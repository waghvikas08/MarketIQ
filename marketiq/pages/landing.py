from __future__ import annotations

import streamlit as st

from marketiq.components.charts import revenue_line_chart
from marketiq.components.formatting import escape_html, format_currency, format_number
from marketiq.components.kpi_cards import render_kpis
from marketiq.components.navigation import PAGE_REGISTRY, render_public_header
from marketiq.services.calculations import apply_filters, calculate_kpis, time_series
from marketiq.state import current_filter_state


def _feature_card(icon: str, title: str, description: str, route: str) -> None:
    st.markdown(
        f'<div class="feature-card"><div class="feature-icon">{icon}</div><h3>{title}</h3><p>{description}</p></div>',
        unsafe_allow_html=True,
    )
    if route in PAGE_REGISTRY:
        st.page_link(PAGE_REGISTRY[route], label="Explore this view", icon=":material/arrow_forward:")


def render() -> None:
    render_public_header()
    st.markdown('<div id="home"></div>', unsafe_allow_html=True)

    active = st.session_state.get("active_df")
    if active is None:
        active = __import__("pandas").DataFrame()
    filters = current_filter_state()
    preview_frame = apply_filters(active, filters) if not active.empty else active
    quality = st.session_state.get("processing_report", {})
    kpis = calculate_kpis(preview_frame, discount_available=quality.get("discount_available")) if not preview_frame.empty else {}
    preview_series = time_series(preview_frame, "MS") if not preview_frame.empty else __import__("pandas").DataFrame()
    dataset_name = st.session_state.get("active_dataset_name", "MarketIQ synthetic sample")
    is_sample = st.session_state.get("dataset_source") == "Sample data"

    left, right = st.columns([1.2, .95], gap="large", vertical_alignment="center")
    with left:
        st.markdown(
            '<div class="hero-wrap"><div class="hero-tag">✦ &nbsp;E-commerce sales intelligence</div>'
            '<div class="hero-title">Turn Your E-Commerce Data Into <em>Business Intelligence.</em></div>'
            '<div class="hero-copy">Analyze sales performance, discover product and customer trends, and explore business results through mathematical and statistical analysis.</div></div>',
            unsafe_allow_html=True,
        )
        b1, b2 = st.columns([1.1, 1], gap="small")
        with b1:
            if st.button("Explore dashboard", type="primary", width="stretch", icon=":material/space_dashboard:", key="landing_explore_dashboard"):
                st.switch_page(PAGE_REGISTRY["overview"])
        with b2:
            if st.button("Upload dataset", width="stretch", icon=":material/upload_file:", key="landing_upload_dataset"):
                st.switch_page(PAGE_REGISTRY["upload"])
        st.markdown(
            '<div style="display:flex;gap:1.1rem;flex-wrap:wrap;margin-top:1.1rem;color:#64748B;font-size:.79rem;font-weight:600">'
            '<span>✓ CSV & Excel upload</span><span>✓ Explainable LAUC modules</span><span>✓ Session-only data handling</span></div>',
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(
            f'<div class="hero-preview"><div class="preview-top"><span>Live analytics preview</span>'
            f'<span class="preview-dot">● {"SAMPLE DATA" if is_sample else "ACTIVE DATA"}</span></div>'
            f'<div style="font-size:.77rem;color:#64748B;margin:0 .2rem .2rem">{escape_html(dataset_name)} · updates from the current filter scope</div></div>',
            unsafe_allow_html=True,
        )
        if not preview_series.empty:
            st.plotly_chart(revenue_line_chart(preview_series, title="Monthly net revenue", height=285), width="stretch", config={"displayModeBar": False})
            if kpis:
                stat_cols = st.columns(3)
                stat_items = [
                    ("Net revenue", format_currency(kpis.get("net_revenue"))),
                    ("Unique orders", format_number(kpis.get("unique_orders"))),
                    ("Units sold", format_number(kpis.get("units_sold"), 0)),
                ]
                for col, (label, value) in zip(stat_cols, stat_items):
                    with col:
                        st.markdown(
                            f'<div style="padding:.2rem .25rem"><div style="font-size:.68rem;color:#64748B;font-weight:700">{label}</div>'
                            f'<div style="font:800 1.05rem Manrope,sans-serif;color:#14243A">{value}</div></div>',
                            unsafe_allow_html=True,
                        )
        else:
            st.info("Upload a dataset or load the sample to see the live analytics preview.")

    st.markdown('<div style="height:1px;background:#E2E8F0;margin:1.8rem 0 1rem"></div>', unsafe_allow_html=True)
    capability_cols = st.columns(4)
    for col, value, label in zip(
        capability_cols,
        ["10", "6", "CSV + XLSX", "INR"],
        ["focused views", "LAUC modules", "supported formats", "default currency"],
    ):
        with col:
            st.markdown(
                f'<div style="padding:.75rem 0"><div style="font:800 1.28rem Manrope,sans-serif;color:#14243A">{value}</div>'
                f'<div style="color:#64748B;font-size:.78rem">{label}</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div id="features" class="landing-section"></div>', unsafe_allow_html=True)
    st.markdown('<div class="page-eyebrow">Platform capabilities</div><div class="landing-section-title">From raw rows to clear decisions</div><div class="landing-section-copy">A complete, explainable workflow for exploring e-commerce performance — with every metric derived from the active dataset.</div>', unsafe_allow_html=True)
    features = [
        ("↗", "Sales performance", "Track gross and net revenue, discounts, unique orders, growth and period trends.", "sales"),
        ("▦", "Product performance", "Compare product and category contribution by revenue, volume and realized price.", "products"),
        ("◉", "Customer analysis", "Review repeat purchasing, value and spend distribution when customer IDs are available.", "customers"),
        ("⌖", "Regional analysis", "Compare city and region performance without inventing unsupported location values.", "regions"),
        ("ƒx", "Mathematical analysis", "See statistics, matrix applications, correlation, regression and discrete calculus.", "math"),
        ("▤", "Interactive reporting", "Explore responsive Plotly charts and download a filter-aware PDF or CSV summary.", "reports"),
    ]
    for start in range(0, len(features), 3):
        cols = st.columns(3, gap="medium")
        for col, feature in zip(cols, features[start : start + 3]):
            with col:
                _feature_card(*feature)

    st.markdown('<div id="analytics" class="landing-section"></div>', unsafe_allow_html=True)
    st.markdown('<div class="page-eyebrow">Simple, transparent workflow</div><div class="landing-section-title">How MarketIQ works</div><div class="landing-section-copy">Go from an uploaded file to a complete analysis without hiding the data-cleaning decisions.</div>', unsafe_allow_html=True)
    steps = [
        ("01", "Upload dataset", "Load a CSV or Excel file, or start with the labelled synthetic sample."),
        ("02", "Validate & clean", "Inspect schema, missing values, duplicates, dates and numeric fields before processing."),
        ("03", "Explore insights", "Apply shared filters and review dynamic dashboards, statistical and LAUC calculations."),
        ("04", "Generate a report", "Download a polished PDF, a filtered clean dataset or a KPI summary CSV."),
    ]
    step_cols = st.columns(4, gap="small")
    for col, (number, title, body) in zip(step_cols, steps):
        with col:
            st.markdown(f'<div class="step-card"><div class="step-number">{number}</div><h3>{title}</h3><p>{body}</p></div>', unsafe_allow_html=True)

    st.markdown('<div class="landing-section"></div>', unsafe_allow_html=True)
    preview_left, preview_right = st.columns([1.05, .95], gap="large", vertical_alignment="center")
    with preview_left:
        st.markdown('<div class="page-eyebrow">Live product preview</div><div class="landing-section-title">A real dashboard, not a mock-up</div><div class="landing-section-copy">This preview is rendered from the active MarketIQ dataset. Open the dashboard to explore its shared date, category, location and payment filters.</div>', unsafe_allow_html=True)
        if st.button("Open live dashboard", type="primary", icon=":material/space_dashboard:", key="landing_open_live_dashboard"):
            st.switch_page(PAGE_REGISTRY["overview"])
    with preview_right:
        metrics_preview = [
            {"label": "Net revenue", "value": format_currency(kpis.get("net_revenue")) if kpis else "N/A", "helper": "After discounts; refunds only if supplied"},
            {"label": "Unique orders", "value": format_number(kpis.get("unique_orders")) if kpis else "N/A", "helper": "Distinct order IDs, not line count"},
            {"label": "Average order value", "value": format_currency(kpis.get("average_order_value")) if kpis else "N/A", "helper": "Net revenue ÷ unique orders"},
        ]
        render_kpis(metrics_preview, columns=3)

    st.markdown('<div class="landing-section"></div>', unsafe_allow_html=True)
    st.markdown('<div class="page-eyebrow">LAUC in practice</div><div class="landing-section-title">Mathematics connected to business</div><div class="landing-section-copy">Each module uses actual records from the active dataset, shows the formula and explains assumptions in first-year engineering language.</div>', unsafe_allow_html=True)
    math_cards = [
        ("Σ", "Descriptive statistics", "Summarize line revenue with mean, median, mode, range, sample variance and standard deviation."),
        ("Aᵀ", "Matrices", "Build a product-by-month quantity matrix, transpose it and multiply by a price vector."),
        ("r", "Correlation", "Measure linear association between suitable numeric variables; association is not causation."),
        ("ŷ", "Regression", "Fit an explainable least-squares line to monthly sales and report R²."),
        ("Δ", "Rate of change", "Calculate month-to-month revenue change and label the rate in rupees per month."),
        ("∫", "Cumulative sales", "Use a running sum for discrete revenue and contrast it with continuous integration."),
    ]
    for start in range(0, 6, 3):
        cols = st.columns(3, gap="small")
        for col, (symbol, title, body) in zip(cols, math_cards[start : start + 3]):
            with col:
                st.markdown(f'<div class="lauc-card"><div class="math-symbol">{symbol}</div><h3>{title}</h3><p>{body}</p></div>', unsafe_allow_html=True)

    st.markdown('<div id="about" class="landing-section"></div>', unsafe_allow_html=True)
    about_left, about_right = st.columns([1.2, .8], gap="large")
    with about_left:
        st.markdown('<div class="page-eyebrow">About this project</div><div class="landing-section-title">Built for explainable analytics</div>', unsafe_allow_html=True)
        st.markdown(
            "MarketIQ is an academic e-commerce sales intelligence prototype. It focuses on a traceable data workflow: "
            "load records, review quality, process explicitly, explore calculations and export a report. It is not a shopping site, "
            "and it does not process payments, claim AI predictions or retain uploaded files on a server.",
        )
    with about_right:
        st.markdown('<div class="miq-panel"><div class="page-eyebrow">Project boundaries</div><div style="font-weight:750;color:#14243A">Practical and honest by design</div><ul style="color:#64748B;font-size:.85rem;line-height:1.75;padding-left:1.15rem"><li>Synthetic sample data is clearly labelled.</li><li>Customer analysis is aggregated.</li><li>Every insight is computed from the current scope.</li><li>Uploads are held in session memory only.</li></ul></div>', unsafe_allow_html=True)

    st.markdown('<div id="team" class="landing-section"></div>', unsafe_allow_html=True)
    st.markdown('<div class="page-eyebrow">Project information</div><div class="landing-section-title">Team & academic details</div><div class="landing-section-copy">These editable fields are intentionally placeholders. Add your own institution, course, team and faculty details before your demonstration.</div>', unsafe_allow_html=True)
    profile = st.session_state.setdefault("project_profile", {
        "institution": "Add institution name", "department": "Add department", "course": "Add course / subject",
        "academic_year": "Add academic year", "team_members": "Add team member names", "faculty_guide": "Add faculty guide",
    })
    profile_cols = st.columns(3)
    for col, (key, label) in zip(profile_cols, [("institution", "Institution"), ("department", "Department"), ("course", "Course / subject")]):
        with col:
            widget_key = f"profile_{key}"
            if widget_key not in st.session_state:
                st.session_state[widget_key] = profile.get(key, "")
            profile[key] = st.text_input(label, key=widget_key)
    profile_cols = st.columns(3)
    for col, (key, label) in zip(profile_cols, [("academic_year", "Academic year"), ("team_members", "Team members"), ("faculty_guide", "Faculty guide")]):
        with col:
            widget_key = f"profile_{key}"
            if widget_key not in st.session_state:
                st.session_state[widget_key] = profile.get(key, "")
            profile[key] = st.text_input(label, key=widget_key)
    st.session_state["project_profile"] = profile

    st.markdown(
        '<div class="footer-box"><div style="display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap;align-items:flex-start">'
        '<div><h3>MarketIQ</h3><p>Turn your e-commerce data into business intelligence.</p><p>Academic analytics prototype · Default currency INR</p></div>'
        '<div><h3>Explore</h3><p>Upload & validate · Sales · Products · Customers · Regions · LAUC analysis · Reports</p></div>'
        '<div><h3>Responsible by design</h3><p>No shopping cart, payment processing, accounts or cloud data retention.</p></div>'
        '</div><div style="border-top:1px solid rgba(255,255,255,.16);margin-top:1rem;padding-top:.8rem;color:#94A3B8;font-size:.72rem">© MarketIQ academic project · Synthetic sample data is clearly labelled</div></div>',
        unsafe_allow_html=True,
    )
    footer_links = st.columns(5)
    for col, (route, label) in zip(footer_links, [("home", "Home"), ("upload", "Upload"), ("overview", "Dashboard"), ("math", "LAUC analysis"), ("reports", "Reports")]):
        if route in PAGE_REGISTRY:
            with col:
                st.page_link(PAGE_REGISTRY[route], label=label, width="stretch")
