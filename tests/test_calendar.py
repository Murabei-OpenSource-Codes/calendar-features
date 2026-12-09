"""Tests for Brazilian calendar transformers."""

import unittest

import pandas as pd

from calendar_features.calendar import CalendarioBrasilTransformer


class TestCalendarioBrasilTransformer(unittest.TestCase):
    """Smoke tests for ``CalendarioBrasilTransformer``."""

    def test_christmas_is_holiday_not_business_day(self) -> None:
        """National holiday should not count as business day."""
        dates = pd.DatetimeIndex(["2024-12-25", "2024-12-26"])
        result = CalendarioBrasilTransformer().fit_transform(dates)
        self.assertFalse(result.loc["2024-12-25", "eh_dia_util"])
        self.assertTrue(result.loc["2024-12-25", "eh_feriado"])
        self.assertTrue(result.loc["2024-12-26", "eh_dia_util"])


if __name__ == "__main__":
    unittest.main()