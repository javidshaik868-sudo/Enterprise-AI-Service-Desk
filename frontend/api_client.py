from __future__ import annotations

import os
from typing import Any

import httpx


class ApiError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def _request(
    method: str,
    path: str,
    *,
    token: str | None = None,
    payload: dict[str, Any] | None = None,
    params: dict[str, str | int] | None = None,
) -> Any:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    base_url = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    try:
        response = httpx.request(
            method,
            f"{base_url}{path}",
            headers=headers,
            json=payload,
            params=params,
            timeout=15,
        )
    except httpx.HTTPError as error:
        raise ApiError(
            "Cannot connect to the service desk API. Check that the backend is running."
        ) from error

    if response.is_error:
        try:
            body = response.json()
        except ValueError:
            body = {}
        detail = (
            body.get("detail", "The request failed.")
            if isinstance(body, dict)
            else "The service desk API returned an invalid response."
        )
        raise ApiError(str(detail), response.status_code)

    if response.status_code == 204:
        return None
    try:
        return response.json()
    except ValueError as error:
        raise ApiError("The service desk API returned an invalid response.") from error


def login(email: str, password: str) -> dict[str, Any]:
    return _request(
        "POST",
        "/api/auth/login",
        payload={"email": email, "password": password},
    )


def current_user(token: str) -> dict[str, Any]:
    return _request("GET", "/api/auth/me", token=token)


def health() -> dict[str, Any]:
    return _request("GET", "/api/health")


def chat(messages: list[dict[str, str]], token: str) -> dict[str, Any]:
    return _request(
        "POST",
        "/api/chat",
        token=token,
        payload={"messages": messages},
    )


def create_ticket(
    subject: str, description: str, priority: str, token: str
) -> dict[str, Any]:
    return _request(
        "POST",
        "/api/tickets",
        token=token,
        payload={
            "subject": subject,
            "description": description,
            "priority": priority,
        },
    )


def list_tickets(token: str) -> list[dict[str, Any]]:
    return _request("GET", "/api/tickets", token=token)


def analytics(token: str) -> dict[str, Any]:
    return _request("GET", "/api/analytics", token=token)


def search_knowledge(query: str, token: str) -> list[dict[str, Any]]:
    result = _request(
        "GET",
        "/api/knowledge/search",
        token=token,
        params={"query": query},
    )
    return result["results"]


def create_user(
    email: str, password: str, role: str, token: str
) -> dict[str, Any]:
    return _request(
        "POST",
        "/api/auth/users",
        token=token,
        payload={"email": email, "password": password, "role": role},
    )


def ingest_knowledge(
    title: str, source: str, content: str, token: str
) -> dict[str, Any]:
    return _request(
        "POST",
        "/api/knowledge/documents",
        token=token,
        payload={"title": title, "source": source, "content": content},
    )


def update_ticket_status(
    ticket_id: int, ticket_status: str, token: str
) -> dict[str, Any]:
    return _request(
        "PATCH",
        f"/api/tickets/{ticket_id}/status",
        token=token,
        payload={"status": ticket_status},
    )
