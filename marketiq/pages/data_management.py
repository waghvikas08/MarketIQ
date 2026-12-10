from __future__ import annotations

import pandas as pd
import streamlit as st

from marketiq.components.formatting import format_number
from marketiq.components.kpi_cards import render_kpis
from marketiq.components.navigation import PAGE_REGISTRY, render_dashboard_shell
from marketiq.components.tables import render_table
from marketiq.pages.common import section_heading
from marketiq.state import reset_to_sample_dataset


def render() -> None:
    _, _ = render_dashboard_shell(
        "Dataset management",
        "Inspect the active dataset, its schema, quality flags and processing decisions.",
        "data",
        show_filters=False,
    )
    active = st.session_state.get("active_df", pd.DataFrame())
    raw = st.session_state.get("source_df", pd.DataFrame())
    report = st.session_state.get("processing_report", {})
    if active.empty:
        st.warning("There is no processed active dataset. Load a sample or upload a file.")
        if "upload" in PAGE_REGISTRY:
            st.page_link(PAGE_REGISTRY["upload"], label="Open dataset upload", icon=":material/upload_file:")
        return
    dataset_name = st.session_state.get("active_dataset_name", "Active dataset")
    source = st.session_state.get("dataset_source", "Active dataset")
    size_bytes = st.session_state.get("dataset_size_bytes")
    columns_count = len([col for col in active.columns if not str(col).startswith("Line ")])
    render_kpis([
        {"label": "Active dataset", "value": dataset_name, "helper": source},
        {"label": "Processed records", "value": format_number(len(active)), "helper": "Rows in the cleaned working dataset"},
        {"label": "Source records", "value": format_number(len(raw)), "helper": "Original upload retained separately in memory"},
        {"label": "Source columns", "value": format_number(len(raw.columns)), "helper": f"{columns_count} recognized + derived analytics fields"},
        {"label": "File size", "value": f"{size_bytes / (1024*1024):.2f} MB" if size_bytes else "Bundled sample", "helper": "Uploaded file is not persisted to disk"},
        {"label": "Cleaning status", "value": "Processed" if report.get("processing_complete") else "Not processed", "helper": "Analytics use the cleaned active dataset"},
    ], columns=3)

    action_cols = st.columns([1.2, 1, 2])
    with action_cols[0]:
        if st.button("Reset to sample dataset", width="stretch", icon=":material/restart_alt:", key="reset_to_sample_from_data"):
            with st.spinner("Loading the synthetic sample dataset…"):
                reset_to_sample_dataset()
            st.success("The active dataset has been reset to the MarketIQ synthetic sample.")
            st.rerun()
    with action_cols[1]:
        if "upload" in PAGE_REGISTRY:
            st.page_link(PAGE_REGISTRY["upload"], label="Upload another dataset", icon=":material/upload_file:")
    with action_cols[2]:
        st.caption("Uploaded files stay in this Streamlit session and are not written to a persistent database or cloud storage.")

    section_heading("Active schema", "Canonical fields and data types used in analytics")
    schema_rows = []
    for column in active.columns:
        if str(column).startswith("Line "):
            origin = "Derived by MarketIQ"
        else:
            origin = report.get("field_mapping", {}).get(column, column)
        schema_rows.append({"MarketIQ field": column, "Data type": str(active[column].dtype), "Source header": origin})
    render_table(pd.DataFrame(schema_rows), height=390)

    report_rows = [
        ("Original rows", report.get("input_rows", len(raw))),
        ("Retained rows", report.get("retained_rows", len(active))),
        ("Rows excluded", report.get("excluded_rows", 0)),
        ("Flagged rows", report.get("flagged_rows", 0)),
        ("Exact duplicates removed", report.get("duplicates_removed", 0)),
        ("Rows with required-field issues", report.get("rows_with_required_issues", 0)),
        ("Missing source values", report.get("missing_total", 0)),
        ("Invalid dates", report.get("invalid_dates", 0)),
        ("Invalid quantities", report.get("invalid_quantities", 0)),
        ("Invalid prices", report.get("invalid_prices", 0)),
        ("Invalid discount rates", report.get("invalid_discount_rates", 0)),
        ("Invalid discount amounts", report.get("invalid_discount_amounts", 0)),
        ("Invalid refund amounts", report.get("invalid_refund_amounts", 0)),
        ("Discount data available", "Yes" if report.get("discount_available") else "No"),
        ("Refund data available", "Yes" if report.get("refund_available") else "No"),
    ]
    section_heading("Data-quality and processing summary", "No questionable records are removed without an explicit processing rule")
    quality_table = pd.DataFrame(report_rows, columns=["Check", "Result"])
    quality_table["Result"] = quality_table["Result"].astype(str)
    render_table(quality_table, height=370)

    with st.expander("Cleaning rules applied", expanded=False):
        for note in report.get("cleaning_notes", []):
            st.markdown(f"- {note}")
        if report.get("exclusion_reasons"):
            st.markdown("**Required-field exclusions (counts can overlap):**")
            for reason, count in report["exclusion_reasons"].items():
                st.markdown(f"- {reason}: {count:,}")
        if report.get("ignored_columns"):
            st.markdown("**Unrecognized source columns left only in the original upload:** " + ", ".join(report["ignored_columns"]))

    with st.expander("Preview cleaned records", expanded=False):
        preview = active.drop(columns=["Customer ID"], errors="ignore").head(30)
        st.caption("Customer IDs are hidden in this preview. The original source dataset remains unchanged in session memory.")
        render_table(preview, height=400)
