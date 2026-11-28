"""Biznes-qoidalar — server tomonida (frontenddagi data.js bilan bir xil mantiq).
Barcha cheklovlar shu yerda tekshiriladi, shuning uchun brauzer orqali chetlab o'tib bo'lmaydi."""
import datetime as dt

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .deps import now_time, today
from .models import (
    Booking,
    Checkin,
    Klass,
    Plan,
    Promo,
    Review,
    Sub,
    Trainer,
    TSession,
    User,
    WLog,
)

RULES = dict(no_show_limit=3, no_show_window=30, penalty_days=7, cancel_before_min=60, book_ahead_days=14,
             max_freezes=2, refer_bonus_new=20000, refer_bonus_old=30000)
ZONES = {"gym": "Trenajyor zali", "group": "Guruh darslari", "pool": "Basseyn"}
SLOTS = ["07:00", "08:00", "09:00", "10:00", "11:00", "12:00", "14:00", "15:00", "16:00", "17:00", "18:00", "19:00", "20:00", "21:00"]
DAYS = ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"]
OPEN_SES = ("Kutilmoqda", "Tasdiqlangan")


def to_min(t: str) -> int:
    h, m = (t or "0:0").split(":")
    return int(h) * 60 + int(m)


def overlap(a1, a2, b1, b2) -> bool:
    return a1 < b2 and b1 < a2


def fmt(d: dt.date) -> str:
    return d.strftime("%d.%m.%Y")


def is_past(d: dt.date, time: str) -> bool:
    return d < today() or (d == today() and to_min(time) <= to_min(now_time()))


