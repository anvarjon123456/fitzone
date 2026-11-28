"""Sozlamalar — .env fayldan yoki muhit o'zgaruvchilaridan o'qiladi."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "FitZone API"
    # Lokal: SQLite. Serverda: postgresql+psycopg://user:parol@db:5432/fitzone
    DATABASE_URL: str = "sqlite:///./fitzone.db"
    SECRET_KEY: str = "dev-secret-faqat-lokal-uchun-ALBATTA-ALMASHTIRING"
    JWT_DAYS_REMEMBER: int = 7
    JWT_HOURS_SHORT: int = 12
    TZ: str = "Asia/Tashkent"
    CORS_ORIGINS: str = "*"              # vergul bilan: https://fitzone.uz,https://www.fitzone.uz
    SEED_DEMO: bool = True               # bo'sh bazaga demo ma'lumot yozish
    FRONTEND_DIR: str = "../frontend"    # frontend fayllari (FastAPI o'zi ham bera oladi)
    SCHEDULER: bool = True               # kundalik avtomatik ishlar
    TELEGRAM_BOT_TOKEN: str = ""         # @BotFather dan olinadi (ixtiyoriy)
    TELEGRAM_ADMIN_CHAT_ID: str = ""     # administratorlar guruhi/chat ID (ixtiyoriy)
    PAY_DUE_DAYS: int = 3                # to'lov so'rovi necha kunda to'lanmasa bekor bo'ladi
    BANK_DETAILS: str = "FitZone MChJ · H/r 2020 8000 0000 0000 0001 · Bank: Kapitalbank · MFO 01158 · STIR 300 000 000"
    LOGIN_MAX_FAILS: int = 5
    LOGIN_LOCK_MIN: int = 5


settings = Settings()
