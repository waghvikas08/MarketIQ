from __future__ import annotations

from html import escape
from typing import Any

import streamlit as st


def render_kpis(items: list[dict[str, Any]], columns: int = 3) -> None:
    """Render aligned, responsive KPI cards from already-computed metrics."""
    if not items:
        return
    for start in range(0, len(items), columns):
        group = items[start : start + columns]
        cols = st.columns(columns)
        for col, item in zip(cols, group):
            delta = item.get("delta")
            delta_html = ""
            if delta:
                delta_class = item.get("delta_class", "kpi-neutral")
                delta_html = f'<div class="kpi-delta {escape(delta_class)}">{escape(str(delta))}</div>'
            helper = item.get("helper", "")
            card = f"""
            <div class="miq-kpi-card">
              <div class="kpi-label">{escape(str(item.get('label', 'Metric')))}</div>
              <div class="kpi-value">{escape(str(item.get('value', 'N/A')))}</div>
              {delta_html}
              <div class="kpi-helper">{escape(str(helper))}</div>
            </div>
            """
            with col:
                st.markdown(card, unsafe_allow_html=True)
