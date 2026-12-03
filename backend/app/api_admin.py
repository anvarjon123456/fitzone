"""Administrator endpointlari: abonement turlari, darslar, murabbiylar, a'zoliklar (pulni qaytarish bilan),
foydalanuvchilar, qabulxona, xabarlar, promokod, sertifikat, jihozlar, arizalar, zaxira."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from . import payments as pay
from .api_member import D, money
from .api_public import EMAIL, PHONE, next_code
from .db import Base, get_db
from .deps import audit, err, next_receipt, notify, now_time, roles, today
from .models import (
    Booking,
    Checkin,
    Equipment,
    Gift,
    Klass,
    Lead,
    LoginFail,
    Measure,
    Notification,
    Plan,
    Promo,
    Review,
    Sub,
    Ticket,
    Trainer,
    TSession,
    User,
    Wait,
    Weight,
    WLog,
    Workout,
)
from .payments import gift_code
from .rules import (
    DAYS,
    ZONES,
    check_in_error,
    fmt,
    is_past,
    live_subs,
    overlap,
    sub_status,
    to_min,
)
from .security import hash_password, new_id, temp_password

router = APIRouter(prefix="/api")
Admin = roles("admin")


# ---------------- Abonement turlari ----------------
class PlanIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=80)
    type: str
    days: int = Field(ge=1, le=730)
    price: int = Field(ge=0)
    features: str = ""
    zones: list[str]
    time_from: str = Field(default="", alias="from")
    time_to: str = Field(default="", alias="to")
    freezeMax: int = Field(default=0, ge=0, le=120)
    pt: int = Field(default=0, ge=0, le=100)
    family: int = Field(default=0, ge=0, le=5)
    active: bool = True


def plan_fields(d: PlanIn) -> dict:
    zones = [z for z in d.zones if z in ZONES]
    if not zones:
        err("Kamida bitta zonani tanlang")
    if bool(d.time_from) != bool(d.time_to) or (d.time_from and to_min(d.time_from) >= to_min(d.time_to)):
        err("Kirish vaqti oralig‘i noto‘g‘ri")
    return dict(name=d.name.strip(), category=d.category.strip(), type=d.type, days=d.days, price=d.price, features=d.features,
                zones=zones, time_from=d.time_from, time_to=d.time_to, freeze_max=d.freezeMax, pt=d.pt, family=d.family, active=d.active)


@router.post("/plans")
def create_plan(d: PlanIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    p = Plan(id=new_id(), **plan_fields(d))
    db.add(p)
    audit(db, u.id, "Abonement yaratildi: " + p.name)
    db.commit()
    return p.as_dict()


@router.put("/plans/{pid}")
def update_plan(pid: str, d: PlanIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    p = db.get(Plan, pid) or err("Topilmadi", 404)
    for k, v in plan_fields(d).items():
        setattr(p, k, v)
    audit(db, u.id, "Abonement tahrirlandi: " + p.name)
    db.commit()
    return p.as_dict()


@router.post("/plans/{pid}/toggle")
def toggle_plan(pid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    p = db.get(Plan, pid) or err("Topilmadi", 404)
    p.active = not p.active
    audit(db, u.id, f"Abonement {'faollashtirildi' if p.active else 'nofaol qilindi'}: {p.name}")
    db.commit()
    return {"active": p.active}


@router.delete("/plans/{pid}")
def delete_plan(pid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    p = db.get(Plan, pid) or err("Topilmadi", 404)
    n = db.scalar(select(func.count()).select_from(Sub).where(Sub.plan_id == pid))
    if n:
        err(f"Bu abonement bo‘yicha {n} ta a’zolik bor. O‘rniga nofaol qiling.")
    db.delete(p)
    audit(db, u.id, "Abonement o‘chirildi: " + p.name)
    db.commit()
    return {"ok": True}


# ---------------- Darslar ----------------
class ClassIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    trainerId: str
    day: int = Field(ge=0, le=6)
    time: str
    dur: int = Field(ge=15, le=180)
    cap: int = Field(ge=1, le=100)
    room: str = "Zal"
    zone: str = "group"


def check_class(db: Session, d: ClassIn, cid: str | None):
    st, en = to_min(d.time), to_min(d.time) + d.dur
    if st < 360 or en > 1380:
        err("Dars 06:00–23:00 oralig‘ida bo‘lishi kerak")
    if d.zone not in ZONES or not db.get(Trainer, d.trainerId):
        err("Murabbiy yoki zona noto‘g‘ri")
    for x in db.scalars(select(Klass).where(Klass.day == d.day, Klass.id != (cid or ""))):
        if overlap(st, en, to_min(x.time), to_min(x.time) + x.dur) and (x.trainer_id == d.trainerId or x.room.lower() == d.room.strip().lower()):
            err(f"Vaqt kesishadi: {x.title} ({x.time}, {'murabbiy band' if x.trainer_id == d.trainerId else 'xona band'})")


@router.post("/classes")
def create_class(d: ClassIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    check_class(db, d, None)
    c = Klass(id=new_id(), title=d.title.strip(), trainer_id=d.trainerId, day=d.day, time=d.time, dur=d.dur, cap=d.cap, room=d.room.strip() or "Zal", zone=d.zone)
    db.add(c)
    audit(db, u.id, "Dars qo‘shildi: " + c.title)
    db.commit()
    return c.as_dict()


@router.put("/classes/{cid}")
def update_class(cid: str, d: ClassIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    c = db.get(Klass, cid) or err("Topilmadi", 404)
    check_class(db, d, cid)
    if d.day != c.day or d.time != c.time:  # vaqt o'zgarsa — kelgusi yozilishlar bekor qilinadi
        for b in db.scalars(select(Booking).where(Booking.class_id == cid, Booking.date >= today())):
            if not is_past(b.date, c.time):
                notify(db, b.user_id, "Dars vaqti o‘zgardi", f"“{c.title}” darsi endi {DAYS[d.day]}, {d.time} da. Yozilishingiz bekor qilindi — qayta band qiling.", "📅")
                db.delete(b)
    c.title, c.trainer_id, c.day, c.time, c.dur, c.cap, c.room, c.zone = d.title.strip(), d.trainerId, d.day, d.time, d.dur, d.cap, d.room.strip() or "Zal", d.zone
    audit(db, u.id, "Dars tahrirlandi: " + c.title)
    db.commit()
    return c.as_dict()


@router.delete("/classes/{cid}")
def delete_class(cid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    c = db.get(Klass, cid) or err("Topilmadi", 404)
    for b in db.scalars(select(Booking).where(Booking.class_id == cid, Booking.date >= today())):
        if not is_past(b.date, c.time):
            notify(db, b.user_id, "Dars bekor qilindi", f"“{c.title}” ({fmt(b.date)}) jadvaldan olib tashlandi.", "⚠️")
            db.delete(b)
    db.execute(delete(Wait).where(Wait.class_id == cid))
    db.delete(c)
    audit(db, u.id, "Dars o‘chirildi: " + c.title)
    db.commit()
    return {"ok": True}


# ---------------- Murabbiylar ----------------
class TrainerIn(BaseModel):
    name: str = Field(min_length=1)
    spec: str = Field(min_length=1)
    exp: int = Field(default=0, ge=0, le=60)
    emoji: str = "💪"
    bio: str = ""
    price: int = Field(default=0, ge=0)
    salary: int = Field(default=0, ge=0)
    perClass: int = Field(default=0, ge=0)
    commission: int = Field(default=0, ge=0, le=100)
    # Murabbiyning tizimga kirish hisobi (administrator yaratadi — murabbiy ro'yxatdan o'tmaydi)
    email: str = ""
    phone: str = ""
    password: str = ""
    mustChange: bool = False


def trainer_account(db: Session, t: Trainer, d: TrainerIn, creating: bool) -> User | None:
    """Murabbiy profiliga bog'langan login hisobini yaratadi yoki yangilaydi."""
    acc = db.scalar(select(User).where(User.trainer_id == t.id, User.role == "trainer"))
    email, phone, pw = d.email.strip(), d.phone.strip(), d.password
    if email and not EMAIL.match(email):
        err("Email noto‘g‘ri")
    if phone and not PHONE.match(phone):
        err("Telefon formati: +998 90 123 45 67")
    if pw and len(pw) < 6:
        err("Parol kamida 6 belgidan iborat bo‘lsin")
    if email and db.scalar(select(User).where(func.lower(User.email) == email.lower(), User.id != (acc.id if acc else ""))):
        err("Bu email boshqa foydalanuvchida band")
    if not acc:
        if creating and not (email and pw):
            err("Murabbiy tizimga kirishi uchun email va parol kiriting")
        if not email:
            return None
        if not pw:
            err("Yangi hisob uchun parol kiriting")
        code = next_code(db)
        acc = User(id=new_id(), code=code, ref="REF" + code[3:], name=t.name, email=email, phone=phone or None, role="trainer",
                   trainer_id=t.id, password_hash=hash_password(pw), must_change=d.mustChange, created=today())
        db.add(acc)
        return acc
    acc.name = t.name
    if email:
        acc.email = email
    if phone:
        acc.phone = phone
    if pw:
        acc.password_hash = hash_password(pw)
        acc.must_change = d.mustChange
    return acc


