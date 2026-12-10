from __future__ import annotations

import pandas as pd
import streamlit as st

from marketiq.components.charts import donut_chart, product_bar_chart, revenue_bar_chart, revenue_line_chart
from marketiq.components.formatting import format_currency, format_number
from marketiq.components.kpi_cards import render_kpis
from marketiq.components.navigation import render_dashboard_shell, render_empty_filtered_state
from marketiq.components.tables import render_table
from marketiq.pages.common import delta_for_metric, dataframe_currency_table, render_insights, section_heading
from marketiq.services.calculations import (
    calculate_kpis,
    category_summary,
    period_comparison,
    product_summary,
    recent_lines,
    time_series,
    with_line_metrics,
)
from marketiq.services.insights import build_insights


def render() -> None:
    filtered, filters = render_dashboard_shell(
        "Overview dashboard",
        "A focused view of revenue, orders, products and business signals in the selected scope.",
        "overview",
    )
    if filtered.empty:
        render_empty_filtered_state()
        return
    full = st.session_state["active_df"]
    report = st.session_state.get("processing_report", {})
    metrics = calculate_kpis(filtered, discount_available=report.get("discount_available"))
    comparison = period_comparison(full, filters)

    revenue_delta, revenue_class = delta_for_metric(comparison, "net_revenue", currency=True)
    orders_delta, orders_class = delta_for_metric(comparison, "unique_orders")
    aov_delta, aov_class = delta_for_metric(comparison, "average_order_value", currency=True)
    cards = [
        {"label": "Net revenue", "value": format_currency(metrics["net_revenue"]), "helper": "Net sales after discounts; refunds if supplied", "delta": revenue_delta, "delta_class": revenue_class},
        {"label": "Unique orders", "value": format_number(metrics["unique_orders"]), "helper": "Distinct Order ID values", "delta": orders_delta, "delta_class": orders_class},
        {"label": "Units sold", "value": format_number(metrics["units_sold"], 0), "helper": "Sum of valid quantities"},
        {"label": "Average order value", "value": format_currency(metrics["average_order_value"]), "helper": "Net revenue ÷ unique orders", "delta": aov_delta, "delta_class": aov_class},
        {"label": "Average selling price", "value": format_currency(metrics["average_selling_price"]), "helper": "Net revenue ÷ units sold"},
        {"label": "Total discounts", "value": format_currency(metrics["discount_amount"]) if metrics["discount_available"] else "Not provided", "helper": "Line discounts in the active scope"},
    ]
    render_kpis(cards, columns=3)
    if not metrics["discount_available"]:
        st.caption("No usable discount field is present. Discount amount is unavailable; net sales equal gross sales before any supplied refunds.")

    monthly = time_series(filtered, "MS")
    categories = category_summary(filtered)
    products = product_summary(filtered)
    col1, col2 = st.columns([1.45, 1], gap="medium")
    with col1:
        section_heading("Revenue trend", "Monthly net revenue from the selected dates and filters")
        if not monthly.empty:
            st.plotly_chart(revenue_line_chart(monthly, title="Monthly net revenue", height=365), width="stretch")
        else:
            st.info("No dated sales observations are available for this chart.")
    with col2:
        section_heading("Category contribution", "Share of net revenue in the selected scope")
        if not categories.empty:
            st.plotly_chart(donut_chart(categories, title="Revenue mix by category", height=365), width="stretch")
        elif "Category" not in filtered:
            st.info("Category analysis is unavailable because the dataset does not include a Category field.")
        else:
            st.info("No category revenue is available in this scope.")

    col3, col4 = st.columns([1, 1], gap="medium")
    with col3:
        section_heading("Revenue by category", "Sorted by net revenue; the share denominator follows the active filters")
        if not categories.empty:
            st.plotly_chart(revenue_bar_chart(categories, title="Net revenue by category", height=350), width="stretch")
        else:
            st.info("Category comparison requires a Category field with values.")
    with col4:
        section_heading("Top products", "Top 10 by net revenue")
        if not products.empty:
            st.plotly_chart(product_bar_chart(products, value_column="Net_Revenue", title="Top products by net revenue", limit=10, height=350), width="stretch")
        else:
            st.info("Product ranking requires Product Name values.")

    insight_col, recent_col = st.columns([.9, 1.1], gap="medium")
    with insight_col:
        section_heading("Business insights", "Generated from the active dataset — not hard-coded")
        render_insights(build_insights(filtered, filters, full_frame=full))
        if not comparison.get("available"):
            st.caption(comparison.get("reason", "Period comparison is not available for this selection."))
    with recent_col:
        section_heading("Recent order lines", "Latest records in the selected scope; customer identifiers are not shown")
        recent = recent_lines(filtered, limit=10)
        if not recent.empty:
            recent["Order Date"] = pd.to_datetime(recent["Order Date"]).dt.strftime("%d %b %Y")
            recent = recent.rename(columns={"Line Net Revenue": "Net Revenue", "Quantity": "Units"})
            display = dataframe_currency_table(recent, {"Net Revenue": "currency", "Units": "number"})
            render_table(display, height=365)
        else:
            st.info("No recent order lines are available.")

    with st.expander("Metric definitions", expanded=False):
        st.markdown(
            "- **Gross sales:** Σ (quantity × unit price).\n"
            "- **Discount amount:** Σ (quantity × unit price × discount rate), or the supplied direct discount amount when present.\n"
            "- **Net sales:** gross sales − discount amount.\n"
            "- **Net revenue:** net sales − refunds when a Refund Amount field is supplied.\n"
            "- **Orders:** distinct Order ID values; multiple product rows may belong to one order.\n"
            "- **AOV / average selling price:** net revenue ÷ unique orders / units sold.",
        )
