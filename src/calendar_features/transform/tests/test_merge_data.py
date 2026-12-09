"""Tests for ``MergeData``."""
import unittest
import pandas as pd

# Local imports
from calendar_features.exceptions import CalendarFeaturesValidationError
from calendar_features.transform.merge_data import MergeData


class TestMergeData(unittest.TestCase):
    """Merge long and wide feature tables."""

    def test_merge_matrixes_on_date(self):
        left = pd.DataFrame({
            "date": ["2024-01-01", "2024-01-02"],
            "a": [1.0, 0.0],
        })
        right = pd.DataFrame({
            "date": ["2024-01-02", "2024-01-03"],
            "b": [2.0, 3.0],
        })
        merged = MergeData.merge_matrixes([left, right])
        self.assertEqual(len(merged), 3)
        self.assertTrue(merged["date"].is_monotonic_increasing)
        self.assertListEqual(
            sorted(merged.columns.tolist()), ["a", "b", "date"])

    def test_merge_matrixes_rejects_overlapping_columns(self):
        left = pd.DataFrame({"date": ["2024-01-01"], "feat": [1.0]})
        right = pd.DataFrame({"date": ["2024-01-01"], "feat": [2.0]})
        with self.assertRaises(CalendarFeaturesValidationError) as ctx:
            MergeData.merge_matrixes([left, right])
        self.assertIn("overlapping_columns", ctx.exception.payload)

    def test_merge_matrixes_rejects_duplicate_dates(self):
        frame = pd.DataFrame({
            "date": ["2024-01-01", "2024-01-01"],
            "a": [1.0, 2.0],
        })
        with self.assertRaises(CalendarFeaturesValidationError):
            MergeData.merge_matrixes([frame])

    def test_merge_and_build_matrix_rejects_duplicate_keys(self):
        rows = pd.DataFrame({
            "date": ["2024-01-01", "2024-01-01"],
            "name": ["x", "x"],
            "value": [1.0, 2.0],
        })
        with self.assertRaises(CalendarFeaturesValidationError):
            MergeData.merge_and_build_matrix([rows])

    def test_merge_and_build_matrix_requires_columns(self):
        with self.assertRaises(CalendarFeaturesValidationError):
            MergeData.merge_and_build_matrix([pd.DataFrame({"date": []})])