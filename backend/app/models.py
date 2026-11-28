"""Ma'lumotlar bazasi jadvallari.
Ustun nomlari Python uslubida (snake_case); frontendga JSON camelCase bo'lib boradi
(masalan user_id -> userId) — Dictable.as_dict() orqali."""
import datetime as dt

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base

RENAME = {"time_from": "from", "time_to": "to", "from_user": "from", "to_target": "to"}


def camel(s: str) -> str:
    p = s.split("_")
    return p[0] + "".join(x.title() for x in p[1:])


class Dictable:
    __hidden__: tuple = ()

    def as_dict(self) -> dict:
        d = {}
        for c in self.__table__.columns:  # type: ignore[attr-defined]
            if c.key in self.__hidden__:
                continue
            v = getattr(self, c.key)
            if isinstance(v, (dt.date, dt.datetime)):
                v = v.isoformat()
            d[RENAME.get(c.key, camel(c.key))] = v
        return d


def S(n=64, **kw):
    return mapped_column(String(n), **kw)


class User(Base, Dictable):
    __tablename__ = "users"
    __hidden__ = ("password_hash", "telegram_chat_id")
    id: Mapped[str] = S(32, primary_key=True)
    code: Mapped[str] = S(16, unique=True, index=True)
    ref: Mapped[str] = S(16, unique=True)
    name: Mapped[str] = S(120)
    email: Mapped[str] = S(160, unique=True, index=True)
    phone: Mapped[str | None] = S(32, nullable=True)
    role: Mapped[str] = S(16, default="member")          # admin | trainer | member
    trainer_id: Mapped[str | None] = S(32, nullable=True)
    password_hash: Mapped[str] = S(200)
    must_change: Mapped[bool] = mapped_column(Boolean, default=False)
    blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    balance: Mapped[int] = mapped_column(Integer, default=0)
    goal: Mapped[float | None] = mapped_column(Float, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    referred_by: Mapped[str | None] = S(32, nullable=True)
    telegram_chat_id: Mapped[str | None] = S(32, nullable=True)
    created: Mapped[dt.date] = mapped_column(Date)


class Plan(Base, Dictable):
    __tablename__ = "plans"
    id: Mapped[str] = S(32, primary_key=True)
    name: Mapped[str] = S(120)
    category: Mapped[str] = S(80)
    type: Mapped[str] = S(20)
    days: Mapped[int] = mapped_column(Integer)
    price: Mapped[int] = mapped_column(Integer)
    features: Mapped[str] = mapped_column(Text, default="")
    zones: Mapped[list] = mapped_column(JSON, default=list)       # ["gym","group","pool"]
    time_from: Mapped[str] = S(5, default="")
    time_to: Mapped[str] = S(5, default="")
    freeze_max: Mapped[int] = mapped_column(Integer, default=0)
    pt: Mapped[int] = mapped_column(Integer, default=0)
    family: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Trainer(Base, Dictable):
    __tablename__ = "trainers"
    id: Mapped[str] = S(32, primary_key=True)
    name: Mapped[str] = S(120)
    spec: Mapped[str] = S(120)
    exp: Mapped[int] = mapped_column(Integer, default=0)
    emoji: Mapped[str] = S(8, default="💪")
    bio: Mapped[str] = mapped_column(Text, default="")
    price: Mapped[int] = mapped_column(Integer, default=0)
    salary: Mapped[int] = mapped_column(Integer, default=0)
    per_class: Mapped[int] = mapped_column(Integer, default=0)
    commission: Mapped[int] = mapped_column(Integer, default=0)


class Klass(Base, Dictable):
    """Guruh darsi (haftalik takrorlanadi)."""
    __tablename__ = "classes"
    id: Mapped[str] = S(32, primary_key=True)
    title: Mapped[str] = S(120)
    trainer_id: Mapped[str] = S(32, index=True)
    day: Mapped[int] = mapped_column(Integer)          # 0 = Dushanba
    time: Mapped[str] = S(5)
    dur: Mapped[int] = mapped_column(Integer, default=60)
    cap: Mapped[int] = mapped_column(Integer, default=10)
    room: Mapped[str] = S(80, default="Zal")
    zone: Mapped[str] = S(10, default="group")


class Sub(Base, Dictable):
    """A'zolik (sotib olingan abonement)."""
    __tablename__ = "subs"
    id: Mapped[str] = S(32, primary_key=True)
    receipt: Mapped[str] = S(20, default="—")
    user_id: Mapped[str] = S(32, index=True)
    plan_id: Mapped[str] = S(32, index=True)
    start: Mapped[dt.date] = mapped_column(Date)
    end: Mapped[dt.date] = mapped_column(Date)
    price: Mapped[int] = mapped_column(Integer, default=0)
    paid: Mapped[int] = mapped_column(Integer, default=0)
    balance_used: Mapped[int] = mapped_column(Integer, default=0)
    promo: Mapped[str] = S(20, default="")
    frozen: Mapped[bool] = mapped_column(Boolean, default=False)
    frozen_at: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    freeze_used: Mapped[int] = mapped_column(Integer, default=0)
    freeze_count: Mapped[int] = mapped_column(Integer, default=0)
    pt_left: Mapped[int] = mapped_column(Integer, default=0)
    pay: Mapped[str] = S(40, default="")
    created: Mapped[dt.date] = mapped_column(Date)
    status: Mapped[str] = S(12, default="ok")          # ok | refunded
    family_of: Mapped[str | None] = S(32, nullable=True, index=True)
    refund: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class Booking(Base, Dictable):
    __tablename__ = "bookings"
    id: Mapped[str] = S(32, primary_key=True)
    user_id: Mapped[str] = S(32, index=True)
    class_id: Mapped[str] = S(32, index=True)
    date: Mapped[dt.date] = mapped_column(Date, index=True)
    status: Mapped[str] = S(10, default="band")        # band | keldi | kelmadi
    created: Mapped[dt.date] = mapped_column(Date)


class Wait(Base, Dictable):
    __tablename__ = "waitlist"
    id: Mapped[str] = S(32, primary_key=True)
    user_id: Mapped[str] = S(32)
    class_id: Mapped[str] = S(32, index=True)
    date: Mapped[dt.date] = mapped_column(Date)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=lambda: dt.datetime.now(dt.UTC).replace(tzinfo=None))


