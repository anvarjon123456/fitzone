"""FitZone API — kirish nuqtasi.
Lokal ishga tushirish (backend papkasida):   uvicorn app.main:app --reload
Keyin: http://localhost:8000 (sayt) va http://localhost:8000/docs (API hujjatlari)."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import scheduler
from .api_admin import router as admin_router
from .api_bootstrap import router as bootstrap_router
from .api_member import router as member_router
from .api_public import router as public_router
from .config import settings
from .db import Base, engine
from .seed import ensure_seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Jadvallar: lokal/SQLite uchun avtomatik; serverda Alembic migratsiyasi ishlatiladi (DEPLOY.md)
    Base.metadata.create_all(engine)
    if settings.SEED_DEMO:
        ensure_seed()
    scheduler.start()
    yield
    scheduler.stop()


app = FastAPI(title=settings.APP_NAME, version="3.0.0", lifespan=lifespan,
              description="Fitnes zali a’zoligini boshqarish tizimi — REST API")
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",")],
                   allow_credentials=False, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    return resp


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": "Serverda kutilmagan xato. Keyinroq urinib ko‘ring."})


for r in (public_router, bootstrap_router, member_router, admin_router):
    app.include_router(r)

# Frontend: Nginx bo'lmasa ham FastAPI o'zi saytni beradi (lokal ishlatish uchun qulay)
FRONT = (Path(__file__).resolve().parent.parent / settings.FRONTEND_DIR).resolve()
if FRONT.exists():
    app.mount("/", StaticFiles(directory=FRONT, html=True), name="frontend")
else:
    @app.get("/")
    def root():
        return FileResponse(FRONT / "index.html") if (FRONT / "index.html").exists() else {"app": settings.APP_NAME, "docs": "/docs"}
