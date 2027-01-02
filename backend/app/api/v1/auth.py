"""Authentication API routes (Supabase Auth when configured + SQLite local fallback)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.models import (
    LocalCredential,
    NotificationPreference,
    UserPreference,
    UserProfile,
    UserSetting,
)
from app.services.timeline_service import get_current_stage

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()

EMAIL_REGEX = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterRequest(BaseModel):
    email: str = Field(pattern=EMAIL_REGEX, max_length=255)
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(default="", max_length=160)
    phone: Optional[str] = None
    role: str = Field(default="mother", pattern="^(mother|partner)$")
    preferred_language: str = Field(default="en", pattern="^(en|ta)$")


class LoginRequest(BaseModel):
    email: str = Field(pattern=EMAIL_REGEX, max_length=255)
    password: str = Field(min_length=1)


def _user_summary(db: Session, user: UserProfile) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "phone": user.phone,
        "full_name": user.full_name,
        "role": user.role,
        "preferred_language": user.preferred_language,
        "city": user.city,
        "state": user.state,
        "onboarding_completed": user.onboarding_completed,
        "onboarding_step": user.onboarding_step,
        "current_stage": get_current_stage(db, user.id),
    }


def _use_supabase_auth() -> bool:
    return bool(settings.SUPABASE_URL and settings.SUPABASE_ANON_KEY and settings.SUPABASE_SERVICE_ROLE_KEY)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    existing = db.query(UserProfile).filter(UserProfile.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    if _use_supabase_auth():
        # Create user in Supabase Auth (trigger auto-creates profiles, preferences, settings rows)
        r = httpx.post(
            f"{settings.SUPABASE_URL}/auth/v1/admin/users",
            headers={
                "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
                "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "email": email,
                "password": payload.password,
                "email_confirm": True,
                "user_metadata": {"full_name": payload.full_name.strip()},
            },
            timeout=15,
        )
        if r.status_code not in (200, 201):
            detail = "Could not register account."
            try:
                body = r.json()
                detail = body.get("msg") or body.get("message") or detail
            except Exception:
                pass
            raise HTTPException(status_code=400, detail=detail)
        sb_user = r.json()
        user_id = sb_user["id"]

        user = db.query(UserProfile).filter(UserProfile.id == user_id).first()
        if not user:
            user = UserProfile(id=user_id, email=email, full_name=payload.full_name.strip())
            db.add(user)
        user.phone = payload.phone
        user.full_name = payload.full_name.strip()
        user.role = payload.role
        user.preferred_language = payload.preferred_language
        user.auth_provider = "supabase"
        user.consent_accepted_at = datetime.now(timezone.utc)

        pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
        if pref:
            pref.language = payload.preferred_language
        else:
            db.add(UserPreference(user_id=user.id, language=payload.preferred_language))
        if not db.query(UserSetting).filter(UserSetting.user_id == user.id).first():
            db.add(UserSetting(user_id=user.id))
        if not db.query(NotificationPreference).filter(NotificationPreference.user_id == user.id).first():
            db.add(NotificationPreference(user_id=user.id))
        db.commit()
        db.refresh(user)
    else:
        user = UserProfile(
            email=email,
            phone=payload.phone,
            full_name=payload.full_name.strip(),
            role=payload.role,
            preferred_language=payload.preferred_language,
            auth_provider="local",
            consent_accepted_at=datetime.now(timezone.utc),
        )
        db.add(user)
        db.flush()
        db.add(LocalCredential(user_id=user.id, password_hash=hash_password(payload.password)))
        db.add(UserPreference(user_id=user.id, language=payload.preferred_language))
        db.add(UserSetting(user_id=user.id))
        db.add(NotificationPreference(user_id=user.id))
        db.commit()
        db.refresh(user)

    token = create_access_token(user.id, {"email": user.email, "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": _user_summary(db, user)}


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if _use_supabase_auth():
        r = httpx.post(
            f"{settings.SUPABASE_URL}/auth/v1/token?grant_type=password",
            headers={
                "apikey": settings.SUPABASE_ANON_KEY,
                "Content-Type": "application/json",
            },
            json={"email": email, "password": payload.password},
            timeout=15,
        )
        if r.status_code != 200:
            raise HTTPException(status_code=401, detail="Invalid email or password.")
        sb_user = r.json().get("user") or {}
        user_id = sb_user.get("id")
        user = db.query(UserProfile).filter(UserProfile.id == user_id, UserProfile.deleted_at.is_(None)).first()
        if not user:
            raise HTTPException(status_code=401, detail="User profile not found.")
    else:
        user = db.query(UserProfile).filter(UserProfile.email == email, UserProfile.deleted_at.is_(None)).first()
        if not user:
            raise HTTPException(status_code=401, detail="Invalid email or password.")
        cred = db.query(LocalCredential).filter(LocalCredential.user_id == user.id).first()
        if not cred or not verify_password(payload.password, cred.password_hash):
            raise HTTPException(status_code=401, detail="Invalid email or password.")

    token = create_access_token(user.id, {"email": user.email, "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": _user_summary(db, user)}


@router.post("/verify")
def verify_session(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"verified": True, "user": _user_summary(db, user)}


@router.get("/me")
def get_me(user: UserProfile = Depends(get_current_user), db: Session = Depends(get_db)):
    return _user_summary(db, user)


@router.post("/logout")
def logout():
    return {"logged_out": True}


@router.post("/forgot-password")
def forgot_password(payload: dict):
    email = payload.get("email", "")
    if _use_supabase_auth() and email:
        try:
            httpx.post(
                f"{settings.SUPABASE_URL}/auth/v1/recover",
                headers={"apikey": settings.SUPABASE_ANON_KEY, "Content-Type": "application/json"},
                json={"email": email},
                timeout=10,
            )
        except Exception:
            pass
    return {
        "accepted": True,
        "message": f"If an account exists for {email}, password reset instructions have been sent via Supabase Auth.",
    }
