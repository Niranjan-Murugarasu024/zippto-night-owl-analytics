"""
Phase 10: Automated Validation Tests for Data Cleaning, Business Rules, Unit Economics, and Experiment Denominators
Run with: python -m unittest discover -s tests
"""

import json
import unittest
from pathlib import Path
import pandas as pd

ROOT = Path(r"e:\Accio")
PROC_DIR = ROOT / "data" / "processed"
OUT_DIR = ROOT / "outputs"


class TestZipptoNightOwl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orders = pd.read_parquet(PROC_DIR / "orders_delivered_cleaned.parquet")
        cls.refunds = pd.read_parquet(PROC_DIR / "refunds_cleaned.parquet")
        cls.cancelled = pd.read_parquet(PROC_DIR / "orders_cancelled_cleaned.parquet")
        cls.store_nights = pd.read_parquet(PROC_DIR / "store_nights.parquet")
        cls.exp = pd.read_parquet(PROC_DIR / "experiment_assignment.parquet")
        cls.audit = json.loads((OUT_DIR / "cleaning_audit.json").read_text(encoding="utf-8"))

    def test_row_count_reconciliation(self):
        self.assertEqual(self.audit["raw_orders_rows"], 340249)
        self.assertEqual(self.audit["duplicate_order_rows_removed"], 3702)
        self.assertEqual(self.audit["test_rows_removed"], 900)
        total_clean = len(self.orders) + len(self.refunds) + len(self.cancelled)
        self.assertEqual(total_clean, 340249 - 3702 - 900)
        self.assertEqual(len(self.orders), 316981)

    def test_city_standardization(self):
        expected_cities = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}
        self.assertEqual(set(self.orders["city"].unique()), expected_cities)

    def test_utc_conversion_and_night_window(self):
        self.assertEqual(self.audit["raw_utc_rows"], 102224)
        night = self.orders[self.orders["is_night"]]
        self.assertTrue((night["hour_ist"] >= 0).all() and (night["hour_ist"] < 4).all())
        # No night orders before launch (2026-09-28 00:00 IST)
        self.assertEqual(len(night[~night["since_launch"]]), 0)

    def test_no_test_orders_or_duplicates_remain(self):
        self.assertTrue((self.orders["is_test"] == False).all())
        self.assertEqual(self.orders["order_id"].nunique(), len(self.orders))

    def test_refund_reconciliation(self):
        self.assertEqual(len(self.refunds), 10005)
        self.assertAlmostEqual(
            self.orders["refund_amount"].sum(),
            self.refunds["refund_amount"].sum(),
            places=2,
        )
        self.assertAlmostEqual(
            self.orders["net_gmv"].sum(),
            self.orders["gmv"].sum() - self.orders["refund_amount"].sum(),
            places=2,
        )

    def test_store_night_cost_completeness(self):
        # 16 night-enabled stores * 56 nights = 896 store-nights
        self.assertEqual(len(self.store_nights), 896)
        self.assertAlmostEqual(self.store_nights["night_store_cost"].sum(), 2060800.0, places=2)

    def test_experiment_denominator(self):
        self.assertEqual(len(self.exp), 42000)
        self.assertEqual(self.exp["customer_id"].nunique(), 42000)
        self.assertEqual(set(self.exp["experiment_group"].unique()), {"free_delivery", "control"})


if __name__ == "__main__":
    unittest.main()
