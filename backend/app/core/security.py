"""Authentication & Security utilities (bcrypt, JWT, Supabase JWT verification)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any, Optional

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db

settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8")[:72], salt).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], hashed.encode("utf-8"))
    except Exception:
        return False


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_access_token(subject: str, extra: Optional[dict[str, Any]] = None, expires_minutes: Optional[int] = None) -> str:
    """Create a compact HS256 JWT token without external jose fragility."""
    header = {"alg": "HS256", "typ": "JWT"}
    now = int(time.time())
    ttl = (expires_minutes if expires_minutes is not None else settings.ACCESS_TOKEN_EXPIRE_MINUTES) * 60
    payload: dict[str, Any] = {"sub": subject, "iat": now, "exp": now + ttl, "iss": "momnme"}
    if extra:
        payload.update(extra)
    h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{h_b64}.{p_b64}.{_b64url_encode(sig)}"


def decode_hs256_token(token: str, secret: str) -> dict[str, Any]:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed token")
    h_b64, p_b64, s_b64 = parts
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    expected = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    actual = _b64url_decode(s_b64)
    if not hmac.compare_digest(expected, actual):
        raise ValueError("Invalid token signature")
    payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
    exp = payload.get("exp")
    if exp is not None and int(exp) < int(time.time()):
        raise ValueError("Token expired")
    return payload


def decode_token(token: str) -> dict[str, Any]:
    """Try Supabase JWT secret first if configured, else app SECRET_KEY."""
    errors = []
    if settings.SUPABASE_JWT_SECRET:
        try:
            return decode_hs256_token(token, settings.SUPABASE_JWT_SECRET)
        except Exception as exc:
            errors.append(f"supabase:{exc}")
    try:
        return decode_hs256_token(token, settings.SECRET_KEY)
    except Exception as exc:
        errors.append(f"local:{exc}")
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
    )


def hash_invite_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_referral_code(length: int = 8) -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "MM-" + "".join(secrets.choice(alphabet) for _ in range(length))


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    """FastAPI dependency returning the authenticated User ORM row."""
    from app.models.models import UserProfile  # local import avoids cycles

    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

    payload = decode_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token missing subject")

    user = db.query(UserProfile).filter(UserProfile.id == user_id, UserProfile.deleted_at.is_(None)).first()
    if not user:
        # If authenticated via Supabase Auth for the first time, provision local profile row
        if payload.get("email") and settings.SUPABASE_JWT_SECRET:
            user = UserProfile(
                id=user_id,
                email=payload.get("email"),
                full_name=payload.get("user_metadata", {}).get("full_name", ""),
                role="mother",
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        else:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account not found")
    return user
