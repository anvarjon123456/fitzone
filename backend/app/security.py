"""Parol xeshlash (bcrypt) va JWT tokenlar."""
import datetime as dt
import secrets

import bcrypt
import jwt

from .config import settings

ALG = "HS256"


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode()[:72], bcrypt.gensalt(rounds=12)).decode()


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode()[:72], hashed.encode())
    except ValueError:
        return False


def create_token(user_id: str, remember: bool) -> tuple[str, int]:
    """JWT qaytaradi va uning tugash vaqtini (ms) — frontend sessiya uchun."""
    life = dt.timedelta(days=settings.JWT_DAYS_REMEMBER) if remember else dt.timedelta(hours=settings.JWT_HOURS_SHORT)
    exp = dt.datetime.now(dt.UTC) + life
    token = jwt.encode({"sub": user_id, "exp": exp, "rem": remember}, settings.SECRET_KEY, algorithm=ALG)
    return token, int(exp.timestamp() * 1000)


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[ALG])
    except jwt.PyJWTError:
        return None


def new_id() -> str:
    return secrets.token_hex(5)


def temp_password() -> str:
    return secrets.token_urlsafe(6)[:8]
