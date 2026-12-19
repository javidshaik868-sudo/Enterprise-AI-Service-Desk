from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st


def render_metrics(summary: dict[str, Any]) -> None:
    metric_cols = st.columns(3, gap="small")
    for col, icon, label, key, style in [
        (metric_cols[0], "🎟️", "Total Tickets", "total", ""),
        (metric_cols[1], "✓", "Resolved", "resolved", "green"),
        (metric_cols[2], "◷", "Pending", "pending", "amber"),
    ]:
        with col:
            st.markdown(
                f'<div class="metric {style}"><div class="metric-label">'
                f"{icon} {label}</div>"
                f'<div class="metric-value">{summary[key]:,}</div></div>',
                unsafe_allow_html=True,
            )


def render_chart(weekly: list[dict[str, Any]]) -> None:
    frame = pd.DataFrame(weekly).set_index("week").rename(
        columns={"created": "Created", "resolved": "Resolved"}
    )
    with st.container(key="ticket_chart_panel"):
        st.markdown(
            '<div class="chart-title"><span>📊 Weekly Ticket Activity</span>'
            '<span class="chart-legend">Created · Resolved</span></div>',
            unsafe_allow_html=True,
        )
        st.line_chart(frame, height=210)
