"""Integration tests: work_days + sazonality via ``MergeData``."""
import unittest
import pandas as pd
from pandas.testing import assert_frame_equal


# Local imports
from calendar_features.sazonality import SazonalityYearlyDummyFeatures
from calendar_features.transform import MergeData
from calendar_features.work_days import WorkDaysFeatures


class TestWorkDaysSazonalityIntegration(unittest.TestCase):
    """Merge feature matrices from work-day and sazonality builders."""

    def test_merge_matrixes_combines_wide_tables(self):
        """``get_matrix`` outputs join on ``date`` without column overlap."""
        work_matrix = WorkDaysFeatures(
            start_year=2024, end_year=2024,
            country="BR", language="pt_BR",
            business_days=[1, 5, -5, -1]).get_matrix()
        sazonality_matrix = SazonalityYearlyDummyFeatures(
            start_year=2024, end_year=2024).get_matrix()

        work_cols = set(work_matrix.columns) - {"date"}
        saz_cols = set(sazonality_matrix.columns) - {"date"}
        self.assertFalse(work_cols & saz_cols)

        merged = MergeData.merge_matrixes(
            [work_matrix, sazonality_matrix])
        self.assertEqual(len(merged), 366)
        self.assertTrue(
            pd.api.types.is_datetime64_any_dtype(merged["date"]))
        self.assertTrue(saz_cols <= set(merged.columns))
        self.assertTrue(work_cols <= set(merged.columns))

    def test_merge_and_build_matrix_from_long_features(self):
        """Long ``get_features`` tables pivot into one wide matrix."""
        work_long = WorkDaysFeatures(
            start_year=2024, end_year=2024,
            country="BR", language="pt_BR",
            business_days=[1, 5, -5, -1]).get_features()
        saz_long = SazonalityYearlyDummyFeatures(
            start_year=2024, end_year=2024).get_features()

        matrix = MergeData.merge_and_build_matrix(
            [work_long, saz_long])
        self.assertIn("date", matrix.columns)
        self.assertGreater(len(matrix.columns), 3)
        self.assertEqual(
            matrix["date"].min(),
            pd.Timestamp(year=2024, month=1, day=1))
        holiday_col = work_long["name"].iloc[0]
        self.assertIn(holiday_col, matrix.columns)
        self.assertIn("month_dummy__02", matrix.columns)

    def test_merge_matrixes_matches_merge_and_build_matrix(self):
        """Wide merge and long pivot paths yield the same combined matrix."""
        work = WorkDaysFeatures(
            start_year=2024, end_year=2024,
            country="BR", language="pt_BR",
            business_days=[1, 5, -5, -1],
        )
        sazonality = SazonalityYearlyDummyFeatures(
            start_year=2024, end_year=2024,
        )

        via_matrix = MergeData.merge_matrixes(
            [work.get_matrix(), sazonality.get_matrix()])
        via_long = MergeData.merge_and_build_matrix(
            [work.get_features(), sazonality.get_features()])

        feature_cols = sorted(
            col for col in via_matrix.columns if col != "date")
        via_matrix = via_matrix.loc[:, ["date"] + feature_cols]
        via_long = via_long.loc[:, ["date"] + feature_cols]

        self.assertTrue(via_matrix["date"].is_monotonic_increasing)
        self.assertTrue(via_long["date"].is_monotonic_increasing)
        assert_frame_equal(via_matrix, via_long, check_dtype=False)