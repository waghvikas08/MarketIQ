from __future__ import annotations

from io import BytesIO
import unittest

import numpy as np
import pandas as pd

from marketiq.services.calculations import (
    apply_filters,
    calculate_kpis,
    period_comparison,
    safe_divide,
)
from marketiq.services.data_cleaner import process_dataset
from marketiq.services.data_loader import canonicalize_columns, read_sample_dataset, read_uploaded_dataset
from marketiq.services.math_analysis import (
    monthly_regression,
    pearson_correlation,
    product_month_matrix,
)
from marketiq.services.report_generator import build_pdf_report


class DataProcessingTests(unittest.TestCase):
    def test_order_lines_count_as_one_unique_order(self):
        raw = pd.DataFrame([
            {"Order ID": "O-1", "Order Date": "2026-01-05", "Product Name": "A", "Category": "Tech", "Quantity": 2, "Unit Price": 10, "Discount Rate": 0.10},
            {"Order ID": "O-1", "Order Date": "2026-01-05", "Product Name": "B", "Category": "Tech", "Quantity": 1, "Unit Price": 20, "Discount Rate": 10},
        ])
        clean, report = process_dataset(raw)
        metrics = calculate_kpis(clean, discount_available=report["discount_available"])
        self.assertEqual(metrics["unique_orders"], 1)
        self.assertEqual(metrics["units_sold"], 3)
        self.assertEqual(metrics["gross_sales"], 40)
        self.assertAlmostEqual(metrics["discount_amount"], 4)
        self.assertAlmostEqual(metrics["net_revenue"], 36)
        self.assertAlmostEqual(metrics["average_order_value"], 36)

    def test_percentage_discount_normalization(self):
        raw = pd.DataFrame([
            {"Order ID": "O-1", "Order Date": "2026-02-01", "Product Name": "A", "Quantity": 1, "Unit Price": 100, "Discount Rate": "10%"},
            {"Order ID": "O-2", "Order Date": "2026-02-02", "Product Name": "A", "Quantity": 1, "Unit Price": 100, "Discount Rate": 10},
            {"Order ID": "O-3", "Order Date": "2026-02-03", "Product Name": "A", "Quantity": 1, "Unit Price": 100, "Discount Rate": 0.10},
        ])
        clean, report = process_dataset(raw)
        self.assertTrue((clean["Discount Rate"].dropna().round(4) == 0.1).all())
        self.assertAlmostEqual(calculate_kpis(clean, report["discount_available"])["discount_amount"], 30)
        self.assertGreaterEqual(report["discount_percent_values_normalized"], 2)

    def test_direct_discount_amount_takes_precedence_and_is_validated(self):
        raw = pd.DataFrame([
            {"Order ID": "O-1", "Order Date": "2026-02-01", "Product Name": "A", "Quantity": 1, "Unit Price": 100, "Discount Rate": 0.5, "Discount Amount": 10},
            {"Order ID": "O-2", "Order Date": "2026-02-02", "Product Name": "B", "Quantity": 1, "Unit Price": 100, "Discount Rate": 0.1, "Discount Amount": 120},
        ])
        clean, report = process_dataset(raw)
        self.assertAlmostEqual(clean["Line Discount Amount"].sum(), 10)
        self.assertEqual(report["invalid_discount_amounts"], 1)
        self.assertAlmostEqual(calculate_kpis(clean, report["discount_available"])["net_sales"], 190)

    def test_cleaning_flags_duplicates_and_invalid_required_rows(self):
        valid = {"Order ID": "O-1", "Order Date": "2026-01-01", "Product Name": "A", "Quantity": 1, "Unit Price": 10}
        raw = pd.DataFrame([
            valid,
            valid.copy(),
            {"Order ID": "O-2", "Order Date": "not a date", "Product Name": "B", "Quantity": 1, "Unit Price": 10},
            {"Order ID": "O-3", "Order Date": "2026-01-02", "Product Name": "C", "Quantity": "bad", "Unit Price": 10},
            {"Order ID": "O-4", "Order Date": "2026-01-03", "Product Name": "D", "Quantity": 1, "Unit Price": -1},
        ])
        clean, report = process_dataset(raw)
        self.assertEqual(len(clean), 1)
        self.assertEqual(report["duplicates_removed"], 1)
        self.assertEqual(report["excluded_rows"], 3)
        self.assertEqual(report["retained_rows"], 1)
        self.assertEqual(report["invalid_dates"], 1)
        self.assertEqual(report["invalid_quantities"], 1)
        self.assertEqual(report["invalid_prices"], 1)

    def test_missing_required_column_is_rejected(self):
        raw = pd.DataFrame({"Order ID": ["O-1"], "Order Date": ["2026-01-01"]})
        with self.assertRaisesRegex(ValueError, "Required columns are missing"):
            process_dataset(raw)

    def test_manual_schema_mapping(self):
        raw = pd.DataFrame({
            "Transaction": ["O-1"],
            "Sold At": ["2026-01-01"],
            "Item": ["A"],
            "Units": [1],
            "Price Each": [25],
        })
        mapped, mapping = canonicalize_columns(raw, {
            "Order ID": "Transaction",
            "Order Date": "Sold At",
            "Product Name": "Item",
            "Quantity": "Units",
            "Unit Price": "Price Each",
        })
        self.assertEqual(mapped["Order ID"].iloc[0], "O-1")
        self.assertEqual(mapped["Product Name"].iloc[0], "A")
        self.assertEqual(mapping["Unit Price"], "Price Each")

    def test_inr_price_strings_and_safe_division(self):
        raw = pd.DataFrame([
            {"Order ID": "O-1", "Order Date": "2026-01-01", "Product Name": "A", "Quantity": "2", "Unit Price": "₹1,250.00"},
        ])
        clean, report = process_dataset(raw)
        metrics = calculate_kpis(clean, report["discount_available"])
        self.assertEqual(metrics["gross_sales"], 2500)
        self.assertIsNone(safe_divide(1, 0))
        self.assertEqual(safe_divide(10, 2), 5)


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = read_sample_dataset()
        cls.clean, cls.report = process_dataset(cls.raw)

    def test_filters_apply_date_and_category(self):
        filtered = apply_filters(self.clean, {
            "date_range": (pd.Timestamp("2026-01-01").date(), pd.Timestamp("2026-03-31").date()),
            "categories": ["Electronics"],
            "locations": [],
            "payment_methods": [],
        })
        self.assertGreater(len(filtered), 0)
        self.assertTrue(filtered["Category"].eq("Electronics").all())
        self.assertTrue(filtered["Order Date"].between("2026-01-01", "2026-03-31").all())

    def test_zero_baseline_growth_is_not_divided(self):
        raw = pd.DataFrame([
            {"Order ID": "O-0", "Order Date": "2026-01-01", "Product Name": "A", "Quantity": 1, "Unit Price": 0},
            {"Order ID": "O-1", "Order Date": "2026-01-02", "Product Name": "A", "Quantity": 1, "Unit Price": 100},
        ])
        clean, _ = process_dataset(raw)
        comparison = period_comparison(clean, {"date_range": (pd.Timestamp("2026-01-02").date(), pd.Timestamp("2026-01-02").date())})
        self.assertTrue(comparison["available"])
        self.assertEqual(comparison["previous"]["net_revenue"], 0)
        self.assertIsNone(comparison["growth_percent"])

    def test_matrix_dimensions_and_multiplication(self):
        matrix = product_month_matrix(self.clean, product_limit=5, month_limit=4)
        self.assertEqual(matrix["dimensions"], (5, 4))
        q = matrix["matrix"].to_numpy(dtype=float)
        prices = matrix["price_vector"]
        calculated = q.T @ prices
        expected = matrix["revenue_by_month"]["Gross Revenue (Qᵀ × p)"].to_numpy()
        np.testing.assert_allclose(calculated, expected)
        self.assertEqual(matrix["transpose"].shape, (4, 5))
        self.assertEqual(matrix["gram_matrix"].shape, (5, 5))

    def test_correlation_requires_sufficient_valid_observations(self):
        too_small = pearson_correlation(pd.DataFrame({"x": [1, 2], "y": [2, 4]}), "x", "y")
        self.assertFalse(too_small["available"])
        result = pearson_correlation(pd.DataFrame({"x": [1, 2, 3, 4], "y": [2, 4, 6, 8]}), "x", "y")
        self.assertTrue(result["available"])
        self.assertAlmostEqual(result["coefficient"], 1.0)

    def test_monthly_regression_reports_observed_trend(self):
        regression = monthly_regression(self.clean)
        self.assertTrue(regression["available"])
        self.assertEqual(regression["observations"], 18)
        self.assertIn("Revenue =", regression["equation"])

    def test_sample_dataset_is_labelled_and_processable(self):
        self.assertEqual(len(self.raw), 1261)
        self.assertEqual(len(self.clean), 1253)
        self.assertEqual(self.report["duplicates_removed"], 1)
        self.assertEqual(self.report["excluded_rows"], 7)
        self.assertTrue(self.report["discount_available"])
        self.assertEqual(self.report["invalid_discount_rates"], 1)

    def test_report_pdf_is_generated(self):
        date_range = (self.clean["Order Date"].min().date(), self.clean["Order Date"].max().date())
        pdf = build_pdf_report(
            dataset_name="MarketIQ synthetic sample",
            dataset_source="Sample data",
            frame=self.clean,
            processing_report=self.report,
            filters={"date_range": date_range, "categories": [], "locations": [], "payment_methods": []},
            insights=["Electronics has the highest net revenue in this selected scope."],
        )
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertGreater(len(pdf), 15_000)


class FileLoadingTests(unittest.TestCase):
    def test_csv_and_xlsx_uploads(self):
        csv_bytes = b"Order ID,Order Date,Product Name,Quantity,Unit Price\nO-1,2026-01-01,A,1,20\n"
        csv_frame = read_uploaded_dataset("sales.csv", csv_bytes)
        self.assertEqual(csv_frame.shape, (1, 5))

        buffer = BytesIO()
        pd.DataFrame({"Order ID": ["O-1"], "Order Date": ["2026-01-01"], "Product Name": ["A"], "Quantity": [1], "Unit Price": [20]}).to_excel(buffer, index=False)
        xlsx_frame = read_uploaded_dataset("sales.xlsx", buffer.getvalue())
        self.assertEqual(xlsx_frame.shape, (1, 5))

    def test_invalid_file_types_and_empty_files_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported file type"):
            read_uploaded_dataset("sales.xls", b"not xlsx")
        with self.assertRaises(ValueError):
            read_uploaded_dataset("empty.csv", b"")


if __name__ == "__main__":
    unittest.main()
