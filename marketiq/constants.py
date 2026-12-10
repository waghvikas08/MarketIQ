from __future__ import annotations

APP_NAME = "MarketIQ"
TAGLINE = "Turn Your E-Commerce Data Into Business Intelligence."
CURRENCY = "INR"
CURRENCY_SYMBOL = "₹"

COLORS = {
    "navy": "#14243A",
    "blue": "#2563EB",
    "background": "#F7F9FC",
    "white": "#FFFFFF",
    "teal": "#0F766E",
    "amber": "#D97706",
    "red": "#DC2626",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "blue_soft": "#EFF6FF",
    "teal_soft": "#ECFDF5",
    "amber_soft": "#FFFBEB",
}

REQUIRED_COLUMNS = ["Order ID", "Order Date", "Product Name", "Quantity", "Unit Price"]
OPTIONAL_COLUMNS = [
    "Category",
    "Discount Rate",
    "Discount Amount",
    "Customer ID",
    "City",
    "Region",
    "Payment Method",
    "Refund Amount",
]
CANONICAL_COLUMNS = REQUIRED_COLUMNS + OPTIONAL_COLUMNS

FIELD_LABELS = {
    "Order ID": "Order ID",
    "Order Date": "Order date",
    "Product Name": "Product name",
    "Category": "Category",
    "Quantity": "Quantity",
    "Unit Price": "Unit price",
    "Discount Rate": "Discount rate",
    "Discount Amount": "Discount amount",
    "Customer ID": "Customer ID",
    "City": "City",
    "Region": "Region",
    "Payment Method": "Payment method",
    "Refund Amount": "Refund amount",
}

PAGE_META = [
    ("overview", "Overview", ":material/space_dashboard:", "/"),
    ("sales", "Sales analytics", ":material/trending_up:", "/"),
    ("products", "Product analytics", ":material/category:", "/"),
    ("customers", "Customer analytics", ":material/groups:", "/"),
    ("regions", "Regional analytics", ":material/location_on:", "/"),
    ("math", "Mathematical analysis", ":material/functions:", "/"),
    ("reports", "Reports", ":material/description:", "/"),
    ("data", "Dataset management", ":material/storage:", "/"),
]

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_UPLOAD_ROWS = 200_000
