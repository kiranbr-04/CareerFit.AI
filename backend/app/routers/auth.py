"""Authentication endpoints for user registration, login, and profile retrieval."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.database.models import User
from app.database.repositories import get_or_create_default_user
from app.database.schemas import AuthTokenResponse, UserLoginRequest, UserProfile, UserRegisterRequest
from app.services.auth_service import authenticate_user, get_current_user_optional, register_user

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


def _to_profile(user: User) -> UserProfile:
    return UserProfile(
        id=user.id,
        name=user.display_name,
        email=user.email,
        created_at=user.created_at,
    )


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED, summary="Register a new user account")
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    try:
        user, token = register_user(db, name=payload.name, email=payload.email, password=payload.password)
        return AuthTokenResponse(access_token=token, user=_to_profile(user))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/login", response_model=AuthTokenResponse, summary="Authenticate user and return bearer token")
def login(payload: UserLoginRequest, db: Session = Depends(get_db)) -> AuthTokenResponse:
    try:
        user, token = authenticate_user(db, email=payload.email, password=payload.password)
        return AuthTokenResponse(access_token=token, user=_to_profile(user))
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.get("/me", response_model=UserProfile, summary="Get current active user profile")
def get_me(
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
) -> UserProfile:
    user = current_user or get_or_create_default_user(db)
    if current_user is None:
        db.commit()
    return _to_profile(user)
