"""Avtomatik ishlar (APScheduler):
 - har soatda: muzlatish limiti tugagan abonementlarni davom ettirish, o'tgan navbatlarni tozalash, eski bloklarni o'chirish
 - har kuni 09:00 da: 3 kundan keyin tugaydigan abonementlar egalariga eslatma
Bir nechta worker ishlasa takrorlanmasligi uchun faqat bitta jarayonda yoqing (uvicorn bitta worker bilan ishlaganda SCHEDULER=true)."""
import datetime as dt

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import delete, select

from .config import settings
from .db import SessionLocal
from .deps import TZ, notify, today, utcnow
from .models import Klass, LoginFail, Plan, Sub, Wait
from .rules import fmt, freeze_left, is_past, live_subs, unfreeze

_sched: BackgroundScheduler | None = None


def hourly():
    with SessionLocal() as db:
        for s in db.scalars(select(Sub).where(Sub.frozen == True)):
            if s.frozen_at and (today() - s.frozen_at).days >= freeze_left(db, s):
                unfreeze(db, s)
                notify(db, s.user_id, "Abonement avtomatik davom ettirildi",
                       f"Muzlatish limiti tugadi. Abonement {fmt(s.end)} gacha amal qiladi.", "❄️")
        for w in db.scalars(select(Wait)):
            c = db.get(Klass, w.class_id)
            if not c or is_past(w.date, c.time):
                db.delete(w)
        db.execute(delete(LoginFail).where(LoginFail.until < utcnow()))
        from .payments import expire_overdue
        expire_overdue(db)            # muddatida to'lanmagan to'lov so'rovlari
        db.commit()


def daily():
    with SessionLocal() as db:
        target = today() + dt.timedelta(days=3)
        for s in db.scalars(select(Sub).where(Sub.end == target, Sub.status != "refunded", Sub.family_of.is_(None))):
            if any(x.start > s.end for x in live_subs(db, s.user_id)):
                continue  # allaqachon uzaytirgan
            p = db.get(Plan, s.plan_id)
            notify(db, s.user_id, "Abonement tugayapti ⏳", f"“{p.name}” abonementingiz {fmt(s.end)} kuni tugaydi. Uzaytirishni unutmang!", "⏳")
        db.commit()


def start():
    global _sched
    if not settings.SCHEDULER or _sched:
        return
    _sched = BackgroundScheduler(timezone=TZ)
    _sched.add_job(hourly, "interval", hours=1, next_run_time=dt.datetime.now(TZ) + dt.timedelta(seconds=10))
    _sched.add_job(daily, "cron", hour=9, minute=0)
    _sched.start()


def stop():
    global _sched
    if _sched:
        _sched.shutdown(wait=False)
        _sched = None
