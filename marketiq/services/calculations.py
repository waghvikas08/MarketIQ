from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd


def safe_divide(numerator: float | int | None, denominator: float | int | None) -> float | None:
    if numerator is None or denominator is None:
        return None
    try:
        denominator = float(denominator)
        numerator = float(numerator)
    except (TypeError, ValueError):
        return None
    if not np.isfinite(denominator) or not np.isfinite(numerator) or denominator == 0:
        return None
    result = numerator / denominator
    return float(result) if np.isfinite(result) else None


def has_discount_data(frame: pd.DataFrame) -> bool:
    return any(column in frame and frame[column].notna().any() for column in ["Discount Rate", "Discount Amount"])


def with_line_metrics(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with consistent line-level gross, discount and net calculations."""
    data = frame.copy(deep=True)
    if "Quantity" not in data or "Unit Price" not in data:
        return data
    quantity = pd.to_numeric(data["Quantity"], errors="coerce")
    unit_price = pd.to_numeric(data["Unit Price"], errors="coerce")
    gross = quantity * unit_price
    if "Line Gross Sales" not in data:
        data["Line Gross Sales"] = gross
    if "Line Discount Amount" not in data:
        if "Discount Amount" in data and data["Discount Amount"].notna().any():
            discount = pd.to_numeric(data["Discount Amount"], errors="coerce").fillna(0.0)
        elif "Discount Rate" in data and data["Discount Rate"].notna().any():
            discount = gross * pd.to_numeric(data["Discount Rate"], errors="coerce").fillna(0.0)
        else:
            discount = pd.Series(0.0, index=data.index)
        data["Line Discount Amount"] = discount
    if "Line Net Sales" not in data:
        data["Line Net Sales"] = gross - pd.to_numeric(data["Line Discount Amount"], errors="coerce").fillna(0.0)
    if "Line Refund Amount" not in data:
        refund = pd.to_numeric(data.get("Refund Amount", pd.Series(0.0, index=data.index)), errors="coerce").fillna(0.0)
        data["Line Refund Amount"] = refund
    if "Line Net Revenue" not in data:
        data["Line Net Revenue"] = data["Line Net Sales"] - data["Line Refund Amount"]
    return data


def calculate_kpis(frame: pd.DataFrame, discount_available: bool | None = None) -> dict[str, Any]:
    data = with_line_metrics(frame)
    gross = float(data["Line Gross Sales"].sum()) if len(data) else 0.0
    discount_exists = has_discount_data(data) if discount_available is None else bool(discount_available)
    discount = float(data["Line Discount Amount"].sum()) if discount_exists and len(data) else (0.0 if discount_exists else None)
    net_sales = gross - (discount or 0.0)
    refunds = float(data["Line Refund Amount"].sum()) if "Refund Amount" in data.columns and data["Refund Amount"].notna().any() else 0.0
    net_revenue = net_sales - refunds
    unique_orders = int(data["Order ID"].dropna().nunique()) if "Order ID" in data else 0
    units = float(pd.to_numeric(data["Quantity"], errors="coerce").fillna(0).sum()) if "Quantity" in data else 0.0
    aov = safe_divide(net_revenue, unique_orders)
    asp = safe_divide(net_revenue, units)
    return {
        "gross_sales": gross,
        "discount_amount": discount,
        "net_sales": float(net_sales),
        "refund_amount": refunds if refunds else (None if "Refund Amount" not in data else 0.0),
        "net_revenue": float(net_revenue),
        "unique_orders": unique_orders,
        "units_sold": units,
        "average_order_value": aov,
        "average_selling_price": asp,
        "order_lines": int(len(data)),
        "discount_available": discount_exists,
        "refund_available": bool("Refund Amount" in data.columns and data["Refund Amount"].notna().any()),
    }


def _selected_values(values: Any) -> list[Any]:
    if values is None:
        return []
    if isinstance(values, (str, bytes)):
        return [values]
    return list(values)


def apply_non_date_filters(frame: pd.DataFrame, filters: dict[str, Any] | None = None) -> pd.DataFrame:
    filters = filters or {}
    data = frame.copy(deep=False)
    for filter_key, column in [("categories", "Category"), ("locations", "Location"), ("payment_methods", "Payment Method")]:
        selected = _selected_values(filters.get(filter_key))
        if not selected:
            continue
        if filter_key == "locations":
            geo = location_series(data)
            data = data.loc[geo.isin(selected)]
        elif column in data:
            data = data.loc[data[column].fillna("Not provided").astype(str).isin(selected)]
    return data


def location_series(frame: pd.DataFrame) -> pd.Series:
    city = frame["City"].astype("string").str.strip() if "City" in frame else pd.Series(pd.NA, index=frame.index, dtype="string")
    region = frame["Region"].astype("string").str.strip() if "Region" in frame else pd.Series(pd.NA, index=frame.index, dtype="string")
    if "City" in frame and "Region" in frame:
        result = city.where(city.notna() & city.ne(""), region)
        both = city.notna() & city.ne("") & region.notna() & region.ne("") & city.ne(region)
        result.loc[both] = city.loc[both] + " · " + region.loc[both]
        return result.fillna("Not provided").astype(str)
    if "City" in frame:
        return city.fillna("Not provided").astype(str)
    if "Region" in frame:
        return region.fillna("Not provided").astype(str)
    return pd.Series("Not provided", index=frame.index, dtype="string")


def apply_filters(frame: pd.DataFrame, filters: dict[str, Any] | None = None) -> pd.DataFrame:
    filters = filters or {}
    data = apply_non_date_filters(frame, filters)
    date_range = filters.get("date_range")
    if date_range and "Order Date" in data and len(date_range) == 2:
        start, end = date_range
        if start is not None and end is not None:
            start_ts = pd.Timestamp(start)
            end_exclusive = pd.Timestamp(end) + pd.Timedelta(days=1)
            order_date = pd.to_datetime(data["Order Date"], errors="coerce")
            data = data.loc[(order_date >= start_ts) & (order_date < end_exclusive)]
    return data.copy()


def _group_metrics(frame: pd.DataFrame, group_col: str) -> pd.DataFrame:
    data = with_line_metrics(frame)
    if group_col == "Location":
        groups = location_series(data)
    elif group_col in data:
        groups = data[group_col].fillna("Not provided").astype(str)
    else:
        return pd.DataFrame()
    data = data.assign(_group=groups)
    result = data.groupby("_group", dropna=False).agg(
        Net_Revenue=("Line Net Revenue", "sum"),
        Net_Sales=("Line Net Sales", "sum"),
        Gross_Sales=("Line Gross Sales", "sum"),
        Discount_Amount=("Line Discount Amount", "sum"),
        Units_Sold=("Quantity", "sum"),
        Unique_Orders=("Order ID", "nunique"),
        Product_Count=("Product Name", "nunique"),
    ).reset_index().rename(columns={"_group": group_col})
    result["Contribution (%)"] = result["Net_Revenue"].map(lambda value: safe_divide(value * 100, result["Net_Revenue"].sum()))
    result["Average Selling Price"] = result.apply(lambda row: safe_divide(row["Net_Revenue"], row["Units_Sold"]), axis=1)
    return result


def category_summary(frame: pd.DataFrame) -> pd.DataFrame:
    return _group_metrics(frame, "Category")


def regional_summary(frame: pd.DataFrame) -> pd.DataFrame:
    return _group_metrics(frame, "Location")


def product_summary(frame: pd.DataFrame) -> pd.DataFrame:
    data = with_line_metrics(frame)
    if "Product Name" not in data or data.empty:
        return pd.DataFrame()
    result = data.groupby("Product Name", dropna=False).agg(
        Net_Revenue=("Line Net Revenue", "sum"),
        Net_Sales=("Line Net Sales", "sum"),
        Gross_Sales=("Line Gross Sales", "sum"),
        Discount_Amount=("Line Discount Amount", "sum"),
        Units_Sold=("Quantity", "sum"),
        Unique_Orders=("Order ID", "nunique"),
        Category=("Category", "first") if "Category" in data else ("Product Name", "first"),
    ).reset_index()
    if "Category" not in data:
        result["Category"] = "Not provided"
    result["Contribution (%)"] = result["Net_Revenue"].map(lambda value: safe_divide(value * 100, result["Net_Revenue"].sum()))
    result["Average Selling Price"] = result.apply(lambda row: safe_divide(row["Net_Revenue"], row["Units_Sold"]), axis=1)
    return result.sort_values("Net_Revenue", ascending=False).reset_index(drop=True)


def time_series(frame: pd.DataFrame, frequency: str = "MS", *, metric: str = "Line Net Revenue") -> pd.DataFrame:
    data = with_line_metrics(frame)
    if data.empty or "Order Date" not in data:
        return pd.DataFrame(columns=["Order Date", "Net Revenue", "Orders", "Units Sold"])
    if metric not in data:
        metric = "Line Net Revenue"
    data = data.dropna(subset=["Order Date"]).copy()
    if data.empty:
        return pd.DataFrame(columns=["Order Date", "Net Revenue", "Orders", "Units Sold"])
    data["Order Date"] = pd.to_datetime(data["Order Date"], errors="coerce")
    grouped = data.groupby(pd.Grouper(key="Order Date", freq=frequency)).agg(
        Net_Revenue=(metric, "sum"),
        Gross_Sales=("Line Gross Sales", "sum"),
        Net_Sales=("Line Net Sales", "sum"),
        Discount_Amount=("Line Discount Amount", "sum"),
        Orders=("Order ID", "nunique"),
        Units_Sold=("Quantity", "sum"),
    )
    if grouped.empty:
        return pd.DataFrame(columns=["Order Date", "Net Revenue", "Orders", "Units Sold"])
    grouped = grouped.asfreq(frequency, fill_value=0)
    grouped.index.name = "Order Date"
    return grouped.reset_index().rename(columns={"Net_Revenue": "Net Revenue", "Gross_Sales": "Gross Sales", "Net_Sales": "Net Sales", "Discount_Amount": "Discount Amount", "Units_Sold": "Units Sold"})


def quarterly_summary(frame: pd.DataFrame) -> pd.DataFrame:
    quarterly = time_series(frame, "QS")
    if quarterly.empty:
        return quarterly
    quarterly["Quarter"] = pd.to_datetime(quarterly["Order Date"]).dt.to_period("Q").astype(str)
    return quarterly


def period_comparison(
    full_frame: pd.DataFrame,
    filters: dict[str, Any] | None,
    *,
    metric_key: str = "net_revenue",
) -> dict[str, Any]:
    filters = filters or {}
    date_range = filters.get("date_range")
    if not date_range or len(date_range) != 2 or date_range[0] is None or date_range[1] is None or "Order Date" not in full_frame:
        return {"available": False, "reason": "Choose a valid date range to compare periods."}
    start, end = pd.Timestamp(date_range[0]).normalize(), pd.Timestamp(date_range[1]).normalize()
    if end < start:
        return {"available": False, "reason": "The selected date range is invalid."}
    duration_days = (end - start).days + 1
    previous_end = start - pd.Timedelta(days=1)
    previous_start = previous_end - pd.Timedelta(days=duration_days - 1)

    non_date = apply_non_date_filters(full_frame, filters)
    dates = pd.to_datetime(non_date["Order Date"], errors="coerce")
    current_df = non_date.loc[(dates >= start) & (dates < end + pd.Timedelta(days=1))]
    previous_df = non_date.loc[(dates >= previous_start) & (dates < previous_end + pd.Timedelta(days=1))]

    all_dates = pd.to_datetime(full_frame["Order Date"], errors="coerce").dropna()
    if all_dates.empty or previous_start < all_dates.min().normalize():
        return {
            "available": False,
            "reason": "Not enough earlier history in this dataset for an equal-length previous-period comparison.",
            "current": calculate_kpis(current_df),
            "previous_start": previous_start.date(),
            "previous_end": previous_end.date(),
        }
    current = calculate_kpis(current_df)
    previous = calculate_kpis(previous_df)
    current_value = current.get(metric_key)
    previous_value = previous.get(metric_key)
    difference = (current_value or 0.0) - (previous_value or 0.0) if current_value is not None and previous_value is not None else None
    growth = safe_divide(difference * 100, previous_value) if difference is not None and previous_value not in (None, 0) else None
    return {
        "available": True,
        "current": current,
        "previous": previous,
        "difference": difference,
        "growth_percent": growth,
        "current_start": start.date(),
        "current_end": end.date(),
        "previous_start": previous_start.date(),
        "previous_end": previous_end.date(),
        "zero_baseline": previous_value == 0,
    }


def recent_lines(frame: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    data = with_line_metrics(frame)
    if data.empty:
        return pd.DataFrame()
    columns = [column for column in ["Order ID", "Order Date", "Product Name", "Category", "Quantity", "Line Net Revenue", "City", "Region"] if column in data]
    result = data.sort_values("Order Date", ascending=False).loc[:, columns].head(limit).copy()
    result = result.rename(columns={"Line Net Revenue": "Net Revenue"})
    return result


def build_filter_options(frame: pd.DataFrame) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {"categories": [], "locations": [], "payment_methods": []}
    if "Category" in frame:
        result["categories"] = sorted(frame["Category"].dropna().astype(str).unique().tolist())
    if ("City" in frame) or ("Region" in frame):
        result["locations"] = sorted(value for value in location_series(frame).unique().tolist() if value != "Not provided")
    if "Payment Method" in frame:
        result["payment_methods"] = sorted(frame["Payment Method"].dropna().astype(str).unique().tolist())
    return result


def format_date_range(date_range: tuple[Any, Any] | list[Any] | None) -> str:
    if not date_range or len(date_range) < 2 or date_range[0] is None or date_range[1] is None:
        return "All available dates"
    start, end = date_range[:2]
    return f"{pd.Timestamp(start).strftime('%d %b %Y')} – {pd.Timestamp(end).strftime('%d %b %Y')}"
