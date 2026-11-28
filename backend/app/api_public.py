"""Ochiq endpointlar (tizimga kirmasdan): bosh sahifa ma'lumotlari, ariza, kirish, ro'yxatdan o'tish."""
import datetime as dt
import re

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .deps import audit, current_user, err, notify, now, today, utcnow
from .models import (
    Booking,
    Checkin,
    Klass,
    Lead,
    LoginFail,
    Plan,
    Review,
    Sub,
    Trainer,
    User,
)
from .rules import RULES
from .security import create_token, hash_password, new_id, verify_password

router = APIRouter(prefix="/api")
PHONE = re.compile(r"^\+?998[\s-]?\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}$")
EMAIL = re.compile(r"^\S+@\S+\.\S+$")
PUBLIC_TRAINER = ("id", "name", "spec", "exp", "emoji", "bio", "price")


@router.get("/health")
def health():
    return {"ok": True, "time": now().isoformat()}


@router.get("/public")
def public(db: Session = Depends(get_db)):
    """Bosh sahifa uchun: abonementlar, murabbiylar, jadval, joylar soni, sharhlar va umumiy raqamlar."""
    t = today()
    reviews = list(db.scalars(select(Review)))
    rev_users = {r.user_id for r in reviews}
    users = [{"id": u.id, "name": u.name, "role": u.role} for u in db.scalars(select(User).where(User.id.in_(rev_users)))]
    counts = db.execute(select(Booking.class_id, Booking.date, func.count()).where(Booking.date >= t).group_by(Booking.class_id, Booking.date)).all()
    # joylar soni uchun anonim yozuvlar (kim yozilgani ko'rsatilmaydi)
    bookings = [{"id": f"x{i}_{j}", "userId": None, "classId": c, "date": d.isoformat(), "status": "band"} for i, (c, d, n) in enumerate(counts) for j in range(n)]
    members = db.scalar(select(func.count()).select_from(User).where(User.role == "member", User.blocked == False)) or 0
    active = db.scalar(select(func.count(func.distinct(Sub.user_id))).where(Sub.status != "refunded", Sub.frozen == False, Sub.start <= t, Sub.end >= t)) or 0
    week = db.scalar(select(func.count()).select_from(Checkin).where(Checkin.date > t - dt.timedelta(days=7))) or 0
    return {
        "plans": [p.as_dict() for p in db.scalars(select(Plan).where(Plan.active == True))],
        "trainers": [{k: v for k, v in tr.as_dict().items() if k in PUBLIC_TRAINER} for tr in db.scalars(select(Trainer))],
        "classes": [c.as_dict() for c in db.scalars(select(Klass))],
        "reviews": [r.as_dict() for r in reviews], "users": users, "bookings": bookings,
        "publicStats": {"members": members, "active": active, "week": week},
    }


class LeadIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    phone: str
    msg: str = Field(default="", max_length=1000)


@router.post("/leads")
def create_lead(d: LeadIn, db: Session = Depends(get_db)):
    if not PHONE.match(d.phone.strip()):
        err("Telefon formati: +998 90 123 45 67")
    db.add(Lead(id=new_id(), name=d.name.strip(), phone=d.phone.strip(), msg=d.msg, created=today()))
    notify(db, "admins", "Saytdan yangi ariza", f"{d.name} ({d.phone}): {d.msg or '—'}", "📞")
    db.commit()
    return {"ok": True}


# ---------------- Autentifikatsiya ----------------
class LoginIn(BaseModel):
    email: str
    password: str
    remember: bool = True


def session_out(u: User, remember: bool) -> dict:
    token, exp = create_token(u.id, remember)
    return {"token": token, "exp": exp, "remember": remember, "user": u.as_dict()}


