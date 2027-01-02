"""MomNMe! FastAPI Application Entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    auth,
    dashboard,
    health,
    nutrition,
    partner_ai_notif,
    postpartum_baby,
    profile,
    support,
)
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.nutrition.engine import seed_food_catalog

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_food_catalog(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="MomNMe! API",
    description="Intelligent Maternal & Newborn Healthcare Platform — Every Stage. Every Moment. Every Mother.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "env": settings.APP_ENV,
        "integrations": {
            "supabase_configured": settings.is_supabase_configured,
            "gemini_configured": settings.is_gemini_configured,
            "fcm_configured": settings.is_fcm_configured,
            "database_mode": "postgresql" if "postgres" in settings.DATABASE_URL else "sqlite_dev",
        },
    }


prefix = settings.API_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(profile.router, prefix=prefix)
app.include_router(dashboard.router, prefix=prefix)
app.include_router(nutrition.router, prefix=prefix)
app.include_router(health.router, prefix=prefix)
app.include_router(support.router, prefix=prefix)
app.include_router(postpartum_baby.router, prefix=prefix)
app.include_router(partner_ai_notif.router, prefix=prefix)