class TSession(Base, Dictable):
    """Shaxsiy mashg'ulot (murabbiy bilan)."""
    __tablename__ = "sessions"
    id: Mapped[str] = S(32, primary_key=True)
    user_id: Mapped[str] = S(32, index=True)
    trainer_id: Mapped[str] = S(32, index=True)
    date: Mapped[dt.date] = mapped_column(Date)
    time: Mapped[str] = S(5)
    status: Mapped[str] = S(20, default="Kutilmoqda")
    note: Mapped[str] = S(200, default="")
    from_package: Mapped[bool] = mapped_column(Boolean, default=False)
    sub_id: Mapped[str | None] = S(32, nullable=True)


class Notification(Base, Dictable):
    __tablename__ = "notifications"
    id: Mapped[str] = S(32, primary_key=True)
    to_target: Mapped[str | None] = S(32, nullable=True, index=True)   # None=hammaga, 'admins', yoki user id
    from_user: Mapped[str | None] = S(32, nullable=True)
    type: Mapped[str] = S(8, default="🔔")
    title: Mapped[str] = S(120)
    text: Mapped[str] = mapped_column(Text)
    created: Mapped[dt.date] = mapped_column(Date)
    read_by: Mapped[list] = mapped_column(JSON, default=list)


class Review(Base, Dictable):
    __tablename__ = "reviews"
    id: Mapped[str] = S(32, primary_key=True)
    user_id: Mapped[str] = S(32)
    trainer_id: Mapped[str] = S(32, index=True)
    rating: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    created: Mapped[dt.date] = mapped_column(Date)
    reply: Mapped[str | None] = mapped_column(Text, nullable=True)


class Checkin(Base, Dictable):
    __tablename__ = "checkins"
    id: Mapped[str] = S(32, primary_key=True)
    user_id: Mapped[str] = S(32, index=True)
    date: Mapped[dt.date] = mapped_column(Date, index=True)
    time: Mapped[str] = S(5)
    by: Mapped[str | None] = S(32, nullable=True)


class Weight(Base, Dictable):
    __tablename__ = "weights"
    id: Mapped[str] = S(32, primary_key=True)
    user_id: Mapped[str] = S(32, index=True)
    date: Mapped[dt.date] = mapped_column(Date)
    weight: Mapped[float] = mapped_column(Float)


class Measure(Base, Dictable):
    __tablename__ = "measures"
    id: Mapped[str] = S(32, primary_key=True)
    user_id: Mapped[str] = S(32, index=True)
    date: Mapped[dt.date] = mapped_column(Date)
    waist: Mapped[float | None] = mapped_column(Float, nullable=True)
    chest: Mapped[float | None] = mapped_column(Float, nullable=True)
    hips: Mapped[float | None] = mapped_column(Float, nullable=True)
    arm: Mapped[float | None] = mapped_column(Float, nullable=True)
    fat: Mapped[float | None] = mapped_column(Float, nullable=True)


class Workout(Base, Dictable):
    __tablename__ = "workouts"
    id: Mapped[str] = S(32, primary_key=True)
    user_id: Mapped[str] = S(32, index=True)
    ex_id: Mapped[str] = S(8)
    day: Mapped[int] = mapped_column(Integer)
    sets: Mapped[int] = mapped_column(Integer)
    reps: Mapped[str] = S(20)
    weight: Mapped[float] = mapped_column(Float, default=0)


