"""Authentication business logic: registration, Argon2id verification, email verification, reset, sessions."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.rate_limiter import login_rate_limiter
from app.core.security import (
    create_access_token,
    generate_secure_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.database.auth_schemas import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserPublic,
)
from app.database.models import AuthToken, User
from app.services.email_service import send_auth_email


def to_user_public(user: User) -> UserPublic:
    return UserPublic(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone_number=user.phone_number,
        is_verified=user.is_verified,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )


def _create_single_use_token(
    db: Session,
    *,
    user_id: UUID,
    token_type: str,
    expires_delta: timedelta,
) -> str:
    raw = generate_secure_token()
    now = datetime.now(timezone.utc)
    # Invalidate prior unused tokens of the same type for hygiene
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user_id,
            AuthToken.token_type == token_type,
            AuthToken.used_at.is_(None),
            AuthToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    db.add(
        AuthToken(
            user_id=user_id,
            token_hash=hash_token(raw),
            token_type=token_type,
            expires_at=now + expires_delta,
        )
    )
    db.flush()
    return raw


def register_user(db: Session, payload: RegisterRequest) -> AuthResponse:
    normalized_email = payload.email.strip().lower()

    existing = db.execute(select(User).where(User.email == normalized_email)).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    now = datetime.now(timezone.utc)
    user = User(
        display_name=payload.full_name,
        full_name=payload.full_name,
        email=normalized_email,
        phone_number=payload.phone_number,
        password_hash=hash_password(payload.password),
        is_verified=True,
        is_active=True,
        terms_accepted=True,
        terms_accepted_at=now,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return AuthResponse(
        message="Account created successfully! You can now sign in to your account.",
        user=to_user_public(user),
    )


def authenticate_user(
    db: Session,
    payload: LoginRequest,
    *,
    client_ip: str,
) -> Tuple[AuthResponse, str, int]:
    settings = get_settings()
    normalized_email = payload.email.strip().lower()
    rate_key = f"{client_ip}:{normalized_email}"

    login_rate_limiter.check_and_consume(
        rate_key,
        max_attempts=settings.login_rate_limit_attempts,
        window_seconds=settings.login_rate_limit_window_seconds,
    )

    user = db.execute(select(User).where(User.email == normalized_email)).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        login_rate_limiter.record_failure(rate_key, settings.login_rate_limit_window_seconds)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email address or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is currently disabled.",
        )

    login_rate_limiter.reset(rate_key)
    now = datetime.now(timezone.utc)
    expires_delta = (
        timedelta(days=settings.remember_me_expire_days)
        if payload.remember_me
        else timedelta(minutes=settings.access_token_expire_minutes)
    )
    expires_seconds = int(expires_delta.total_seconds())

    session_record = AuthToken(
        user_id=user.id,
        token_hash=hash_token(generate_secure_token()),
        token_type="session",
        remember_me=payload.remember_me,
        expires_at=now + expires_delta,
    )
    db.add(session_record)
    user.last_login_at = now
    db.flush()

    access_token = create_access_token(
        user_id=user.id,
        session_id=session_record.id,
        expires_delta=expires_delta,
    )
    db.commit()
    db.refresh(user)

    resp = AuthResponse(
        message="Signed in successfully.",
        access_token=access_token,
        token_type="bearer",
        expires_in_seconds=expires_seconds,
        user=to_user_public(user),
    )
    return resp, access_token, expires_seconds


def revoke_session_token(db: Session, *, session_id: UUID) -> None:
    session_row = db.get(AuthToken, session_id)
    if session_row is not None and session_row.revoked_at is None:
        session_row.revoked_at = datetime.now(timezone.utc)
        db.commit()


def initiate_password_reset(db: Session, payload: ForgotPasswordRequest) -> AuthResponse:
    settings = get_settings()
    normalized_email = payload.email.strip().lower()
    user = db.execute(select(User).where(User.email == normalized_email)).scalar_one_or_none()

    generic_msg = "If an account exists for that email address, a password reset link has been sent."
    if user is None or not user.is_active:
        return AuthResponse(message=generic_msg)

    raw_token = _create_single_use_token(
        db,
        user_id=user.id,
        token_type="password_reset",
        expires_delta=timedelta(minutes=settings.password_reset_expire_minutes),
    )
    db.commit()

    reset_url = f"{settings.frontend_url.rstrip('/')}/reset-password?token={raw_token}"
    preview = send_auth_email(
        to_email=user.email,
        subject="Reset your CareerFit AI password",
        body_text=(
            f"Hi {user.full_name},\n\n"
            f"Use the link below within {settings.password_reset_expire_minutes} minutes to reset your password:"
        ),
        action_url=reset_url,
        raw_token=raw_token,
    )
    return AuthResponse(
        message=generic_msg,
        dev_preview_url=preview["preview_url"] if preview else None,
        dev_preview_token=preview["preview_token"] if preview else None,
    )


def complete_password_reset(db: Session, payload: ResetPasswordRequest) -> AuthResponse:
    token_hash = hash_token(payload.token.strip())
    token_row = db.execute(
        select(AuthToken).where(
            AuthToken.token_hash == token_hash,
            AuthToken.token_type == "password_reset",
        )
    ).scalar_one_or_none()

    now = datetime.now(timezone.utc)
    if (
        token_row is None
        or token_row.used_at is not None
        or token_row.revoked_at is not None
        or token_row.expires_at.replace(tzinfo=timezone.utc) <= now
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset link is invalid or has expired.",
        )

    user = db.get(User, token_row.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated user account not found.")

    user.password_hash = hash_password(payload.new_password)
    token_row.used_at = now
    # Revoke all active sessions after password reset
    db.execute(
        update(AuthToken)
        .where(
            AuthToken.user_id == user.id,
            AuthToken.token_type == "session",
            AuthToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    db.commit()

    return AuthResponse(message="Password updated successfully. You may now sign in with your new password.")
