from __future__ import annotations

import html
from typing import Any

import streamlit as st

from frontend import api_client
from frontend.api_client import ApiError


def render_recent_tickets() -> None:
    tickets = _load_tickets()
    if tickets is None:
        return
    if not tickets:
        rows = '<div class="item-row">No tickets have been submitted.</div>'
    else:
        rows = "".join(_ticket_row(ticket) for ticket in tickets[:3])
    st.markdown(
        '<div class="panel bottom-panel"><div class="bottom-heading">'
        '<span>🎟 Recent Tickets</span><span style="color:#58a8ff">View all →</span>'
        f"</div>{rows}</div>",
        unsafe_allow_html=True,
    )


def render_my_tickets() -> None:
    tickets = _load_tickets()
    if tickets is None:
        return
    if not tickets:
        st.info("You do not have any tickets yet.")
        return
    for ticket in tickets:
        st.markdown(
            f'<div class="panel" style="padding:.85rem 1rem;margin:.55rem 0">'
            f'<div class="bottom-heading"><span>{_ticket_id(ticket["id"])}</span>'
            f'<span class="tag blue">{html.escape(ticket["status"].replace("_", " ").title())}'
            f"</span></div>"
            f'<div style="color:#aab9d7;font-size:.82rem">'
            f'{html.escape(ticket["subject"])}</div>'
            f'<div style="color:#9eafd0;font-size:.76rem">'
            f'Priority: {html.escape(ticket["priority"].title())}</div></div>',
            unsafe_allow_html=True,
        )


def render_create_ticket() -> None:
    with st.form("create_ticket_form", clear_on_submit=True):
        subject = st.text_input(
            "Issue summary",
            key="ticket_subject",
            max_chars=200,
            placeholder="Briefly describe the issue",
        )
        description = st.text_area(
            "Description",
            key="ticket_description",
            max_chars=10000,
            placeholder="What happened, and what have you tried?",
        )
        priority = st.selectbox(
            "Priority",
            ("low", "normal", "high", "urgent"),
            index=1,
            key="ticket_priority",
            format_func=str.title,
        )
        submitted = st.form_submit_button("Submit Ticket", type="primary")

    if not submitted:
        return
    if not subject.strip() or not description.strip():
        st.error("Enter both an issue summary and a description.")
        return

    try:
        ticket = api_client.create_ticket(
            subject.strip(),
            description.strip(),
            priority,
            st.session_state.access_token,
        )
    except ApiError as error:
        _show_api_error(error)
        return

    st.success(f"Ticket {_ticket_id(ticket['id'])} created.")


def render_knowledge_articles() -> None:
    with st.form("knowledge_search_form"):
        query = st.text_input(
            "Search articles",
            key="knowledge_query",
            placeholder="Search setup guides and troubleshooting",
        )
        submitted = st.form_submit_button("Search")

    should_search = submitted or st.session_state.pop(
        "knowledge_search_requested", False
    )
    if should_search:
        if not query.strip():
            st.error("Enter a search term.")
            return
        try:
            st.session_state.knowledge_results = api_client.search_knowledge(
                query.strip(),
                st.session_state.access_token,
            )
        except ApiError as error:
            _show_api_error(error)
            return

    results = st.session_state.get("knowledge_results", [])
    if not results:
        st.info("Search the knowledge base to find relevant articles.")
        return

    for result in results:
        st.markdown(
            f'<div class="panel" style="padding:.85rem 1rem;margin:.55rem 0">'
            f'<div class="bottom-heading"><span>{html.escape(result["title"])}</span>'
            f'<span class="tag blue">{html.escape(result["source"])}</span></div>'
            f'<div style="color:#aab9d7;font-size:.82rem">'
            f'{html.escape(result["content"])}</div></div>',
            unsafe_allow_html=True,
        )


def _load_tickets() -> list[dict[str, Any]] | None:
    try:
        return api_client.list_tickets(st.session_state.access_token)
    except ApiError as error:
        _show_api_error(error)
        return None


def _ticket_row(ticket: dict[str, Any]) -> str:
    status_text = ticket["status"].replace("_", " ").title()
    return (
        '<div class="item-row"><span class="item-left">'
        '<span style="color:#12d68f">●</span>'
        f"<b>{_ticket_id(ticket['id'])}</b> {html.escape(ticket['subject'])}</span>"
        f'<span class="tag{" blue" if ticket["status"] != "resolved" else ""}">'
        f"{html.escape(status_text)}</span></div>"
    )


def _ticket_id(ticket_id: int) -> str:
    return f"#TKT-{ticket_id:04d}"


def _show_api_error(error: ApiError) -> None:
    if error.status_code == 401:
        st.session_state.pop("access_token", None)
        st.session_state.pop("current_user", None)
        st.rerun()
        return
    st.error(str(error))
