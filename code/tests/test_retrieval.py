import shutil
import sqlite3
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


CODE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = CODE_DIR.parent / "dataset"
sys.path.insert(0, str(CODE_DIR))

from retrieval import get_deliveries
from retrieval import get_secondary_reports


class GetDeliveriesTests(unittest.TestCase):
    def test_sample_case_at_request_cutoff(self):
        rows = get_deliveries(DATASET_DIR, "case_01", "2026-06-05")

        self.assertIsInstance(rows, list)
        for row in rows:
            self.assertIsInstance(row, dict)
        self.assertCountEqual(
            [row["delivery_id"] for row in rows],
            ["delivery_01", "delivery_02", "delivery_03", "delivery_04"],
        )

    def test_cutoff_includes_deliveries_on_that_date(self):
        rows = get_deliveries(DATASET_DIR, "case_01", "2026-05-26")

        self.assertCountEqual(
            [(row["delivery_id"], row["delivery_date"]) for row in rows],
            [("delivery_01", "2026-05-26"), ("delivery_02", "2026-05-26")],
        )

    def test_cutoff_before_first_delivery_returns_empty_list(self):
        self.assertEqual(get_deliveries(DATASET_DIR, "case_01", "2026-05-25"), [])

    def test_unknown_case_returns_empty_list(self):
        self.assertEqual(get_deliveries(DATASET_DIR, "unknown_case", "2026-06-05"), [])

    def test_missing_delivery_database_is_not_created(self):
        with TemporaryDirectory() as directory:
            dataset_dir = Path(directory)
            shutil.copyfile(DATASET_DIR / "case_scopes.sqlite", dataset_dir / "case_scopes.sqlite")

            with self.assertRaises(sqlite3.OperationalError):
                get_deliveries(dataset_dir, "case_01", "2026-06-05")

            self.assertFalse((dataset_dir / "delivery_report.sqlite").exists())

    def test_missing_scope_database_is_not_created(self):
        with TemporaryDirectory() as directory:
            dataset_dir = Path(directory)
            shutil.copyfile(DATASET_DIR / "delivery_report.sqlite", dataset_dir / "delivery_report.sqlite")

            with self.assertRaises(sqlite3.OperationalError):
                get_deliveries(dataset_dir, "case_01", "2026-06-05")

            self.assertFalse((dataset_dir / "case_scopes.sqlite").exists())

    def test_seattle_text_report_is_pending_on_june_5(self):
        rows = get_secondary_reports(DATASET_DIR, ["delivery_04"], "2026-06-05")

        self.assertEqual(
            rows,
            [{
                "report_id": "secondary-report_04",
                "delivery_id": "delivery_04",
                "metric": "seven_day_uninstall_rate",
                "numerator": None,
                "denominator": 28,
                "window_days": 7,
                "reported_on": "2026-06-05",
                "settles_on": "2026-06-08",
            }],
        )

    def test_seattle_text_report_history_includes_the_settled_snapshot_on_june_8(self):
        rows = get_secondary_reports(DATASET_DIR, ["delivery_04"], "2026-06-08")

        self.assertEqual(
            [
                (row["report_id"], row["reported_on"], row["numerator"], row["denominator"])
                for row in rows
            ],
            [
                ("secondary-report_04", "2026-06-05", None, 28),
                ("secondary-report_05", "2026-06-08", 0, 28),
            ],
        )

    def test_multiple_delivery_ids_only_return_matching_snapshots(self):
        rows = get_secondary_reports(
            DATASET_DIR, ["delivery_01", "delivery_04"], "2026-06-05"
        )

        self.assertCountEqual(
            [(row["delivery_id"], row["report_id"]) for row in rows],
            [("delivery_01", "secondary-report_01"), ("delivery_04", "secondary-report_04")],
        )

    def test_empty_input_returns_empty_list_without_opening_database(self):
        with TemporaryDirectory() as directory:
            self.assertEqual(get_secondary_reports(directory, [], "2026-06-05"), [])

    def test_missing_secondary_database_is_not_created(self):
        with TemporaryDirectory() as directory:
            with self.assertRaises(sqlite3.OperationalError):
                get_secondary_reports(directory, ["delivery_04"], "2026-06-05")

            self.assertFalse((Path(directory) / "secondary_reports.sqlite").exists())