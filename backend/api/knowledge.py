from __future__ import annotations

import logging
from typing import Any

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, status

from ai_engine.ingestion.chunking import chunk_text
from backend.core.dependencies import get_current_user, require_admin
from backend.schemas.knowledge import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentResponse,
    KnowledgeSearchResponse,
    KnowledgeSource,
)
from database.repositories.service_desk import (
    create_knowledge_document,
    search_knowledge,
)


LOGGER = logging.getLogger(__name__)
router = APIRouter(prefix="/api/knowledge", tags=["knowledge base"])


@router.post("/documents", response_model=KnowledgeDocumentResponse, status_code=201)
def ingest_document(
    request: KnowledgeDocumentCreate,
    admin: dict[str, Any] = Depends(require_admin),
) -> KnowledgeDocumentResponse:
    chunks = chunk_text(request.content)
    if not chunks:
        raise HTTPException(status_code=422, detail="The document has no searchable text.")
    try:
        document = create_knowledge_document(
            request.title.strip(),
            request.source.strip(),
            admin["id"],
            chunks,
        )
    except (psycopg.Error, RuntimeError) as error:
        LOGGER.exception("Database error ingesting knowledge document")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Knowledge storage is temporarily unavailable.",
        ) from error
    return KnowledgeDocumentResponse(**document)


@router.get("/search", response_model=KnowledgeSearchResponse)
def find_knowledge(
    query: str = Query(min_length=1, max_length=500),
    limit: int = Query(default=5, ge=1, le=10),
    _user: dict[str, Any] = Depends(get_current_user),
) -> KnowledgeSearchResponse:
    try:
        results = search_knowledge(query, limit)
    except (psycopg.Error, RuntimeError) as error:
        LOGGER.exception("Database error searching knowledge")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Knowledge search is temporarily unavailable.",
        ) from error
    return KnowledgeSearchResponse(
        results=[
            KnowledgeSource(
                document_id=item["document_id"],
                title=item["title"],
                source=item["source"],
                chunk_index=item["chunk_index"],
                content=item["content"],
            )
            for item in results
        ]
    )
