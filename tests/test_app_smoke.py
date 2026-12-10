from __future__ import annotations

import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class StreamlitAppSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60).run()

    def test_landing_page_loads(self):
        self.at.switch_page("pages/home.py").run(timeout=60)
        self.assertEqual(len(self.at.exception), 0)
        self.assertGreaterEqual(len(self.at.get("plotly_chart")), 1)
        self.assertIn("Explore dashboard", [button.label for button in self.at.button])
        self.at.button(key="landing_explore_dashboard").click().run(timeout=60)
        self.assertEqual(len(self.at.exception), 0)
        self.assertGreaterEqual(len(self.at.get("plotly_chart")), 4)

    def test_every_view_loads(self):
        for path in [
            "pages/upload.py",
            "pages/overview.py",
            "pages/sales.py",
            "pages/products.py",
            "pages/customers.py",
            "pages/regions.py",
            "pages/math.py",
            "pages/reports.py",
            "pages/data.py",
        ]:
            with self.subTest(page=path):
                self.at.switch_page(path).run(timeout=60)
                self.assertEqual(len(self.at.exception), 0, [error.message for error in self.at.exception])

    def test_manual_csv_mapping_and_processing(self):
        at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60).run()
        at.switch_page("pages/upload.py").run(timeout=60)
        csv_bytes = (
            b"txn_ref,when_sold,item_label,qty_sold,each_price,market_area\n"
            b"A100,2025-01-02,Widget,2,12.5,West\n"
            b"A100,2025-01-02,Gadget,1,8.0,West\n"
            b"A101,2025-01-03,Widget,1,12.5,East\n"
        )
        at.file_uploader(key="dataset_uploader").upload("orders.csv", csv_bytes, "text/csv").run(timeout=60)
        mapping = {
            "map_required_order_id": "txn_ref",
            "map_required_order_date": "when_sold",
            "map_required_product_name": "item_label",
            "map_required_quantity": "qty_sold",
            "map_required_unit_price": "each_price",
            "map_optional_region": "market_area",
        }
        for widget_key, source_column in mapping.items():
            at.selectbox(key=widget_key).set_value(source_column)
        at.run(timeout=60)
        self.assertEqual(len(at.exception), 0, [error.message for error in at.exception])
        at.button(key="clean_process_dataset").click().run(timeout=60)
        self.assertEqual(len(at.exception), 0, [error.message for error in at.exception])

        active = at.session_state["active_df"]
        source = at.session_state["source_df"]
        self.assertEqual(len(active), 3)
        self.assertEqual(active["Order ID"].nunique(), 2)
        self.assertAlmostEqual(active["Line Gross Sales"].sum(), 45.5)
        self.assertEqual(active["Region"].tolist(), ["West", "West", "East"])
        self.assertIn("txn_ref", source.columns)
        self.assertIn("market_area", source.columns)

    def test_sample_upload_process_and_pdf_generation(self):
        self.at.switch_page("pages/upload.py").run(timeout=60)
        self.at.button(key="use_sample_dataset").click().run(timeout=60)
        self.assertEqual(len(self.at.exception), 0)
        self.at.button(key="clean_process_dataset").click().run(timeout=60)
        self.assertEqual(len(self.at.exception), 0)
        self.assertEqual(len(self.at.session_state["active_df"]), 1253)

        self.at.switch_page("pages/reports.py").run(timeout=60)
        self.at.button(key="generate_report_pdf").click().run(timeout=60)
        self.assertEqual(len(self.at.exception), 0)
        self.assertTrue(self.at.session_state["report_pdf_bytes"].startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
