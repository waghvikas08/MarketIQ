from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from marketiq.components.charts import cumulative_chart, correlation_heatmap, rate_chart, regression_chart, scatter_chart
from marketiq.components.formatting import format_currency, format_number
from marketiq.components.navigation import render_dashboard_shell, render_empty_filtered_state
from marketiq.components.tables import render_table
from marketiq.pages.common import section_heading
from marketiq.services.calculations import with_line_metrics
from marketiq.services.math_analysis import (
    cumulative_revenue,
    descriptive_statistics,
    monthly_regression,
    numeric_analysis_columns,
    pearson_correlation,
    product_month_matrix,
    rate_of_change,
)


def _stat_metric(label: str, value: str, formula: str) -> None:
    st.markdown(
        f'<div class="miq-panel" style="min-height:104px;padding:.85rem 1rem"><div class="page-eyebrow">{label}</div>'
        f'<div style="font:800 1.12rem Manrope,sans-serif;color:#14243A;margin:.2rem 0">{value}</div>'
        f'<div style="font-size:.72rem;color:#64748B">{formula}</div></div>',
        unsafe_allow_html=True,
    )


def _statistics_tab(data: pd.DataFrame) -> None:
    st.markdown('<div class="math-module"><div class="math-label">Module 1 · Descriptive statistics</div><h3>Summarize a selected numerical variable</h3><p class="muted-note">Statistics are computed from valid, numeric values in the active filtered scope. Variance and standard deviation use the sample formula (n − 1).</p></div>', unsafe_allow_html=True)
    choices = [column for column in ["Line Net Revenue", "Line Gross Sales", "Quantity", "Unit Price", "Discount Rate"] if column in data]
    if not choices:
        st.info("No suitable numerical field is available in the current dataset.")
        return
    labels = {
        "Line Net Revenue": "Line net revenue (INR)",
        "Line Gross Sales": "Line gross sales (INR)",
        "Quantity": "Quantity (units)",
        "Unit Price": "Unit price (INR)",
        "Discount Rate": "Discount rate (decimal)",
    }
    selected = st.selectbox("Input variable", choices, format_func=lambda value: labels.get(value, value), key="math_stats_variable")
    series = pd.to_numeric(data[selected], errors="coerce").dropna()
    stats = descriptive_statistics(series)
    st.caption(f"Input data: {stats['count']:,} valid observations from the selected dataset and filters.")
    mode = ", ".join(format_currency(value, 2) if "Revenue" in selected or "Price" in selected else format_number(value, 3) for value in stats["mode"]) or "No repeated value"
    def value_for(key: str, currency: bool = False):
        value = stats.get(key)
        if value is None:
            return "N/A"
        return format_currency(value, 2) if currency else format_number(value, 3)
    cols = st.columns(4)
    stats_to_show = [
        ("Mean", value_for("mean", "Revenue" in selected or "Price" in selected), "Σx / n"),
        ("Median", value_for("median", "Revenue" in selected or "Price" in selected), "Middle sorted observation"),
        ("Mode", mode, "Most frequent exact value(s)"),
        ("Minimum", value_for("min", "Revenue" in selected or "Price" in selected), "Observed minimum"),
    ]
    for col, (label, value, formula) in zip(cols, stats_to_show):
        with col:
            _stat_metric(label, value, formula)
    cols = st.columns(4)
    stats_to_show = [
        ("Maximum", value_for("max", "Revenue" in selected or "Price" in selected), "Observed maximum"),
        ("Range", value_for("range", "Revenue" in selected or "Price" in selected), "Maximum − minimum"),
        ("Sample variance", value_for("variance", "Revenue" in selected or "Price" in selected), "Σ(x − x̄)² / (n − 1)"),
        ("Sample standard deviation", value_for("std_dev", "Revenue" in selected or "Price" in selected), "√ sample variance"),
    ]
    for col, (label, value, formula) in zip(cols, stats_to_show):
        with col:
            _stat_metric(label, value, formula)
    st.latex(r"\bar{x}=\frac{1}{n}\sum_{i=1}^{n}x_i,\qquad s^2=\frac{\sum_{i=1}^{n}(x_i-\bar{x})^2}{n-1},\qquad s=\sqrt{s^2}")
    st.markdown("**Interpretation:** The mean is sensitive to unusually large or small values; the median describes the middle observation. The range measures spread, while sample standard deviation describes typical deviation from the mean in the same units as the selected variable.")
    if len(series) >= 2:
        box = px.box(x=series, points="outliers", color_discrete_sequence=["#2563EB"])
        box.update_layout(template="plotly_white", title="Distribution and outliers", height=300, margin=dict(l=20, r=20, t=45, b=25), font=dict(family="DM Sans, sans-serif", color="#475569"), showlegend=False, paper_bgcolor="rgba(255,255,255,0)", plot_bgcolor="#fff")
        box.update_xaxes(title=labels.get(selected, selected))
        st.plotly_chart(box, width="stretch")


