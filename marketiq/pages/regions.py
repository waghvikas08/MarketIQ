from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from marketiq.components.charts import regional_category_chart, revenue_bar_chart
from marketiq.components.formatting import format_currency, format_number
from marketiq.components.kpi_cards import render_kpis
from marketiq.components.navigation import render_dashboard_shell, render_empty_filtered_state
from marketiq.components.tables import render_table
from marketiq.pages.common import dataframe_currency_table, section_heading
from marketiq.services.calculations import location_series, regional_summary


def render() -> None:
    filtered, _ = render_dashboard_shell(
        "Regional analytics",
        "Compare revenue and distinct orders by the location information supplied in your dataset.",
        "regions",
    )
    if filtered.empty:
        render_empty_filtered_state()
        return
    if not ("City" in filtered or "Region" in filtered):
        st.markdown('<div class="miq-panel" style="padding:1.5rem"><div class="page-eyebrow">Optional field unavailable</div><h3 style="margin:.3rem 0;color:#14243A">No regional field was provided</h3><p style="margin:.2rem 0;color:#64748B">Add a City or Region column to enable regional comparisons. MarketIQ does not infer locations from customer or order identifiers.</p></div>', unsafe_allow_html=True)
        return
    data = filtered.copy()
    data["Location"] = location_series(data)
    locations = regional_summary(data)
    locations = locations.loc[locations["Location"].ne("Not provided")].copy()
    if locations.empty:
        st.info("No usable City or Region values are present in the selected scope.")
        return
    top = locations.sort_values("Net_Revenue", ascending=False).iloc[0]
    bottom = locations.sort_values("Net_Revenue", ascending=True).iloc[0]
    render_kpis([
        {"label": "Locations in scope", "value": format_number(len(locations)), "helper": "Distinct supplied city/region labels"},
        {"label": "Highest-performing region", "value": str(top["Location"]), "helper": format_currency(top["Net_Revenue"]) + " net revenue"},
        {"label": "Lowest-performing region", "value": str(bottom["Location"]), "helper": format_currency(bottom["Net_Revenue"]) + " net revenue"},
        {"label": "Location-order pairs", "value": format_number(locations["Unique_Orders"].sum()), "helper": "Sum of distinct orders per location"},
        {"label": "Revenue leader share", "value": f"{top['Contribution (%)']:.1f}%", "helper": "Share of net revenue across provided locations"},
        {"label": "City / region mapping", "value": "Provided fields", "helper": "Combined as city · region when both exist"},
    ], columns=3)

    col1, col2 = st.columns([1.1, .9], gap="medium")
    with col1:
        section_heading("Net revenue by city / region", "Sorted in descending order; values follow the active filters")
        st.plotly_chart(revenue_bar_chart(locations, label_column="Location", value_column="Net_Revenue", title="Regional net revenue", horizontal=True, height=390), width="stretch")
    with col2:
        section_heading("Unique orders by location", "Distinct Order IDs in each location")
        orders = locations.sort_values("Unique_Orders", ascending=False)
        fig = px.bar(orders, x="Location", y="Unique_Orders", color_discrete_sequence=["#0F766E"], text_auto=True)
        fig.update_traces(marker_line_width=0, textposition="outside", cliponaxis=False)
        fig.update_layout(template="plotly_white", title="Order count by city / region", height=390, margin=dict(l=15, r=15, t=45, b=20), font=dict(family="DM Sans, sans-serif", color="#475569"), showlegend=False, paper_bgcolor="rgba(255,255,255,0)", plot_bgcolor="#fff")
        fig.update_xaxes(title="Location", tickangle=-25)
        fig.update_yaxes(title="Unique orders", gridcolor="#EEF2F7")
        st.plotly_chart(fig, width="stretch")

    if "Category" in data and data["Category"].notna().any():
        by_location_category = data.groupby(["Location", data["Category"].fillna("Not provided")], as_index=False).agg(**{"Net Revenue": ("Line Net Revenue", "sum")})
        by_location_category = by_location_category.rename(columns={"Category": "Category"})
        section_heading("Regional category comparison", "A grouped view of categories with supplied city/region labels")
        st.plotly_chart(regional_category_chart(by_location_category), width="stretch")
    else:
        st.info("Regional category comparison is unavailable because Category values were not supplied.")

    display = locations.rename(columns={"Location": "City / region", "Unique_Orders": "Unique orders", "Units_Sold": "Units sold", "Net_Revenue": "Net revenue", "Gross_Sales": "Gross sales", "Discount_Amount": "Discount amount", "Contribution (%)": "Revenue contribution"})
    display = dataframe_currency_table(display, {"Net revenue": "currency", "Gross sales": "currency", "Discount amount": "currency", "Units sold": "number", "Revenue contribution": "percent"})
    section_heading("Regional performance table", "Aggregated totals only")
    render_table(display, height=340)
    st.caption("No map is shown: a labelled bar view is more reliable for the city/region values currently supplied.")
