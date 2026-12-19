from __future__ import annotations

import logging
from typing import Any

import psycopg
from fastapi import APIRouter, Depends, HTTPException, status
from psycopg.errors import UniqueViolation

from backend.core.dependencies import get_current_user, require_admin
from backend.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from backend.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserResponse
from database.repositories.service_desk import create_user, get_user_by_email


LOGGER = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["authentication"])
ACCESS_TOKEN_MINUTES = 60


@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest) -> TokenResponse:
    try:
        user = get_user_by_email(str(request.email).lower())
    except (psycopg.Error, RuntimeError) as error:
        LOGGER.exception("Database error during login")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is temporarily unavailable.",
        ) from error

    if user is None or not user["is_active"] or not verify_password(
        request.password, user["password_hash"]
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        token = create_access_token(user["id"], ACCESS_TOKEN_MINUTES)
    except RuntimeError as error:
        LOGGER.error("JWT signing key is not configured")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    return TokenResponse(access_token=token, expires_in=ACCESS_TOKEN_MINUTES * 60)


@router.get("/me", response_model=UserResponse)
def current_user(
    user: dict[str, Any] = Depends(get_current_user),
) -> UserResponse:
    return UserResponse(id=user["id"], email=user["email"], role=user["role"])


@router.post("/users", response_model=UserResponse, status_code=201)
def add_user(
    request: UserCreate,
    _admin: dict[str, Any] = Depends(require_admin),
) -> UserResponse:
    try:
        user = create_user(
            str(request.email).lower(),
            hash_password(request.password),
            request.role,
        )
    except UniqueViolation as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with that email already exists.",
        ) from error
    except (psycopg.Error, RuntimeError) as error:
        LOGGER.exception("Database error creating account")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Account creation is temporarily unavailable.",
        ) from error
    return UserResponse(id=user["id"], email=user["email"], role=user["role"])
