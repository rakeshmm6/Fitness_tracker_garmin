"""
VitalPulse — Main Application
==============================
Production-ready fitness readiness & body battery API.

Run with:
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.readiness import router as readiness_router
from app.api.sync import router as sync_router
from app.core.background import start_scheduler, stop_scheduler
from app.core.config import get_settings

settings = get_settings()

# ── Logging ────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


# ── Lifespan ───────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info(f"Starting {settings.APP_NAME}")
    start_scheduler()
    yield
    stop_scheduler()
    logger.info(f"Shutting down {settings.APP_NAME}")


# ── App ────────────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Consumer fitness readiness & body battery API. "
        "Non-medical wellness insights powered by Google Fit data."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS (allow React Native dev)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(sync_router)
app.include_router(readiness_router)


# ── Health Check ───────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "ok", "app": settings.APP_NAME}
