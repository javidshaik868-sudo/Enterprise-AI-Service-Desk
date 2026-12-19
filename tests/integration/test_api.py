import asyncio
import os
from unittest.mock import patch

import httpx

from backend.core.dependencies import get_current_user
from backend.core.security import create_access_token
from backend.main import app


def api_request(
    method: str,
    path: str,
    payload: dict[str, object] | None = None,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    async def send_request() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as client:
            return await client.request(method, path, json=payload, headers=headers)

    return asyncio.run(send_request())


def test_health_reports_assistant_readiness(monkeypatch) -> None:
    class ReadyClient:
        def __init__(self, timeout: int | None = None) -> None:
            pass

        def list_models(self) -> set[str]:
            return {"thara:latest"}

    monkeypatch.setattr("backend.main.TharaClient", ReadyClient)

    response = api_request("GET", "/api/health")

    assert response.status_code == 200
    assert response.json()["assistant"] == {"name": "Thara", "ready": True}


def test_chat_uses_the_local_assistant(monkeypatch) -> None:
    class ReadyClient:
        def chat(
            self, messages: list[dict[str, str]], context: str | None = None
        ) -> str:
            assert messages[-1] == {"role": "user", "content": "Help me."}
            assert context is None
            return "Let's troubleshoot this together."

    monkeypatch.setattr("backend.main.TharaClient", ReadyClient)
    monkeypatch.setattr("backend.main.search_knowledge", lambda query, limit: [])
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "email": "user@example.com",
        "role": "user",
        "is_active": True,
    }

    try:
        response = api_request(
            "POST",
            "/api/chat",
            {"messages": [{"role": "user", "content": "Help me."}]},
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Let's troubleshoot this together.",
        "sources": [],
    }


def test_chat_requires_authentication() -> None:
    response = api_request(
        "POST",
        "/api/chat",
        {"messages": [{"role": "user", "content": "Help me."}]},
    )

    assert response.status_code == 401


def test_login_returns_a_short_lived_access_token(monkeypatch) -> None:
    monkeypatch.setattr(
        "backend.api.auth.get_user_by_email",
        lambda email: {
            "id": 8,
            "email": "user@example.com",
            "password_hash": "hashed",
            "role": "user",
            "is_active": True,
        },
    )
    monkeypatch.setattr(
        "backend.api.auth.verify_password",
        lambda password, hashed: password == "correct password",
    )
    monkeypatch.setattr(
        "backend.api.auth.create_access_token",
        lambda user_id, expires: f"token-for-{user_id}-{expires}",
    )

    response = api_request(
        "POST",
        "/api/auth/login",
        {"email": "USER@example.com", "password": "correct password"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "access_token": "token-for-8-60",
        "token_type": "bearer",
        "expires_in": 3600,
    }


def test_access_token_resolves_active_user(monkeypatch) -> None:
    user = {
        "id": 8,
        "email": "user@example.com",
        "role": "user",
        "is_active": True,
    }
    monkeypatch.setattr("backend.core.dependencies.get_user_by_id", lambda user_id: user)
    with patch.dict(os.environ, {"JWT_SECRET_KEY": "x" * 48}):
        token = create_access_token(8)
        response = api_request(
            "GET",
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200
    assert response.json() == {
        "id": 8,
        "email": "user@example.com",
        "role": "user",
    }


def test_ticket_creation_is_owned_by_authenticated_user(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def store_ticket(user_id, subject, description, priority):
        captured.update(
            user_id=user_id,
            subject=subject,
            description=description,
            priority=priority,
        )
        return {
            "id": 12,
            "subject": subject,
            "description": description,
            "priority": priority,
            "status": "open",
        }

    monkeypatch.setattr("backend.api.tickets.create_ticket", store_ticket)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 6,
        "email": "user@example.com",
        "role": "user",
        "is_active": True,
    }

    try:
        response = api_request(
            "POST",
            "/api/tickets",
            {
                "subject": "  VPN disconnects  ",
                "description": "  It disconnects every few minutes.  ",
                "priority": "high",
            },
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 201
    assert captured == {
        "user_id": 6,
        "subject": "VPN disconnects",
        "description": "It disconnects every few minutes.",
        "priority": "high",
    }


def test_chat_retrieves_and_returns_knowledge_sources(monkeypatch) -> None:
    class GroundedClient:
        def chat(
            self, messages: list[dict[str, str]], context: str | None = None
        ) -> str:
            assert context is not None
            assert "VPN setup" in context
            return "Follow the VPN setup guide [1]."

    monkeypatch.setattr("backend.main.TharaClient", GroundedClient)
    monkeypatch.setattr(
        "backend.main.search_knowledge",
        lambda query, limit: [
            {
                "title": "VPN setup",
                "source": "kb://vpn",
                "content": "Reconnect the company VPN client.",
            }
        ],
    )
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 1,
        "email": "user@example.com",
        "role": "user",
        "is_active": True,
    }

    try:
        response = api_request(
            "POST",
            "/api/chat",
            {"messages": [{"role": "user", "content": "VPN help"}]},
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 200
    assert response.json()["sources"] == [
        {"title": "VPN setup", "source": "kb://vpn"}
    ]


def test_non_admin_cannot_ingest_knowledge() -> None:
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 2,
        "email": "user@example.com",
        "role": "user",
        "is_active": True,
    }

    try:
        response = api_request(
            "POST",
            "/api/knowledge/documents",
            {"title": "Policy", "source": "intranet", "content": "Policy text."},
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 403


def test_admin_ingests_a_document_as_searchable_chunks(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def store_document(title, source, created_by, chunks):
        captured.update(
            title=title,
            source=source,
            created_by=created_by,
            chunks=chunks,
        )
        return {
            "id": 7,
            "title": title,
            "source": source,
            "chunk_count": len(chunks),
        }

    monkeypatch.setattr(
        "backend.api.knowledge.create_knowledge_document",
        store_document,
    )
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 3,
        "email": "admin@example.com",
        "role": "admin",
        "is_active": True,
    }

    try:
        response = api_request(
            "POST",
            "/api/knowledge/documents",
            {
                "title": "VPN setup",
                "source": "intranet/vpn",
                "content": "Connect the company VPN using the approved client.",
            },
        )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 201
    assert response.json()["chunk_count"] == 1
    assert captured["created_by"] == 3