def minutes_until(d: dt.date, time: str) -> int:
    from .deps import now
    t = dt.datetime.combine(d, dt.time(*map(int, time.split(":"))))
    return int((t - now().replace(tzinfo=None)).total_seconds() // 60)


def monday_of(d: dt.date) -> dt.date:
    return d - dt.timedelta(days=d.weekday())


def next_occ(c: Klass) -> dt.date:
    d = monday_of(today()) + dt.timedelta(days=c.day)
    return d + dt.timedelta(days=7) if is_past(d, c.time) else d


# ---------------- A'zoliklar ----------------
def live_subs(db: Session, uid: str) -> list[Sub]:
    return list(db.scalars(select(Sub).where(Sub.user_id == uid, Sub.status != "refunded")))


def sub_on(db: Session, uid: str, d: dt.date) -> Sub | None:
    L = [s for s in live_subs(db, uid) if not s.frozen and s.start <= d <= s.end]
    return max(L, key=lambda s: s.end) if L else None


def active_sub(db: Session, uid: str) -> Sub | None:
    return sub_on(db, uid, today())


def sub_status(s: Sub) -> str:
    if s.status == "refunded":
        return "Qaytarilgan"
    if s.frozen:
        return "Muzlatilgan"
    if s.start > today():
        return "Kutilmoqda"
    left = (s.end - today()).days
    return "Tugagan" if left < 0 else "Tugayapti" if left <= 7 else "Faol"


def next_start(db: Session, uid: str) -> dt.date:
    """Yangi abonement mavjudlari va to'lovi kutilayotgan so'rovlar oxiridan keyin boshlanadi (ustma-ust tushmaydi)."""
    from .models import PayRequest
    ends = [x.end for x in live_subs(db, uid)]
    for r in db.scalars(select(PayRequest).where(PayRequest.user_id == uid, PayRequest.status == "pending", PayRequest.kind == "sub")):
        p = db.get(Plan, r.plan_id)
        if p and r.start:
            ends.append(r.start + dt.timedelta(days=p.days - 1))
    s = today()
    for e in sorted(ends):
        if e >= s:
            s = e + dt.timedelta(days=1)
    return s


def freeze_left(db: Session, s: Sub) -> int:
    p = db.get(Plan, s.plan_id)
    return max(0, (p.freeze_max if p else 0) - (s.freeze_used or 0))


def can_freeze(db: Session, s: Sub) -> str | None:
    """None — mumkin, aks holda sabab."""
    if s.frozen or s.family_of or s.status == "refunded" or sub_status(s) not in ("Faol", "Tugayapti"):
        return "Bu abonementni muzlatib bo‘lmaydi"
    if freeze_left(db, s) <= 0:
        return "Muzlatish limiti tugagan"
    if (s.freeze_count or 0) >= RULES["max_freezes"]:
        return f"Ko‘pi bilan {RULES['max_freezes']} marta muzlatish mumkin"
    return None


def unfreeze(db: Session, s: Sub) -> int:
    used = min(max(0, (today() - s.frozen_at).days), freeze_left(db, s)) if s.frozen_at else 0
    s.end = s.end + dt.timedelta(days=used)
    s.freeze_used = (s.freeze_used or 0) + used
    s.frozen, s.frozen_at = False, None
    for k in db.scalars(select(Sub).where(Sub.family_of == s.id)):
        k.end, k.frozen, k.frozen_at = s.end, False, None
    return used


def has_zone(db: Session, s: Sub | None, zone: str) -> bool:
    p = db.get(Plan, s.plan_id) if s else None
    return bool(p and zone in (p.zones or []))


def in_window(p: Plan | None, time: str, dur: int = 0) -> bool:
    if not p or not p.time_from or not p.time_to:
        return True
    return to_min(time) >= to_min(p.time_from) and to_min(time) + dur <= to_min(p.time_to)


# ---------------- Guruh darslari ----------------
def booked_count(db: Session, cid: str, d: dt.date) -> int:
    return db.scalar(select(func.count()).select_from(Booking).where(Booking.class_id == cid, Booking.date == d)) or 0


def penalty_until(db: Session, uid: str) -> dt.date | None:
    frm = today() - dt.timedelta(days=RULES["no_show_window"])
    ns = sorted(db.scalars(select(Booking.date).where(Booking.user_id == uid, Booking.status == "kelmadi", Booking.date >= frm)), reverse=True)
    if len(ns) < RULES["no_show_limit"]:
        return None
    until = ns[0] + dt.timedelta(days=RULES["penalty_days"])
    return until if until >= today() else None


def member_busy(db: Session, uid: str, d: dt.date, start: int, dur: int, ignore_class: str | None = None) -> bool:
    for s in db.scalars(select(TSession).where(TSession.user_id == uid, TSession.date == d, TSession.status.in_(OPEN_SES + ("Yakunlangan",)))):
        if overlap(start, start + dur, to_min(s.time), to_min(s.time) + 60):
            return True
    for b in db.scalars(select(Booking).where(Booking.user_id == uid, Booking.date == d)):
        c = db.get(Klass, b.class_id)
        if c and c.id != ignore_class and overlap(start, start + dur, to_min(c.time), to_min(c.time) + c.dur):
            return True
    return False


def trainer_busy(db: Session, tid: str, d: dt.date, start: int, dur: int, ignore_ses: str | None = None) -> bool:
    for s in db.scalars(select(TSession).where(TSession.trainer_id == tid, TSession.date == d, TSession.status != "Bekor qilingan")):
        if s.id != ignore_ses and overlap(start, start + dur, to_min(s.time), to_min(s.time) + 60):
            return True
    for c in db.scalars(select(Klass).where(Klass.trainer_id == tid, Klass.day == d.weekday())):
        if overlap(start, start + dur, to_min(c.time), to_min(c.time) + c.dur):
            return True
    return False


def free_slots(db: Session, tid: str, d: dt.date, uid: str | None) -> list[str]:
    return [s for s in SLOTS if not (d == today() and to_min(s) <= to_min(now_time()))
            and not trainer_busy(db, tid, d, to_min(s), 60) and not (uid and member_busy(db, uid, d, to_min(s), 60))]


def book_error(db: Session, u: User, c: Klass, d: dt.date) -> str | None:
    if d.weekday() != c.day:
        return "Bu sanada bu dars yo‘q"
    if is_past(d, c.time):
        return "Bu dars allaqachon o‘tgan"
    if (d - today()).days > RULES["book_ahead_days"]:
        return f"Faqat {RULES['book_ahead_days']} kun oldindan band qilish mumkin"
    if db.scalar(select(Booking).where(Booking.user_id == u.id, Booking.class_id == c.id, Booking.date == d)):
        return "Siz allaqachon yozilgansiz"
    pen = penalty_until(db, u.id)
    if pen:
        return f"Jarima: {fmt(pen)} gacha band qila olmaysiz (3 marta kelmagansiz)"
    s = sub_on(db, u.id, d)
    if not s:
        return f"{fmt(d)} sanasida amal qiladigan abonement yo‘q"
    p = db.get(Plan, s.plan_id)
    if not has_zone(db, s, c.zone):
        return f"“{p.name}” abonementi {ZONES[c.zone].lower()} uchun amal qilmaydi"
    if not in_window(p, c.time, c.dur):
        return f"Abonementingiz faqat {p.time_from}–{p.time_to} oralig‘ida amal qiladi"
    if member_busy(db, u.id, d, to_min(c.time), c.dur, c.id):
        return "Bu vaqtda sizda boshqa mashg‘ulot bor"
    return None


def can_cancel(db: Session, b: Booking) -> bool:
    c = db.get(Klass, b.class_id)
    return bool(c) and b.status == "band" and minutes_until(b.date, c.time) >= RULES["cancel_before_min"]


# ---------------- Boshqa qoidalar ----------------
def can_review(db: Session, uid: str, tid: str) -> bool:
    if db.scalar(select(TSession).where(TSession.user_id == uid, TSession.trainer_id == tid, TSession.status == "Yakunlangan")):
        return True
    for b in db.scalars(select(Booking).where(Booking.user_id == uid, Booking.status == "keldi")):
        c = db.get(Klass, b.class_id)
        if c and c.trainer_id == tid:
            return True
    return False


def promo_check(db: Session, code: str, uid: str) -> Promo | None:
    """Promokodni tekshiradi; yaroqsiz bo'lsa ValueError (sabab bilan)."""
    code = (code or "").strip().upper()
    if not code:
        return None
    p = db.scalar(select(Promo).where(Promo.code == code))
    if not p or not p.active:
        raise ValueError("Promokod topilmadi")
    if p.until and p.until < today():
        raise ValueError("Promokod muddati o‘tgan")
    if p.limit and p.uses >= p.limit:
        raise ValueError("Promokod limiti tugagan")
    from .models import PayRequest
    mine = (db.scalar(select(func.count()).select_from(Sub).where(Sub.user_id == uid, Sub.promo == code)) or 0) + \
        (db.scalar(select(func.count()).select_from(PayRequest).where(PayRequest.user_id == uid, PayRequest.promo == code,
                                                                     PayRequest.status == "pending")) or 0)
    if p.per_user and mine >= p.per_user:
        raise ValueError(f"Bu promokodni allaqachon ishlatgansiz ({p.per_user} marta ruxsat)")
    return p


def check_in_error(db: Session, u: User | None) -> str | None:
    if not u:
        return "A’zo topilmadi"
    if u.blocked:
        return "Hisob bloklangan"
    s = active_sub(db, u.id)
    if not s:
        return "Bugun amal qiladigan abonement yo‘q"
    p = db.get(Plan, s.plan_id)
    if not in_window(p, now_time()):
        return f"Kirish vaqti: {p.time_from}–{p.time_to}"
    if db.scalar(select(Checkin).where(Checkin.user_id == u.id, Checkin.date == today())):
        return "Bugun allaqachon kirgan"
    return None


def points_map(db: Session) -> dict[str, int]:
    """Reyting uchun ballar (frontenddagi formula bilan bir xil)."""
    P: dict[str, int] = {}
    def add(uid, n):
        P[uid] = P.get(uid, 0) + n
    for (uid,) in db.execute(select(Checkin.user_id)):
        add(uid, 10)
    for uid, st in db.execute(select(Booking.user_id, Booking.status)):
        add(uid, 5 if st == "keldi" else -5 if st == "kelmadi" else 0)
    for (uid,) in db.execute(select(WLog.user_id)):
        add(uid, 8)
    for (uid,) in db.execute(select(Review.user_id)):
        add(uid, 5)
    for (uid,) in db.execute(select(TSession.user_id).where(TSession.status == "Yakunlangan")):
        add(uid, 15)
    return P


def payroll(db: Session, t: Trainer, ym: str) -> dict:
    y, m = map(int, ym.split("-"))
    first = dt.date(y, m, 1)
    nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
    held, d = 0, first
    classes = list(db.scalars(select(Klass).where(Klass.trainer_id == t.id)))
    while d < nxt and d <= today():
        held += sum(1 for c in classes if c.day == d.weekday())
        d += dt.timedelta(days=1)
    ses = db.scalar(select(func.count()).select_from(TSession).where(TSession.trainer_id == t.id, TSession.status == "Yakunlangan",
                                                                      TSession.date >= first, TSession.date < nxt)) or 0
    bonus = round(ses * (t.price or 0) * (t.commission or 0) / 100)
    return dict(held=held, ses=ses, base=t.salary or 0, classPay=held * (t.per_class or 0), bonus=bonus,
                total=(t.salary or 0) + held * (t.per_class or 0) + bonus)
