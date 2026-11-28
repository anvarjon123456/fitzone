"""Umumiy yordamchilar: joriy foydalanuvchi, rol tekshiruvi, bildirishnoma, audit, vaqt."""
import datetime as dt
import threading
from zoneinfo import ZoneInfo

import httpx
from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import Audit, Counter, Notification, User
from .security import decode_token, new_id

TZ = ZoneInfo(settings.TZ)


def now() -> dt.datetime:
    return dt.datetime.now(TZ)


def today() -> dt.date:
    return now().date()


def utcnow() -> dt.datetime:
    """UTC vaqt (bazada timezone'siz saqlanadi)."""
    return dt.datetime.now(dt.UTC).replace(tzinfo=None)


def now_time() -> str:
    return now().strftime("%H:%M")


def err(msg: str, code: int = 400):
    """Foydalanuvchiga tushunarli xato (frontend toast qilib ko'rsatadi)."""
    raise HTTPException(status_code=code, detail=msg)


def current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        err("Tizimga kiring", 401)
    data = decode_token(authorization.split(" ", 1)[1])
    if not data:
        err("Sessiya muddati tugagan — qayta kiring", 401)
    u = db.get(User, data["sub"])
    if not u:
        err("Foydalanuvchi topilmadi", 401)
    if u.blocked:
        err("Hisobingiz bloklangan", 403)
    return u


def optional_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User | None:
    if not authorization:
        return None
    data = decode_token(authorization.split(" ", 1)[-1])
    return db.get(User, data["sub"]) if data else None


def roles(*allowed: str):
    """Rolga asoslangan avtorizatsiya: Depends(roles('admin'))"""
    def dep(u: User = Depends(current_user)) -> User:
        if u.role not in allowed:
            err("Bu amal uchun ruxsat yo‘q", 403)
        return u
    return dep


def audit(db: Session, uid: str | None, action: str):
    db.add(Audit(id=new_id(), at=now().replace(tzinfo=None), user_id=uid, action=action))


def next_receipt(db: Session) -> str:
    c = db.get(Counter, "receipt")
    if not c:
        c = Counter(name="receipt", value=2000)
        db.add(c)
    c.value += 1
    return f"CHK-{c.value}"


def _telegram(chat_id: str, text: str):
    if not settings.TELEGRAM_BOT_TOKEN or not chat_id:
        return
    def send():
        try:
            httpx.post(f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage",
                       json={"chat_id": chat_id, "text": text}, timeout=8)
        except Exception:
            pass
    threading.Thread(target=send, daemon=True).start()


def notify(db: Session, to: str | None, title: str, text: str, typ: str = "🔔", sender: str | None = None):
    """Ichki bildirishnoma + (sozlangan bo'lsa) Telegram xabar.
    to: None — hammaga, 'admins' — administratorlarga, aks holda foydalanuvchi id."""
    db.add(Notification(id=new_id(), to_target=to, from_user=sender, type=typ, title=title, text=text,
                        created=today(), read_by=[sender] if sender else []))
    msg = f"{typ} {title}\n{text}"
    if to == "admins":
        _telegram(settings.TELEGRAM_ADMIN_CHAT_ID, msg)
    elif to:
        u = db.get(User, to)
        if u and u.telegram_chat_id:
            _telegram(u.telegram_chat_id, msg)
