from __future__ import annotations

import hashlib
import html

import pandas as pd
import streamlit as st

from marketiq.components.formatting import escape_html
from marketiq.components.navigation import PAGE_REGISTRY, render_public_header
from marketiq.components.tables import render_table
from marketiq.constants import CANONICAL_COLUMNS, OPTIONAL_COLUMNS, REQUIRED_COLUMNS
from marketiq.services.data_cleaner import inspect_quality, process_dataset
from marketiq.services.data_loader import canonicalize_columns, missing_required_columns, read_sample_dataset, read_uploaded_dataset
from marketiq.state import set_active_dataset


def _set_pending(raw: pd.DataFrame, *, name: str, size: int | None, source: str, signature: tuple | None = None) -> None:
    st.session_state["pending_raw_df"] = raw.copy(deep=True)
    st.session_state["pending_file_name"] = name
    st.session_state["pending_file_size"] = size
    st.session_state["pending_source"] = source
    st.session_state["pending_signature"] = signature
    st.session_state["pending_load_error"] = None
    st.session_state["manual_mapping"] = {}
    st.session_state["pending_source_notice"] = ""


def _quality_metric(label: str, value: str, helper: str) -> str:
    return (
        '<div class="miq-kpi-card" style="min-height:102px;padding:14px 16px">'
        f'<div class="kpi-label">{escape_html(label)}</div><div class="kpi-value" style="font-size:1.28rem">{escape_html(value)}</div>'
        f'<div class="kpi-helper">{escape_html(helper)}</div></div>'
    )


def _render_quality_summary(report: dict) -> None:
    cols = st.columns(4)
    values = [
        ("Source rows", f"{report.get('input_rows', 0):,}", "Rows before cleaning"),
        ("Columns", f"{report.get('column_count', 0):,}", "Detected input fields"),
        ("Missing values", f"{report.get('missing_total', 0):,}", "Blank cells across source"),
        ("Duplicate rows", f"{report.get('duplicate_rows', 0):,}", "Exact duplicate records"),
    ]
    for col, (label, value, helper) in zip(cols, values):
        with col:
            st.markdown(_quality_metric(label, value, helper), unsafe_allow_html=True)


def _load_uploaded(uploaded_file, file_bytes: bytes, signature: tuple) -> None:
    raw = read_uploaded_dataset(uploaded_file.name, file_bytes)
    _set_pending(raw, name=uploaded_file.name, size=uploaded_file.size, source="Uploaded file", signature=signature)
    st.session_state["last_seen_upload_signature"] = signature


