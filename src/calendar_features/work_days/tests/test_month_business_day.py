"""Tests for ``MonthBusinessDay``."""
import unittest
import pandas as pd

# Local imports
from calendar_features.work_days.month_business_day import MonthBusinessDay


class TestMonthBusinessDay(unittest.TestCase):
    """Month workday ordinal features."""

    def test_first_and_fifth_from_start(self):
        """Ordinals count from the first workday of the month."""
        holidays = pd.DataFrame({
            "date": [pd.Timestamp("2024-01-01")],
            "name": ["Holiday"],
        })
        rows = MonthBusinessDay.run(
            2024, 2024, holidays, [1, 5], prefix="bd__")
        first = rows.loc[rows["name"] == "bd__01"].iloc[0]
        self.assertEqual(first["date"], pd.Timestamp("2024-01-02"))
        fifth = rows.loc[rows["name"] == "bd__05", "date"].iloc[0]
        self.assertEqual(fifth, pd.Timestamp("2024-01-08"))

    def test_last_workday_when_month_ends_on_weekend(self):
        """-1 tags the last workday, not the last calendar day."""
        holidays = pd.DataFrame(columns=["date", "name"])
        rows = MonthBusinessDay.run(
            2024, 2024, holidays, [-1], prefix="bd__")
        june = rows[
            (rows["date"].dt.year == 2024) & (rows["date"].dt.month == 6)
        ]
        self.assertEqual(len(june), 1)
        self.assertEqual(june.iloc[0]["date"], pd.Timestamp("2024-06-28"))
        self.assertEqual(june.iloc[0]["name"], "bd__m01")