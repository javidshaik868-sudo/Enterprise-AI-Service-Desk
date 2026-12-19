from __future__ import annotations

import html
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = str(Path(__file__).resolve().parents[1])
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.core.config import load_app_environment
from frontend.chat import (
    render_chat_thread,
    render_voice_input,
    send_to_thara,
    thara_status,
)
from frontend import api_client
from frontend.admin_ui import render_admin_panel
from frontend.api_client import ApiError
from frontend.dashboard import render_chart, render_metrics
from frontend.ticket_ui import (
    render_create_ticket,
    render_knowledge_articles,
    render_my_tickets,
    render_recent_tickets,
)

load_app_environment()


st.set_page_config(
    page_title="Enterprise AI Service Desk",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)


st.markdown(
    """
    <style>
    :root {
        --page: #09142d;
        --panel: #111f3d;
        --panel-raised: #17294e;
        --line: #293d6a;
        --text: #f3f6ff;
        --muted: #9eafd0;
        --blue: #1789ff;
        --purple: #6654ff;
        --green: #08c68a;
    }

    .stApp {
        color: var(--text);
        background:
            radial-gradient(ellipse at 75% 0%, rgba(35, 76, 171, .18), transparent 38%),
            var(--page);
    }
    [data-testid="stHeader"] { background: transparent; }
    .block-container {
        max-width: 1600px;
        padding: 1.15rem 1.6rem 2rem;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #101d3c, #0d1832);
        border-right: 1px solid #26385f;
    }
    [data-testid="stSidebar"] > div:first-child { padding: 1rem .85rem; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: var(--muted);
    }
    [data-testid="stRadio"] > div { gap: .38rem; }
    [data-testid="stRadio"] label {
        border-radius: 10px;
        padding: .62rem .7rem;
        color: #dce5fb !important;
        transition: background .15s ease;
    }
    [data-testid="stRadio"] label:hover { background: #1b2b52; }
    [data-testid="stRadio"] label:has(input:checked) {
        background: linear-gradient(100deg, #7654ff, #405af4);
        color: white !important;
    }
    [data-testid="stRadio"] label > div:first-child { display: none; }
    [data-testid="stRadio"] label p { font-size: .92rem; }
    [data-testid="stTextInput"] input {
        color: var(--text);
        background: #17284b;
        border-color: #293d68;
        border-radius: 12px;
    }
    [data-testid="stTextInput"] input:focus {
        border-color: #5884ff;
        box-shadow: 0 0 0 1px #5884ff;
    }
    [data-testid="stButton"] button {
        color: white;
        background: #1b2c52;
        border: 1px solid #304675;
        border-radius: 10px;
        min-height: 2.55rem;
        transition: transform .12s ease, filter .12s ease;
    }
    [data-testid="stButton"] button:hover {
        color: white;
        border-color: #6684e8;
        filter: brightness(1.12);
        transform: translateY(-1px);
    }
    [data-testid="stForm"] {
        border: 0;
        padding: 0;
    }
    [data-testid="stForm"] [data-testid="stTextInput"] { margin-bottom: 0; }
    h1, h2, h3 { color: var(--text); letter-spacing: -.025em; }
    .brand-mark {
        display: grid;
        place-items: center;
        width: 58px;
        height: 58px;
        margin: 0 auto .65rem;
        border-radius: 18px;
        background: linear-gradient(145deg, #242f7e, #162858);
        box-shadow: 0 0 28px rgba(90, 83, 255, .32);
        font-size: 2rem;
    }
    .brand-name {
        color: white;
        text-align: center;
        font-size: 1.16rem;
        font-weight: 750;
        line-height: 1.25;
    }
    .brand-subtitle {
        margin: .35rem 0 1.35rem;
        color: #a9b8d8;
        text-align: center;
        font-size: .9rem;
    }
    .topbar {
        display: flex;
        align-items: center;
        justify-content: flex-end;
        gap: 1rem;
        min-height: 2.7rem;
        color: #dbe5ff;
    }
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: .45rem;
        padding: .45rem .8rem;
        border: 1px solid rgba(8, 198, 138, .22);
        border-radius: 999px;
        color: #62e2b5;
        background: rgba(8, 198, 138, .12);
        font-size: .83rem;
        font-weight: 650;
    }
    .status-dot {
        width: 9px;
        height: 9px;
        border-radius: 50%;
        background: #10d89a;
        box-shadow: 0 0 10px rgba(16, 216, 154, .7);
    }
    .status-pill.status-warning {
        border-color: rgba(255, 178, 71, .3);
        color: #ffd18a;
        background: rgba(255, 178, 71, .12);
    }
    .status-pill.status-warning .status-dot {
        background: #ffb347;
        box-shadow: none;
    }
    .avatar {
        display: inline-grid;
        place-items: center;
        width: 34px;
        height: 34px;
        border-radius: 50%;
        color: white;
        background: linear-gradient(145deg, #7657ff, #315af5);
        font-size: .78rem;
        font-weight: 750;
    }
    .hero {
        position: relative;
        display: flex;
        align-items: center;
        justify-content: space-between;
        min-height: 154px;
        margin: .45rem 0 1rem;
        padding: 1.45rem 2rem;
        overflow: hidden;
        border: 1px solid #4354d4;
        border-radius: 17px;
        background:
            radial-gradient(ellipse at 83% 30%, rgba(110, 63, 255, .78), transparent 33%),
            radial-gradient(ellipse at 62% 110%, rgba(0, 153, 255, .5), transparent 40%),
            linear-gradient(105deg, #101c48, #183d9b 58%, #222b88);
        box-shadow: 0 0 24px rgba(73, 89, 255, .23), inset 0 0 35px rgba(37, 105, 255, .17);
    }
    .hero:after {
        position: absolute;
        inset: 0;
        background: linear-gradient(90deg, transparent 55%, rgba(255,255,255,.035));
        content: "";
        pointer-events: none;
    }
    .hero-copy { position: relative; z-index: 1; }
    .hero h1 {
        margin: 0 0 .35rem;
        font-size: clamp(1.55rem, 2.3vw, 2.15rem);
        font-weight: 780;
    }
    .hero h1 span {
        color: #56bfff;
        background: linear-gradient(90deg, #4bc9ff, #7d72ff);
        background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .hero p { margin: 0; color: #e1e9ff; }
    .hero-features {
        display: flex;
        flex-wrap: wrap;
        gap: 1.2rem;
        margin-top: 1rem;
        color: #e5edff;
        font-size: .83rem;
    }
    .hero-bot {
        position: relative;
        z-index: 1;
        padding: .2rem 1.6rem;
        font-size: 4.8rem;
        filter: drop-shadow(0 8px 18px rgba(10, 14, 70, .4));
    }
    .hero-bubble {
        position: relative;
        z-index: 1;
        max-width: 180px;
        padding: .9rem 1rem;
        border: 1px solid rgba(111, 190, 255, .65);
        border-radius: 16px;
        color: white;
        background: rgba(11, 34, 104, .68);
        box-shadow: 0 0 18px rgba(56, 154, 255, .25);
        font-size: 1.05rem;
        font-weight: 650;
    }
    .panel {
        border: 1px solid var(--line);
        border-radius: 14px;
        background: linear-gradient(155deg, rgba(20, 36, 70, .98), rgba(15, 28, 56, .98));
        box-shadow: 0 8px 24px rgba(0, 0, 0, .12);
    }
    .chat-panel { overflow: hidden; }
    .panel-heading {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: .82rem 1rem;
        border-bottom: 1px solid #2a3d66;
        color: white;
        font-weight: 700;
    }
    .panel-title { display: flex; align-items: center; gap: .55rem; }
    .panel-title-icon { color: #55a9ff; font-size: 1.15rem; }
    .chat-thread {
        display: flex;
        flex-direction: column;
        gap: .8rem;
        min-height: 237px;
        max-height: 310px;
        padding: 1rem;
        overflow-y: auto;
        background: linear-gradient(145deg, #eaf1ff, #dce8ff);
    }
    .chat-row { display: flex; align-items: flex-start; gap: .55rem; }
    .chat-row.user { justify-content: flex-end; }
    .chat-face {
        display: grid;
        place-items: center;
        flex: 0 0 30px;
        width: 30px;
        height: 30px;
        border-radius: 50%;
        color: white;
        background: linear-gradient(145deg, #269fff, #344de4);
    }
    .bubble {
        max-width: 88%;
        padding: .75rem .9rem;
        border-radius: 13px;
        color: #132449;
        background: #d7e4ff;
        font-size: .86rem;
        line-height: 1.45;
    }
    .bubble.user {
        color: #102044;
        background: #78b5ff;
    }
    .bubble ol { margin: .45rem 0 .25rem; padding-left: 1.25rem; }
    .bubble-meta {
        display: flex;
        justify-content: space-between;
        gap: 1rem;
        margin-top: .5rem;
        padding-top: .4rem;
        border-top: 1px solid rgba(46, 79, 139, .18);
        color: #47628f;
        font-size: .72rem;
    }
    .chat-compose {
        padding: .7rem;
        border-top: 1px solid #d5e0f6;
        background: #f3f6ff;
    }
    .metric {
        min-height: 101px;
        padding: .85rem .75rem;
        border: 1px solid rgba(94, 139, 255, .2);
        border-radius: 13px;
        color: white;
        background: linear-gradient(145deg, #1555a5, #13396e);
    }
    .metric.green { background: linear-gradient(145deg, #087b70, #07584f); }
    .metric.amber { background: linear-gradient(145deg, #98610c, #63400d); }
    .metric-label { color: #dce9ff; font-size: .78rem; }
    .metric-value { margin: .25rem 0; font-size: 1.65rem; font-weight: 750; }
    .metric-trend { color: #74efbd; font-size: .74rem; }
    .chart-panel { margin-top: .8rem; padding: 1rem; }
    .chart-title {
        display: flex;
        justify-content: space-between;
        margin-bottom: .35rem;
        color: white;
        font-weight: 700;
    }
    .chart-legend { color: #c2cde5; font-size: .72rem; }
    .chart-legend span { margin-left: .7rem; }
    .bottom-panel { min-height: 170px; padding: .9rem 1rem; }
    .bottom-heading {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: .6rem;
        color: white;
        font-size: .92rem;
        font-weight: 700;
    }
    .item-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: .6rem;
        padding: .4rem 0;
        border-bottom: 1px solid rgba(74, 96, 142, .25);
        color: #dbe5fb;
        font-size: .77rem;
    }
    .item-row:last-child { border-bottom: 0; }
    .item-left { display: flex; align-items: center; gap: .55rem; }
    .item-icon { color: #4aaeff; }
    .tag {
        padding: .16rem .55rem;
        border-radius: 999px;
        color: #e7fff8;
        background: #079b79;
        font-size: .68rem;
        white-space: nowrap;
    }
    .tag.blue { background: #1768c4; }
    .st-key-quick_actions_panel {
        min-height: 170px;
        padding: .9rem 1rem;
        border: 1px solid var(--line);
        border-radius: 12px;
        background: var(--panel);
    }
    .st-key-quick_actions_panel [data-testid="stButton"] button {
        min-height: 3.1rem;
        white-space: normal;
    }
    .st-key-quick_action_ask_ai button { background: linear-gradient(110deg, #7752f5, #4d43e2); }
    .st-key-quick_action_create_ticket button { background: linear-gradient(110deg, #168fff, #1765dc); }
    .st-key-quick_action_browse_kb button { background: linear-gradient(110deg, #08b887, #078c70); }
    .st-key-quick_action_analytics button { background: linear-gradient(110deg, #ff9a24, #e87a13); }
    .st-key-dashboard_knowledge_panel, .st-key-ticket_chart_panel {
        padding: .9rem 1rem;
        border: 1px solid var(--line);
        border-radius: 12px;
        background: var(--panel);
    }
    .sidebar-ai {
        margin: .9rem .15rem 1.2rem;
        padding: .8rem;
        border: 1px solid #293c67;
        border-radius: 12px;
        background: linear-gradient(140deg, #1a2c54, #142344);
        color: #dbe6ff;
        font-size: .76rem;
    }
    .sidebar-user {
        display: flex;
        align-items: center;
        gap: .65rem;
        margin: 1rem .2rem .75rem;
        color: #e4ecff;
        font-size: .78rem;
    }
    .page-intro { margin: .4rem 0 1rem; color: var(--muted); }
    .notice {
        padding: .8rem 1rem;
        border: 1px solid #6659c9;
        border-radius: 10px;
        color: #e6e2ff;
        background: rgba(102, 84, 255, .12);
        font-size: .85rem;
    }
    @media (max-width: 900px) {
        .hero-bot, .hero-bubble { display: none; }
        .hero { padding: 1.25rem; }
        .block-container { padding: 1rem .8rem 1.5rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def render_login_page() -> None:
    st.title("Sign in to Enterprise AI Service Desk")
    st.caption("Use your organization account to access tickets and Thara.")
    with st.form("login_form", clear_on_submit=True):
        email = st.text_input("Email", key="login_email")
        password = st.text_input(
            "Password",
            type="password",
            key="login_password",
        )
        submitted = st.form_submit_button("Sign in", type="primary")
    if not submitted:
        return

    try:
        token = api_client.login(email.strip(), password)
    except ApiError as error:
        st.error(str(error))
        return
    st.session_state.access_token = token["access_token"]
    st.rerun()


access_token = st.session_state.get("access_token")
if access_token:
    try:
        st.session_state.current_user = api_client.current_user(access_token)
    except ApiError as error:
        if error.status_code == 401:
            st.session_state.pop("access_token", None)
            st.session_state.pop("current_user", None)
            st.warning("Your session expired. Sign in again to continue.")
            render_login_page()
        else:
            st.error(str(error))
        st.stop()
else:
    render_login_page()
    st.stop()


PAGES = [
    "Home",
    "AI Assistant",
    "My Tickets",
    "Create Ticket",
    "Knowledge Base",
    "Analytics",
    "Admin Panel",
]

if "active_page" not in st.session_state:
    st.session_state.active_page = "Home"
if st.session_state.get("chat_schema_version") != 2:
    st.session_state.chat_messages = []
    st.session_state.chat_error = None
    st.session_state.chat_schema_version = 2


def navigate_to(page: str) -> None:
    st.session_state.active_page = page


def navigate_to_knowledge_search() -> None:
    query = st.session_state.header_search_query.strip()
    if not query:
        st.session_state.header_search_error = "Enter a search term."
        return
    st.session_state.pop("header_search_error", None)
    st.session_state.knowledge_query = query
    st.session_state.knowledge_search_requested = True
    st.session_state.active_page = "Knowledge Base"


def render_live_analytics() -> None:
    try:
        analytics = api_client.analytics(st.session_state.access_token)
    except ApiError as error:
        if error.status_code == 401:
            st.session_state.pop("access_token", None)
            st.session_state.pop("current_user", None)
            st.rerun()
            return
        st.error(str(error))
        return
    render_metrics(analytics)
    render_chart(analytics["weekly"])


def render_dashboard() -> None:
    thara_state, thara_detail = thara_status()
    status_class = (
        "status-pill" if thara_state == "Online" else "status-pill status-warning"
    )
    main_col, stats_col = st.columns([1.62, 1], gap="medium")
    with main_col:
        st.markdown('<div class="panel chat-panel">', unsafe_allow_html=True)
        heading_col, clear_col = st.columns([4, 1])
        with heading_col:
            st.markdown(
                '<div class="panel-heading"><span class="panel-title">'
                '<span class="panel-title-icon">💬</span>Thara AI Assistant '
                f'<span class="{status_class}"><span class="status-dot"></span>'
                f"{html.escape(thara_state)}</span>"
                "</span></div>",
                unsafe_allow_html=True,
            )
        with clear_col:
            if st.button("🗑 Clear Chat", key="clear_chat", use_container_width=True):
                st.session_state.chat_messages = []
                st.session_state.chat_error = None
                st.rerun()
        if st.session_state.chat_error:
            st.error(st.session_state.chat_error)
        elif thara_state != "Online":
            st.info(thara_detail)
        render_chat_thread()
        with st.form("chat_form", clear_on_submit=True):
            input_col, send_col = st.columns([7, 1])
            with input_col:
                prompt = st.text_input(
                    "Ask anything",
                    placeholder="Ask anything about your IT issue...",
                    max_chars=8000,
                    label_visibility="collapsed",
                )
            with send_col:
                submitted = st.form_submit_button("➤", use_container_width=True)
        render_voice_input("dashboard")
        st.markdown("</div>", unsafe_allow_html=True)
        if submitted and prompt.strip():
            with st.spinner("Thara is thinking..."):
                send_to_thara(prompt.strip())
            st.rerun()

    with stats_col:
        render_live_analytics()

    knowledge_col, tickets_col, actions_col = st.columns([1.05, 1.05, 1], gap="small")
    with knowledge_col:
        with st.container(key="dashboard_knowledge_panel"):
            st.markdown(
                '<div class="bottom-heading">📚 Knowledge Base</div>',
                unsafe_allow_html=True,
            )
            st.caption("Search your organization’s support guides and policies.")
            st.button(
                "Browse Knowledge Base",
                key="dashboard_browse_knowledge",
                use_container_width=True,
                on_click=navigate_to,
                args=("Knowledge Base",),
            )
    with tickets_col:
        render_recent_tickets()
    with actions_col:
        with st.container(key="quick_actions_panel"):
            st.markdown(
                '<div class="bottom-heading">⚡ Quick Actions</div>',
                unsafe_allow_html=True,
            )
            action_columns = st.columns(2, gap="small")
            actions = (
                ("💬 Ask AI Assistant", "AI Assistant", "quick_action_ask_ai"),
                ("🎟 Create Ticket", "Create Ticket", "quick_action_create_ticket"),
                ("📖 Browse KB", "Knowledge Base", "quick_action_browse_kb"),
                ("📊 View Analytics", "Analytics", "quick_action_analytics"),
            )
            for index, (label, page, key) in enumerate(actions):
                with action_columns[index % 2]:
                    st.button(
                        label,
                        key=key,
                        use_container_width=True,
                        on_click=navigate_to,
                        args=(page,),
                    )


def render_other_page(page: str) -> None:
    descriptions = {
        "AI Assistant": "Ask a question and get grounded answers from your knowledge base.",
        "My Tickets": "Review requests and track their resolution status.",
        "Create Ticket": "Submit an IT request and track it with your other tickets.",
        "Knowledge Base": "Browse support articles and troubleshooting guides.",
        "Analytics": "Monitor service desk activity and resolution trends.",
        "Admin Panel": "Manage accounts, knowledge documents, and tickets.",
    }
    st.title(page)
    st.markdown(f'<p class="page-intro">{descriptions[page]}</p>', unsafe_allow_html=True)
    if page == "Create Ticket":
        st.info("Tickets are stored in the shared service-desk database.")

    if page == "AI Assistant":
        thara_state, thara_detail = thara_status()
        if st.session_state.chat_error:
            st.error(st.session_state.chat_error)
        elif thara_state != "Online":
            st.info(thara_detail)
        render_chat_thread()
        with st.form("assistant_page_chat", clear_on_submit=True):
            question = st.text_input(
                "Your question",
                placeholder="Describe your IT issue...",
                max_chars=8000,
            )
            send = st.form_submit_button("Send")
        render_voice_input("assistant")
        if send and question.strip():
            with st.spinner("Thara is thinking..."):
                send_to_thara(question.strip())
            st.rerun()
    elif page == "Create Ticket":
        render_create_ticket()
    elif page in {"My Tickets", "Knowledge Base"}:
        if page == "My Tickets":
            render_my_tickets()
        else:
            render_knowledge_articles()
    elif page == "Admin Panel":
        render_admin_panel()
    else:
        render_live_analytics()


with st.sidebar:
    st.markdown(
        '<div class="brand-mark">🧠</div>'
        '<div class="brand-name">Enterprise AI<br>Service Desk</div>'
        '<div class="brand-subtitle">Knowledge Copilot</div>',
        unsafe_allow_html=True,
    )
    current_user = st.session_state.current_user
    available_pages = (
        PAGES
        if current_user["role"] == "admin"
        else [page for page in PAGES if page != "Admin Panel"]
    )
    if st.session_state.active_page not in available_pages:
        st.session_state.active_page = "Home"
    st.radio(
        "Navigation",
        available_pages,
        key="active_page",
        label_visibility="collapsed",
        format_func=lambda page: {
            "Home": "⌂   Home",
            "AI Assistant": "☏   AI Assistant",
            "My Tickets": "▣   My Tickets",
            "Create Ticket": "✚   Create Ticket",
            "Knowledge Base": "▤   Knowledge Base",
            "Analytics": "▥   Analytics",
            "Admin Panel": "⚙   Admin Panel",
        }[page],
    )
    st.markdown(
        '<div class="sidebar-ai"><div style="font-size:.9rem;font-weight:700">⚡ Powered by<br>'
        "Thara AI</div><div style=\"margin-top:.45rem;color:#aab9d7\">Local · Private · Helpful</div></div>"
        '<div class="sidebar-user"><span class="avatar">JS</span>'
        f"<span><b>{html.escape(current_user['email'])}</b><br>"
        f"<span style=\"color:#9eafd0\">{html.escape(current_user['role'].title())}</span>"
        "</span></div>",
        unsafe_allow_html=True,
    )
    if st.button("Sign out", key="sign_out", use_container_width=True):
        st.session_state.pop("access_token", None)
        st.session_state.pop("current_user", None)
        st.rerun()


header_search, header_status = st.columns([5, 2])
with header_search:
    with st.form("header_knowledge_search", clear_on_submit=True):
        search_col, button_col = st.columns([8, 1])
        with search_col:
            st.text_input(
                "Search",
                key="header_search_query",
                placeholder="⌕  Search knowledge base...",
                label_visibility="collapsed",
            )
        with button_col:
            st.form_submit_button("⌕", on_click=navigate_to_knowledge_search)
    if st.session_state.get("header_search_error"):
        st.error(st.session_state.header_search_error)
with header_status:
    model_state, _ = thara_status()
    state_text = "Thara Online" if model_state == "Online" else f"Thara {model_state}"
    header_status_class = (
        "status-pill" if model_state == "Online" else "status-pill status-warning"
    )
    indicator = (
        '<span class="status-dot"></span>'
    )
    st.markdown(
        f'<div class="topbar"><span class="{header_status_class}">{indicator}'
        f"{html.escape(state_text)}</span><span>♧</span>"
        '<span class="avatar">JS</span></div>',
        unsafe_allow_html=True,
    )


if st.session_state.active_page == "Home":
    st.markdown(
        '<section class="hero"><div class="hero-copy"><h1>Welcome to '
        '<span>AI Service Desk!</span></h1><p>Your intelligent assistant for instant support, '
        "answers and automation.</p><div class=\"hero-features\">"
        "<span>⚡ Get help instantly</span><span>📘 Search knowledge</span>"
        "<span>🎟 Create ticket</span><span>✅ Track resolution</span>"
        '</div></div><div class="hero-bot">🤖</div>'
        '<div class="hero-bubble">How can I help<br>you today?</div></section>',
        unsafe_allow_html=True,
    )
    render_dashboard()
else:
    render_other_page(st.session_state.active_page)
