"""Authentication API routes (Supabase Auth compatible + local JWT auth)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models.models import (
    NotificationPreference,
    UserPreference,
    UserProfile,
    UserSetting,
)
from app.services.timeline_service import get_current_stage

router = APIRouter(prefix="/auth", tags=["Authentication"])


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


class VerifyTokenRequest(BaseModel):
    access_token: Optional[str] = None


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


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(UserProfile).filter(UserProfile.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    user = UserProfile(
        email=payload.email.lower(),
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role=payload.role,
        preferred_language=payload.preferred_language,
        consent_accepted_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()
    db.add(UserPreference(user_id=user.id, language=payload.preferred_language))
    db.add(UserSetting(user_id=user.id))
    db.add(NotificationPreference(user_id=user.id))
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, {"email": user.email, "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": _user_summary(db, user)}


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = (
        db.query(UserProfile)
        .filter(UserProfile.email == payload.email.lower(), UserProfile.deleted_at.is_(None))
        .first()
    )
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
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
    return {
        "accepted": True,
        "message": (
            f"If an account exists for {email}, password reset instructions are handled via Supabase Auth when configured."
        ),
    }
