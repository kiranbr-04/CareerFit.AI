"""Authentication, salted PBKDF2 password hashing, signed bearer tokens, and ownership enforcement."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Optional
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.database.models import User
from app.database.repositories import get_or_create_default_user
from app.services.text_preprocessor import mask_email

PBKDF2_ITERATIONS = 210_000


def hash_password(password: str) -> str:
    """Hash a password with a cryptographically random 16-byte salt using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(plain_password: str, stored_hash: Optional[str]) -> bool:
    """Verify a password against a stored PBKDF2-HMAC-SHA256 hash using constant-time comparison."""
    if not stored_hash or "$" not in stored_hash:
        return False
    try:
        alg, iter_str, salt_hex, hash_hex = stored_hash.split("$", 3)
        if alg != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except Exception:
        return False

    dk = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(dk, expected)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * ((4 - len(data) % 4) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_access_token(user_id: UUID, email: str) -> str:
    """Create an HMAC-SHA256 signed bearer token containing user_id and expiration."""
    settings = get_settings()
    now = int(time.time())
    exp = now + max(1, settings.auth_token_expire_hours) * 3600
    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": now,
        "exp": exp,
    }
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(
        settings.auth_secret_key.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{payload_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict:
    """Verify HMAC signature and expiration, returning payload dict."""
    settings = get_settings()
    if not token or "." not in token:
        raise ValueError("Invalid token format.")
    payload_b64, sig_b64 = token.split(".", 1)
    expected_sig = hmac.new(
        settings.auth_secret_key.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    actual_sig = _b64url_decode(sig_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Invalid token signature.")
    payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    if int(payload.get("exp", 0)) < int(time.time()):
        raise ValueError("Token has expired.")
    return payload


def register_user(db: Session, *, name: str, email: str, password: str) -> tuple[User, str]:
    normalized_email = email.strip().lower()
    existing = db.execute(select(User).where(User.email == normalized_email)).scalar_one_or_none()
    if existing is not None:
        raise ValueError("An account with this email address already exists.")

    user = User(
        display_name=name.strip(),
        email=normalized_email,
        email_masked=mask_email(normalized_email),
        password_hash=hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, normalized_email)
    return user, token


def authenticate_user(db: Session, *, email: str, password: str) -> tuple[User, str]:
    normalized_email = email.strip().lower()
    user = db.execute(select(User).where(User.email == normalized_email)).scalar_one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        raise PermissionError("Invalid email or password.")
    token = create_access_token(user.id, normalized_email)
    return user, token


def get_current_user_optional(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """
    Resolve authenticated user from Authorization Bearer header when provided.
    Returns None when no Authorization header is sent so anonymous personal workspace
    requests continue functioning seamlessly.
    """
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authorization header.")
    try:
        payload = decode_access_token(parts[1].strip())
        user_id = UUID(payload["sub"])
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session token.") from exc

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account not found.")
    return user


def resolve_effective_owner_id(db: Session, current_user: Optional[User]) -> UUID:
    if current_user is not None:
        return current_user.id
    return get_or_create_default_user(db).id


def verify_ownership(record_user_id: Optional[UUID], current_user: Optional[User], db: Session) -> None:
    """
    Enforce record ownership:
    - Authenticated users can only access/delete records belonging to them.
    - Anonymous workspace requests can only access/delete default workspace records (not private user records).
    """
    if current_user is not None:
        if record_user_id != current_user.id:
            raise PermissionError("You do not have permission to access or modify this record.")
        return

    # Anonymous workspace: allow legacy NULL or default workspace user records, block private registered-user records
    if record_user_id is None:
        return
    default_user = get_or_create_default_user(db)
    if record_user_id != default_user.id:
        raise PermissionError("Authentication is required to access another user's private record.")
