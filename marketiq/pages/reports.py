from __future__ import annotations

from datetime import datetime, timezone
from io import StringIO
import re

import pandas as pd
import streamlit as st

from marketiq.components.formatting import format_currency, format_number, format_percent
from marketiq.components.kpi_cards import render_kpis
from marketiq.components.navigation import PAGE_REGISTRY, render_dashboard_shell, render_empty_filtered_state
from marketiq.components.tables import render_table
from marketiq.pages.common import render_insights, section_heading
from marketiq.services.calculations import calculate_kpis, format_date_range
from marketiq.services.insights import build_insights
from marketiq.services.report_generator import build_pdf_report


def _scope_signature(filters: dict, frame: pd.DataFrame) -> tuple:
    return (
        st.session_state.get("dataset_version", 0),
        repr(filters),
        int(len(frame)),
        round(float(frame["Line Net Revenue"].sum()), 4) if "Line Net Revenue" in frame else 0,
    )


def _summary_csv(dataset_name: str, filters: dict, metrics: dict) -> bytes:
    rows = [
        ("Dataset", dataset_name),
        ("Date scope", format_date_range(filters.get("date_range"))),
        ("Categories", ", ".join(filters.get("categories") or []) or "All"),
        ("Locations", ", ".join(filters.get("locations") or []) or "All"),
        ("Payment methods", ", ".join(filters.get("payment_methods") or []) or "All"),
        ("Gross sales (INR)", metrics["gross_sales"]),
        ("Discount amount (INR)", metrics["discount_amount"] if metrics["discount_available"] else "Not provided"),
        ("Net sales (INR)", metrics["net_sales"]),
        ("Refund amount (INR)", metrics["refund_amount"] if metrics["refund_available"] else "Not provided"),
        ("Net revenue (INR)", metrics["net_revenue"]),
        ("Unique orders", metrics["unique_orders"]),
        ("Units sold", metrics["units_sold"]),
        ("Average order value (INR)", metrics["average_order_value"] if metrics["average_order_value"] is not None else "N/A"),
        ("Average selling price (INR)", metrics["average_selling_price"] if metrics["average_selling_price"] is not None else "N/A"),
        ("Generated at (UTC)", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")),
    ]
    return pd.DataFrame(rows, columns=["Metric", "Value"]).to_csv(index=False).encode("utf-8-sig")


def render() -> None:
    filtered, filters = render_dashboard_shell(
        "Reports & exports",
        "Generate a professional report from the current dataset and shared filter scope.",
        "reports",
    )
    if filtered.empty:
        render_empty_filtered_state()
        return
    report = st.session_state.get("processing_report", {})
    metrics = calculate_kpis(filtered, discount_available=report.get("discount_available"))
    dataset_name = st.session_state.get("active_dataset_name", "Active dataset")
    source = st.session_state.get("dataset_source", "Active dataset")
    signature = _scope_signature(filters, filtered)
    insights = build_insights(filtered, filters, full_frame=st.session_state["active_df"])

    render_kpis([
        {"label": "Report scope", "value": format_number(len(filtered)), "helper": "Cleaned order-line records"},
        {"label": "Net revenue", "value": format_currency(metrics["net_revenue"]), "helper": "Current filter scope"},
        {"label": "Unique orders", "value": format_number(metrics["unique_orders"]), "helper": "Distinct order IDs"},
        {"label": "Date range", "value": format_date_range(filters.get("date_range")), "helper": "Current global date filter"},
    ], columns=2)

    section_heading("Report preview", "The PDF includes the quality summary, KPIs, sales/product charts, LAUC calculations and limitations")
    preview_cols = st.columns([1.05, .95], gap="medium")
    with preview_cols[0]:
        st.markdown('<div class="miq-panel"><div class="page-eyebrow">Included sections</div><ol style="color:#475569;font-size:.86rem;line-height:1.8;padding-left:1.2rem;margin:.5rem 0"><li>Dataset details, current filter scope and cleaning summary</li><li>KPI definitions and calculated values</li><li>Monthly sales and category revenue charts</li><li>Top products and data-derived insights</li><li>Statistics, matrix dimensions, correlation, regression, rates and cumulative revenue</li><li>Conclusion and analysis limitations</li></ol></div>', unsafe_allow_html=True)
    with preview_cols[1]:
        st.markdown('<div class="miq-panel"><div class="page-eyebrow">Current scope</div>', unsafe_allow_html=True)
        st.markdown(f"**Dataset:** {dataset_name}  \n**Source:** {source}  \n**Dates:** {format_date_range(filters.get('date_range'))}  \n**Category filters:** {', '.join(filters.get('categories') or []) or 'All'}  \n**Location filters:** {', '.join(filters.get('locations') or []) or 'All'}  \n**Payment filters:** {', '.join(filters.get('payment_methods') or []) or 'All'}")
        st.markdown('</div>', unsafe_allow_html=True)

    section_heading("Data-derived insights", "Included in the PDF report")
    render_insights(insights)

    st.markdown('<div style="height:1px;background:#E2E8F0;margin:1.2rem 0"></div>', unsafe_allow_html=True)
    if st.button("Generate PDF report", type="primary", icon=":material/picture_as_pdf:", width="stretch", key="generate_report_pdf"):
        with st.spinner("Building your PDF report and vector charts…"):
            try:
                pdf_bytes = build_pdf_report(
                    dataset_name=dataset_name,
                    dataset_source=source,
                    frame=filtered,
                    processing_report=report,
                    filters=filters,
                    insights=insights,
                )
                st.session_state["report_pdf_bytes"] = pdf_bytes
                st.session_state["report_pdf_signature"] = signature
                clean_name = re.sub(r"[^A-Za-z0-9_-]+", "_", dataset_name).strip("_") or "dataset"
                st.session_state["report_pdf_name"] = f"MarketIQ_Report_{clean_name}.pdf"
                st.success(f"Report generated: {len(pdf_bytes):,} bytes. It reflects the current active filter scope.")
            except Exception as exc:
                st.error(f"PDF generation failed. Your dashboard state is unchanged. Details: {exc}")

    pdf_bytes = st.session_state.get("report_pdf_bytes")
    if pdf_bytes and st.session_state.get("report_pdf_signature") == signature:
        st.download_button(
            "Download PDF report",
            data=pdf_bytes,
            file_name=st.session_state.get("report_pdf_name", "MarketIQ_Report.pdf"),
            mime="application/pdf",
            type="primary",
            width="stretch",
            key="download_market_iq_pdf",
        )
    elif st.session_state.get("report_pdf_bytes"):
        st.info("The filter scope changed after the last report was generated. Generate the PDF again to refresh it.")

    section_heading("CSV exports", "The cleaned CSV omits Customer ID by default; the original source remains untouched in session memory")
    export_cols = [column for column in filtered.columns if column != "Customer ID"]
    filtered_export = filtered.loc[:, export_cols].copy()
    csv_bytes = filtered_export.to_csv(index=False).encode("utf-8-sig")
    summary_bytes = _summary_csv(dataset_name, filters, metrics)
    csv_col1, csv_col2 = st.columns(2)
    with csv_col1:
        st.download_button(
            "Download filtered cleaned CSV",
            data=csv_bytes,
            file_name="MarketIQ_filtered_cleaned_data.csv",
            mime="text/csv",
            width="stretch",
            key="download_filtered_csv",
            help="Customer ID is omitted for privacy. Numeric values and line calculations use the documented cleaning rules.",
        )
    with csv_col2:
        st.download_button(
            "Download KPI summary CSV",
            data=summary_bytes,
            file_name="MarketIQ_KPI_summary.csv",
            mime="text/csv",
            width="stretch",
            key="download_kpi_summary_csv",
        )
    st.caption("Individual chart-image export is not included; the PDF report contains readable vector charts and is suitable for printing. Interactive charts remain available in each analytics view.")
