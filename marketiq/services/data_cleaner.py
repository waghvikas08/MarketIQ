from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from marketiq.constants import CANONICAL_COLUMNS, REQUIRED_COLUMNS
from marketiq.services.data_loader import canonicalize_columns, missing_required_columns


def _blank_to_na(series: pd.Series) -> pd.Series:
    result = series.copy()
    if pd.api.types.is_object_dtype(result) or pd.api.types.is_string_dtype(result):
        result = result.replace(r"^\s*$", pd.NA, regex=True)
    return result


def _numeric_values(series: pd.Series, *, percent_strings: bool = False) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Parse user-supplied numeric values without silently turning errors into zero.

    Returns (values, invalid_nonblank_mask, explicit_percent_mask). Currency
    symbols and thousands separators are supported for prices and amounts.
    """
    source = _blank_to_na(series)
    text = source.astype("string").str.strip()
    explicit_percent = text.str.endswith("%", na=False)
    cleaned = (
        text.str.replace(r"(?i)INR|RS\.?|₹|\$|€|£", "", regex=True)
        .str.replace(",", "", regex=False)
        .str.replace("%", "", regex=False)
        .str.replace(r"\s+", "", regex=True)
    )
    values = pd.to_numeric(cleaned, errors="coerce").astype("float64")
    if percent_strings:
        values.loc[explicit_percent] = values.loc[explicit_percent] / 100.0
    invalid = source.notna() & values.isna()
    return values, invalid, explicit_percent


def _normalize_discount_rate(series: pd.Series) -> tuple[pd.Series, pd.Series, int]:
    values, invalid_text, explicit_percent = _numeric_values(series, percent_strings=True)
    # Accept both 0.10 and 10 as a 10% discount; values over 100% are invalid.
    implied_percent = values.gt(1) & values.le(100) & ~explicit_percent
    values.loc[implied_percent] = values.loc[implied_percent] / 100.0
    invalid_range = values.notna() & ((values < 0) | (values > 1))
    invalid = invalid_text | invalid_range
    values.loc[invalid] = np.nan
    return values, invalid, int((implied_percent | explicit_percent).sum())


def _numeric_for_report(frame: pd.DataFrame, column: str, *, discount: bool = False) -> tuple[pd.Series, pd.Series, int]:
    if column not in frame.columns:
        return pd.Series(np.nan, index=frame.index, dtype="float64"), pd.Series(False, index=frame.index), 0
    if discount:
        return _normalize_discount_rate(frame[column])
    values, invalid, explicit_percent = _numeric_values(frame[column])
    return values, invalid, int(explicit_percent.sum())


def inspect_quality(frame: pd.DataFrame) -> dict[str, Any]:
    """Compute a transparent pre-cleaning quality report from a canonical frame."""
    view = frame.copy(deep=True)
    view = view.replace(r"^\s*$", pd.NA, regex=True)
    rows = int(len(view))
    required_missing = missing_required_columns(view)
    missing_by_column = {str(col): int(view[col].isna().sum()) for col in view.columns}
    missing_total = int(sum(missing_by_column.values()))
    duplicate_columns = [column for column in CANONICAL_COLUMNS if column in view.columns]
    duplicate_view = view.loc[:, duplicate_columns] if duplicate_columns else view
    duplicate_rows = int(duplicate_view.duplicated().sum()) if rows else 0

    if "Order Date" in view:
        parsed_dates = pd.to_datetime(view["Order Date"], errors="coerce")
        invalid_dates = int((view["Order Date"].notna() & parsed_dates.isna()).sum())
        missing_dates = int(view["Order Date"].isna().sum())
    else:
        invalid_dates = 0
        missing_dates = rows

    if "Quantity" in view:
        quantity, invalid_qty_text, _ = _numeric_values(view["Quantity"])
        invalid_qty = int((invalid_qty_text | (quantity.notna() & quantity.le(0))).sum())
        missing_qty = int(view["Quantity"].isna().sum())
        non_numeric_qty = int(invalid_qty_text.sum())
        non_positive_qty = int((quantity.notna() & quantity.le(0)).sum())
    else:
        invalid_qty = missing_qty = non_numeric_qty = non_positive_qty = 0

    if "Unit Price" in view:
        price, invalid_price_text, _ = _numeric_values(view["Unit Price"])
        invalid_price = int((invalid_price_text | (price.notna() & price.lt(0))).sum())
        missing_price = int(view["Unit Price"].isna().sum())
        non_numeric_price = int(invalid_price_text.sum())
        negative_price = int((price.notna() & price.lt(0)).sum())
    else:
        invalid_price = missing_price = non_numeric_price = negative_price = 0

    if "Discount Rate" in view:
        rate, invalid_rate, percent_converted = _normalize_discount_rate(view["Discount Rate"])
        missing_rate = int(view["Discount Rate"].isna().sum())
        invalid_discount = int(invalid_rate.sum())
    else:
        rate = pd.Series(np.nan, index=view.index, dtype="float64")
        missing_rate = invalid_discount = percent_converted = 0

    if "Discount Amount" in view:
        amount, invalid_amount_text, _ = _numeric_values(view["Discount Amount"])
        invalid_amount = invalid_amount_text | (amount.notna() & amount.lt(0))
        if "Quantity" in view and "Unit Price" in view:
            gross_quality = quantity * price
            invalid_amount = invalid_amount | (amount.notna() & gross_quality.notna() & amount.gt(gross_quality))
        invalid_discount_amount = int(invalid_amount.sum())
        missing_discount_amount = int(view["Discount Amount"].isna().sum())
    else:
        invalid_discount_amount = missing_discount_amount = 0

    if "Refund Amount" in view:
        refund_values, invalid_refund_text, _ = _numeric_values(view["Refund Amount"])
        invalid_refund_amount = int((invalid_refund_text | (refund_values.notna() & refund_values.lt(0))).sum())
        missing_refund_amount = int(view["Refund Amount"].isna().sum())
    else:
        invalid_refund_amount = missing_refund_amount = 0

    order_id_missing = int(view["Order ID"].isna().sum()) if "Order ID" in view else rows
    product_missing = int(view["Product Name"].isna().sum()) if "Product Name" in view else rows
    ignored_columns = [str(col) for col in view.columns if col not in CANONICAL_COLUMNS]
    type_map = {str(col): str(dtype) for col, dtype in view.dtypes.items()}
    source_mapping = dict(frame.attrs.get("source_column_mapping", {}))

    issue_masks = []
    if "Order ID" in view:
        issue_masks.append(view["Order ID"].isna())
    if "Product Name" in view:
        issue_masks.append(view["Product Name"].isna())
    if "Order Date" in view:
        issue_masks.append(view["Order Date"].isna() | pd.to_datetime(view["Order Date"], errors="coerce").isna())
    if "Quantity" in view:
        issue_masks.append(view["Quantity"].isna() | quantity.isna() | quantity.le(0))
    if "Unit Price" in view:
        issue_masks.append(view["Unit Price"].isna() | price.isna() | price.lt(0))
    if issue_masks and rows:
        row_issues = np.logical_or.reduce([mask.to_numpy(dtype=bool) for mask in issue_masks])
        rows_with_required_issues = int(row_issues.sum())
    else:
        rows_with_required_issues = 0
    if rows:
        missing_any_mask = view.isna().any(axis=1)
        rows_with_missing = int(missing_any_mask.sum())
    else:
        rows_with_missing = 0

    return {
        "input_rows": rows,
        "column_count": int(len(view.columns)),
        "missing_required_columns": required_missing,
        "missing_total": missing_total,
        "missing_by_column": missing_by_column,
        "rows_with_missing_values": rows_with_missing,
        "duplicate_rows": duplicate_rows,
        "invalid_dates": invalid_dates,
        "missing_dates": missing_dates,
        "invalid_quantities": invalid_qty,
        "non_numeric_quantities": non_numeric_qty,
        "non_positive_quantities": non_positive_qty,
        "missing_quantities": missing_qty,
        "invalid_prices": invalid_price,
        "non_numeric_prices": non_numeric_price,
        "negative_prices": negative_price,
        "missing_prices": missing_price,
        "invalid_discount_rates": invalid_discount,
        "missing_discount_rates": missing_rate,
        "invalid_discount_amounts": invalid_discount_amount,
        "missing_discount_amounts": missing_discount_amount,
        "invalid_refund_amounts": invalid_refund_amount,
        "missing_refund_amounts": missing_refund_amount,
        "discount_percent_values_normalized": percent_converted,
        "missing_order_ids": order_id_missing,
        "missing_product_names": product_missing,
        "rows_with_required_issues": rows_with_required_issues,
        "detected_types": type_map,
        "field_mapping": source_mapping,
        "ignored_columns": ignored_columns,
        "discount_available": bool(
            ("Discount Rate" in view.columns and rate.notna().any())
            or ("Discount Amount" in view.columns and view["Discount Amount"].notna().any())
        ),
        "refund_available": bool("Refund Amount" in view.columns and view["Refund Amount"].notna().any()),
    }


def process_dataset(
    raw_frame: pd.DataFrame,
    manual_mapping: dict[str, str] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Create the cleaned working dataset while leaving the supplied source intact."""
    if raw_frame is None or raw_frame.empty:
        raise ValueError("The dataset is empty. Upload a file with at least one data row.")
    canonical, mapping = canonicalize_columns(raw_frame, manual_mapping)
    quality = inspect_quality(canonical)
    missing = quality["missing_required_columns"]
    if missing:
        needed = ", ".join(missing)
        raise ValueError(
            f"Required columns are missing: {needed}. Use the column-mapping controls to connect your source headers "
            "to Order ID, Order Date, Product Name, Quantity and Unit Price."
        )

    # Only recognized schema fields are used in the active working dataset.
    recognized = [column for column in CANONICAL_COLUMNS if column in canonical.columns]
    work = canonical.loc[:, recognized].copy(deep=True)
    work = work.replace(r"^\s*$", pd.NA, regex=True)
    original_count = int(len(work))
    missing_cell_indices = set(work.index[work.isna().any(axis=1)].tolist())

    # Whole-row duplicates are removed transparently; repeated Order IDs are valid order lines.
    duplicate_mask = work.duplicated(keep="first")
    duplicate_indices = set(work.index[duplicate_mask].tolist())
    duplicates_removed = int(duplicate_mask.sum())
    work = work.loc[~duplicate_mask].copy()

    work["Order ID"] = work["Order ID"].astype("string").str.strip().replace("", pd.NA)
    work["Product Name"] = work["Product Name"].astype("string").str.strip().replace("", pd.NA)
    work["Order Date"] = pd.to_datetime(work["Order Date"], errors="coerce")
    work["Quantity"], invalid_qty_text, _ = _numeric_values(work["Quantity"])
    work["Unit Price"], invalid_price_text, _ = _numeric_values(work["Unit Price"])

    missing_order_id = work["Order ID"].isna()
    missing_product = work["Product Name"].isna()
    invalid_date = work["Order Date"].isna()
    invalid_quantity = invalid_qty_text | work["Quantity"].isna() | work["Quantity"].le(0)
    invalid_price = invalid_price_text | work["Unit Price"].isna() | work["Unit Price"].lt(0)
    excluded_mask = missing_order_id | missing_product | invalid_date | invalid_quantity | invalid_price
    excluded_indices = set(work.index[excluded_mask].tolist())
    excluded_rows = int(excluded_mask.sum())

    exclusion_reasons = {
        "Missing Order ID": int(missing_order_id.sum()),
        "Missing/blank product name": int(missing_product.sum()),
        "Missing or invalid order date": int(invalid_date.sum()),
        "Invalid/non-positive quantity": int(invalid_quantity.sum()),
        "Invalid/negative unit price": int(invalid_price.sum()),
    }
    work = work.loc[~excluded_mask].copy()
    if work.empty:
        raise ValueError(
            "No valid rows remain after applying the required-field checks. Review the flagged values and column mapping, "
            "then upload a corrected file."
        )

    for column in ["Category", "Customer ID", "City", "Region", "Payment Method"]:
        if column in work.columns:
            work[column] = work[column].astype("string").str.strip().replace("", pd.NA)

    rate_invalid_rows = 0
    rate_missing_rows = 0
    percent_normalized = 0
    optional_issue_indices: set = set()
    if "Discount Rate" in work.columns:
        rates, rate_invalid_mask, percent_normalized = _normalize_discount_rate(work["Discount Rate"])
        rate_invalid_rows = int(rate_invalid_mask.sum())
        rate_missing_rows = int(work["Discount Rate"].isna().sum())
        optional_issue_indices.update(work.index[rate_invalid_mask | rates.isna()].tolist())
        work["Discount Rate"] = rates

    direct_discount_invalid = 0
    direct_discount_missing = 0
    if "Discount Amount" in work.columns:
        amount, invalid_amount_text, _ = _numeric_values(work["Discount Amount"])
        gross_base = work["Quantity"] * work["Unit Price"]
        invalid_amount_mask = invalid_amount_text | amount.lt(0) | amount.gt(gross_base)
        direct_discount_invalid = int(invalid_amount_mask.sum())
        direct_discount_missing = int(work["Discount Amount"].isna().sum())
        optional_issue_indices.update(work.index[invalid_amount_mask | amount.isna()].tolist())
        amount.loc[invalid_amount_mask] = np.nan
        work["Discount Amount"] = amount

    refund_invalid = 0
    refund_missing = 0
    if "Refund Amount" in work.columns:
        refunds, invalid_refund_text, _ = _numeric_values(work["Refund Amount"])
        invalid_refund_mask = invalid_refund_text | (refunds.notna() & refunds.lt(0))
        refund_invalid = int(invalid_refund_mask.sum())
        refund_missing = int(work["Refund Amount"].isna().sum())
        optional_issue_indices.update(work.index[invalid_refund_mask | refunds.isna()].tolist())
        refunds.loc[invalid_refund_mask] = np.nan
        work["Refund Amount"] = refunds

    gross = work["Quantity"] * work["Unit Price"]
    if "Discount Amount" in work.columns and work["Discount Amount"].notna().any():
        line_discount = work["Discount Amount"].fillna(0.0)
        discount_method = "Direct Discount Amount column; blanks/invalid values are treated as zero after being flagged."
        discount_available = True
        discount_assumed_zero = int(work["Discount Amount"].isna().sum())
    elif "Discount Rate" in work.columns and work["Discount Rate"].notna().any():
        line_discount = gross * work["Discount Rate"].fillna(0.0)
        discount_method = "Quantity × Unit Price × Discount Rate; blanks/invalid rates are treated as zero after being flagged."
        discount_available = True
        discount_assumed_zero = int(work["Discount Rate"].isna().sum())
    else:
        line_discount = pd.Series(0.0, index=work.index, dtype="float64")
        discount_method = "No usable discount field was supplied; discount amount is reported as unavailable and net sales equal gross sales."
        discount_available = False
        discount_assumed_zero = 0

    # Guard against an inconsistent direct-discount amount without silently clipping it.
    above_gross = line_discount.gt(gross)
    if above_gross.any():
        line_discount.loc[above_gross] = 0.0
        direct_discount_invalid += int(above_gross.sum())
        discount_assumed_zero += int(above_gross.sum())

    refunds = work["Refund Amount"].fillna(0.0) if "Refund Amount" in work.columns else pd.Series(0.0, index=work.index)
    work["Line Gross Sales"] = gross.astype("float64")
    work["Line Discount Amount"] = line_discount.astype("float64")
    work["Line Net Sales"] = (gross - line_discount).astype("float64")
    work["Line Refund Amount"] = refunds.astype("float64")
    work["Line Net Revenue"] = (gross - line_discount - refunds).astype("float64")

    if "Discount Rate" in work.columns:
        # Keep missing values missing in the dataset; calculations use explicit zero-fill above.
        work["Discount Rate"] = work["Discount Rate"].astype("float64")
    if "Discount Amount" in work.columns:
        work["Discount Amount"] = work["Discount Amount"].astype("float64")
    if "Refund Amount" in work.columns:
        work["Refund Amount"] = work["Refund Amount"].astype("float64")

    ignored_columns = [str(col) for col in canonical.columns if col not in CANONICAL_COLUMNS]
    valid_rows = int(len(work))
    optional_flagged = rate_invalid_rows + direct_discount_invalid + refund_invalid
    missing_optional_rows = rate_missing_rows + direct_discount_missing + refund_missing
    flagged_indices = duplicate_indices | excluded_indices | missing_cell_indices | optional_issue_indices
    flagged_rows = len(flagged_indices)
    notes = [
        f"Removed {duplicates_removed:,} exact duplicate row(s); repeated Order IDs were retained as separate order lines.",
        f"Excluded {excluded_rows:,} row(s) because a required field was missing or invalid.",
        discount_method,
        "Refunds are subtracted only when a Refund Amount field is supplied; missing/invalid refund values are treated as zero and flagged."
        if "Refund Amount" in work.columns
        else "Refunds are outside this analysis because no Refund Amount field was supplied.",
        "Tax, cancelled-order and return rules are outside the analysis unless represented by an explicit refund field.",
    ]
    if percent_normalized:
        notes.append(f"Normalized {percent_normalized:,} discount value(s) expressed as percentages to decimal rates.")
    if ignored_columns:
        notes.append("Unrecognized columns were kept in the original upload but excluded from the analytics working dataset.")
    if optional_flagged or missing_optional_rows:
        notes.append(
            f"Optional value checks found {optional_flagged:,} invalid and {missing_optional_rows:,} missing value(s); "
            "affected discount/refund amounts are explicitly treated as zero for calculation."
        )

    report = {
        **quality,
        "field_mapping": mapping or quality.get("field_mapping", {}),
        "valid_rows": valid_rows,
        "retained_rows": valid_rows,
        "excluded_rows": int(original_count - duplicates_removed - valid_rows),
        "rows_excluded_for_required_fields": excluded_rows,
        "duplicates_removed": duplicates_removed,
        "flagged_rows": flagged_rows,
        "exclusion_reasons": exclusion_reasons,
        "optional_invalid_values": {
            "discount_rates": rate_invalid_rows,
            "discount_amounts": direct_discount_invalid,
            "refund_amounts": refund_invalid,
        },
        "optional_missing_values": {
            "discount_rates": rate_missing_rows,
            "discount_amounts": direct_discount_missing,
            "refund_amounts": refund_missing,
        },
        "discount_available": discount_available,
        "refund_available": bool("Refund Amount" in work.columns and work["Refund Amount"].notna().any()),
        "discount_assumed_zero": discount_assumed_zero,
        "ignored_columns": ignored_columns,
        "cleaning_notes": notes,
        "processing_complete": True,
        "input_rows": original_count,
        "cleaned_columns": [str(col) for col in work.columns],
    }
    return work.reset_index(drop=True), report