class WLog(Base, Dictable):
    __tablename__ = "wlogs"
    id: Mapped[str] = S(32, primary_key=True)
    user_id: Mapped[str] = S(32, index=True)
    date: Mapped[dt.date] = mapped_column(Date)
    items: Mapped[list] = mapped_column(JSON, default=list)


class Promo(Base, Dictable):
    __tablename__ = "promos"
    id: Mapped[str] = S(32, primary_key=True)
    code: Mapped[str] = S(20, unique=True)
    percent: Mapped[int] = mapped_column(Integer)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    limit: Mapped[int] = mapped_column(Integer, default=0)
    per_user: Mapped[int] = mapped_column(Integer, default=1)
    uses: Mapped[int] = mapped_column(Integer, default=0)
    until: Mapped[dt.date | None] = mapped_column(Date, nullable=True)


class Gift(Base, Dictable):
    __tablename__ = "gifts"
    id: Mapped[str] = S(32, primary_key=True)
    code: Mapped[str] = S(20, unique=True)
    amount: Mapped[int] = mapped_column(Integer)
    buyer_id: Mapped[str] = S(32)
    redeemed_by: Mapped[str | None] = S(32, nullable=True)
    created: Mapped[dt.date] = mapped_column(Date)
    redeemed_at: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    pay: Mapped[str] = S(40, default="")
    receipt: Mapped[str] = S(20, default="—")


class Equipment(Base, Dictable):
    __tablename__ = "equipment"
    id: Mapped[str] = S(32, primary_key=True)
    name: Mapped[str] = S(120)
    category: Mapped[str] = S(60)
    qty: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = S(20, default="Ishlaydi")
    service: Mapped[dt.date] = mapped_column(Date)


class Ticket(Base, Dictable):
    __tablename__ = "tickets"
    id: Mapped[str] = S(32, primary_key=True)
    user_id: Mapped[str] = S(32, index=True)
    subject: Mapped[str] = S(120)
    sub_id: Mapped[str | None] = S(32, nullable=True)
    status: Mapped[str] = S(20, default="Ochiq")
    created: Mapped[dt.date] = mapped_column(Date)
    messages: Mapped[list] = mapped_column(JSON, default=list)


class Lead(Base, Dictable):
    __tablename__ = "leads"
    id: Mapped[str] = S(32, primary_key=True)
    name: Mapped[str] = S(120)
    phone: Mapped[str] = S(32)
    msg: Mapped[str] = mapped_column(Text, default="")
    created: Mapped[dt.date] = mapped_column(Date)


class Audit(Base, Dictable):
    __tablename__ = "audit"
    id: Mapped[str] = S(32, primary_key=True)
    at: Mapped[dt.datetime] = mapped_column(DateTime, index=True)
    user_id: Mapped[str | None] = S(32, nullable=True)
    action: Mapped[str] = mapped_column(Text)


class LoginFail(Base):
    __tablename__ = "login_fails"
    email: Mapped[str] = S(160, primary_key=True)
    n: Mapped[int] = mapped_column(Integer, default=0)
    until: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class PayRequest(Base, Dictable):
    """To'lov so'rovi: a'zo abonement yoki sertifikat uchun so'rov yuboradi, administrator to'lovni
    qabulxonada (naqd / karta terminali) yoki bank o'tkazmasi bo'yicha tasdiqlaydi."""
    __tablename__ = "pay_requests"
    id: Mapped[str] = S(32, primary_key=True)
    kind: Mapped[str] = S(8, default="sub")             # sub | gift
    user_id: Mapped[str] = S(32, index=True)
    plan_id: Mapped[str | None] = S(32, nullable=True)
    start: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    price: Mapped[int] = mapped_column(Integer, default=0)       # chegirmadan keyingi narx
    amount: Mapped[int] = mapped_column(Integer, default=0)      # to'lanishi kerak (bonusdan keyin)
    balance_used: Mapped[int] = mapped_column(Integer, default=0)
    promo: Mapped[str] = S(20, default="")
    method: Mapped[str] = S(40, default="")
    note: Mapped[str] = S(300, default="")
    proof: Mapped[str | None] = mapped_column(Text, nullable=True)   # chek rasmi (data URL)
    status: Mapped[str] = S(12, default="pending", index=True)      # pending | approved | rejected | cancelled | expired
    created: Mapped[dt.datetime] = mapped_column(DateTime)
    due: Mapped[dt.date] = mapped_column(Date)
    decided_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    decided_by: Mapped[str | None] = S(32, nullable=True)
    reason: Mapped[str] = S(300, default="")
    result_id: Mapped[str | None] = S(32, nullable=True)       # yaratilgan Sub yoki Gift id
    receipt: Mapped[str] = S(20, default="—")

    def as_dict(self) -> dict:
        d = super().as_dict()
        d["hasProof"] = bool(d.pop("proof", None))
        return d


class Counter(Base):
    __tablename__ = "counters"
    name: Mapped[str] = S(32, primary_key=True)
    value: Mapped[int] = mapped_column(Integer, default=0)