def _matrix_tab(data: pd.DataFrame) -> None:
    st.markdown('<div class="math-module"><div class="math-label">Module 2 · Matrix operations</div><h3>Product × month quantity matrix</h3><p class="muted-note">Rows represent products, columns represent months, and each cell is the sum of units sold in that product-month pair. The example uses up to the eight highest-volume products and six latest months in scope.</p></div>', unsafe_allow_html=True)
    matrix = product_month_matrix(data, product_limit=8, month_limit=6)
    if matrix["dimensions"] == (0, 0):
        st.info("Matrix analysis needs Product Name and Order Date fields with usable values.")
        return
    rows, cols = matrix["dimensions"]
    st.caption(f"Q dimensions: {rows} × {cols}. Qᵀ dimensions: {cols} × {rows}. Missing product-month combinations are zero units, not missing observations.")
    left, right = st.columns([1.15, .85], gap="medium")
    with left:
        section_heading("Quantity matrix Q", "Products × monthly periods")
        display_q = matrix["matrix"].copy()
        display_q.index.name = "Product"
        render_table(display_q.reset_index(), height=310)
    with right:
        section_heading("Transpose Qᵀ", "Months × products")
        display_t = matrix["transpose"].copy()
        display_t.index.name = "Month"
        render_table(display_t.reset_index(), height=310)

    st.latex(r"Q\in\mathbb{R}^{p\times m},\qquad Q^T\in\mathbb{R}^{m\times p},\qquad \mathbf{R}_{gross}=Q^T\mathbf{p}")
    st.markdown(f"**Revenue multiplication:** {matrix['multiplication_dimensions']}. A quantity-weighted average base unit price is used for each product, so multiplying Qᵀ by the price vector returns estimated **gross** revenue by month before discounts. If unit prices vary within a product, this average-price method may differ from line-by-line totals.")
    price_table = pd.DataFrame({"Product": matrix["products"], "Weighted average unit price": matrix["price_vector"]})
    price_table["Weighted average unit price"] = price_table["Weighted average unit price"].map(lambda value: format_currency(value, 2))
    cols_row = st.columns([.75, 1.25], gap="medium")
    with cols_row[0]:
        section_heading("Price vector p", "One price per product")
        render_table(price_table, height=280)
    with cols_row[1]:
        section_heading("Monthly gross revenue · Qᵀp", "Matrix product returns one revenue value per month")
        revenue_table = matrix["revenue_by_month"].copy()
        revenue_table["Gross Revenue (Qᵀ × p)"] = revenue_table["Gross Revenue (Qᵀ × p)"].map(lambda value: format_currency(value, 2))
        render_table(revenue_table, height=280)

    with st.expander("Valid matrix multiplication: product dot-product matrix", expanded=False):
        st.markdown(f"Q × Qᵀ is dimensionally valid because the inner dimensions match: **{matrix['gram_dimensions']}**. Each cell is the dot product of two products' monthly unit vectors — a mathematical similarity measure of their unit patterns, not a causal relationship.")
        gram = matrix["gram_matrix"].copy().round(1)
        gram.index.name = "Product"
        render_table(gram.reset_index(), height=300)


