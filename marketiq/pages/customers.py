from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from marketiq.components.charts import histogram_chart
from marketiq.components.formatting import format_currency, format_number, format_percent
from marketiq.components.kpi_cards import render_kpis
from marketiq.components.navigation import render_dashboard_shell, render_empty_filtered_state
from marketiq.pages.common import section_heading
from marketiq.services.calculations import apply_non_date_filters, with_line_metrics


def _customer_new_trend(customer_summary: pd.DataFrame) -> pd.DataFrame:
    if customer_summary.empty:
        return pd.DataFrame()
    dated = customer_summary.dropna(subset=["First observed date"]).copy()
    if dated.empty:
        return pd.DataFrame()
    dated["Month"] = pd.to_datetime(dated["First observed date"]).dt.to_period("M").dt.to_timestamp()
    return dated.groupby("Month", as_index=False).agg(**{"First-observed customers": ("Customer ID", "nunique")})


def render() -> None:
    filtered, filters = render_dashboard_shell(
        "Customer analytics",
        "Review anonymized customer value and repeat purchasing when Customer IDs are available.",
        "customers",
    )
    if filtered.empty:
        render_empty_filtered_state()
        return
    if "Customer ID" not in filtered or filtered["Customer ID"].dropna().empty:
        st.markdown('<div class="miq-panel" style="padding:1.5rem"><div class="page-eyebrow">Optional field unavailable</div><h3 style="margin:.3rem 0;color:#14243A">Customer analysis needs a usable Customer ID</h3><p style="margin:.2rem 0;color:#64748B">The active dataset does not contain a usable Customer ID column. MarketIQ will not infer or fabricate customer counts. Add an anonymized Customer ID field to enable aggregated customer analysis.</p></div>', unsafe_allow_html=True)
        return

    data = with_line_metrics(filtered)
    data = data.dropna(subset=["Customer ID"]).copy()
    data["Customer ID"] = data["Customer ID"].astype(str).str.strip()
    data = data.loc[data["Customer ID"].ne("")]
    if data.empty:
        st.info("No usable customer IDs remain in this filter scope.")
        return

    # First-purchase history uses the same category/location/payment filters, but
    # spans the full active dataset before applying the selected date window.
    history = with_line_metrics(apply_non_date_filters(st.session_state["active_df"], filters))
    history = history.dropna(subset=["Customer ID", "Order Date"]).copy()
    history["Customer ID"] = history["Customer ID"].astype(str).str.strip()
    history = history.loc[history["Customer ID"].ne("")]
    first_dates = history.groupby("Customer ID")["Order Date"].min() if not history.empty else pd.Series(dtype="datetime64[ns]")

    summary = data.groupby("Customer ID", as_index=False).agg(
        Spend=("Line Net Revenue", "sum"),
        Orders=("Order ID", "nunique"),
    )
    summary["First observed date"] = summary["Customer ID"].map(first_dates)
    date_range = filters.get("date_range")
    if date_range and len(date_range) == 2:
        start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)
        first_dates_parsed = pd.to_datetime(first_dates, errors="coerce")
        new_customers = int(((first_dates_parsed >= start) & (first_dates_parsed < end)).sum())
    else:
        new_customers = int(first_dates.nunique())

    customers = int(summary["Customer ID"].nunique())
    average_spend = float(summary["Spend"].mean()) if customers else None
    repeat_count = int(summary["Orders"].gt(1).sum())
    repeat_rate = repeat_count / customers * 100 if customers else None
    frequency = float(summary["Orders"].mean()) if customers else None

    render_kpis([
        {"label": "Unique customers", "value": format_number(customers), "helper": "Distinct, non-blank Customer IDs"},
        {"label": "New / first observed", "value": format_number(new_customers), "helper": "First qualifying purchase in selected dates"},
        {"label": "Repeat customers", "value": format_number(repeat_count), "helper": "More than one distinct order in this scope"},
        {"label": "Average spend / customer", "value": format_currency(average_spend), "helper": "Mean aggregate net spend"},
        {"label": "Repeat customer rate", "value": format_percent(repeat_rate), "helper": "Repeat customers ÷ unique customers"},
        {"label": "Purchase frequency", "value": format_number(frequency, 2) + " orders", "helper": "Mean distinct orders per customer"},
    ], columns=3)
    st.caption("First observed means the earliest purchase found in the active dataset under the selected category/location/payment filters. If history before the uploaded dataset is missing, it is not a lifetime new-customer count. Repeat status is evaluated within the selected date scope. Individual IDs are never displayed.")

    col1, col2 = st.columns(2, gap="medium")
    with col1:
        section_heading("Customer spending distribution", "One aggregated spend total per customer; no customer-level table is exposed")
        spend_data = summary.rename(columns={"Spend": "Customer Spend"})
        st.plotly_chart(histogram_chart(spend_data, "Customer Spend", title="Net spend per customer", currency=True, height=360), width="stretch")
    with col2:
        section_heading("First-observed customer trend", "First qualifying purchase month within the full active history")
        trend_source = first_dates.rename("First observed date").reset_index()
        trend = _customer_new_trend(trend_source)
        if date_range and len(date_range) == 2 and not trend.empty:
            start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)
            trend["Month"] = pd.to_datetime(trend["Month"])
            trend = trend.loc[(trend["Month"] < end) & (trend["Month"] + pd.offsets.MonthEnd(0) >= start)]
        if not trend.empty:
            fig = px.bar(trend, x="Month", y="First-observed customers", color_discrete_sequence=["#0F766E"], text_auto=True)
            fig.update_traces(marker_line_width=0, textposition="outside", cliponaxis=False)
            fig.update_layout(template="plotly_white", title="First-observed customers by month", height=360, margin=dict(l=15, r=15, t=45, b=20), font=dict(family="DM Sans, sans-serif", color="#475569"), showlegend=False, paper_bgcolor="rgba(255,255,255,0)", plot_bgcolor="#fff")
            fig.update_xaxes(title="Month", tickformat="%b %Y")
            fig.update_yaxes(title="First-observed customers", gridcolor="#EEF2F7")
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("No first-purchase observations fall within the selected dates.")

    if len(summary) >= 2:
        spend = summary["Spend"].dropna()
        stats = {
            "Median spend": format_currency(spend.median()),
            "25th percentile": format_currency(spend.quantile(.25)),
            "75th percentile": format_currency(spend.quantile(.75)),
        }
        section_heading("Spend distribution summary", "Quartiles are computed over aggregated customer spend")
        cols = st.columns(3)
        for col, (label, value) in zip(cols, stats.items()):
            with col:
                st.metric(label, value)
