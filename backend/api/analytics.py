from __future__ import annotations

import logging
from typing import Any

import psycopg
from fastapi import APIRouter, Depends, HTTPException, status

from backend.core.dependencies import get_current_user
from database.repositories.service_desk import ticket_analytics


LOGGER = logging.getLogger(__name__)
router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("")
def get_ticket_analytics(
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        return ticket_analytics(user["id"], user["role"] == "admin")
    except (psycopg.Error, RuntimeError) as error:
        LOGGER.exception("Database error loading ticket analytics")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Analytics are temporarily unavailable.",
        ) from error
