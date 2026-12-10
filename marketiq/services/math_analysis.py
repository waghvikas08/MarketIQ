from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from marketiq.services.calculations import time_series, with_line_metrics


def descriptive_statistics(values: pd.Series | list[float]) -> dict[str, Any]:
    series = pd.to_numeric(pd.Series(values), errors="coerce").dropna()
    if series.empty:
        return {"count": 0, "mean": None, "median": None, "mode": [], "min": None, "max": None, "range": None, "variance": None, "std_dev": None}
    mode_values = series.mode(dropna=True).tolist()
    variance = float(series.var(ddof=1)) if len(series) > 1 else None
    std_dev = float(series.std(ddof=1)) if len(series) > 1 else None
    minimum, maximum = float(series.min()), float(series.max())
    return {
        "count": int(series.count()),
        "mean": float(series.mean()),
        "median": float(series.median()),
        "mode": mode_values[:5],
        "min": minimum,
        "max": maximum,
        "range": maximum - minimum,
        "variance": variance,
        "std_dev": std_dev,
        "variance_method": "Sample variance (n − 1 denominator)",
    }


def product_month_matrix(frame: pd.DataFrame, product_limit: int = 8, month_limit: int = 6) -> dict[str, Any]:
    data = with_line_metrics(frame)
    empty = {
        "matrix": pd.DataFrame(), "transpose": pd.DataFrame(), "gram_matrix": pd.DataFrame(),
        "revenue_by_month": pd.DataFrame(), "products": [], "months": [], "price_vector": np.array([]),
        "dimensions": (0, 0), "multiplication_dimensions": "Not available",
    }
    if data.empty or "Product Name" not in data or "Order Date" not in data:
        return empty
    data = data.dropna(subset=["Product Name", "Order Date"]).copy()
    if data.empty:
        return empty
    data["Month"] = pd.to_datetime(data["Order Date"]).dt.to_period("M").astype(str)
    product_rank = data.groupby("Product Name")["Quantity"].sum().sort_values(ascending=False)
    products = product_rank.head(product_limit).index.tolist()
    months = sorted(data["Month"].unique().tolist())[-month_limit:]
    scoped = data.loc[data["Product Name"].isin(products) & data["Month"].isin(months)]
    matrix = scoped.pivot_table(index="Product Name", columns="Month", values="Quantity", aggfunc="sum", fill_value=0)
    matrix = matrix.reindex(index=products, columns=months, fill_value=0).astype(float)
    q = matrix.to_numpy(dtype=float)
    transpose_array = q.T
    gram_array = q @ q.T

    # One base unit-price estimate per product; Q^T p gives gross revenue by period.
    if not scoped.empty:
        weighted_prices = (scoped["Unit Price"] * scoped["Quantity"]).groupby(scoped["Product Name"]).sum()
        product_units = scoped.groupby("Product Name")["Quantity"].sum()
        price_by_product = weighted_prices.div(product_units.where(product_units.ne(0))).fillna(0.0)
    else:
        price_by_product = pd.Series(dtype=float)
    price_vector = np.array([float(price_by_product.get(product, 0.0)) for product in products], dtype=float)
    gross_revenue = transpose_array @ price_vector
    revenue_by_month = pd.DataFrame({"Month": months, "Gross Revenue (Qᵀ × p)": gross_revenue})
    transpose = pd.DataFrame(transpose_array, index=months, columns=products)
    gram = pd.DataFrame(gram_array, index=products, columns=products)
    return {
        "matrix": matrix,
        "transpose": transpose,
        "gram_matrix": gram,
        "revenue_by_month": revenue_by_month,
        "products": products,
        "months": months,
        "price_vector": price_vector,
        "dimensions": (int(q.shape[0]), int(q.shape[1])),
        "multiplication_dimensions": f"({q.shape[1]} × {q.shape[0]}) · ({q.shape[0]} × 1) = ({q.shape[1]} × 1)",
        "gram_dimensions": f"({q.shape[0]} × {q.shape[1]}) · ({q.shape[1]} × {q.shape[0]}) = ({q.shape[0]} × {q.shape[0]})",
    }


