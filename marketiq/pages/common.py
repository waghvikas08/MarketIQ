from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from marketiq.components.formatting import format_currency, format_number, format_percent


def section_heading(title: str, description: str = "") -> None:
    st.markdown(
        f'<div class="section-heading"><div><h2>{escape(title)}</h2><p>{escape(description)}</p></div></div>',
        unsafe_allow_html=True,
    )


def render_insights(insights: list[str]) -> None:
    for insight in insights:
        st.markdown(
            f'<div class="insight-card"><div class="insight-icon">↗</div><div class="insight-text">{escape(str(insight))}</div></div>',
            unsafe_allow_html=True,
        )


def delta_for_metric(comparison: dict, key: str, *, percent: bool = True, currency: bool = False) -> tuple[str | None, str]:
    if not comparison.get("available"):
        return None, "kpi-neutral"
    current = comparison.get("current", {}).get(key)
    previous = comparison.get("previous", {}).get(key)
    if current is None or previous is None:
        return None, "kpi-neutral"
    change = current - previous
    if currency:
        abs_label = format_currency(abs(change))
    else:
        abs_label = format_number(abs(change), 0 if key == "unique_orders" else 1)
    growth = comparison.get("growth_percent") if key in {"net_revenue", "gross_sales"} else None
    if growth is not None:
        marker = "↑" if growth > 0 else "↓" if growth < 0 else "→"
        return f"{marker} {abs(growth):.1f}% vs previous period", "kpi-positive" if growth >= 0 else "kpi-negative"
    if previous == 0:
        return "Previous period baseline was zero", "kpi-neutral"
    marker = "↑" if change > 0 else "↓" if change < 0 else "→"
    return f"{marker} {abs_label} vs previous period", "kpi-positive" if change >= 0 else "kpi-negative"


def dataframe_currency_table(frame: pd.DataFrame, columns: dict[str, str]) -> pd.DataFrame:
    """Create a display-only copy with consistently formatted measures."""
    result = frame.copy()
    for column, kind in columns.items():
        if column not in result:
            continue
        if kind == "currency":
            result[column] = result[column].map(format_currency)
        elif kind == "number":
            result[column] = result[column].map(lambda value: format_number(value, 1))
        elif kind == "percent":
            result[column] = result[column].map(format_percent)
    return result
