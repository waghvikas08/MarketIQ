from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from marketiq.components.charts import order_volume_chart, rate_chart, revenue_line_chart
from marketiq.components.formatting import format_currency, format_number, format_percent
from marketiq.components.kpi_cards import render_kpis
from marketiq.components.navigation import render_dashboard_shell, render_empty_filtered_state
from marketiq.components.tables import render_table
from marketiq.pages.common import delta_for_metric, section_heading
from marketiq.services.calculations import calculate_kpis, period_comparison, quarterly_summary, time_series


def _quarter_chart(quarterly: pd.DataFrame):
    fig = px.bar(quarterly, x="Quarter", y="Net Revenue", color_discrete_sequence=["#2563EB"], text_auto=".2s")
    fig.update_traces(marker_line_width=0, textposition="outside", cliponaxis=False, hovertemplate="%{x}<br>Net revenue: ₹%{y:,.0f}<extra></extra>")
    fig.update_layout(template="plotly_white", title="Quarterly net revenue", height=325, margin=dict(l=15, r=15, t=45, b=20), font=dict(family="DM Sans, sans-serif", color="#475569"), showlegend=False, paper_bgcolor="rgba(255,255,255,0)", plot_bgcolor="#fff")
    fig.update_yaxes(title="Net revenue (INR)", tickprefix="₹", tickformat="~s", gridcolor="#EEF2F7")
    fig.update_xaxes(title="Quarter")
    return fig


def render() -> None:
    filtered, filters = render_dashboard_shell(
        "Sales analytics",
        "Understand revenue, discount, order volume and period-to-period momentum.",
        "sales",
    )
    if filtered.empty:
        render_empty_filtered_state()
        return
    report = st.session_state.get("processing_report", {})
    metrics = calculate_kpis(filtered, discount_available=report.get("discount_available"))
    comparison = period_comparison(st.session_state["active_df"], filters)
    revenue_delta, revenue_class = delta_for_metric(comparison, "net_revenue", currency=True)
    orders_delta, orders_class = delta_for_metric(comparison, "unique_orders")
    aov_delta, aov_class = delta_for_metric(comparison, "average_order_value", currency=True)
    render_kpis([
        {"label": "Gross sales", "value": format_currency(metrics["gross_sales"]), "helper": "Σ quantity × unit price"},
        {"label": "Net sales", "value": format_currency(metrics["net_sales"]), "helper": "Gross sales − discounts", "delta": revenue_delta, "delta_class": revenue_class},
        {"label": "Discount amount", "value": format_currency(metrics["discount_amount"]) if metrics["discount_available"] else "Not provided", "helper": "Explicitly derived from the supplied discount field"},
        {"label": "Unique orders", "value": format_number(metrics["unique_orders"]), "helper": "Distinct Order IDs", "delta": orders_delta, "delta_class": orders_class},
        {"label": "Average order value", "value": format_currency(metrics["average_order_value"]), "helper": "Net revenue ÷ unique orders", "delta": aov_delta, "delta_class": aov_class},
    ], columns=3)

    if comparison.get("available"):
        current, previous = comparison["current"], comparison["previous"]
        with st.container(border=True):
            section_heading("Current vs previous period", "Equal-length windows, using the same non-date filters")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Current net revenue", format_currency(current["net_revenue"]))
            c2.metric("Previous net revenue", format_currency(previous["net_revenue"]))
            c3.metric("Absolute change", format_currency(comparison["difference"]))
            c4.metric("Percentage change", format_percent(comparison["growth_percent"]) if comparison["growth_percent"] is not None else "N/A", help="Not calculated when the previous-period baseline is zero.")
            st.caption(f"Current: {comparison['current_start']:%d %b %Y} – {comparison['current_end']:%d %b %Y}  ·  Previous: {comparison['previous_start']:%d %b %Y} – {comparison['previous_end']:%d %b %Y}")
    else:
        st.info(comparison.get("reason", "A comparable previous period is not available."))

    daily = time_series(filtered, "D")
    monthly = time_series(filtered, "MS")
    daily_col, monthly_col = st.columns(2, gap="medium")
    with daily_col:
        section_heading("Daily revenue", "Each point is the net revenue for that date; empty days are zero within the observed span")
        if len(daily):
            st.plotly_chart(revenue_line_chart(daily, title="Daily net revenue", height=350), width="stretch")
        else:
            st.info("Daily revenue needs valid order dates.")
    with monthly_col:
        section_heading("Monthly trend & order volume", "Monthly revenue and distinct order IDs")
        if len(monthly):
            st.plotly_chart(revenue_line_chart(monthly, title="Monthly net revenue", height=350), width="stretch")
        else:
            st.info("Monthly revenue is unavailable for this scope.")

    order_col, quarter_col = st.columns(2, gap="medium")
    with order_col:
        section_heading("Order-volume analysis", "Count distinct orders in each month, not line items")
        if len(monthly):
            st.plotly_chart(order_volume_chart(monthly, title="Unique orders by month", height=320), width="stretch")
    with quarter_col:
        section_heading("Quarterly comparison", "Available when the selected data spans multiple quarters")
        quarter = quarterly_summary(filtered)
        if len(quarter) >= 2:
            st.plotly_chart(_quarter_chart(quarter), width="stretch")
        else:
            st.info("Select a date range spanning at least two quarters to compare quarterly revenue.")

    section_heading("Revenue growth by month", "Absolute change from the previous monthly bucket; rate is INR per month")
    if len(monthly) > 1:
        monthly = monthly.copy()
        monthly["Change in revenue"] = monthly["Net Revenue"].diff()
        monthly["Growth (%)"] = monthly["Net Revenue"].pct_change().replace([float("inf"), -float("inf")], float("nan")) * 100
        display = monthly[["Order Date", "Net Revenue", "Orders", "Change in revenue", "Growth (%)"]].copy()
        display["Order Date"] = pd.to_datetime(display["Order Date"]).dt.strftime("%b %Y")
        display["Net Revenue"] = display["Net Revenue"].map(format_currency)
        display["Orders"] = display["Orders"].map(format_number)
        display["Change in revenue"] = display["Change in revenue"].map(format_currency)
        display["Growth (%)"] = display["Growth (%)"].map(lambda value: format_percent(value) if pd.notna(value) else "N/A (zero baseline)")
        render_table(display, height=320)
        st.caption("Percentage growth is shown only when the previous month has a non-zero revenue baseline. Monthly trend lines summarize historical records; they are not guaranteed forecasts.")
    else:
        st.info("At least two monthly buckets are needed for a growth calculation.")
