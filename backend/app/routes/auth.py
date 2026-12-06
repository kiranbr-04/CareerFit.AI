"""Authentication REST endpoints: register, login, logout, forgot/reset password, profile."""

from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.connection import get_db
from app.models.models import User
from app.schemas.auth_schemas import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserPublic,
)
from app.services.auth_service import (
    authenticate_user,
    complete_password_reset,
    initiate_password_reset,
    register_user,
    revoke_session_token,
    to_user_public,
)
from app.utils.security import (
    COOKIE_NAME,
    decode_access_token,
    extract_raw_jwt_from_request,
    get_current_user,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
_optional_bearer = HTTPBearer(auto_error=False)


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    return register_user(db, payload)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    auth_resp, access_token, expires_seconds = authenticate_user(db, payload, client_ip=client_ip)
    response.set_cookie(
        key=COOKIE_NAME,
        value=access_token,
        httponly=True,
        samesite=settings.cookie_samesite,
        secure=settings.cookie_secure,
        max_age=expires_seconds,
        path="/",
    )
    return auth_resp


@router.post("/logout", response_model=AuthResponse)
def logout(
    request: Request,
    response: Response,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_optional_bearer),
    db: Session = Depends(get_db),
) -> AuthResponse:
    raw_token = extract_raw_jwt_from_request(request, credentials)
    if raw_token:
        try:
            payload = decode_access_token(raw_token)
            revoke_session_token(db, session_id=UUID(payload["sid"]))
        except Exception:
            pass
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return AuthResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserPublic)
def get_me(current_user: User = Depends(get_current_user)) -> UserPublic:
    return to_user_public(current_user)


@router.post("/forgot-password", response_model=AuthResponse)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)) -> AuthResponse:
    return initiate_password_reset(db, payload)


@router.post("/reset-password", response_model=AuthResponse)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)) -> AuthResponse:
    return complete_password_reset(db, payload)
