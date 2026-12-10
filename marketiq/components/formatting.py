from __future__ import annotations

import math
from datetime import date, datetime
from html import escape

import pandas as pd


def _indian_grouping(value: float, decimals: int = 0) -> str:
    negative = value < 0
    value = abs(value)
    raw = f"{value:,.{decimals}f}"
    integer, dot, fractional = raw.partition(".")
    digits = integer.replace(",", "")
    if len(digits) > 3:
        last_three = digits[-3:]
        remaining = digits[:-3]
        groups = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        integer = ",".join(groups + [last_three])
    else:
        integer = digits
    result = integer + (dot + fractional if dot else "")
    return f"-{result}" if negative else result


def format_currency(value: object, decimals: int = 0, *, symbol: str = "₹") -> str:
    if value is None or pd.isna(value):
        return "N/A"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "N/A"
    if not math.isfinite(number):
        return "N/A"
    return f"{symbol}{_indian_grouping(number, decimals)}"


def format_number(value: object, decimals: int = 0) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "N/A"
    if not math.isfinite(number):
        return "N/A"
    return _indian_grouping(number, decimals)


def format_percent(value: object, decimals: int = 1) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "N/A"
    if not math.isfinite(number):
        return "N/A"
    return f"{number:,.{decimals}f}%"


def format_compact_currency(value: object) -> str:
    if value is None or pd.isna(value):
        return "₹0"
    number = float(value)
    absolute = abs(number)
    if absolute >= 10_000_000:
        return f"₹{number / 10_000_000:.1f}Cr"
    if absolute >= 100_000:
        return f"₹{number / 100_000:.1f}L"
    if absolute >= 1_000:
        return f"₹{number / 1_000:.0f}k"
    return f"₹{number:,.0f}"


def format_date(value: object, pattern: str = "%d %b %Y") -> str:
    if value is None or pd.isna(value):
        return "—"
    try:
        return pd.Timestamp(value).strftime(pattern)
    except Exception:
        return str(value)


def escape_html(value: object) -> str:
    return escape(str(value), quote=True)