def pearson_correlation(frame: pd.DataFrame, x_column: str, y_column: str) -> dict[str, Any]:
    data = frame[[x_column, y_column]].copy()
    data[x_column] = pd.to_numeric(data[x_column], errors="coerce")
    data[y_column] = pd.to_numeric(data[y_column], errors="coerce")
    data = data.replace([np.inf, -np.inf], np.nan).dropna()
    result: dict[str, Any] = {"available": False, "observations": int(len(data)), "x_column": x_column, "y_column": y_column}
    if len(data) < 3:
        result["reason"] = "At least three paired, valid observations are needed to calculate Pearson correlation."
        return result
    if data[x_column].nunique() < 2 or data[y_column].nunique() < 2:
        result["reason"] = "Correlation is undefined because one selected variable has no variation."
        return result
    coefficient = float(data[x_column].corr(data[y_column], method="pearson"))
    if not np.isfinite(coefficient):
        result["reason"] = "A valid correlation coefficient could not be calculated for these values."
        return result
    absolute = abs(coefficient)
    strength = "very weak" if absolute < 0.2 else "weak" if absolute < 0.4 else "moderate" if absolute < 0.7 else "strong"
    direction = "positive" if coefficient > 0 else "negative" if coefficient < 0 else "no linear"
    result.update({
        "available": True,
        "coefficient": coefficient,
        "strength": strength,
        "direction": direction,
        "data": data,
        "interpretation": f"The selected variables have a {strength} {direction} linear association in these observations. Correlation does not prove causation.",
    })
    return result


def monthly_regression(frame: pd.DataFrame) -> dict[str, Any]:
    series = time_series(frame, "MS", metric="Line Net Revenue")
    if series.empty:
        return {"available": False, "reason": "No dated sales observations are available for a monthly trend."}
    series = series.copy()
    x = np.arange(len(series), dtype=float)
    y = pd.to_numeric(series["Net Revenue"], errors="coerce").to_numpy(dtype=float)
    valid = np.isfinite(x) & np.isfinite(y)
    x, y = x[valid], y[valid]
    series = series.loc[valid].reset_index(drop=True)
    if len(y) < 3:
        return {"available": False, "reason": "At least three monthly observations are needed for a useful trend fit."}
    slope, intercept = np.polyfit(x, y, 1)
    fitted = slope * x + intercept
    total_variation = float(np.sum((y - np.mean(y)) ** 2))
    residual = float(np.sum((y - fitted) ** 2))
    r_squared = 1 - residual / total_variation if total_variation > 0 else None
    series["Period Index"] = x.astype(int)
    series["Fitted Revenue"] = fitted
    return {
        "available": True,
        "slope": float(slope),
        "intercept": float(intercept),
        "r_squared": float(r_squared) if r_squared is not None and np.isfinite(r_squared) else None,
        "observations": int(len(y)),
        "series": series,
        "equation": f"Revenue = {slope:,.2f} × t + {intercept:,.2f}",
        "interpretation": "The slope describes the fitted change in monthly revenue per month within the observed data. It is a trend summary, not a guaranteed forecast.",
    }


def rate_of_change(frame: pd.DataFrame) -> pd.DataFrame:
    series = time_series(frame, "MS", metric="Line Net Revenue")
    if series.empty:
        return pd.DataFrame(columns=["Month", "Net Revenue", "Change in Revenue", "Rate (₹ / month)"])
    series = series.copy()
    series["Change in Revenue"] = series["Net Revenue"].diff()
    series["Rate (₹ / month)"] = series["Change in Revenue"]  # Consecutive monthly buckets have Δt = 1 month.
    series["Month"] = pd.to_datetime(series["Order Date"]).dt.strftime("%b %Y")
    return series[["Month", "Net Revenue", "Change in Revenue", "Rate (₹ / month)"]]


def cumulative_revenue(frame: pd.DataFrame) -> pd.DataFrame:
    series = time_series(frame, "MS", metric="Line Net Revenue")
    if series.empty:
        return pd.DataFrame(columns=["Order Date", "Net Revenue", "Cumulative Revenue"])
    series = series.copy()
    series["Cumulative Revenue"] = series["Net Revenue"].cumsum()
    return series[["Order Date", "Net Revenue", "Cumulative Revenue"]]


def numeric_analysis_columns(frame: pd.DataFrame) -> list[str]:
    data = with_line_metrics(frame)
    candidates = ["Discount Rate", "Unit Price", "Quantity", "Line Gross Sales", "Line Net Revenue"]
    available = []
    for column in candidates:
        if column in data:
            numeric = pd.to_numeric(data[column], errors="coerce")
            if numeric.notna().sum() >= 3 and numeric.nunique(dropna=True) > 1:
                available.append(column)
    return available
