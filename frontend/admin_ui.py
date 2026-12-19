from __future__ import annotations

import streamlit as st

from frontend import api_client
from frontend.api_client import ApiError


def render_admin_panel() -> None:
    user_tab, knowledge_tab, tickets_tab = st.tabs(
        ("Manage Users", "Ingest Knowledge", "Manage Tickets")
    )
    with user_tab:
        _render_user_form()
    with knowledge_tab:
        _render_knowledge_form()
    with tickets_tab:
        _render_ticket_status_form()


def _render_user_form() -> None:
    with st.form("admin_create_user_form", clear_on_submit=True):
        email = st.text_input("User email", key="admin_user_email")
        password = st.text_input(
            "Temporary password",
            type="password",
            key="admin_user_password",
            help="Use at least 12 characters.",
        )
        role = st.selectbox("Role", ("user", "admin"), key="admin_user_role")
        submitted = st.form_submit_button("Create account")

    if not submitted:
        return
    try:
        user = api_client.create_user(
            email.strip(),
            password,
            role,
            st.session_state.access_token,
        )
    except ApiError as error:
        _show_api_error(error)
        return
    st.success(f"Created {user['role']} account for {user['email']}.")


def _render_knowledge_form() -> None:
    with st.form("admin_knowledge_form", clear_on_submit=True):
        title = st.text_input("Document title", key="admin_document_title")
        source = st.text_input(
            "Source or URL",
            key="admin_document_source",
            placeholder="Internal policy URL or document reference",
        )
        content = st.text_area(
            "Document text",
            key="admin_document_content",
            max_chars=100000,
            height=220,
        )
        submitted = st.form_submit_button("Ingest document")

    if not submitted:
        return
    try:
        document = api_client.ingest_knowledge(
            title.strip(),
            source.strip(),
            content,
            st.session_state.access_token,
        )
    except ApiError as error:
        _show_api_error(error)
        return
    st.success(
        f"Ingested {document['title']} into {document['chunk_count']} searchable chunks."
    )


def _render_ticket_status_form() -> None:
    try:
        tickets = api_client.list_tickets(st.session_state.access_token)
    except ApiError as error:
        _show_api_error(error)
        return
    if not tickets:
        st.info("There are no tickets to manage.")
        return

    ticket_by_id = {ticket["id"]: ticket for ticket in tickets}
    with st.form("admin_ticket_status_form"):
        ticket_id = st.selectbox(
            "Ticket",
            tuple(ticket_by_id),
            format_func=lambda value: (
                f"#TKT-{value:04d} · {ticket_by_id[value]['subject']}"
            ),
        )
        ticket_status = st.selectbox(
            "Status",
            ("open", "in_progress", "resolved", "closed"),
            format_func=str.title,
        )
        submitted = st.form_submit_button("Update ticket")

    if not submitted:
        return
    try:
        updated = api_client.update_ticket_status(
            ticket_id,
            ticket_status,
            st.session_state.access_token,
        )
    except ApiError as error:
        _show_api_error(error)
        return
    st.success(
        f"Updated #TKT-{updated['id']:04d} to "
        f"{updated['status'].replace('_', ' ').title()}."
    )


def _show_api_error(error: ApiError) -> None:
    if error.status_code == 401:
        st.session_state.pop("access_token", None)
        st.session_state.pop("current_user", None)
        st.rerun()
        return
    st.error(str(error))
