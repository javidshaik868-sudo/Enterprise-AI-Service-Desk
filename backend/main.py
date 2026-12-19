from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

import psycopg
from fastapi import Depends, FastAPI, HTTPException, status

from backend.api.analytics import router as analytics_router
from backend.api.auth import router as auth_router
from backend.api.knowledge import router as knowledge_router
from backend.api.tickets import router as tickets_router
from backend.core.config import load_app_environment
from backend.core.dependencies import get_current_user
from backend.core.security import validate_signing_key
from backend.schemas.chat import ChatRequest, ChatResponse, ChatSource
from backend.services.thara import TharaClient, TharaError
from database.connection import (
    close_pool,
    database_connection,
    open_pool,
    run_migrations,
)
from database.repositories.service_desk import search_knowledge


LOGGER = logging.getLogger(__name__)

load_app_environment()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    try:
        if os.environ.get("DATABASE_URL"):
            await asyncio.to_thread(run_migrations)
            await asyncio.to_thread(open_pool)
            validate_signing_key()
        else:
            LOGGER.warning(
                "DATABASE_URL is unset; persistent features will return service unavailable."
            )
        yield
    finally:
        await asyncio.to_thread(close_pool)


production_mode = os.environ.get("APP_ENV", "development").lower() == "production"
app = FastAPI(
    title="Enterprise AI Copilot API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if production_mode else "/docs",
    redoc_url=None if production_mode else "/redoc",
    openapi_url=None if production_mode else "/openapi.json",
)
app.include_router(auth_router)
app.include_router(tickets_router)
app.include_router(knowledge_router)
app.include_router(analytics_router)


@app.get("/api/health/live")
def liveness() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/health/ready")
def readiness() -> dict[str, object]:
    checks: dict[str, bool] = {"database": False, "assistant": False}
    try:
        with database_connection() as connection:
            connection.execute("SELECT 1")
        checks["database"] = True
    except (psycopg.Error, RuntimeError):
        LOGGER.warning("Database readiness check failed", exc_info=True)

    try:
        models = TharaClient(timeout=2).list_models()
        checks["assistant"] = any(
            model == "thara" or model.startswith("thara:") for model in models
        )
    except TharaError:
        LOGGER.warning("Assistant readiness check failed", exc_info=True)

    if not all(checks.values()):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not_ready", "checks": checks},
        )
    return {"status": "ok", "checks": checks}


@app.get("/api/health")
def health() -> dict[str, object]:
    try:
        models = TharaClient(timeout=2).list_models()
    except TharaError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    ready = any(model == "thara" or model.startswith("thara:") for model in models)
    return {
        "status": "ok",
        "assistant": {"name": "Thara", "ready": ready},
    }


@app.post("/api/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    _user: dict = Depends(get_current_user),
) -> ChatResponse:
    messages = [message.model_dump() for message in request.messages]
    if messages[-1]["role"] != "user":
        raise HTTPException(
            status_code=422,
            detail="The last message must be from the user.",
        )

    try:
        matches = search_knowledge(messages[-1]["content"], limit=4)
    except (psycopg.Error, RuntimeError) as error:
        LOGGER.exception("Knowledge retrieval failed during chat")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Knowledge retrieval is temporarily unavailable.",
        ) from error

    context = "\n\n".join(
        f"[{index}] {match['title']} ({match['source']})\n{match['content']}"
        for index, match in enumerate(matches, start=1)
    )
    try:
        answer = TharaClient().chat(messages, context=context or None)
    except TharaError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return ChatResponse(
        answer=answer,
        sources=[
            ChatSource(title=match["title"], source=match["source"])
            for match in matches
        ],
    )