@router.post("/auth/login")
def login(d: LoginIn, db: Session = Depends(get_db)):
    em = d.email.strip().lower()
    if not em or not d.password:
        err("Email va parolni kiriting")
    lf = db.get(LoginFail, em)
    nowu = utcnow()
    if lf and lf.until and lf.until > nowu:
        err(f"Juda ko‘p xato urinish. {int((lf.until - nowu).total_seconds() // 60) + 1} daqiqadan so‘ng qayta urinib ko‘ring.", 429)
    u = db.scalar(select(User).where(func.lower(User.email) == em))
    if not u or not verify_password(d.password, u.password_hash):
        lf = lf or LoginFail(email=em, n=0)
        db.add(lf)
        lf.n += 1
        left = settings.LOGIN_MAX_FAILS - lf.n
        if lf.n >= settings.LOGIN_MAX_FAILS:
            lf.until, lf.n = nowu + dt.timedelta(minutes=settings.LOGIN_LOCK_MIN), 0
            audit(db, None, f"Kirish bloklandi (ko‘p xato): {em}")
        db.commit()
        err("Email yoki parol noto‘g‘ri" + (f" (qolgan urinishlar: {left})" if left > 0 else ""), 401)
    if u.blocked:
        err("Hisobingiz bloklangan. Administratorga murojaat qiling.", 403)
    if lf:
        db.delete(lf)
    audit(db, u.id, "Tizimga kirdi")
    db.commit()
    return session_out(u, d.remember)


class RegisterIn(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    email: str
    phone: str = ""
    password: str = Field(min_length=6, max_length=128)
    ref: str = ""


def next_code(db: Session) -> str:
    n = 1001
    codes = set(db.scalars(select(User.code)))
    while f"FZ-{n}" in codes:
        n += 1
    return f"FZ-{n}"


@router.post("/auth/register")
def register(d: RegisterIn, db: Session = Depends(get_db)):
    if not EMAIL.match(d.email):
        err("Email noto‘g‘ri formatda")
    if db.scalar(select(User).where(func.lower(User.email) == d.email.lower())):
        err("Bu email allaqachon ro‘yxatdan o‘tgan")
    if d.phone and not PHONE.match(d.phone.strip()):
        err("Telefon formati: +998 90 123 45 67")
    ref_u = None
    if d.ref:
        ref_u = db.scalar(select(User).where(User.ref == d.ref.strip().upper(), User.role == "member"))
        if not ref_u:
            err("Taklif kodi topilmadi")
    code = next_code(db)
    u = User(id=new_id(), code=code, ref="REF" + code[3:], name=d.name.strip(), email=d.email.strip(), phone=d.phone.strip() or None,
             role="member", password_hash=hash_password(d.password), created=today(), balance=0)
    db.add(u)
    notify(db, u.id, "Xush kelibsiz!", "Ro‘yxatdan o‘tganingiz bilan tabriklaymiz! Birinchi abonementga 20% chegirma: YANGI20", "🎉")
    if ref_u:
        u.referred_by = ref_u.id
        u.balance += RULES["refer_bonus_new"]
        ref_u.balance = (ref_u.balance or 0) + RULES["refer_bonus_old"]
        notify(db, u.id, "Taklif bonusi", f"{RULES['refer_bonus_new']:,} so‘m bonus hamyoningizga tushdi.".replace(",", " "), "🎁")
        notify(db, ref_u.id, "Do‘stingiz qo‘shildi! 🎉", f"{u.name} sizning kodingiz bilan ro‘yxatdan o‘tdi. Hamyoningizga {RULES['refer_bonus_old']:,} so‘m bonus qo‘shildi.".replace(",", " "), "🎁")
    notify(db, "admins", "Yangi a’zo", f"{u.name} ro‘yxatdan o‘tdi.", "👤")
    audit(db, u.id, "Ro‘yxatdan o‘tdi: " + u.email)
    db.commit()
    return session_out(u, True)


class PwIn(BaseModel):
    old: str = ""
    new: str = Field(min_length=6, max_length=128)


@router.post("/auth/change-password")
def change_password(d: PwIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    if not u.must_change and not verify_password(d.old, u.password_hash):
        err("Joriy parol noto‘g‘ri")
    u.password_hash, u.must_change = hash_password(d.new), False
    audit(db, u.id, "Parol o‘zgartirildi")
    db.commit()
    return {"ok": True}


@router.post("/auth/logout")
def logout(u: User = Depends(current_user), db: Session = Depends(get_db)):
    audit(db, u.id, "Tizimdan chiqdi")
    db.commit()
    return {"ok": True}
