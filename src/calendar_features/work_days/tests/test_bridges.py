"""Tests for workday bridge helpers."""
import unittest
from calendar_features.work_days.bridges import BuildWorkdayBridges
from calendar_features.work_days.work_days import WorkDaysFeatures


class TestBridgesAux(unittest.TestCase):
    """Tests for ``BuildWorkdayBridges``."""

    def test_build_bridges_from_holidays(self):
        """Build bridges from weekday holidays."""
        features = WorkDaysFeatures(
            start_year=2022, end_year=2022,
            country="BR", language="pt_BR")
        holiday_dates = features.weekday_holidays()
        bridges = BuildWorkdayBridges.run(
            start_year=2022,
            end_year=2022,
            holiday_dates=holiday_dates)
        self.assertIn('date', bridges.columns)
        self.assertIn('name', bridges.columns)