def _correlation_tab(data: pd.DataFrame) -> None:
    st.markdown('<div class="math-module"><div class="math-label">Module 3 · Pearson correlation</div><h3>Measure linear association</h3><p class="muted-note">Select two numeric fields. At least three paired observations and non-zero variation in both fields are required.</p></div>', unsafe_allow_html=True)
    candidates = numeric_analysis_columns(data)
    if len(candidates) < 2:
        st.info("Correlation is unavailable: add at least two numerical variables with three or more valid, varying observations.")
        return
    x_default = "Discount Rate" if "Discount Rate" in candidates else candidates[0]
    y_default = "Quantity" if "Quantity" in candidates and x_default != "Quantity" else next((value for value in candidates if value != x_default), candidates[-1])
    xcol, ycol = st.columns(2)
    with xcol:
        x = st.selectbox("Variable x", candidates, index=candidates.index(x_default), key="math_corr_x")
    with ycol:
        y_options = [column for column in candidates if column != x]
        y_index = y_options.index(y_default) if y_default in y_options else 0
        y = st.selectbox("Variable y", y_options, index=y_index, key="math_corr_y")
    result = pearson_correlation(data, x, y)
    st.latex(r"r_{xy}=\frac{\sum_{i=1}^{n}(x_i-\bar{x})(y_i-\bar{y})}{\sqrt{\sum_{i=1}^{n}(x_i-\bar{x})^2}\sqrt{\sum_{i=1}^{n}(y_i-\bar{y})^2}}")
    if not result.get("available"):
        st.warning(result.get("reason", "Correlation is not available for this selection."))
        return
    left, right = st.columns([1.35, .65], gap="medium")
    with left:
        st.plotly_chart(scatter_chart(result["data"], x, y, title="Observed pairs with optional linear fit", height=390), width="stretch")
    with right:
        st.metric("Pearson r", f"{result['coefficient']:.4f}")
        st.metric("Valid paired observations", format_number(result["observations"]))
        st.markdown(f"**Interpretation:** {result['interpretation']}")
        st.markdown("**Scale:** r is between −1 and +1. Values near zero indicate little linear association; the sign gives direction. The strength label is a descriptive rule of thumb, not a universal threshold.")
    numeric = with_line_metrics(data)
    heatmap_columns = [column for column in candidates if column in numeric]
    if len(heatmap_columns) >= 2:
        corr = numeric[heatmap_columns].apply(pd.to_numeric, errors="coerce").corr(method="pearson", min_periods=3)
        section_heading("Correlation matrix", "Pearson r across suitable numeric variables")
        st.plotly_chart(correlation_heatmap(corr), width="stretch")


def _regression_tab(data: pd.DataFrame) -> None:
    st.markdown('<div class="math-module"><div class="math-label">Module 4 · Simple linear regression</div><h3>Fit a trend to observed monthly net revenue</h3><p class="muted-note">The independent variable t is the month index starting at zero. The least-squares line summarizes the observed period and is not a guaranteed future-sales prediction.</p></div>', unsafe_allow_html=True)
    regression = monthly_regression(data)
    st.latex(r"\hat{y}=mt+b,\qquad R^2=1-\frac{\sum_i(y_i-\hat{y}_i)^2}{\sum_i(y_i-\bar{y})^2}")
    if not regression.get("available"):
        st.info(regression.get("reason", "Regression is not available for this scope."))
        return
    col1, col2, col3 = st.columns(3)
    col1.metric("Slope m", format_currency(regression["slope"], 2) + " / month")
    col2.metric("Intercept b", format_currency(regression["intercept"], 2))
    col3.metric("R-squared", f"{regression['r_squared']:.4f}" if regression.get("r_squared") is not None else "N/A")
    st.code(regression["equation"], language="text")
    st.plotly_chart(regression_chart(regression), width="stretch")
    st.markdown(f"**Interpretation:** {regression['interpretation']} A positive slope means the fitted monthly trend rises over the observed months; it does not establish why revenue changed.")


