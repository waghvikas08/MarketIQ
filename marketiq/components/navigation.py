from __future__ import annotations

import pandas as pd
import streamlit as st

from marketiq.components.formatting import escape_html
from marketiq.constants import PAGE_META
from marketiq.services.calculations import apply_filters, build_filter_options, format_date_range
from marketiq.state import current_filter_state, reset_filter_values

PAGE_REGISTRY: dict = {}


def set_page_registry(pages: dict) -> None:
    global PAGE_REGISTRY
    PAGE_REGISTRY = pages


def _logo_html(*, light: bool = False) -> str:
    word_color = "#FFFFFF" if light else "#14243A"
    return f"""
    <div class="miq-logo {'sidebar-logo' if light else ''}" style="color:{word_color}">
      <span class="miq-logo-mark" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
          <path d="M4 18V13.5M10 18V8M16 18V11M22 18V4" stroke="white" stroke-width="2.4" stroke-linecap="round"/>
          <path d="M3 20H22" stroke="white" stroke-width="1.7" stroke-linecap="round" opacity=".75"/>
        </svg>
      </span>
      <span>MarketIQ</span>
    </div>
    """


def render_public_header() -> None:
    st.markdown('<style>[data-testid="stSidebar"]{display:none!important}[data-testid="stSidebarCollapsedControl"]{display:none!important}</style>', unsafe_allow_html=True)
    cols = st.columns([2.0, 4.1, 1.5, 1.35], vertical_alignment="center")
    with cols[0]:
        st.markdown(_logo_html(), unsafe_allow_html=True)
    with cols[1]:
        st.markdown(
            "<div style='display:flex;gap:1.25rem;justify-content:center;align-items:center;font-size:.84rem;font-weight:650'>"
            "<a href='#home' style='color:#475569;text-decoration:none'>Home</a>"
            "<a href='#features' style='color:#475569;text-decoration:none'>Features</a>"
            "<a href='#analytics' style='color:#475569;text-decoration:none'>Analytics</a>"
            "<a href='#about' style='color:#475569;text-decoration:none'>About</a>"
            "<a href='#team' style='color:#475569;text-decoration:none'>Project team</a></div>",
            unsafe_allow_html=True,
        )
    with cols[2]:
        if "overview" in PAGE_REGISTRY:
            st.page_link(PAGE_REGISTRY["overview"], label="Open dashboard", icon=":material/space_dashboard:")
    with cols[3]:
        if "upload" in PAGE_REGISTRY:
            st.page_link(PAGE_REGISTRY["upload"], label="Upload data", icon=":material/upload_file:")
    st.markdown("<div style='height:1px;background:#E2E8F0;margin:.8rem 0 0'></div>", unsafe_allow_html=True)


def _ensure_filters(frame) -> tuple[list, list, list]:
    options = build_filter_options(frame)
    dates = st.session_state.get("filter_dates")
    if not dates:
        from marketiq.state import _default_date_range
        st.session_state["filter_dates"] = _default_date_range(frame)
    for key, option_key in [
        ("filter_categories", "categories"),
        ("filter_locations", "locations"),
        ("filter_payment_methods", "payment_methods"),
    ]:
        current = st.session_state.get(key, [])
        st.session_state[key] = [value for value in current if value in options[option_key]]
    return options["categories"], options["locations"], options["payment_methods"]


