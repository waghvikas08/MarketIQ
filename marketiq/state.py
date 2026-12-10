from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from marketiq.services.data_cleaner import process_dataset
from marketiq.services.data_loader import read_sample_dataset

FILTER_KEYS = ["filter_dates", "filter_categories", "filter_locations", "filter_payment_methods"]


def _date_bounds(frame: pd.DataFrame) -> tuple[date | None, date | None]:
    if frame.empty or "Order Date" not in frame:
        return None, None
    dates = pd.to_datetime(frame["Order Date"], errors="coerce").dropna()
    if dates.empty:
        return None, None
    return dates.min().date(), dates.max().date()


def _default_date_range(frame: pd.DataFrame, *, recent_sample: bool = False) -> tuple[date, date] | tuple[()]:
    start, end = _date_bounds(frame)
    if start is None or end is None:
        return ()
    chosen_start = start
    if recent_sample and (end - start).days > 240:
        chosen_start = max(start, end - timedelta(days=180))
    return chosen_start, end


def set_active_dataset(
    raw_frame: pd.DataFrame,
    processed_frame: pd.DataFrame,
    report: dict,
    *,
    name: str,
    source: str,
    size_bytes: int | None = None,
    recent_sample: bool = False,
) -> None:
    """Replace the active in-memory dataset and invalidate dependent UI state."""
    st.session_state["source_df"] = raw_frame.copy(deep=True)
    st.session_state["active_df"] = processed_frame.copy(deep=True)
    st.session_state["processing_report"] = dict(report)
    st.session_state["active_dataset_name"] = name
    st.session_state["dataset_source"] = source
    st.session_state["dataset_size_bytes"] = size_bytes
    st.session_state["dataset_version"] = int(st.session_state.get("dataset_version", 0)) + 1
    st.session_state["dataset_ready"] = True
    st.session_state["report_pdf_bytes"] = None
    st.session_state["report_pdf_signature"] = None
    st.session_state["pending_raw_df"] = None
    st.session_state["pending_file_name"] = None
    st.session_state["pending_file_size"] = None
    st.session_state["manual_mapping"] = {}
    st.session_state["pending_load_error"] = None
    st.session_state["filter_dates"] = _default_date_range(processed_frame, recent_sample=recent_sample)
    st.session_state["filter_categories"] = []
    st.session_state["filter_locations"] = []
    st.session_state["filter_payment_methods"] = []


def reset_to_sample_dataset() -> None:
    raw = read_sample_dataset()
    processed, report = process_dataset(raw)
    set_active_dataset(
        raw,
        processed,
        report,
        name="MarketIQ synthetic sample",
        source="Sample data",
        size_bytes=None,
        recent_sample=True,
    )


def initialize_state() -> None:
    if st.session_state.get("dataset_ready"):
        return
    raw = read_sample_dataset()
    processed, report = process_dataset(raw)
    set_active_dataset(
        raw,
        processed,
        report,
        name="MarketIQ synthetic sample",
        source="Sample data",
        size_bytes=None,
        recent_sample=True,
    )
    st.session_state.setdefault("project_profile", {
        "institution": "Add institution name",
        "department": "Add department",
        "course": "Add course / subject",
        "academic_year": "Add academic year",
        "team_members": "Add team member names",
        "faculty_guide": "Add faculty guide",
    })
    st.session_state.setdefault("landing_preview_mode", "active")


def reset_filter_values() -> None:
    frame = st.session_state.get("active_df", pd.DataFrame())
    st.session_state["filter_dates"] = _default_date_range(frame)
    st.session_state["filter_categories"] = []
    st.session_state["filter_locations"] = []
    st.session_state["filter_payment_methods"] = []
    st.session_state["report_pdf_bytes"] = None
    st.session_state["report_pdf_signature"] = None


def current_filter_state() -> dict:
    dates = st.session_state.get("filter_dates", ())
    if not dates:
        dates = _default_date_range(st.session_state.get("active_df", pd.DataFrame()))
    elif len(dates) == 1:
        dates = (dates[0], dates[0])
    elif len(dates) != 2:
        dates = _default_date_range(st.session_state.get("active_df", pd.DataFrame()))
    return {
        "date_range": dates,
        "categories": st.session_state.get("filter_categories", []),
        "locations": st.session_state.get("filter_locations", []),
        "payment_methods": st.session_state.get("filter_payment_methods", []),
    }
