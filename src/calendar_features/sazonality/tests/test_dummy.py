"""Tests for sazonality dummy feature builders."""
import unittest
import pandas as pd


# Local imports
from calendar_features.sazonality.dummy import (
    SazonalityMonthlyDummyFeatures, SazonalityWeeklyDummyFeatures,
    SazonalityYearlyDummyFeatures)


class TestSazonalityYearlyDummyFeatures(unittest.TestCase):
    """Tests for ``SazonalityYearlyDummyFeatures`` (month-of-year)."""

    def test_stores_year_range(self):
        """Constructor keeps start_year and end_year."""
        features = SazonalityYearlyDummyFeatures(
            start_year=2022, end_year=2026)
        self.assertEqual(features.start_year, 2022)
        self.assertEqual(features.end_year, 2026)

    def test_month_dummy_zero_padded_name(self):
        """March dates use month_dummy__03."""
        features = SazonalityYearlyDummyFeatures(
            start_year=2024, end_year=2024, drop_value=None)
        result = features.get_features()
        march = result.loc[result["date"] == pd.Timestamp("2024-03-15")]
        self.assertEqual(march.iloc[0]["name"], "month_dummy__03")

    def test_drop_reference_month_removes_rows(self):
        """Default drop_value=1 omits January from long features."""
        features = SazonalityYearlyDummyFeatures(
            start_year=2024, end_year=2024)
        result = features.get_features()
        jan = result.loc[result["date"].dt.month == 1]
        self.assertEqual(len(jan), 0)

    def test_get_matrix_has_all_days_in_range(self):
        """Matrix includes every calendar day with numeric fill."""
        features = SazonalityYearlyDummyFeatures(
            start_year=2024, end_year=2024, drop_value=None)
        matrix = features.get_matrix()
        self.assertEqual(len(matrix), 366)
        self.assertIn("month_dummy__01", matrix.columns)


class TestSazonalityMonthlyDummyFeatures(unittest.TestCase):
    """Tests for ``SazonalityMonthlyDummyFeatures`` (week-of-month)."""

    def test_stores_year_range(self):
        """Constructor keeps start_year and end_year."""
        features = SazonalityMonthlyDummyFeatures(
            start_year=2022, end_year=2026)
        self.assertEqual(features.start_year, 2022)
        self.assertEqual(features.end_year, 2026)

    def test_week_of_month_capped_at_four(self):
        """Month-end fill days map to week_dummy__04."""
        features = SazonalityMonthlyDummyFeatures(
            start_year=2024, end_year=2024, drop_value=None)
        result = features.get_features()
        jan_31 = result.loc[result["date"] == pd.Timestamp("2024-01-31")]
        jan_07 = result.loc[result["date"] == pd.Timestamp("2024-01-07")]
        self.assertEqual(jan_31.iloc[0]["name"], "week_dummy__04")
        self.assertEqual(jan_07.iloc[0]["name"], "week_dummy__01")

    def test_one_active_dummy_per_day(self):
        """Each date has a single name and value 1 in long format."""
        features = SazonalityMonthlyDummyFeatures(
            start_year=2024, end_year=2024, drop_value=None)
        result = features.get_features()
        dupes = result.duplicated(subset=["date"], keep=False)
        self.assertFalse(dupes.any())
        self.assertTrue((result["value"] == 1).all())


class TestSazonalityWeeklyDummyFeatures(unittest.TestCase):
    """Tests for ``SazonalityWeeklyDummyFeatures`` (day-of-week)."""

    def test_stores_year_range(self):
        """Constructor keeps start_year and end_year."""
        features = SazonalityWeeklyDummyFeatures(
            start_year=2022, end_year=2026)
        self.assertEqual(features.start_year, 2022)
        self.assertEqual(features.end_year, 2026)

    def test_weekday_dummy_from_day_of_week(self):
        """Monday uses weekday_dummy__0 (pandas Monday=0)."""
        features = SazonalityWeeklyDummyFeatures(
            start_year=2024, end_year=2024, drop_value=None)
        result = features.get_features()
        monday = result.loc[result["date"] == pd.Timestamp("2024-01-01")]
        self.assertEqual(monday.iloc[0]["name"], "weekday_dummy__0")

    def test_default_drops_sunday(self):
        """drop_value=6 removes Sunday rows from long features."""
        features = SazonalityWeeklyDummyFeatures(
            start_year=2024, end_year=2024)
        result = features.get_features()
        sundays = result.loc[result["date"].dt.day_of_week == 6]
        self.assertEqual(len(sundays), 0)

    def test_get_matrix_covers_full_year(self):
        """Matrix has one row per day; dropped weekdays are all-zero rows."""
        features = SazonalityWeeklyDummyFeatures(
            start_year=2024, end_year=2024)
        matrix = features.get_matrix()
        self.assertEqual(len(matrix), 366)