def render_dashboard_shell(
    title: str,
    subtitle: str,
    current: str,
    *,
    show_filters: bool = True,
) -> tuple[pd.DataFrame, dict]:
    """Draw the shared dashboard sidebar, header and persistent global filters."""
    frame = st.session_state.get("active_df")
    if frame is None:
        frame = pd.DataFrame()
    categories, locations, payment_methods = _ensure_filters(frame)
    source = st.session_state.get("dataset_source", "Active dataset")
    dataset_name = st.session_state.get("active_dataset_name", "No active dataset")

    with st.sidebar:
        st.markdown(_logo_html(light=True), unsafe_allow_html=True)
        st.markdown('<div class="sidebar-section-label">Workspace</div>', unsafe_allow_html=True)
        active_glyphs = {"overview": "◫", "sales": "↗", "products": "▦", "customers": "◉", "regions": "⌖", "math": "ƒx", "reports": "▤", "data": "▧"}
        for key, label, icon, _ in PAGE_META:
            if key == current:
                st.markdown(f'<div class="sidebar-active"><span>{escape_html(active_glyphs.get(key, "•"))}</span><span>{escape_html(label)}</span></div>', unsafe_allow_html=True)
            elif key in PAGE_REGISTRY:
                st.page_link(PAGE_REGISTRY[key], label=label, icon=icon)
        st.markdown("<div style='height:1px;background:rgba(255,255,255,.14);margin:1rem 0 .75rem'></div>", unsafe_allow_html=True)
        if "upload" in PAGE_REGISTRY:
            st.page_link(PAGE_REGISTRY["upload"], label="Upload another dataset", icon=":material/add_circle_outline:")

        if show_filters and not frame.empty:
            st.markdown('<div class="sidebar-section-label" style="margin-top:1.2rem">Global filters</div>', unsafe_allow_html=True)
            dates = st.session_state.get("filter_dates")
            min_date = pd_min_date(frame)
            max_date = pd_max_date(frame)
            if min_date and max_date:
                if dates and len(dates) == 2:
                    start = max(min_date, dates[0])
                    end = min(max_date, dates[1])
                    if start > end:
                        start, end = min_date, max_date
                    st.session_state["filter_dates"] = (start, end)
                elif not dates:
                    st.session_state["filter_dates"] = (min_date, max_date)
                st.date_input(
                    "Order date range",
                    min_value=min_date,
                    max_value=max_date,
                    key="filter_dates",
                    help="The date filter is shared across analytics and reports.",
                )
            if categories:
                st.multiselect("Category", categories, key="filter_categories", placeholder="All categories")
            if locations:
                st.multiselect("City / region", locations, key="filter_locations", placeholder="All locations")
            if payment_methods:
                st.multiselect("Payment method", payment_methods, key="filter_payment_methods", placeholder="All methods")
            st.button("Reset filters", on_click=reset_filter_values, width="stretch", key="global_filter_reset")
            st.caption("Leave a selector empty to include all available values.")

        st.markdown("<div style='height:1px;background:rgba(255,255,255,.14);margin:1rem 0 .7rem'></div>", unsafe_allow_html=True)
        st.caption("Academic analytics prototype · INR")

    filters = current_filter_state() if show_filters else {"date_range": None, "categories": [], "locations": [], "payment_methods": []}
    date_label = format_date_range(filters.get("date_range")) if show_filters else "All available dates"
    header_cols = st.columns([4.8, 2.0, 1.0, 1.0], vertical_alignment="center")
    with header_cols[0]:
        st.markdown(
            f'<div class="page-topline"><div><div class="page-eyebrow">MarketIQ · analytics workspace</div>'
            f'<div class="page-title">{escape_html(title)}</div><div class="page-subtitle">{escape_html(subtitle)}</div></div></div>',
            unsafe_allow_html=True,
        )
    with header_cols[1]:
        st.markdown(
            f'<div class="dataset-pill">● ACTIVE · {escape_html(source)}<br><span style="font-weight:600;color:#334155">{escape_html(dataset_name)}</span><br>'
            f'<span style="font-size:.69rem;color:#64748B">{escape_html(date_label)}</span></div>',
            unsafe_allow_html=True,
        )
    with header_cols[2]:
        if "reports" in PAGE_REGISTRY and current != "reports":
            st.page_link(PAGE_REGISTRY["reports"], label="Export", icon=":material/download:")
    with header_cols[3]:
        with st.popover("Project", icon=":material/info:", width="stretch", key=f"project_menu_{current}"):
            st.markdown("**Academic analytics prototype**")
            st.caption("E-commerce sales analysis · INR · No accounts or cloud storage")
            profile = st.session_state.get("project_profile", {})
            if profile.get("institution") and profile.get("institution") != "Add institution name":
                st.write("Institution:", profile["institution"])
            if profile.get("course") and profile.get("course") != "Add course / subject":
                st.write("Course:", profile["course"])
            if "home" in PAGE_REGISTRY:
                st.page_link(PAGE_REGISTRY["home"], label="About MarketIQ", icon=":material/info:")
    filtered = apply_filters(frame, filters) if show_filters else frame.copy()
    return filtered, filters


def pd_min_date(frame):
    if "Order Date" not in frame or frame.empty:
        return None
    values = pd.to_datetime(frame["Order Date"], errors="coerce").dropna()
    return values.min().date() if not values.empty else None


def pd_max_date(frame):
    if "Order Date" not in frame or frame.empty:
        return None
    values = pd.to_datetime(frame["Order Date"], errors="coerce").dropna()
    return values.max().date() if not values.empty else None


def render_empty_filtered_state() -> None:
    st.markdown(
        '<div class="miq-panel" style="text-align:center;padding:2rem">'
        '<div style="font-size:2rem">⌕</div><h3 style="margin:.25rem 0;color:#14243A">No records match these filters</h3>'
        '<p style="margin:.2rem 0;color:#64748B">Adjust the date range or remove one or more filter selections. Use Reset filters in the sidebar to start over.</p>'
        '</div>',
        unsafe_allow_html=True,
    )
