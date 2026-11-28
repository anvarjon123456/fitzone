"""/api/bootstrap — tizimga kirgan foydalanuvchiga ROLIGA QARAB ma'lumotlar to'plami.
A'zo boshqalarning shaxsiy ma'lumotlarini (telefon, email, kimning qaysi darsga yozilgani) ko'rmaydi:
boshqa a'zolarning yozuvlari anonimlashtiriladi — faqat joylar soni uchun."""
from fastapi import APIRouter, Depends
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .deps import current_user
from .models import (
    Audit,
    Booking,
    Checkin,
    Equipment,
    Gift,
    Klass,
    Lead,
    Measure,
    Notification,
    PayRequest,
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
from .rules import points_map

router = APIRouter(prefix="/api")
D = lambda rows: [r.as_dict() for r in rows]
PUBLIC_TRAINER = ("id", "name", "spec", "exp", "emoji", "bio", "price")


def anon(d: dict, keep: tuple) -> dict:
    return {k: (v if k in keep else None) for k, v in d.items()}


@router.get("/bootstrap")
def bootstrap(u: User = Depends(current_user), db: Session = Depends(get_db)):
    q = lambda M, *w: list(db.scalars(select(M).where(*w)) if w else db.scalars(select(M)))
    out = {"v": 3, "me": u.id, "plans": D(q(Plan)), "classes": D(q(Klass)), "reviews": D(q(Review)), "pointsMap": points_map(db),
           "payInfo": {"methods": ["Naqd (qabulxonada)", "Karta terminali (qabulxonada)", "Bank o‘tkazmasi"],
                       "bank": settings.BANK_DETAILS, "dueDays": settings.PAY_DUE_DAYS}}
    if u.role == "admin":
        out.update(users=D(q(User)), trainers=D(q(Trainer)), subs=D(q(Sub)), bookings=D(q(Booking)), waitlist=D(q(Wait)),
                   sessions=D(q(TSession)), notifications=D(q(Notification)), checkins=D(q(Checkin)), weights=[], measures=[],
                   workouts=[], wlogs=[], promos=D(q(Promo)), gifts=D(q(Gift)), equipment=D(q(Equipment)), tickets=D(q(Ticket)),
                   leads=D(q(Lead)), payRequests=D(db.scalars(select(PayRequest).order_by(PayRequest.created.desc()).limit(500))), audit=D(db.scalars(select(Audit).order_by(Audit.at.desc()).limit(500))))
        return out

    trainers = D(q(Trainer))
    out["trainers"] = [t if (u.role == "trainer" and t["id"] == u.trainer_id) else {k: v for k, v in t.items() if k in PUBLIC_TRAINER} for t in trainers]
    my_tid = u.trainer_id if u.role == "trainer" else None
    my_classes = {c.id for c in q(Klass, Klass.trainer_id == my_tid)} if my_tid else set()

    # Yozilishlar: o'ziniki va (murabbiy uchun) o'z darslari — to'liq; qolganlari anonim
    bookings, visible_users = [], {u.id}
    for b in q(Booking):
        d = b.as_dict()
        if b.user_id == u.id or b.class_id in my_classes:
            bookings.append(d)
            visible_users.add(b.user_id)
        else:
            bookings.append(anon(d, ("id", "classId", "date", "status")) | {"status": "band"})
    waitlist = [w.as_dict() if (w.user_id == u.id or w.class_id in my_classes) else anon(w.as_dict(), ("id", "classId", "date")) for w in q(Wait)]
    sessions = []
    for s in q(TSession):
        d = s.as_dict()
        if s.user_id == u.id or s.trainer_id == my_tid:
            sessions.append(d)
            visible_users.add(s.user_id)
        else:  # murabbiy bandligini ko'rsatish uchun faqat vaqt
            sessions.append(anon(d, ("id", "trainerId", "date", "time", "status")))

    # A'zoliklar: o'ziniki + oilaviy reja bo'yicha bog'langanlar
    mine = q(Sub, Sub.user_id == u.id)
    ids = {s.id for s in mine} | {s.family_of for s in mine if s.family_of}
    subs = q(Sub, or_(Sub.user_id == u.id, Sub.family_of.in_(ids), Sub.id.in_(ids)))
    visible_users |= {s.user_id for s in subs}
    visible_users |= {r.user_id for r in q(Review)}

    users = []
    for x in q(User):
        if x.id == u.id:
            users.append(x.as_dict())
        else:
            m = {"id": x.id, "name": x.name, "role": x.role, "trainerId": x.trainer_id, "blocked": x.blocked, "code": None, "email": None, "phone": None}
            if u.role == "trainer" and x.id in visible_users:
                m["phone"] = x.phone
            if x.id in visible_users and any(s.user_id == x.id for s in subs):
                m["email"] = x.email  # oilaviy reja a'zolari
            users.append(m)

    notes = q(Notification, or_(Notification.to_target.is_(None), Notification.to_target == u.id))
    out.update(payRequests=D(q(PayRequest, PayRequest.user_id == u.id)), users=users, subs=D(subs), bookings=bookings, waitlist=waitlist, sessions=sessions, notifications=D(notes),
               checkins=D(q(Checkin, Checkin.user_id == u.id)), weights=D(q(Weight, Weight.user_id == u.id)),
               measures=D(q(Measure, Measure.user_id == u.id)), workouts=D(q(Workout, Workout.user_id == u.id)),
               wlogs=D(q(WLog, WLog.user_id == u.id)), promos=[], gifts=D(q(Gift, Gift.buyer_id == u.id)), equipment=[],
               tickets=D(q(Ticket, Ticket.user_id == u.id)), leads=[], audit=[])
    return out
