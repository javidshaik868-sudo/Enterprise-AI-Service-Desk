from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from database.connection import database_connection


def get_user_by_email(email: str) -> dict[str, Any] | None:
    with database_connection() as connection:
        return connection.execute(
            """
            SELECT id, email, password_hash, role, is_active
            FROM users
            WHERE email = %s
            """,
            (email,),
        ).fetchone()


def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    with database_connection() as connection:
        return connection.execute(
            """
            SELECT id, email, role, is_active
            FROM users
            WHERE id = %s
            """,
            (user_id,),
        ).fetchone()


def create_user(email: str, password_hash: str, role: str) -> dict[str, Any]:
    with database_connection() as connection:
        return connection.execute(
            """
            INSERT INTO users (email, password_hash, role)
            VALUES (%s, %s, %s)
            RETURNING id, email, role, is_active
            """,
            (email, password_hash, role),
        ).fetchone()


def create_ticket(
    user_id: int, subject: str, description: str, priority: str
) -> dict[str, Any]:
    with database_connection() as connection:
        return connection.execute(
            """
            INSERT INTO tickets (created_by, subject, description, priority)
            VALUES (%s, %s, %s, %s)
            RETURNING id, subject, description, priority, status, created_at, updated_at
            """,
            (user_id, subject, description, priority),
        ).fetchone()


def update_ticket_status(ticket_id: int, status: str) -> dict[str, Any] | None:
    with database_connection() as connection:
        return connection.execute(
            """
            UPDATE tickets
            SET status = %s, updated_at = now()
            WHERE id = %s
            RETURNING id, subject, description, priority, status, created_at, updated_at
            """,
            (status, ticket_id),
        ).fetchone()


def list_tickets(user_id: int, is_admin: bool) -> list[dict[str, Any]]:
    query = """
        SELECT t.id, t.subject, t.description, t.priority, t.status,
               t.created_at, t.updated_at, u.email AS requester
        FROM tickets AS t
        JOIN users AS u ON u.id = t.created_by
    """
    parameters: tuple[int, ...] = ()
    if not is_admin:
        query += " WHERE t.created_by = %s"
        parameters = (user_id,)
    query += " ORDER BY t.created_at DESC LIMIT 200"

    with database_connection() as connection:
        return connection.execute(query, parameters).fetchall()


def ticket_analytics(user_id: int, is_admin: bool) -> dict[str, Any]:
    scope = "" if is_admin else " WHERE created_by = %s"
    parameters: tuple[int, ...] = () if is_admin else (user_id,)
    weekly_scope = "" if is_admin else " AND created_by = %s"
    weekly_parameters: tuple[int, ...] = () if is_admin else (user_id,)

    with database_connection() as connection:
        summary = connection.execute(
            """
            SELECT COUNT(*) AS total,
                   COUNT(*) FILTER (WHERE status IN ('resolved', 'closed')) AS resolved,
                   COUNT(*) FILTER (WHERE status IN ('open', 'in_progress')) AS pending
            FROM tickets
            """
            + scope,
            parameters,
        ).fetchone()
        rows = connection.execute(
            """
            SELECT date_trunc('week', created_at)::date AS week,
                   COUNT(*) AS created,
                   COUNT(*) FILTER (WHERE status IN ('resolved', 'closed')) AS resolved
            FROM tickets
            WHERE created_at >= date_trunc('week', now()) - INTERVAL '7 weeks'
            """
            + weekly_scope
            + " GROUP BY week ORDER BY week",
            weekly_parameters,
        ).fetchall()

    counts = {row["week"]: row for row in rows}
    today = date.today()
    current_week = today - timedelta(days=today.weekday())
    weekly = []
    for weeks_ago in reversed(range(8)):
        week = current_week - timedelta(weeks=weeks_ago)
        row = counts.get(week, {})
        weekly.append(
            {
                "week": week.isoformat(),
                "created": row.get("created", 0),
                "resolved": row.get("resolved", 0),
            }
        )
    return {**summary, "weekly": weekly}


def create_knowledge_document(
    title: str,
    source: str,
    created_by: int,
    chunks: list[str],
) -> dict[str, Any]:
    with connect() as connection:
        document = connection.execute(
            """
            INSERT INTO knowledge_documents (title, source, created_by)
            VALUES (%s, %s, %s)
            RETURNING id, title, source, created_at
            """,
            (title, source, created_by),
        ).fetchone()
        connection.executemany(
            """
            INSERT INTO knowledge_chunks (document_id, chunk_index, content)
            VALUES (%s, %s, %s)
            """,
            [
                (document["id"], index, content)
                for index, content in enumerate(chunks)
            ],
        )
        return {**document, "chunk_count": len(chunks)}


def search_knowledge(query: str, limit: int = 5) -> list[dict[str, Any]]:
    if not query.strip():
        return []

    with connect() as connection:
        return connection.execute(
            """
            SELECT d.id AS document_id, d.title, d.source,
                   c.chunk_index, c.content,
                   ts_rank(c.search_vector, plainto_tsquery('english', %s)) AS rank
            FROM knowledge_chunks AS c
            JOIN knowledge_documents AS d ON d.id = c.document_id
            WHERE c.search_vector @@ plainto_tsquery('english', %s)
            ORDER BY rank DESC, d.created_at DESC
            LIMIT %s
            """,
            (query, query, limit),
        ).fetchall()
