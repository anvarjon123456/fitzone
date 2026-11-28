"""A'zo va murabbiy amallari: profil, abonement xaridi, muzlatish, oila, darsga yozilish, navbat,
shaxsiy mashg'ulot, davomat, sharh, murojaat, bildirishnoma, sog'liq ma'lumotlari, hamyon."""
import datetime as dt

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import payments as pay
from .api_public import EMAIL, PHONE
from .db import get_db
from .deps import audit, current_user, err, notify, roles, today
from .models import (
    Booking,
    Gift,
    Klass,
    Measure,
    Notification,
    PayRequest,
    Plan,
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
from .rules import (
    DAYS,
    RULES,
    book_error,
    can_cancel,
    can_freeze,
    can_review,
    fmt,
    free_slots,
    is_past,
    member_busy,
    minutes_until,
    next_start,
    penalty_until,
    promo_check,
    sub_on,
    to_min,
    trainer_busy,
    unfreeze,
)
from .security import new_id

router = APIRouter(prefix="/api")
money = lambda n: f"{int(n):,}".replace(",", " ") + " so‘m"


def D(s: str) -> dt.date:
    try:
        return dt.date.fromisoformat(s)
    except (TypeError, ValueError):
        err("Sana noto‘g‘ri")


def owned(obj, u: User, msg="Topilmadi"):
    if not obj or (obj.user_id != u.id and u.role != "admin"):
        err(msg, 404)
    return obj


# ---------------- Profil ----------------
class MeIn(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=120)
    email: str | None = None
    phone: str | None = None
    height: int | None = Field(default=None, ge=100, le=230)
    age: int | None = Field(default=None, ge=14, le=90)
    goal: float | None = Field(default=None, ge=25, le=300)
    telegramChatId: str | None = None


@router.patch("/me")
def update_me(d: MeIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    if d.email is not None:
        if not EMAIL.match(d.email):
            err("Email noto‘g‘ri formatda")
        if db.scalar(select(User).where(func.lower(User.email) == d.email.lower(), User.id != u.id)):
            err("Bu email band")
        u.email = d.email.strip()
    if d.phone is not None:
        if d.phone and not PHONE.match(d.phone.strip()):
            err("Telefon formati: +998 90 123 45 67")
        u.phone = d.phone.strip() or None
    for k in ("name", "height", "age", "goal"):
        v = getattr(d, k)
        if v is not None:
            setattr(u, k, v.strip() if isinstance(v, str) else v)
    if d.telegramChatId is not None:
        u.telegram_chat_id = d.telegramChatId.strip() or None
    audit(db, u.id, "Profil yangilandi")
    db.commit()
    return u.as_dict()


# ---------------- Abonement ----------------
class PromoIn(BaseModel):
    code: str


@router.post("/promos/check")
def check_promo(d: PromoIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        p = promo_check(db, d.code, u.id)
    except ValueError as e:
        err(str(e))
    return {"percent": p.percent if p else 0}


PROOF_MAX = 2_000_000   # chek rasmi (data URL) — taxminan 1.4 MB gacha


def check_proof(proof: str | None) -> str | None:
    if not proof:
        return None
    if len(proof) > PROOF_MAX or not proof.startswith(("data:image/jpeg;base64,", "data:image/png;base64,", "data:image/webp;base64,")):
        err("Chek rasmi JPG/PNG/WEBP formatida va 1.4 MB dan kichik bo‘lishi kerak")
    return proof


class BuyIn(BaseModel):
    planId: str
    start: str
    pay: str
    promo: str = ""
    useBalance: bool = False
    note: str = Field(default="", max_length=300)
    proof: str | None = None


@router.post("/subs/buy")
def buy(d: BuyIn, u: User = Depends(roles("member")), db: Session = Depends(get_db)):
    """Abonement uchun TO'LOV SO'ROVI yaratadi. Abonement administrator to'lovni tasdiqlagach faollashadi."""
    p = db.get(Plan, d.planId)
    if not p or not p.active:
        err("Abonement topilmadi")
    if d.pay not in pay.METHODS:
        err("To‘lov usulini tanlang")
    if len(pay.pending_of(db, u.id)) >= 3:
        err("Sizda 3 ta to‘lanmagan so‘rov bor. Avval ularni to‘lang yoki bekor qiling.")
    start, ns = D(d.start), next_start(db, u.id)
    if start < ns:
        err(f"Boshlanish sanasi {fmt(ns)} dan oldin bo‘lmaydi")
    try:
        pr = promo_check(db, d.promo, u.id)
    except ValueError as e:
        err(str(e))
    price = round(p.price * (100 - (pr.percent if pr else 0)) / 100)
    bal = min(u.balance or 0, price) if d.useBalance else 0
    r = pay.create(db, u, kind="sub", method=d.pay, price=price, balance_used=bal, plan=p, start=start, promo=pr,
                   note=d.note.strip(), proof=check_proof(d.proof))
    if r.amount == 0:                       # to'liq bonus hisobidan — darhol faollashadi
        pay.approve(db, r, u.id, "Bonus hamyon")
        audit(db, u.id, f"Abonement bonus hisobidan olindi: {p.name}")
        db.commit()
        return r.as_dict()
    notify(db, u.id, "To‘lov so‘rovi qabul qilindi 🧾",
           f"“{p.name}” — {money(r.amount)} ({d.pay}). {fmt(r.due)} gacha to‘lang; administrator tasdiqlagach abonement faollashadi.", "🧾")
    notify(db, "admins", "Yangi to‘lov so‘rovi", f"{u.name}: “{p.name}” — {money(r.amount)} ({d.pay}).", "🧾")
    audit(db, u.id, f"To‘lov so‘rovi: {p.name} — {money(r.amount)}")
    db.commit()
    return r.as_dict()


@router.post("/subs/{sid}/freeze")
def freeze(sid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    s = owned(db.get(Sub, sid), u)
    why = can_freeze(db, s)
    if why:
        err(why)
    s.frozen, s.frozen_at, s.freeze_count = True, today(), (s.freeze_count or 0) + 1
    for k in db.scalars(select(Sub).where(Sub.family_of == s.id)):
        k.frozen, k.frozen_at = True, today()
    audit(db, u.id, "Abonement muzlatildi")
    db.commit()
    return {"ok": True}


@router.post("/subs/{sid}/unfreeze")
def unfreeze_ep(sid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    s = owned(db.get(Sub, sid), u)
    if not s.frozen:
        err("Abonement muzlatilmagan")
    used = unfreeze(db, s)
    audit(db, u.id, f"Abonement davom ettirildi (+{used} kun)")
    db.commit()
    return {"used": used}


class EmailIn(BaseModel):
    email: str


@router.post("/subs/{sid}/family")
def add_family(sid: str, d: EmailIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    s = owned(db.get(Sub, sid), u)
    p = db.get(Plan, s.plan_id)
    kids = list(db.scalars(select(Sub).where(Sub.family_of == sid, Sub.status != "refunded")))
    if not p.family or s.family_of or s.status == "refunded":
        err("Bu abonementga oila a’zosi qo‘shib bo‘lmaydi")
    if len(kids) >= p.family:
        err("Barcha o‘rinlar band")
    f = db.scalar(select(User).where(func.lower(User.email) == d.email.strip().lower()))
    if not f:
        err("Bu email bilan a’zo topilmadi")
    if f.id == s.user_id or f.role != "member":
        err("Bu foydalanuvchini qo‘shib bo‘lmaydi")
    if any(k.user_id == f.id for k in kids):
        err("Allaqachon qo‘shilgan")
    db.add(Sub(id=new_id(), receipt="—", user_id=f.id, plan_id=p.id, start=s.start, end=s.end, price=0, paid=0, frozen=s.frozen,
               frozen_at=s.frozen_at, pay="Oilaviy", created=today(), family_of=s.id))
    notify(db, f.id, "Oilaviy abonementga qo‘shildingiz 👨‍👩‍👧", f"{u.name} sizni “{p.name}” rejasiga qo‘shdi ({fmt(s.start)} – {fmt(s.end)}).", "👨‍👩‍👧")
    audit(db, u.id, "Oila a’zosi qo‘shildi: " + f.name)
    db.commit()
    return {"ok": True}


@router.delete("/subs/{sid}/family/{kid}")
def remove_family(sid: str, kid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    owned(db.get(Sub, sid), u)
    k = db.get(Sub, kid)
    if not k or k.family_of != sid:
        err("Topilmadi", 404)
    db.delete(k)
    notify(db, k.user_id, "Oilaviy abonementdan chiqarildingiz", "Oilaviy rejadagi o‘rningiz bekor qilindi.", "ℹ️")
    db.commit()
    return {"ok": True}


class TextIn(BaseModel):
    text: str = Field(min_length=5, max_length=1000)


@router.post("/subs/{sid}/cancel-request")
def cancel_request(sid: str, d: TextIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    s = owned(db.get(Sub, sid), u)
    p = db.get(Plan, s.plan_id)
    db.add(Ticket(id=new_id(), user_id=u.id, subject="Abonementni bekor qilish", sub_id=sid, status="Ochiq", created=today(),
                  messages=[{"from": u.id, "text": f"{p.name} ({s.receipt}): {d.text.strip()}", "at": today().isoformat()}]))
    notify(db, "admins", "Bekor qilish so‘rovi", f"{u.name}: {p.name}", "↩️")
    db.commit()
    return {"ok": True}


# ---------------- Guruh darslari ----------------
class BookIn(BaseModel):
    classId: str
    date: str


def promote_wait(db: Session, cid: str, d: dt.date):
    """Joy bo'shasa — navbatdagi birinchi mos a'zoga avtomatik band qilinadi."""
    c = db.get(Klass, cid)
    if not c or is_past(d, c.time):
        return
    for w in db.scalars(select(Wait).where(Wait.class_id == cid, Wait.date == d).order_by(Wait.created_at)):
        if db.scalar(select(func.count()).select_from(Booking).where(Booking.class_id == cid, Booking.date == d)) >= c.cap:
            break
        db.delete(w)
        wu = db.get(User, w.user_id)
        db.flush()
        if wu and not book_error(db, wu, c, d):
            db.add(Booking(id=new_id(), user_id=wu.id, class_id=cid, date=d, status="band", created=today()))
            db.flush()
            notify(db, wu.id, "Navbatingiz keldi! 🎉", f"“{c.title}” darsida joy bo‘shadi va sizga band qilindi: {DAYS[d.weekday()]}, {fmt(d)}, {c.time}.", "⏳")


@router.post("/bookings")
def book(d: BookIn, u: User = Depends(roles("member")), db: Session = Depends(get_db)):
    c, day = db.get(Klass, d.classId), D(d.date)
    if not c:
        err("Dars topilmadi", 404)
    why = book_error(db, u, c, day)
    if why:
        err(why)
    if db.scalar(select(func.count()).select_from(Booking).where(Booking.class_id == c.id, Booking.date == day)) >= c.cap:
        err("Joy qolmagan — navbatga yoziling")
    db.add(Booking(id=new_id(), user_id=u.id, class_id=c.id, date=day, status="band", created=today()))
    notify(db, u.id, "Darsga yozildingiz", f"{c.title} — {DAYS[day.weekday()]}, {fmt(day)}, {c.time} ({c.room}).", "📅")
    audit(db, u.id, f"Darsga yozildi: {c.title} {fmt(day)}")
    db.commit()
    return {"ok": True}


@router.delete("/bookings/{bid}")
def cancel_booking(bid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    b = owned(db.get(Booking, bid), u)
    if u.role != "admin" and not can_cancel(db, b):
        err(f"Darsdan {RULES['cancel_before_min']} daqiqadan kam vaqt qolgan — bekor qilib bo‘lmaydi")
    cid, day = b.class_id, b.date
    db.delete(b)
    db.flush()
    promote_wait(db, cid, day)
    audit(db, u.id, "Dars bekor qilindi")
    db.commit()
    return {"ok": True}


@router.post("/waitlist")
def join_wait(d: BookIn, u: User = Depends(roles("member")), db: Session = Depends(get_db)):
    c, day = db.get(Klass, d.classId), D(d.date)
    if not c:
        err("Dars topilmadi", 404)
    why = book_error(db, u, c, day)
    if why:
        err(why)
    if not db.scalar(select(Wait).where(Wait.user_id == u.id, Wait.class_id == c.id, Wait.date == day)):
        db.add(Wait(id=new_id(), user_id=u.id, class_id=c.id, date=day))
    db.commit()
    return {"ok": True}


@router.delete("/waitlist")
def leave_wait(classId: str, date: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    for w in db.scalars(select(Wait).where(Wait.user_id == u.id, Wait.class_id == classId, Wait.date == D(date))):
        db.delete(w)
    db.commit()
    return {"ok": True}


class AttIn(BaseModel):
    status: str


def staff_for_class(u: User, c: Klass | None):
    if not c or not (u.role == "admin" or (u.role == "trainer" and u.trainer_id == c.trainer_id)):
        err("Ruxsat yo‘q", 403)


@router.post("/bookings/{bid}/attendance")
def attendance(bid: str, d: AttIn, u: User = Depends(roles("admin", "trainer")), db: Session = Depends(get_db)):
    b = db.get(Booking, bid)
    if not b or d.status not in ("keldi", "kelmadi", "band"):
        err("Noto‘g‘ri so‘rov")
    c = db.get(Klass, b.class_id)
    staff_for_class(u, c)
    if b.date > today():
        err("Davomatni dars kuni belgilash mumkin")
    before = penalty_until(db, b.user_id)
    b.status = d.status
    db.flush()
    after = penalty_until(db, b.user_id)
    if not before and after:
        notify(db, b.user_id, "Band qilishda cheklov ⛔", f"{RULES['no_show_window']} kun ichida {RULES['no_show_limit']} marta darsga kelmadingiz — {fmt(after)} gacha guruh darslariga yozila olmaysiz.", "⚠️")
    audit(db, u.id, f"Davomat: {d.status} ({c.title} {fmt(b.date)})")
    db.commit()
    return {"ok": True}


class DateIn(BaseModel):
    date: str


@router.post("/classes/{cid}/attendance-all")
def attendance_all(cid: str, d: DateIn, u: User = Depends(roles("admin", "trainer")), db: Session = Depends(get_db)):
    c = db.get(Klass, cid)
    staff_for_class(u, c)
    day = D(d.date)
    if day > today():
        err("Davomatni dars kuni belgilash mumkin")
    for b in db.scalars(select(Booking).where(Booking.class_id == cid, Booking.date == day, Booking.status == "band")):
        b.status = "keldi"
    audit(db, u.id, f"Davomat: hammasi keldi ({c.title} {fmt(day)})")
    db.commit()
    return {"ok": True}


# ---------------- Shaxsiy mashg'ulotlar ----------------
@router.get("/trainers/{tid}/slots")
def slots(tid: str, date: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"slots": free_slots(db, tid, D(date), u.id if u.role == "member" else None)}


class SessionIn(BaseModel):
    trainerId: str
    date: str
    time: str
    note: str = Field(default="", max_length=200)
    pkg: bool = False


@router.post("/sessions")
def create_session(d: SessionIn, u: User = Depends(roles("member")), db: Session = Depends(get_db)):
    t, day = db.get(Trainer, d.trainerId), D(d.date)
    if not t:
        err("Murabbiy topilmadi", 404)
    if day < today() or (day - today()).days > RULES["book_ahead_days"] or is_past(day, d.time):
        err("Sana va vaqtni tanlang")
    s = sub_on(db, u.id, day)
    if not s:
        err(f"{fmt(day)} da amal qiladigan abonement yo‘q")
    if trainer_busy(db, t.id, day, to_min(d.time), 60) or member_busy(db, u.id, day, to_min(d.time), 60):
        err("Bu vaqt band — boshqasini tanlang")
    pkg = d.pkg and (s.pt_left or 0) > 0
    if pkg:
        s.pt_left -= 1
    db.add(TSession(id=new_id(), user_id=u.id, trainer_id=t.id, date=day, time=d.time, status="Kutilmoqda", note=d.note.strip(),
                    from_package=pkg, sub_id=s.id if pkg else None))
    notify(db, "admins", "Yangi band qilish so‘rovi", f"{u.name} → {t.name}: {fmt(day)} {d.time}.", "🕒")
    tu = db.scalar(select(User).where(User.role == "trainer", User.trainer_id == t.id))
    if tu:
        notify(db, tu.id, "Yangi so‘rov", f"{u.name} sizdan {fmt(day)}, {d.time} ga mashg‘ulot so‘radi.", "🕒")
    audit(db, u.id, "Murabbiy band qilindi: " + t.name)
    db.commit()
    return {"ok": True}


class StatusIn(BaseModel):
    status: str


@router.post("/sessions/{sid}/status")
def session_status(sid: str, d: StatusIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    x = db.get(TSession, sid)
    if not x:
        err("Topilmadi", 404)
    st = d.status
    staff = u.role == "admin" or (u.role == "trainer" and u.trainer_id == x.trainer_id)
    if not (staff or (u.role == "member" and x.user_id == u.id and st == "Bekor qilingan")):
        err("Ruxsat yo‘q", 403)
    if st not in ("Tasdiqlangan", "Yakunlangan", "Bekor qilingan"):
        err("Noto‘g‘ri holat")
    if st == "Yakunlangan" and not is_past(x.date, x.time):
        err("Mashg‘ulot vaqti hali kelmagan")
    if st == "Tasdiqlangan" and is_past(x.date, x.time):
        err("Vaqti o‘tgan so‘rovni tasdiqlab bo‘lmaydi")
    if st == "Bekor qilingan" and not staff and minutes_until(x.date, x.time) < RULES["cancel_before_min"]:
        err(f"Mashg‘ulotga {RULES['cancel_before_min']} daqiqadan kam qolgan — administratorga murojaat qiling")
    if st == "Bekor qilingan" and x.from_package and x.sub_id and x.status != "Bekor qilingan":
        s = db.get(Sub, x.sub_id)
        if s:
            s.pt_left = (s.pt_left or 0) + 1
    x.status = st
    t = db.get(Trainer, x.trainer_id)
    if u.id != x.user_id:
        notify(db, x.user_id, f"Mashg‘ulot: {st.lower()}", f"{t.name} bilan {fmt(x.date)}, {x.time} dagi mashg‘ulot holati: {st}.",
               "✅" if st == "Tasdiqlangan" else "❌" if st == "Bekor qilingan" else "🏁")
    else:
        tu = db.scalar(select(User).where(User.role == "trainer", User.trainer_id == x.trainer_id))
        if tu:
            notify(db, tu.id, "Mashg‘ulot bekor qilindi", f"{u.name} {fmt(x.date)}, {x.time} dagi mashg‘ulotni bekor qildi.", "❌")
    audit(db, u.id, f"Mashg‘ulot holati: {st}")
    db.commit()
    return {"ok": True}


# ---------------- Sharhlar ----------------
class ReviewIn(BaseModel):
    trainerId: str
    rating: int = Field(ge=1, le=5)
    text: str = Field(min_length=5, max_length=500)


@router.post("/reviews")
def review(d: ReviewIn, u: User = Depends(roles("member")), db: Session = Depends(get_db)):
    if not can_review(db, u.id, d.trainerId):
        err("Bu murabbiyga sharh yozish huquqingiz yo‘q", 403)
    r = db.scalar(select(Review).where(Review.user_id == u.id, Review.trainer_id == d.trainerId))
    if r:
        r.rating, r.text, r.created, r.reply = d.rating, d.text.strip(), today(), None
    else:
        db.add(Review(id=new_id(), user_id=u.id, trainer_id=d.trainerId, rating=d.rating, text=d.text.strip(), created=today()))
    tu = db.scalar(select(User).where(User.role == "trainer", User.trainer_id == d.trainerId))
    if tu:
        notify(db, tu.id, "Yangi sharh", f"{u.name}: {'★' * d.rating} — {d.text.strip()}", "⭐")
    audit(db, u.id, "Sharh qoldirdi")
    db.commit()
    return {"updated": bool(r)}


class ReplyIn(BaseModel):
    reply: str = Field(default="", max_length=300)


@router.post("/reviews/{rid}/reply")
def reply(rid: str, d: ReplyIn, u: User = Depends(roles("trainer", "admin")), db: Session = Depends(get_db)):
    r = db.get(Review, rid)
    if not r or (u.role == "trainer" and r.trainer_id != u.trainer_id):
        err("Ruxsat yo‘q", 403)
    r.reply = d.reply.strip() or None
    if r.reply:
        notify(db, r.user_id, "Murabbiy javob berdi", r.reply, "💬")
    db.commit()
    return {"ok": True}


@router.delete("/reviews/{rid}")
def del_review(rid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    r = owned(db.get(Review, rid), u)
    db.delete(r)
    audit(db, u.id, "Sharh o‘chirildi")
    db.commit()
    return {"ok": True}


# ---------------- Murojaatlar ----------------
class TicketIn(BaseModel):
    subject: str = Field(max_length=120)
    text: str = Field(min_length=5, max_length=1000)


@router.post("/tickets")
def new_ticket(d: TicketIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    db.add(Ticket(id=new_id(), user_id=u.id, subject=d.subject, status="Ochiq", created=today(),
                  messages=[{"from": u.id, "text": d.text.strip(), "at": today().isoformat()}]))
    notify(db, "admins", "Yangi murojaat", f"{u.name}: {d.subject}", "💬")
    db.commit()
    return {"ok": True}


class MsgIn(BaseModel):
    text: str = Field(default="", max_length=1000)
    close: bool = False


@router.post("/tickets/{tid}/messages")
def ticket_msg(tid: str, d: MsgIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    t = owned(db.get(Ticket, tid), u)
    if t.status == "Yopilgan":
        err("Murojaat yopilgan")
    txt = d.text.strip()
    if not txt and not d.close:
        err("Xabar yozing")
    if txt:
        t.messages = t.messages + [{"from": u.id, "text": txt, "at": today().isoformat()}]
    if u.role == "admin":
        t.status = "Yopilgan" if d.close else "Javob berildi"
        notify(db, t.user_id, "Murojaatingizga javob", f"“{t.subject}”: {txt or 'Murojaat yopildi'}", "💬")
    else:
        t.status = "Ochiq"
        notify(db, "admins", "Murojaatda yangi xabar", f"{u.name}: {t.subject}", "💬")
    db.commit()
    return {"ok": True}


# ---------------- Bildirishnomalar ----------------
def mine_q(u: User):
    conds = [Notification.to_target.is_(None), Notification.to_target == u.id]
    if u.role == "admin":
        conds.append(Notification.to_target == "admins")
    from sqlalchemy import or_
    return select(Notification).where(or_(*conds))


@router.post("/notifications/{nid}/read")
def read_one(nid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    n = db.get(Notification, nid)
    if n and u.id not in (n.read_by or []):
        n.read_by = (n.read_by or []) + [u.id]
        db.commit()
    return {"ok": True}


@router.post("/notifications/read-all")
def read_all(u: User = Depends(current_user), db: Session = Depends(get_db)):
    for n in db.scalars(mine_q(u)):
        if u.id not in (n.read_by or []):
            n.read_by = (n.read_by or []) + [u.id]
    db.commit()
    return {"ok": True}


# ---------------- Sog'liq va mashqlar ----------------
class WeightIn(BaseModel):
    date: str
    weight: float = Field(ge=25, le=300)


@router.post("/weights")
def add_weight(d: WeightIn, u: User = Depends(roles("member")), db: Session = Depends(get_db)):
    day = D(d.date)
    if day > today():
        err("Sana kelajakda bo‘lmaydi")
    w = db.scalar(select(Weight).where(Weight.user_id == u.id, Weight.date == day))
    if w:
        w.weight = d.weight
    else:
        db.add(Weight(id=new_id(), user_id=u.id, date=day, weight=d.weight))
    db.commit()
    return {"ok": True}


class MeasureIn(BaseModel):
    date: str
    waist: float | None = Field(default=None, gt=0, lt=250)
    chest: float | None = Field(default=None, gt=0, lt=250)
    hips: float | None = Field(default=None, gt=0, lt=250)
    arm: float | None = Field(default=None, gt=0, lt=250)
    fat: float | None = Field(default=None, gt=0, lt=70)


@router.post("/measures")
def add_measure(d: MeasureIn, u: User = Depends(roles("member")), db: Session = Depends(get_db)):
    day = D(d.date)
    if day > today():
        err("Sana noto‘g‘ri")
    vals = {k: getattr(d, k) for k in ("waist", "chest", "hips", "arm", "fat") if getattr(d, k) is not None}
    if not vals:
        err("Kamida bitta o‘lchov kiriting")
    for m in db.scalars(select(Measure).where(Measure.user_id == u.id, Measure.date == day)):
        db.delete(m)
    db.add(Measure(id=new_id(), user_id=u.id, date=day, **vals))
    db.commit()
    return {"ok": True}


class WorkoutIn(BaseModel):
    exId: str
    day: int = Field(ge=0, le=6)
    sets: int = Field(ge=1, le=20)
    reps: str = Field(max_length=20)
    weight: float = Field(default=0, ge=0, le=500)


@router.post("/workouts")
def add_workout(d: WorkoutIn, u: User = Depends(roles("member")), db: Session = Depends(get_db)):
    if db.scalar(select(Workout).where(Workout.user_id == u.id, Workout.ex_id == d.exId, Workout.day == d.day)):
        err("Bu mashq shu kunda allaqachon bor")
    db.add(Workout(id=new_id(), user_id=u.id, ex_id=d.exId, day=d.day, sets=d.sets, reps=d.reps, weight=d.weight))
    db.commit()
    return {"ok": True}


class WLogIn(BaseModel):
    items: list[dict]


@router.post("/wlogs")
def add_wlog(d: WLogIn, u: User = Depends(roles("member")), db: Session = Depends(get_db)):
    if db.scalar(select(WLog).where(WLog.user_id == u.id, WLog.date == today())):
        err("Bugungi natija allaqachon yozilgan")
    items = [{"exId": str(i.get("exId")), "sets": int(i.get("sets") or 0), "reps": str(i.get("reps") or ""),
              "weight": max(0.0, min(500.0, float(i.get("weight") or 0)))} for i in d.items[:30]]
    prev = list(db.scalars(select(WLog).where(WLog.user_id == u.id)))
    for it in items:
        best = max([float(x.get("weight") or 0) for w in prev for x in (w.items or []) if x.get("exId") == it["exId"]] or [0])
        if it["weight"] and best and it["weight"] > best:
            notify(db, u.id, "Yangi rekord! 🏅", f"{it['exId']}: {it['weight']} kg", "🏅")
    db.add(WLog(id=new_id(), user_id=u.id, date=today(), items=items))
    audit(db, u.id, "Mashg‘ulot natijasi yozildi")
    db.commit()
    return {"ok": True}


MODELS = {"weights": Weight, "measures": Measure, "workouts": Workout}


@router.delete("/health-data/{kind}/{oid}")
def delete_own(kind: str, oid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    M = MODELS.get(kind)
    if not M:
        err("Topilmadi", 404)
    db.delete(owned(db.get(M, oid), u))
    db.commit()
    return {"ok": True}


# ---------------- Hamyon: sovg'a sertifikati ----------------
class GiftBuyIn(BaseModel):
    amount: int = Field(ge=10000, le=10_000_000)
    pay: str
    note: str = Field(default="", max_length=300)
    proof: str | None = None


@router.post("/gifts/buy")
def buy_gift(d: GiftBuyIn, u: User = Depends(roles("member")), db: Session = Depends(get_db)):
    if d.pay not in pay.METHODS:
        err("To‘lov usulini tanlang")
    if len(pay.pending_of(db, u.id)) >= 3:
        err("Sizda 3 ta to‘lanmagan so‘rov bor. Avval ularni to‘lang yoki bekor qiling.")
    r = pay.create(db, u, kind="gift", method=d.pay, price=d.amount, note=d.note.strip(), proof=check_proof(d.proof))
    notify(db, u.id, "To‘lov so‘rovi qabul qilindi 🧾", f"Sovg‘a sertifikati — {money(d.amount)} ({d.pay}). To‘lov tasdiqlangach kod beriladi.", "🧾")
    notify(db, "admins", "Yangi to‘lov so‘rovi", f"{u.name}: sovg‘a sertifikati — {money(d.amount)} ({d.pay}).", "🧾")
    audit(db, u.id, f"To‘lov so‘rovi: sertifikat — {money(d.amount)}")
    db.commit()
    return r.as_dict()


# ---------------- To'lov so'rovlari (a'zo) ----------------
@router.delete("/pay-requests/{rid}")
def cancel_pay_request(rid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    r = owned(db.get(PayRequest, rid), u)
    try:
        pay.release(db, r, "cancelled", u.id, "A’zo bekor qildi")
    except ValueError as e:
        err(str(e))
    audit(db, u.id, "To‘lov so‘rovi bekor qilindi")
    db.commit()
    return {"ok": True}


class ProofIn(BaseModel):
    proof: str
    note: str = Field(default="", max_length=300)


@router.post("/pay-requests/{rid}/proof")
def upload_proof(rid: str, d: ProofIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    r = owned(db.get(PayRequest, rid), u)
    if r.status != "pending":
        err("So‘rov allaqachon ko‘rib chiqilgan")
    r.proof = check_proof(d.proof)
    if d.note.strip():
        r.note = d.note.strip()
    notify(db, "admins", "To‘lov cheki yuklandi", f"{u.name}: {money(r.amount)} ({r.method}).", "📎")
    db.commit()
    return r.as_dict()


@router.get("/pay-requests/{rid}/proof")
def get_proof(rid: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    r = owned(db.get(PayRequest, rid), u)
    return {"proof": r.proof}


class CodeIn(BaseModel):
    code: str


@router.post("/gifts/redeem")
def redeem(d: CodeIn, u: User = Depends(roles("member")), db: Session = Depends(get_db)):
    g = db.scalar(select(Gift).where(Gift.code == d.code.strip().upper()))
    if not g:
        err("Sertifikat topilmadi")
    if g.redeemed_by:
        err("Bu sertifikat allaqachon ishlatilgan")
    g.redeemed_by, g.redeemed_at = u.id, today()
    u.balance = (u.balance or 0) + g.amount
    notify(db, u.id, "Hamyon to‘ldirildi", f"{money(g.amount)} bonus qo‘shildi.", "👛")
    audit(db, u.id, "Sertifikat faollashtirildi: " + g.code)
    db.commit()
    return {"amount": g.amount}
