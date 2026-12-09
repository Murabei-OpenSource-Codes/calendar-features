"""Tests for ``WorkDaysFeatures``."""
import unittest
from calendar_features.work_days.work_days import WorkDaysFeatures


class TestWorkDaysFeatures(unittest.TestCase):
    """Tests for ``WorkDaysFeatures``."""

    def test_raw_holidays(self):
        """Test the raw_holidays method."""
        features = WorkDaysFeatures(
            start_year=2024, end_year=2026, country="BR",
            language="pt_BR")
        features.raw_holidays()

    def test_raw_holidays_with_filter(self):
        """Test raw_holidays with filter."""
        filter_holidays = [
            'Confraternização Universal',
            'Tiradentes',
            'Sexta-feira Santa',
            'Tiradentes']
        features = WorkDaysFeatures(
            start_year=2024, end_year=2026,
            country="BR", language="pt_BR", filter_holidays=filter_holidays)
        raw_holidays = features.raw_holidays()
        self.assertEqual(set(raw_holidays['name']), set(filter_holidays))

    def test_weekday_holidays(self):
        """Test weekday_holidays drops weekend rows."""
        features = WorkDaysFeatures(
            start_year=2022,
            end_year=2026,
            country="BR",
            language="pt_BR")
        weekday_holidays = features.weekday_holidays()
        available_days = set(weekday_holidays['date'].dt.dayofweek)
        self.assertEqual(available_days, {0, 1, 2, 3, 4})

    def test_get_features(self):
        """Smoke test for composed feature table."""
        features = WorkDaysFeatures(
            start_year=2022, end_year=2022,
            country="BR", language="pt_BR")
        result = features.get_features()
        self.assertIn('date', result.columns)
        self.assertIn('name', result.columns)