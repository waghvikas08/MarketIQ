from __future__ import annotations

import pandas as pd
import streamlit as st

from marketiq.components.charts import donut_chart, product_bar_chart, revenue_bar_chart, scatter_chart
from marketiq.components.formatting import format_currency, format_number, format_percent
from marketiq.components.kpi_cards import render_kpis
from marketiq.components.navigation import render_dashboard_shell, render_empty_filtered_state
from marketiq.components.tables import render_table
from marketiq.pages.common import dataframe_currency_table, section_heading
from marketiq.services.calculations import category_summary, has_discount_data, product_summary, with_line_metrics


def render() -> None:
    filtered, _ = render_dashboard_shell(
        "Product analytics",
        "Compare category and product performance by net revenue, units and discount contribution.",
        "products",
    )
    if filtered.empty:
        render_empty_filtered_state()
        return
    products = product_summary(filtered)
    categories = category_summary(filtered)
    if products.empty:
        st.info("Product analysis needs Product Name values in the active dataset.")
        return
    total_revenue = float(products["Net_Revenue"].sum())
    top_revenue = products.iloc[0]
    top_units = products.sort_values("Units_Sold", ascending=False).iloc[0]
    avg_discount = None
    if has_discount_data(filtered):
        gross = float(filtered["Line Gross Sales"].sum()) if "Line Gross Sales" in filtered else 0.0
        discount = float(filtered["Line Discount Amount"].sum()) if "Line Discount Amount" in filtered else 0.0
        avg_discount = discount / gross * 100 if gross else None

    render_kpis([
        {"label": "Products in scope", "value": format_number(products["Product Name"].nunique()), "helper": "Distinct product names"},
        {"label": "Top product by revenue", "value": str(top_revenue["Product Name"]), "helper": format_currency(top_revenue["Net_Revenue"]) + " net revenue"},
        {"label": "Top product by units", "value": str(top_units["Product Name"]), "helper": format_number(top_units["Units_Sold"], 0) + " units"},
        {"label": "Category count", "value": format_number(categories["Category"].nunique()) if not categories.empty else "Not provided", "helper": "Distinct category labels"},
        {"label": "Average realized selling price", "value": format_currency(products["Net_Revenue"].sum() / products["Units_Sold"].sum()) if products["Units_Sold"].sum() else "N/A", "helper": "Net revenue ÷ units in scope"},
        {"label": "Discount / gross sales", "value": format_percent(avg_discount) if avg_discount is not None else "Not provided", "helper": "Weighted aggregate discount share"},
    ], columns=3)

    col1, col2 = st.columns(2, gap="medium")
    with col1:
        section_heading("Top 10 products by net revenue", "Ranked using discounted net revenue in the active scope")
        st.plotly_chart(product_bar_chart(products, value_column="Net_Revenue", title="Net revenue leaders", limit=10, height=390), width="stretch")
    with col2:
        section_heading("Top 10 products by quantity", "A separate ranking from the revenue leaderboard")
        st.plotly_chart(product_bar_chart(products, value_column="Units_Sold", title="Unit-volume leaders", limit=10, height=390), width="stretch")

    cat_col1, cat_col2 = st.columns([1, 1], gap="medium")
    with cat_col1:
        section_heading("Category-wise revenue", "Sorted category comparison")
        if not categories.empty:
            st.plotly_chart(revenue_bar_chart(categories, title="Net revenue by category", height=350), width="stretch")
        else:
            st.info("Category breakdown is unavailable because the dataset has no Category field.")
    with cat_col2:
        section_heading("Category-wise units", "Units sold by category")
        if not categories.empty:
            st.plotly_chart(product_bar_chart(
                categories.rename(columns={"Category": "Product Name", "Units_Sold": "Units_Sold"}),
                value_column="Units_Sold", title="Units by category", limit=20, height=350,
            ), width="stretch")
        else:
            st.info("Category quantity analysis needs a Category field.")

    if has_discount_data(filtered):
        line_data = with_line_metrics(filtered)
        if "Discount Rate" in line_data and line_data["Discount Rate"].notna().sum() >= 3:
            section_heading("Discount and product quantity", "Exploratory scatter; correlation is not evidence of causation")
            st.plotly_chart(scatter_chart(line_data, "Discount Rate", "Quantity", title="Discount rate vs quantity per line", height=370), width="stretch")
        else:
            st.caption("A discount amount is present, but there are not enough valid discount-rate observations for a rate-versus-quantity scatter.")
    else:
        st.info("Discount analysis is unavailable because no usable Discount Rate or Discount Amount field was supplied.")

    if len(products) >= 6:
        bottom = products.nsmallest(min(5, len(products)), "Net_Revenue").copy()
        bottom["Contribution (%)"] = bottom["Contribution (%)"].map(format_percent)
        bottom["Net_Revenue"] = bottom["Net_Revenue"].map(format_currency)
        bottom["Units_Sold"] = bottom["Units_Sold"].map(lambda value: format_number(value, 1))
        section_heading("Lowest-performing products", "Bottom five by net revenue; shown only with at least six products in scope")
        render_table(bottom[["Product Name", "Category", "Units_Sold", "Net_Revenue", "Contribution (%)"]].rename(columns={"Units_Sold": "Units sold", "Net_Revenue": "Net revenue"}), height=290)
    else:
        st.caption("Lowest-performing ranking is hidden until at least six distinct products are in scope.")

    display = products[["Product Name", "Category", "Units_Sold", "Net_Revenue", "Contribution (%)", "Average Selling Price", "Discount_Amount"]].copy()
    display = display.rename(columns={"Units_Sold": "Units sold", "Net_Revenue": "Net revenue", "Contribution (%)": "Revenue contribution", "Average Selling Price": "Average selling price", "Discount_Amount": "Discount amount"})
    display = dataframe_currency_table(display, {"Units sold": "number", "Net revenue": "currency", "Revenue contribution": "percent", "Average selling price": "currency", "Discount amount": "currency"})
    section_heading("Product contribution table", "Includes contribution to net revenue and average realized selling price")
    render_table(display, height=390)
