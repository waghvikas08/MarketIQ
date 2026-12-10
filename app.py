from __future__ import annotations

import streamlit as st

from marketiq.components.navigation import set_page_registry
from marketiq.components.theme import inject_theme
from marketiq.state import initialize_state

st.set_page_config(
    page_title="MarketIQ · Sales Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "About": "MarketIQ is an academic e-commerce analytics prototype. It turns sales data into clear metrics, mathematical analysis and downloadable reports.",
    },
)

inject_theme()
initialize_state()

# Streamlit supports one path segment per page (not nested /app/overview paths).
# The app uses /app-overview, /app-sales, etc. as working single-segment equivalents.
PAGE_REGISTRY = {
    "home": st.Page("pages/home.py", title="Home", icon=":material/home:", url_path="home", default=True),
    "upload": st.Page("pages/upload.py", title="Upload dataset", icon=":material/upload_file:", url_path="upload"),
    "overview": st.Page("pages/overview.py", title="Overview", icon=":material/space_dashboard:", url_path="app-overview"),
    "sales": st.Page("pages/sales.py", title="Sales analytics", icon=":material/trending_up:", url_path="app-sales"),
    "products": st.Page("pages/products.py", title="Product analytics", icon=":material/category:", url_path="app-products"),
    "customers": st.Page("pages/customers.py", title="Customer analytics", icon=":material/groups:", url_path="app-customers"),
    "regions": st.Page("pages/regions.py", title="Regional analytics", icon=":material/location_on:", url_path="app-regions"),
    "math": st.Page("pages/math.py", title="Mathematical analysis", icon=":material/functions:", url_path="app-math"),
    "reports": st.Page("pages/reports.py", title="Reports", icon=":material/description:", url_path="app-reports"),
    "data": st.Page("pages/data.py", title="Dataset management", icon=":material/storage:", url_path="app-data"),
}
set_page_registry(PAGE_REGISTRY)

current_page = st.navigation(list(PAGE_REGISTRY.values()), position="hidden")
current_page.run()