def render() -> None:
    render_public_header()
    st.markdown('<div style="padding:1.3rem 0 .7rem"><div class="page-eyebrow">Step 01 · data setup</div><h1 style="font-size:2.15rem;margin:.1rem 0 .35rem">Upload & validate your dataset</h1><p style="max-width:820px;color:#64748B">MarketIQ keeps the source separate from the cleaned working data. Review detected issues and the cleaning rules before processing. Customer identifiers are masked in previews.</p></div>', unsafe_allow_html=True)

    uploaded_file = None
    uploaded_bytes = None
    upload_signature = None
    force_upload = False
    upload_col, sample_col = st.columns([1.35, .65], gap="large", vertical_alignment="top")
    with upload_col:
        uploaded_file = st.file_uploader(
            "Choose a CSV or Excel workbook",
            type=["csv", "xlsx"],
            accept_multiple_files=False,
            help="CSV and .xlsx files up to 25 MB and 200,000 rows are supported. Uploads are kept in session memory only.",
            key="dataset_uploader",
        )
        if uploaded_file is not None:
            uploaded_bytes = uploaded_file.getvalue()
            upload_signature = (uploaded_file.name, uploaded_file.size, hashlib.sha256(uploaded_bytes).hexdigest())
            if (
                st.session_state.get("pending_source") == "Sample data"
                and upload_signature == st.session_state.get("last_seen_upload_signature")
            ):
                force_upload = st.button("Use selected upload instead", icon=":material/swap_horiz:", key="switch_to_uploaded_file")
    with sample_col:
        st.markdown('<div class="miq-panel"><div class="page-eyebrow">Ready-to-use demo</div><div style="font:750 1.02rem Manrope,sans-serif;color:#14243A;margin:.2rem 0">Use the synthetic sample</div><p style="font-size:.82rem;line-height:1.5;margin:.25rem 0 .7rem">A labelled sample with multiple order lines, optional fields and a few intentional quality issues for demonstration.</p></div>', unsafe_allow_html=True)
        if st.button("Use sample dataset", width="stretch", icon=":material/dataset:", key="use_sample_dataset"):
            try:
                _set_pending(read_sample_dataset(), name="MarketIQ synthetic sample", size=None, source="Sample data", signature=("sample",))
            except Exception as exc:
                st.session_state["pending_load_error"] = str(exc)

    if uploaded_file is not None and uploaded_bytes is not None:
        signature = upload_signature
        pending_source = st.session_state.get("pending_source")
        last_seen = st.session_state.get("last_seen_upload_signature")
        should_load = pending_source != "Sample data" or force_upload or signature != last_seen
        already_processed = st.session_state.get("processed_upload_signature") == signature
        pending_signature = st.session_state.get("pending_signature")
        if should_load and (force_upload or not already_processed) and signature != pending_signature:
            try:
                _load_uploaded(uploaded_file, uploaded_bytes, signature)
            except ValueError as exc:
                st.session_state["pending_raw_df"] = None
                st.session_state["pending_load_error"] = str(exc)
                st.session_state["pending_file_name"] = uploaded_file.name
                st.session_state["pending_signature"] = signature
                st.session_state["last_seen_upload_signature"] = signature

    error = st.session_state.get("pending_load_error")
    if error:
        st.error(error)
        st.caption("Accepted formats: CSV (.csv) and Excel (.xlsx). Files are limited to 25 MB and 200,000 rows.")

    raw = st.session_state.get("pending_raw_df")
    if raw is None:
        active_name = escape_html(st.session_state.get("active_dataset_name", "MarketIQ synthetic sample"))
        st.markdown(
            f'<div class="miq-panel" style="margin-top:1rem"><div class="page-eyebrow">Current active dataset</div>'
            f'<strong style="color:#14243A">{active_name}</strong><p style="font-size:.82rem;margin:.3rem 0 0;color:#64748B">Choose a file or load the sample above to preview and process a dataset.</p></div>',
            unsafe_allow_html=True,
        )
        return

    filename = st.session_state.get("pending_file_name", "dataset.csv")
    source = st.session_state.get("pending_source", "Uploaded file")
    size_bytes = st.session_state.get("pending_file_size")
    auto_canonical, auto_mapping = canonicalize_columns(raw)
    missing_auto = missing_required_columns(auto_canonical)
    manual_mapping: dict[str, str] = {}
    unmapped_optional = [field for field in OPTIONAL_COLUMNS if field not in auto_canonical.columns]
    unknown_source_columns = [column for column in raw.columns if str(column) not in set(auto_mapping.values())]
    show_mapping = bool(missing_auto or unknown_source_columns)

    if show_mapping:
        if missing_auto:
            st.warning("Some required fields need a column mapping before the data can be processed.")
        with st.expander("Map source headers to MarketIQ fields", expanded=bool(missing_auto)):
            st.caption("Automatic matching handles common headers. Map the required fields first; optionally map category, discount, customer, location, payment or refund fields. A generic Discount column is intentionally left unmapped until you choose whether it is a rate or an amount.")
            choices = ["— choose a source column —"] + [str(column) for column in raw.columns]
            if missing_auto:
                st.markdown("**Required fields**")
                map_cols = st.columns(min(3, len(missing_auto)))
                for index, field in enumerate(missing_auto):
                    widget_key = f"map_required_{field.lower().replace(' ', '_')}"
                    selected = map_cols[index % len(map_cols)].selectbox(field, choices, key=widget_key)
                    if selected != choices[0]:
                        manual_mapping[field] = selected
            if unmapped_optional and unknown_source_columns:
                st.markdown("**Optional fields · advanced mapping**")
                optional_cols = st.columns(2)
                for index, field in enumerate(unmapped_optional):
                    widget_key = f"map_optional_{field.lower().replace(' ', '_')}"
                    selected = optional_cols[index % 2].selectbox(
                        f"{field} (optional)",
                        choices,
                        key=widget_key,
                        help="Choose a source column only when it represents this MarketIQ field.",
                    )
                    if selected != choices[0]:
                        manual_mapping[field] = selected
        st.session_state["manual_mapping"] = manual_mapping
    else:
        st.session_state["manual_mapping"] = {}

    selected_sources = list(manual_mapping.values())
    duplicate_source_mapping = len(selected_sources) != len(set(selected_sources))
    if duplicate_source_mapping:
        st.warning("Each source column can be mapped to only one MarketIQ field. Review the mapping selections.")

    canonical, field_mapping = canonicalize_columns(raw, manual_mapping)
    report = inspect_quality(canonical)

    st.markdown('<div style="height:1px;background:#E2E8F0;margin:1.1rem 0"></div>', unsafe_allow_html=True)
    info_cols = st.columns([2.2, 1, 1, 1])
    with info_cols[0]:
        file_display = escape_html(filename)
        source_display = escape_html(source)
        size_label = f" · {size_bytes / (1024 * 1024):.2f} MB" if size_bytes else " · synthetic sample"
        st.markdown(f'<div class="miq-panel"><div class="page-eyebrow">Selected file</div><div style="font-weight:750;color:#14243A;overflow-wrap:anywhere">{file_display}</div><div style="font-size:.76rem;color:#64748B;margin-top:.28rem">{source_display}{size_label}</div></div>', unsafe_allow_html=True)
    with info_cols[1]:
        st.markdown(f'<div class="miq-panel"><div class="page-eyebrow">Rows</div><div style="font:800 1.25rem Manrope;color:#14243A">{len(raw):,}</div></div>', unsafe_allow_html=True)
    with info_cols[2]:
        st.markdown(f'<div class="miq-panel"><div class="page-eyebrow">Columns</div><div style="font:800 1.25rem Manrope;color:#14243A">{len(raw.columns):,}</div></div>', unsafe_allow_html=True)
    with info_cols[3]:
        required_found = len(REQUIRED_COLUMNS) - len(missing_required_columns(canonical))
        required_color = "#0F766E" if required_found == len(REQUIRED_COLUMNS) else "#DC2626"
        st.markdown(f'<div class="miq-panel"><div class="page-eyebrow">Required fields</div><div style="font:800 1.25rem Manrope;color:{required_color}">{required_found}/{len(REQUIRED_COLUMNS)}</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="section-heading"><div><h2>Data-quality check</h2><p>Quality checks are read-only until you choose to clean and process.</p></div></div>', unsafe_allow_html=True)
    _render_quality_summary(report)
    if report.get("missing_required_columns"):
        st.error("Required columns not found: " + ", ".join(report["missing_required_columns"]))
    else:
        st.success("Required fields are present. Review the checks, preview the records and process when ready.")

    detail_cols = st.columns([1, 1])
    with detail_cols[0]:
        st.markdown("**Detected data types**")
        type_rows = [
            {"MarketIQ field": column, "Source header": field_mapping.get(column, column), "Detected type": dtype}
            for column, dtype in report.get("detected_types", {}).items()
        ]
        render_table(pd.DataFrame(type_rows), height=250)
    with detail_cols[1]:
        st.markdown("**Quality flags**")
        quality_items = [
            ("Missing values", report.get("missing_total", 0)),
            ("Exact duplicate rows", report.get("duplicate_rows", 0)),
            ("Invalid dates", report.get("invalid_dates", 0)),
            ("Invalid quantities", report.get("invalid_quantities", 0)),
            ("Invalid unit prices", report.get("invalid_prices", 0)),
            ("Invalid discount rates", report.get("invalid_discount_rates", 0)),
            ("Invalid discount amounts", report.get("invalid_discount_amounts", 0)),
            ("Invalid refund amounts", report.get("invalid_refund_amounts", 0)),
            ("Rows with required-field issues", report.get("rows_with_required_issues", 0)),
        ]
        render_table(pd.DataFrame(quality_items, columns=["Check", "Count"]), height=250)

    nonzero_missing = [(col, count) for col, count in report.get("missing_by_column", {}).items() if count]
    if nonzero_missing:
        with st.expander("Missing values by column", expanded=False):
            render_table(pd.DataFrame(nonzero_missing, columns=["Column", "Missing values"]), height=240)
    if report.get("ignored_columns"):
        names = ", ".join(escape_html(column) for column in report["ignored_columns"])
        st.markdown(f'<div class="muted-note">Unrecognized source columns: {names}. They remain in the original upload and are not used in analytics.</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-heading"><div><h2>Preview · first 20 rows</h2><p>Search and scroll the recognized fields. Customer IDs are masked and unrecognized fields are not shown in the preview.</p></div></div>', unsafe_allow_html=True)
    preview_columns = [column for column in canonical.columns if column in CANONICAL_COLUMNS]
    preview = canonical.loc[:, preview_columns].head(20).copy()
    if "Customer ID" in preview.columns:
        customer_ids = preview["Customer ID"].dropna().astype(str).unique().tolist()
        masked = {value: f"Customer {index + 1:03d}" for index, value in enumerate(customer_ids)}
        preview["Customer ID"] = preview["Customer ID"].astype("string").map(masked).fillna("Not provided")
    render_table(preview, height=370, key="dataset_preview")

    can_process = not missing_required_columns(canonical) and len(canonical) > 0 and not duplicate_source_mapping
    if can_process:
        if st.button("CLEAN AND PROCESS DATASET", type="primary", width="stretch", icon=":material/cleaning_services:", key="clean_process_dataset"):
            with st.spinner("Validating required fields and preparing the cleaned working dataset…"):
                try:
                    pending_signature = st.session_state.get("pending_signature")
                    processed, processing_report = process_dataset(raw, manual_mapping)
                    set_active_dataset(
                        raw,
                        processed,
                        processing_report,
                        name=filename,
                        source=source,
                        size_bytes=size_bytes,
                        recent_sample=source == "Sample data",
                    )
                    if source == "Uploaded file":
                        st.session_state["processed_upload_signature"] = pending_signature
                        st.session_state["pending_source"] = "Uploaded file"
                    else:
                        st.session_state["processed_upload_signature"] = None
                    st.session_state["last_processing_summary"] = processing_report
                    st.success(f"Dataset processed. {processing_report['retained_rows']:,} valid rows are ready for analytics.")
                    summary_cols = st.columns(5)
                    for col, label, value in zip(
                        summary_cols,
                        ["Original rows", "Retained rows", "Duplicate rows", "Excluded rows", "Flagged rows"],
                        [processing_report["input_rows"], processing_report["retained_rows"], processing_report["duplicates_removed"], processing_report["excluded_rows"], processing_report["flagged_rows"]],
                    ):
                        with col:
                            st.metric(label, f"{value:,}")
                    if "overview" in PAGE_REGISTRY:
                        st.page_link(PAGE_REGISTRY["overview"], label="GO TO ANALYTICS DASHBOARD", icon=":material/arrow_forward:", width="stretch")
                except ValueError as exc:
                    st.error(str(exc))
    else:
        st.info("Map every required column before processing. Required fields: Order ID, Order Date, Product Name, Quantity and Unit Price.")

    if st.session_state.get("dataset_ready") and "overview" in PAGE_REGISTRY:
        st.markdown('<div style="margin-top:1rem"></div>', unsafe_allow_html=True)
        st.page_link(PAGE_REGISTRY["overview"], label="Go to current analytics dashboard", icon=":material/space_dashboard:")
