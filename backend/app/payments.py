"""To'lovlar — onlayn to'lov tizimisiz ishlaydigan "to'lov so'rovi" jarayoni.

1. A'zo abonement (yoki sovg'a sertifikati) tanlaydi va to'lov usulini belgilaydi:
   naqd yoki karta terminali (qabulxonada) yoki bank o'tkazmasi (chek rasmini yuklash mumkin).
2. Tizim "To'lov kutilmoqda" holatidagi so'rov yaratadi — abonement hali faol emas.
   Promokod va bonus hamyondan ishlatilgan summa band qilinadi.
3. Administrator to'lovni qabul qilgach "Tasdiqlash" bosadi → abonement/sertifikat yaratiladi, chek raqami beriladi.
   "Rad etish" yoki a'zoning o'zi bekor qilsa yoki PAY_DUE_DAYS kun ichida to'lanmasa — band qilingan bonus
   hamyonga qaytadi, promokod ishlatilmagan hisoblanadi.
Agar bonusdan keyin to'lanadigan summa 0 bo'lsa, so'rov darhol avtomatik tasdiqlanadi.
"""
import datetime as dt

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import settings
from .deps import audit, next_receipt, notify, now, today
from .models import Gift, PayRequest, Plan, Promo, Sub, User
from .security import new_id

METHODS = ("Naqd (qabulxonada)", "Karta terminali (qabulxonada)", "Bank o‘tkazmasi")
FINAL = ("approved", "rejected", "cancelled", "expired")


def money(n: int) -> str:
    return f"{n:,}".replace(",", " ") + " so‘m"


def gift_code() -> str:
    import secrets
    a = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "GIFT-" + "".join(secrets.choice(a) for _ in range(4)) + "-" + "".join(secrets.choice(a) for _ in range(2))


def pending_of(db: Session, uid: str) -> list[PayRequest]:
    return list(db.scalars(select(PayRequest).where(PayRequest.user_id == uid, PayRequest.status == "pending")))


def promo_pending(db: Session, uid: str, code: str) -> int:
    return db.scalar(select(func.count()).select_from(PayRequest).where(
        PayRequest.user_id == uid, PayRequest.promo == code, PayRequest.status == "pending")) or 0


def create(db: Session, u: User, *, kind: str, method: str, price: int, balance_used: int = 0, plan: Plan | None = None,
           start: dt.date | None = None, promo: Promo | None = None, note: str = "", proof: str | None = None) -> PayRequest:
    r = PayRequest(id=new_id(), kind=kind, user_id=u.id, plan_id=plan.id if plan else None, start=start, price=price,
                   amount=price - balance_used, balance_used=balance_used, promo=promo.code if promo else "", method=method,
                   note=note[:300], proof=proof, status="pending", created=now().replace(tzinfo=None),
                   due=today() + dt.timedelta(days=settings.PAY_DUE_DAYS))
    if promo:
        promo.uses += 1                      # band qilinadi; rad etilsa qaytariladi
    u.balance = (u.balance or 0) - balance_used
    db.add(r)
    db.flush()
    return r


def approve(db: Session, r: PayRequest, by: str, method: str | None = None) -> Sub | Gift:
    from .rules import next_start
    if r.status != "pending":
        raise ValueError("So‘rov allaqachon ko‘rib chiqilgan")
    u = db.get(User, r.user_id)
    if method:
        r.method = method
    r.status, r.decided_at, r.decided_by = "approved", now().replace(tzinfo=None), by
    r.receipt = next_receipt(db)
    if r.kind == "gift":
        res = Gift(id=new_id(), code=gift_code(), amount=r.price, buyer_id=r.user_id, created=today(), pay=r.method, receipt=r.receipt)
        db.add(res)
        notify(db, r.user_id, "Sertifikat tayyor 🎁", f"To‘lov tasdiqlandi. Kod: {res.code} ({money(r.price)}). Chek: {r.receipt}.", "🎁")
    else:
        p = db.get(Plan, r.plan_id)
        if not p:
            raise ValueError("Abonement turi o‘chirilgan")
        db.flush()
        start = max(r.start or today(), next_start(db, r.user_id))
        res = Sub(id=new_id(), receipt=r.receipt, user_id=r.user_id, plan_id=p.id, start=start, end=start + dt.timedelta(days=p.days - 1),
                  price=r.price, paid=r.amount, balance_used=r.balance_used, promo=r.promo, pt_left=p.pt, pay=r.method, created=today())
        db.add(res)
        moved = f" Boshlanish sanasi {start:%d.%m.%Y} ga surildi." if r.start and start != r.start else ""
        notify(db, r.user_id, "To‘lov tasdiqlandi ✅",
               f"“{p.name}” faollashtirildi: {start:%d.%m.%Y} – {res.end:%d.%m.%Y}. Chek: {r.receipt}.{moved}", "💳")
    r.result_id = res.id
    audit(db, by, f"To‘lov tasdiqlandi: {u.name if u else r.user_id} — {money(r.amount)} ({r.method})")
    db.flush()
    return res


def release(db: Session, r: PayRequest, status: str, by: str | None, reason: str = "") -> None:
    """So'rovni yopadi (rad etish / bekor qilish / muddati o'tishi) va band qilinganlarni qaytaradi."""
    if r.status != "pending":
        raise ValueError("So‘rov allaqachon ko‘rib chiqilgan")
    r.status, r.reason = status, reason[:300]
    r.decided_at, r.decided_by = now().replace(tzinfo=None), by
    u = db.get(User, r.user_id)
    if u and r.balance_used:
        u.balance = (u.balance or 0) + r.balance_used
    if r.promo:
        p = db.scalar(select(Promo).where(Promo.code == r.promo))
        if p and p.uses > 0:
            p.uses -= 1
    what = (db.get(Plan, r.plan_id).name if r.plan_id and db.get(Plan, r.plan_id) else "Sovg‘a sertifikati")
    back = f" Bonus hamyonga {money(r.balance_used)} qaytarildi." if r.balance_used else ""
    if status == "rejected":
        notify(db, r.user_id, "To‘lov so‘rovi rad etildi", f"“{what}”: {reason or 'sabab ko‘rsatilmagan'}.{back}", "❌")
    elif status == "expired":
        notify(db, r.user_id, "To‘lov so‘rovi muddati o‘tdi", f"“{what}” uchun to‘lov {settings.PAY_DUE_DAYS} kun ichida qilinmadi — so‘rov bekor qilindi.{back}", "⌛")
    db.flush()


def expire_overdue(db: Session) -> int:
    n = 0
    for r in db.scalars(select(PayRequest).where(PayRequest.status == "pending", PayRequest.due < today())):
        release(db, r, "expired", None)
        n += 1
    return n