def trainer_fields(d: TrainerIn) -> dict:
    return dict(name=d.name.strip(), spec=d.spec.strip(), exp=d.exp, emoji=d.emoji[:8], bio=d.bio, price=d.price, salary=d.salary,
                per_class=d.perClass, commission=d.commission)


@router.post("/trainers")
def create_trainer(d: TrainerIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    t = Trainer(id=new_id(), **trainer_fields(d))
    db.add(t)
    acc = trainer_account(db, t, d, creating=True)
    audit(db, u.id, "Murabbiy qo‘shildi: " + t.name + (f" (hisob: {acc.email})" if acc else ""))
    db.commit()
    return {**t.as_dict(), "account": acc.as_dict() if acc else None}


@router.put("/trainers/{tid}")
def update_trainer(tid: str, d: TrainerIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    t = db.get(Trainer, tid) or err("Topilmadi", 404)
    for k, v in trainer_fields(d).items():
        setattr(t, k, v)
    acc = trainer_account(db, t, d, creating=False)
    audit(db, u.id, "Murabbiy tahrirlandi: " + t.name + (" (parol yangilandi)" if d.password and acc else ""))
    db.commit()
    return {**t.as_dict(), "account": acc.as_dict() if acc else None}


@router.delete("/trainers/{tid}")
def delete_trainer(tid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    t = db.get(Trainer, tid) or err("Topilmadi", 404)
    if db.scalar(select(Klass).where(Klass.trainer_id == tid)):
        err("Avval bu murabbiyning darslarini boshqaga o‘tkazing")
    if db.scalar(select(TSession).where(TSession.trainer_id == tid, TSession.status.in_(("Kutilmoqda", "Tasdiqlangan")))):
        err("Murabbiyda ochiq seanslar bor")
    db.execute(delete(Review).where(Review.trainer_id == tid))
    for x in db.scalars(select(User).where(User.trainer_id == tid)):
        x.trainer_id = None
        if x.role == "trainer":          # murabbiy profili o'chsa, hisobi oddiy a'zoga aylanadi
            x.role = "member"
    db.delete(t)
    audit(db, u.id, "Murabbiy o‘chirildi: " + t.name)
    db.commit()
    return {"ok": True}


# ---------------- A'zoliklar ----------------
class SubIn(BaseModel):
    userId: str
    planId: str
    start: str
    end: str
    paid: int = Field(ge=0)
    pay: str = "Naqd (kassada)"


@router.post("/subs")
def admin_create_sub(d: SubIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    return _save_sub(db, u, d, None)


@router.put("/subs/{sid}")
def admin_update_sub(sid: str, d: SubIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    return _save_sub(db, u, d, db.get(Sub, sid) or err("Topilmadi", 404))


def _save_sub(db: Session, u: User, d: SubIn, s: Sub | None):
    start, end = D(d.start), D(d.end)
    p = db.get(Plan, d.planId)
    m = db.get(User, d.userId)
    if not p or not m or end < start:
        err("Sanalarni to‘g‘ri kiriting")
    for x in live_subs(db, d.userId):
        if (not s or x.id != s.id) and not x.family_of and x.start <= end and x.end >= start:
            err(f"Sanalar boshqa abonement bilan kesishadi: {db.get(Plan, x.plan_id).name} ({fmt(x.start)}–{fmt(x.end)})")
    if s:
        s.user_id, s.plan_id, s.start, s.end, s.paid, s.price, s.pay = d.userId, d.planId, start, end, d.paid, d.paid, d.pay
        for k in db.scalars(select(Sub).where(Sub.family_of == s.id)):
            k.start, k.end = start, end
        audit(db, u.id, "A’zolik tahrirlandi: " + m.name)
    else:
        s = Sub(id=new_id(), receipt=next_receipt(db), user_id=m.id, plan_id=p.id, start=start, end=end, price=d.paid, paid=d.paid,
                pt_left=p.pt, pay=d.pay, created=today())
        db.add(s)
        notify(db, m.id, "Yangi abonement", f"Sizga “{p.name}” abonementi rasmiylashtirildi ({fmt(start)}–{fmt(end)}).", "🎫")
        audit(db, u.id, "A’zolik qo‘shildi: " + m.name)
    db.commit()
    return s.as_dict()


@router.delete("/subs/{sid}")
def admin_delete_sub(sid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    s = db.get(Sub, sid) or err("Topilmadi", 404)
    db.execute(delete(Sub).where(or_(Sub.id == sid, Sub.family_of == sid)))
    audit(db, u.id, "A’zolik o‘chirildi: " + (db.get(User, s.user_id).name if db.get(User, s.user_id) else "?"))
    db.commit()
    return {"ok": True}


class RefundIn(BaseModel):
    amount: int = Field(ge=0)
    reason: str = ""
    ticketId: str | None = None


# ---------------- To'lov so'rovlarini tasdiqlash ----------------
class ApproveIn(BaseModel):
    method: str | None = None


@router.post("/pay-requests/{rid}/approve")
def approve_pay(rid: str, d: ApproveIn, a=Depends(roles("admin")), db: Session = Depends(get_db)):
    from .models import PayRequest
    r = db.get(PayRequest, rid)
    if not r:
        err("Topilmadi", 404)
    if d.method and d.method not in pay.METHODS:
        err("To‘lov usuli noto‘g‘ri")
    try:
        res = pay.approve(db, r, a.id, d.method)
    except ValueError as e:
        err(str(e))
    db.commit()
    return {"request": r.as_dict(), "result": res.as_dict()}


class RejectIn(BaseModel):
    reason: str = Field(min_length=3, max_length=300)


@router.post("/pay-requests/{rid}/reject")
def reject_pay(rid: str, d: RejectIn, a=Depends(roles("admin")), db: Session = Depends(get_db)):
    from .models import PayRequest
    r = db.get(PayRequest, rid)
    if not r:
        err("Topilmadi", 404)
    try:
        pay.release(db, r, "rejected", a.id, d.reason.strip())
    except ValueError as e:
        err(str(e))
    audit(db, a.id, f"To‘lov so‘rovi rad etildi: {money(r.amount)} — {d.reason.strip()}")
    db.commit()
    return r.as_dict()


@router.post("/subs/{sid}/refund")
def refund(sid: str, d: RefundIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    s = db.get(Sub, sid) or err("Topilmadi", 404)
    if s.status == "refunded" or s.family_of:
        err("Bu a’zolik bo‘yicha qaytarib bo‘lmaydi")
    if d.amount > (s.paid or 0):
        err(f"Summa 0 – {money(s.paid)} oralig‘ida bo‘lsin")
    s.status, s.frozen = "refunded", False
    s.refund = {"amount": d.amount, "date": today().isoformat(), "reason": d.reason.strip() or "—", "by": u.id}
    m = db.get(User, s.user_id)
    if s.balance_used and m:
        m.balance = (m.balance or 0) + s.balance_used
    affected = [s.user_id]
    for k in db.scalars(select(Sub).where(Sub.family_of == s.id)):
        k.status, k.refund = "refunded", {"amount": 0, "date": today().isoformat(), "reason": "Asosiy abonement qaytarildi"}
        affected.append(k.user_id)
    db.flush()
    from .rules import sub_on
    for b in db.scalars(select(Booking).where(Booking.user_id.in_(affected), Booking.status == "band", Booking.date >= today())):
        c = db.get(Klass, b.class_id)
        if c and not is_past(b.date, c.time) and not sub_on(db, b.user_id, b.date):
            db.delete(b)
    p = db.get(Plan, s.plan_id)
    notify(db, s.user_id, "Pul qaytarildi ↩️", f"“{p.name}” abonementi bekor qilindi. Qaytarilgan summa: {money(d.amount)}.", "↩️")
    if d.ticketId:
        t = db.get(Ticket, d.ticketId)
        if t:
            t.messages = t.messages + [{"from": u.id, "text": f"Abonement bekor qilindi, {money(d.amount)} qaytarildi.", "at": today().isoformat()}]
            t.status = "Yopilgan"
    audit(db, u.id, f"Pul qaytarildi: {m.name if m else '?'} — {money(d.amount)}")
    db.commit()
    return {"ok": True}


@router.post("/subs/{sid}/remind")
def remind(sid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    s = db.get(Sub, sid) or err("Topilmadi", 404)
    notify(db, s.user_id, "Abonement tugayapti", f"“{db.get(Plan, s.plan_id).name}” abonementingiz {fmt(s.end)} kuni tugaydi. Uzaytirish uchun “Abonementlar” bo‘limiga o‘ting.", "⏳", u.id)
    db.commit()
    return {"ok": True}


# ---------------- Qabulxona ----------------
class CheckIn(BaseModel):
    userId: str | None = None
    code: str | None = None


@router.post("/checkins")
def check_in(d: CheckIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    m = db.get(User, d.userId) if d.userId else db.scalar(select(User).where(User.code == (d.code or "").strip().upper()))
    why = check_in_error(db, m)
    if why:
        err(f"{m.name + ': ' if m else ''}{why}")
    db.add(Checkin(id=new_id(), user_id=m.id, date=today(), time=now_time(), by=u.id))
    audit(db, u.id, "Check-in: " + m.name)
    db.commit()
    classes = [f"{c.time} {c.title}" for b in db.scalars(select(Booking).where(Booking.user_id == m.id, Booking.date == today(), Booking.status == "band"))
               if (c := db.get(Klass, b.class_id))]
    return {"name": m.name, "classes": classes}


# ---------------- Foydalanuvchilar ----------------
def last_admin(db: Session, x: User) -> bool:
    return x.role == "admin" and (db.scalar(select(func.count()).select_from(User).where(User.role == "admin", User.blocked == False)) or 0) <= 1


class UserIn(BaseModel):
    name: str = Field(min_length=3)
    email: str
    phone: str = ""
    role: str = "member"
    password: str = Field(min_length=6)
    trainerId: str | None = None


@router.post("/users")
def create_user(d: UserIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    if not EMAIL.match(d.email) or d.role not in ("admin", "trainer", "member"):
        err("Ism va emailni to‘g‘ri kiriting")
    if db.scalar(select(User).where(func.lower(User.email) == d.email.lower())):
        err("Bu email band")
    if d.phone and not PHONE.match(d.phone):
        err("Telefon formati: +998 90 123 45 67")
    if d.role == "trainer" and not db.get(Trainer, d.trainerId or ""):
        err("Bo‘sh murabbiy profili yo‘q")
    code = next_code(db)
    x = User(id=new_id(), code=code, ref="REF" + code[3:], name=d.name.strip(), email=d.email.strip(), phone=d.phone or None, role=d.role,
             trainer_id=d.trainerId if d.role == "trainer" else None, password_hash=hash_password(d.password), must_change=True, created=today())
    db.add(x)
    audit(db, u.id, "Foydalanuvchi qo‘shildi: " + x.email)
    db.commit()
    return x.as_dict()


class RoleIn(BaseModel):
    role: str
    trainerId: str | None = None


@router.post("/users/{uid}/role")
def set_role(uid: str, d: RoleIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    x = db.get(User, uid) or err("Topilmadi", 404)
    if x.id == u.id or (last_admin(db, x) and d.role != "admin"):
        err("Oxirgi administratorning rolini o‘zgartirib bo‘lmaydi")
    if d.role not in ("admin", "trainer", "member"):
        err("Noto‘g‘ri rol")
    if d.role == "trainer":
        if not db.get(Trainer, d.trainerId or ""):
            err("Murabbiy profilini tanlang")
        if db.scalar(select(User).where(User.trainer_id == d.trainerId, User.id != uid)):
            err("Bu profil boshqa hisobga biriktirilgan")
    x.role, x.trainer_id = d.role, d.trainerId if d.role == "trainer" else None
    notify(db, x.id, "Rolingiz o‘zgardi", f"Sizning yangi rolingiz: {d.role}", "🛡️", u.id)
    audit(db, u.id, f"Rol o‘zgardi: {x.name} → {d.role}")
    db.commit()
    return {"ok": True}


@router.post("/users/{uid}/block")
def toggle_block(uid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    x = db.get(User, uid) or err("Topilmadi", 404)
    if x.id == u.id or (not x.blocked and last_admin(db, x)):
        err("Oxirgi administratorni bloklab bo‘lmaydi")
    x.blocked = not x.blocked
    audit(db, u.id, f"{'Bloklandi' if x.blocked else 'Blokdan chiqarildi'}: {x.name}")
    db.commit()
    return {"blocked": x.blocked}


@router.post("/users/{uid}/reset-password")
def reset_password(uid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    x = db.get(User, uid) or err("Topilmadi", 404)
    pw = temp_password()
    x.password_hash, x.must_change = hash_password(pw), True
    lf = db.get(LoginFail, x.email.lower())
    if lf:
        db.delete(lf)
    audit(db, u.id, "Parol tiklandi: " + x.name)
    db.commit()
    return {"password": pw}


@router.delete("/users/{uid}")
def delete_user(uid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    x = db.get(User, uid) or err("Topilmadi", 404)
    if x.id == u.id or last_admin(db, x):
        err("Oxirgi administratorni o‘chirib bo‘lmaydi")
    sub_ids = list(db.scalars(select(Sub.id).where(Sub.user_id == uid)))
    db.execute(delete(Sub).where(Sub.family_of.in_(sub_ids)))
    for M in (Sub, Booking, Wait, TSession, Review, Checkin, Weight, Measure, Workout, WLog, Ticket):
        db.execute(delete(M).where(M.user_id == uid))
    db.execute(delete(Notification).where(Notification.to_target == uid))
    db.delete(x)
    audit(db, u.id, "Foydalanuvchi o‘chirildi: " + x.name)
    db.commit()
    return {"ok": True}


# ---------------- Xabarlar ----------------
class NotifIn(BaseModel):
    to: str
    type: str = "📢"
    title: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=1, max_length=500)


@router.post("/notifications")
def send(d: NotifIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    if d.to == "all":
        notify(db, None, d.title, d.text, d.type, u.id)
        n = None
    else:
        if d.to == "trainers":
            ids = list(db.scalars(select(User.id).where(User.role == "trainer")))
        elif d.to in ("active", "expiring"):
            want = ("Faol", "Tugayapti") if d.to == "active" else ("Tugayapti",)
            ids = list({s.user_id for s in db.scalars(select(Sub)) if sub_status(s) in want})
        else:
            ids = [d.to]
        for i in ids:
            notify(db, i, d.title, d.text, d.type, u.id)
        n = len(ids)
    audit(db, u.id, "Xabar yuborildi: " + d.title)
    db.commit()
    return {"count": n}


@router.delete("/notifications/{nid}")
def del_notif(nid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    db.execute(delete(Notification).where(Notification.id == nid))
    db.commit()
    return {"ok": True}


# ---------------- Promokod va sertifikatlar ----------------
class PromoIn(BaseModel):
    code: str = Field(pattern=r"^[A-Za-z0-9]{3,20}$")
    percent: int = Field(ge=1, le=90)
    limit: int = Field(default=0, ge=0)
    perUser: int = Field(default=1, ge=0)
    until: str = ""
    active: bool = True


def promo_save(db, u, d: PromoIn, p: Promo | None):
    code = d.code.upper()
    if db.scalar(select(Promo).where(Promo.code == code, Promo.id != (p.id if p else ""))):
        err("Bu kod mavjud")
    p = p or Promo(id=new_id(), uses=0)
    p.code, p.percent, p.limit, p.per_user, p.until, p.active = code, d.percent, d.limit, d.perUser, (D(d.until) if d.until else None), d.active
    db.add(p)
    audit(db, u.id, "Promokod saqlandi: " + code)
    db.commit()
    return p.as_dict()


@router.post("/promos")
def create_promo(d: PromoIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    return promo_save(db, u, d, None)


@router.put("/promos/{pid}")
def update_promo(pid: str, d: PromoIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    return promo_save(db, u, d, db.get(Promo, pid) or err("Topilmadi", 404))


@router.post("/promos/{pid}/toggle")
def toggle_promo(pid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    p = db.get(Promo, pid) or err("Topilmadi", 404)
    p.active = not p.active
    db.commit()
    return {"active": p.active}


@router.delete("/promos/{pid}")
def delete_promo(pid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    db.execute(delete(Promo).where(Promo.id == pid))
    audit(db, u.id, "Promokod o‘chirildi")
    db.commit()
    return {"ok": True}


class AdminGiftIn(BaseModel):
    amount: int = Field(ge=10000)


@router.post("/gifts")
def admin_gift(d: AdminGiftIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    g = Gift(id=new_id(), code=gift_code(), amount=d.amount, buyer_id=u.id, created=today(), pay="Admin", receipt="—")
    db.add(g)
    audit(db, u.id, "Sertifikat yaratildi: " + g.code)
    db.commit()
    return g.as_dict()


@router.delete("/gifts/{gid}")
def delete_gift(gid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    g = db.get(Gift, gid) or err("Topilmadi", 404)
    if g.redeemed_by:
        err("Ishlatilgan sertifikatni o‘chirib bo‘lmaydi")
    db.delete(g)
    db.commit()
    return {"ok": True}


# ---------------- Jihozlar ----------------
class EqIn(BaseModel):
    name: str = Field(min_length=1)
    category: str = "Boshqa"
    qty: int = Field(ge=1)
    status: str = "Ishlaydi"
    service: str


@router.post("/equipment")
def create_eq(d: EqIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    return _eq(db, u, d, None)


@router.put("/equipment/{eid}")
def update_eq(eid: str, d: EqIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    return _eq(db, u, d, db.get(Equipment, eid) or err("Topilmadi", 404))


def _eq(db, u, d: EqIn, e: Equipment | None):
    sv = D(d.service)
    if sv > today():
        err("Xizmat sanasi kelajakda bo‘lmaydi")
    if d.status not in ("Ishlaydi", "Ta’mirda", "Nosoz"):
        err("Noto‘g‘ri holat")
    e = e or Equipment(id=new_id())
    e.name, e.category, e.qty, e.status, e.service = d.name.strip(), d.category.strip() or "Boshqa", d.qty, d.status, sv
    db.add(e)
    audit(db, u.id, "Jihoz saqlandi: " + e.name)
    db.commit()
    return e.as_dict()


class EqStatusIn(BaseModel):
    status: str


@router.post("/equipment/{eid}/status")
def eq_status(eid: str, d: EqStatusIn, u: User = Depends(Admin), db: Session = Depends(get_db)):
    e = db.get(Equipment, eid) or err("Topilmadi", 404)
    if d.status not in ("Ishlaydi", "Ta’mirda", "Nosoz"):
        err("Noto‘g‘ri holat")
    e.status = d.status
    audit(db, u.id, f"Jihoz holati: {e.name} → {d.status}")
    db.commit()
    return {"ok": True}


@router.post("/equipment/{eid}/service")
def eq_service(eid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    e = db.get(Equipment, eid) or err("Topilmadi", 404)
    e.service, e.status = today(), "Ishlaydi"
    audit(db, u.id, "Texnik xizmat: " + e.name)
    db.commit()
    return {"ok": True}


@router.delete("/equipment/{eid}")
def delete_eq(eid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    db.execute(delete(Equipment).where(Equipment.id == eid))
    audit(db, u.id, "Jihoz o‘chirildi")
    db.commit()
    return {"ok": True}


@router.delete("/leads/{lid}")
def delete_lead(lid: str, u: User = Depends(Admin), db: Session = Depends(get_db)):
    db.execute(delete(Lead).where(Lead.id == lid))
    audit(db, u.id, "Ariza yopildi")
    db.commit()
    return {"ok": True}


# ---------------- Zaxira va demo ----------------
@router.get("/admin/backup")
def backup(u: User = Depends(Admin), db: Session = Depends(get_db)):
    """Barcha jadvallar JSON ko'rinishida (parol xeshlarisiz). To'liq zaxira uchun serverda pg_dump ishlating."""
    audit(db, u.id, "Zaxira nusxa olindi")
    db.commit()
    out = {}
    for t in Base.metadata.sorted_tables:
        M = next((m for m in Base.registry.mappers if m.local_table is t), None)
        if M and hasattr(M.class_, "as_dict"):
            out[t.name] = [r.as_dict() for r in db.scalars(select(M.class_))]
    return out


@router.post("/admin/reset-demo")
def reset_demo(u: User = Depends(Admin)):
    from .config import settings
    if not settings.SEED_DEMO:
        err("Demo rejim o‘chirilgan (SEED_DEMO=false)", 403)
    from .seed import reset
    reset()
    return {"ok": True}
