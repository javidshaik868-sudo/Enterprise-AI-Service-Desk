from __future__ import annotations

import logging
from typing import Any

import psycopg
from fastapi import APIRouter, Depends, HTTPException, status

from backend.core.dependencies import get_current_user, require_admin
from backend.schemas.tickets import TicketCreate, TicketStatusUpdate
from database.repositories.service_desk import (
    create_ticket,
    list_tickets,
    update_ticket_status,
)


LOGGER = logging.getLogger(__name__)
router = APIRouter(prefix="/api/tickets", tags=["tickets"])


@router.get("")
def get_tickets(user: dict[str, Any] = Depends(get_current_user)) -> list[dict[str, Any]]:
    try:
        return list_tickets(user["id"], user["role"] == "admin")
    except (psycopg.Error, RuntimeError) as error:
        LOGGER.exception("Database error listing tickets")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Ticket storage is temporarily unavailable.",
        ) from error


@router.post("", status_code=status.HTTP_201_CREATED)
def submit_ticket(
    request: TicketCreate,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    try:
        return create_ticket(
            user["id"],
            request.subject.strip(),
            request.description.strip(),
            request.priority,
        )
    except (psycopg.Error, RuntimeError) as error:
        LOGGER.exception("Database error creating ticket")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Ticket storage is temporarily unavailable.",
        ) from error


@router.patch("/{ticket_id}/status")
def change_ticket_status(
    ticket_id: int,
    request: TicketStatusUpdate,
    _admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    try:
        ticket = update_ticket_status(ticket_id, request.status)
    except (psycopg.Error, RuntimeError) as error:
        LOGGER.exception("Database error updating ticket")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Ticket storage is temporarily unavailable.",
        ) from error
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    return ticket