def _rate_tab(data: pd.DataFrame) -> None:
    st.markdown('<div class="math-module"><div class="math-label">Module 5 · Differentiation / rate of change</div><h3>Revenue momentum between monthly buckets</h3><p class="muted-note">The dataset is discrete. For consecutive monthly buckets, Δt = 1 month, so the rate is the change in monthly revenue per month.</p></div>', unsafe_allow_html=True)
    st.latex(r"\text{Rate of change}=\frac{\Delta R}{\Delta t}=\frac{R_{k}-R_{k-1}}{1\;\text{month}}")
    rates = rate_of_change(data)
    if rates.empty or rates["Rate (₹ / month)"].notna().sum() == 0:
        st.info("At least two monthly observations are required to calculate a rate of change.")
        return
    latest = rates.dropna(subset=["Rate (₹ / month)"]).iloc[-1]
    st.metric("Most recent month-to-month rate", format_currency(latest["Rate (₹ / month)"], 2) + " / month", help="A difference in the monthly revenue totals divided by one monthly interval.")
    st.plotly_chart(rate_chart(rates), width="stretch")
    display = rates.copy()
    display["Net Revenue"] = display["Net Revenue"].map(lambda value: format_currency(value, 2))
    display["Change in Revenue"] = display["Change in Revenue"].map(lambda value: format_currency(value, 2) if pd.notna(value) else "N/A (first bucket)")
    display["Rate (₹ / month)"] = display["Rate (₹ / month)"].map(lambda value: format_currency(value, 2) + " / month" if pd.notna(value) else "N/A")
    section_heading("Revenue change table", "The first period has no prior bucket to compare")
    render_table(display, height=320)
    st.markdown("**Business application:** sustained positive rates can indicate rising sales momentum; negative rates can signal a decline that deserves investigation. This is descriptive and does not identify causes.")


def _cumulative_tab(data: pd.DataFrame) -> None:
    st.markdown('<div class="math-module"><div class="math-label">Module 6 · Integration and cumulative sales</div><h3>Accumulate discrete monthly revenue</h3><p class="muted-note">Each monthly revenue value is summed in order to show the running total over the selected scope.</p></div>', unsafe_allow_html=True)
    st.latex(r"C_n=\sum_{i=1}^{n}R_i;\qquad \int_{t_0}^{t_1}r(t)\,dt\text{ is the continuous area under a revenue-rate curve}")
    cumulative = cumulative_revenue(data)
    if cumulative.empty:
        st.info("Cumulative revenue needs dated sales records.")
        return
    st.metric("Cumulative net revenue", format_currency(cumulative["Cumulative Revenue"].iloc[-1], 2))
    st.plotly_chart(cumulative_chart(cumulative), width="stretch")
    st.markdown("**Discrete vs continuous:** MarketIQ calculates a running sum of the available monthly buckets. In continuous calculus, integrating a revenue-rate function gives area under the rate curve. A dataset of monthly totals is discrete, so this page uses a discrete cumulative sum rather than claiming a continuous integral.")


def render() -> None:
    filtered, _ = render_dashboard_shell(
        "Mathematical analysis",
        "Six explainable LAUC applications, with formulas, real inputs, results and visual interpretation.",
        "math",
    )
    if filtered.empty:
        render_empty_filtered_state()
        return
    tabs = st.tabs([
        "1 · Statistics",
        "2 · Matrices",
        "3 · Correlation",
        "4 · Regression",
        "5 · Rate of change",
        "6 · Cumulative sales",
    ])
    with tabs[0]:
        _statistics_tab(filtered)
    with tabs[1]:
        _matrix_tab(filtered)
    with tabs[2]:
        _correlation_tab(filtered)
    with tabs[3]:
        _regression_tab(filtered)
    with tabs[4]:
        _rate_tab(filtered)
    with tabs[5]:
        _cumulative_tab(filtered)
