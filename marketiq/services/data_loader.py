from __future__ import annotations

from io import BytesIO
from pathlib import Path
import re

import pandas as pd

from marketiq.constants import CANONICAL_COLUMNS, MAX_UPLOAD_BYTES, MAX_UPLOAD_ROWS, REQUIRED_COLUMNS

ROOT_DIR = Path(__file__).resolve().parents[2]
SAMPLE_PATH = ROOT_DIR / "data" / "sample_dataset.csv"


def read_sample_dataset() -> pd.DataFrame:
    """Read the bundled synthetic sample without changing its source values."""
    if not SAMPLE_PATH.exists():
        raise FileNotFoundError(f"Bundled sample dataset not found: {SAMPLE_PATH}")
    return pd.read_csv(SAMPLE_PATH, keep_default_na=True)


def read_uploaded_dataset(file_name: str, file_bytes: bytes) -> pd.DataFrame:
    """Read an in-memory CSV or XLSX upload; no uploaded file is persisted."""
    suffix = Path(file_name or "").suffix.lower()
    if suffix not in {".csv", ".xlsx"}:
        raise ValueError("Unsupported file type. Please upload a CSV (.csv) or Excel (.xlsx) file.")
    if not file_bytes:
        raise ValueError("The selected file is empty. Choose a file that contains a header row and records.")
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        limit_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        raise ValueError(f"This file is larger than the {limit_mb} MB upload limit. Please use a smaller file.")

    buffer = BytesIO(file_bytes)
    try:
        if suffix == ".csv":
            try:
                frame = pd.read_csv(buffer, encoding="utf-8-sig", low_memory=False)
            except UnicodeDecodeError:
                buffer.seek(0)
                frame = pd.read_csv(buffer, encoding="cp1252", low_memory=False)
        else:
            # openpyxl reads cell values only; workbook macros and formulas are never executed.
            frame = pd.read_excel(buffer, engine="openpyxl")
    except pd.errors.EmptyDataError as exc:
        raise ValueError("The file has no readable rows or column headers.") from exc
    except Exception as exc:
        raise ValueError("MarketIQ could not read this file. Check that it is a valid CSV or .xlsx workbook.") from exc

    if frame.empty or len(frame.columns) == 0:
        raise ValueError("The file contains no data rows. Add a header row and at least one record, then try again.")
    if len(frame) > MAX_UPLOAD_ROWS:
        raise ValueError(
            f"This file contains {len(frame):,} rows. The current demo limit is {MAX_UPLOAD_ROWS:,} rows; "
            "please split the file and upload one part at a time."
        )
    return frame


def normalize_header(value: object) -> str:
    """Normalize a column label so common spelling styles can be recognized."""
    text = str(value).strip().lower()
    text = text.replace("%", " percent ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


_ALIAS_GROUPS = {
    "Order ID": [
        "order id", "order number", "order no", "order #", "ord id", "transaction id", "transaction number",
        "invoice id", "invoice number", "sale id",
    ],
    "Order Date": ["order date", "date", "purchase date", "transaction date", "sale date", "created at"],
    "Customer ID": ["customer id", "customer number", "customer no", "client id", "buyer id"],
    "Product Name": ["product name", "product", "item name", "item", "sku name", "product title"],
    "Category": ["category", "product category", "product type", "department"],
    "Quantity": ["quantity", "qty", "units", "units sold", "item quantity"],
    "Unit Price": ["unit price", "price per unit", "selling price", "price"],
    "Discount Rate": [
        "discount rate", "discount percent", "discount percentage", "discount pct",
        "discount rate percent",
    ],
    "Discount Amount": ["discount amount", "discount value", "line discount", "discount inr"],
    "City": ["city", "town", "municipality"],
    "Region": ["region", "state", "province", "territory", "sales region"],
    "Payment Method": ["payment method", "payment type", "payment", "tender type"],
    "Refund Amount": ["refund amount", "refunds", "refund value", "return amount"],
}

_ALIAS_TO_CANONICAL = {
    normalize_header(alias): canonical
    for canonical, aliases in _ALIAS_GROUPS.items()
    for alias in aliases
}


def canonicalize_columns(
    frame: pd.DataFrame,
    manual_mapping: dict[str, str] | None = None,
) -> tuple[pd.DataFrame, dict[str, str]]:
    """Return a copy with recognized fields mapped to MarketIQ's canonical labels.

    `manual_mapping` maps a canonical label to a source column name. It is used
    only for fields the automatic alias matcher could not identify.
    """
    if frame is None:
        return pd.DataFrame(), {}
    result = frame.copy(deep=True)
    result.columns = [str(column).strip() for column in result.columns]
    original_columns = list(result.columns)
    rename: dict[str, str] = {}
    resolved: dict[str, str] = {}

    for canonical, source in (manual_mapping or {}).items():
        if source in result.columns and canonical in CANONICAL_COLUMNS:
            if source != canonical and canonical not in result.columns:
                rename[source] = canonical
                resolved[canonical] = source

    result = result.rename(columns=rename)
    for column in result.columns:
        if column in _ALIAS_GROUPS:
            resolved.setdefault(column, column)
            continue
        target = _ALIAS_TO_CANONICAL.get(normalize_header(column))
        if target and target not in result.columns and target not in rename.values():
            rename[column] = target
            resolved[target] = column

    result = result.rename(columns=rename)
    for canonical in CANONICAL_COLUMNS:
        if canonical in result.columns:
            resolved.setdefault(canonical, canonical)

    # Keep a deterministic source mapping for the upload screen.
    resolved = {key: value for key, value in resolved.items() if key in result.columns}
    result.attrs["source_column_mapping"] = resolved
    result.attrs["source_columns"] = original_columns
    return result, resolved


def missing_required_columns(frame: pd.DataFrame) -> list[str]:
    return [column for column in REQUIRED_COLUMNS if column not in frame.columns]
