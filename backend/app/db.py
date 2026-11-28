"""Ma'lumotlar bazasiga ulanish (SQLAlchemy 2)."""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings


def normalize_url(url: str) -> str:
    """Neon / Render bergan "postgres://..." yoki "postgresql://..." manzilini psycopg 3 drayveriga moslaydi."""
    for old in ("postgres://", "postgresql://"):
        if url.startswith(old):
            return "postgresql+psycopg://" + url[len(old):]
    return url


DATABASE_URL = normalize_url(settings.DATABASE_URL)
_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI dependency: har bir so'rov uchun alohida sessiya."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
