"""Tests for sazonality Fourier feature builders."""
import unittest
import numpy as np
import pandas as pd

# Local imports
from calendar_features.sazonality.fourrier import (
    SazonalityMonthlyFourrierFeatures, SazonalityYearlyFourrierFeatures,
    calculate_fourrier_series, validate_functions,
    validate_variable_template,)


class TestCalculateFourrierSeries(unittest.TestCase):
    """Tests for ``calculate_fourrier_series``."""

    def test_returns_series_aligned_to_index(self):
        """Output is a Series with the same index as time_index."""
        time_index = pd.Series([1, 2, 3], index=[10, 20, 30])
        result = calculate_fourrier_series(
            time_index, harmonic=1, fun="sin", period=365)
        self.assertIsInstance(result, pd.Series)
        self.assertListEqual(list(result.index), [10, 20, 30])

    def test_rejects_invalid_fun(self):
        """Unsupported trig name raises ValueError."""
        time_index = pd.Series([1])
        with self.assertRaises(ValueError):
            calculate_fourrier_series(
                time_index, harmonic=1, fun="tan", period=7)


class TestValidateHelpers(unittest.TestCase):
    """Tests for template and function validators."""

    def test_variable_template_requires_placeholders(self):
        """Template must include fun and harmonic placeholders."""
        with self.assertRaises(ValueError):
            validate_variable_template("only_{fun}")
        self.assertEqual(
            validate_variable_template("x_{fun}_{harmonic}"),
            "x_{fun}_{harmonic}")

    def test_validate_functions_normalizes_and_rejects(self):
        """Functions are lowercased; unknown names fail."""
        self.assertEqual(
            validate_functions(["SIN", "cos"]), ["sin", "cos"])
        with self.assertRaises(ValueError):
            validate_functions(["tan"])


class TestSazonalityYearlyFourrierFeatures(unittest.TestCase):
    """Tests for ``SazonalityYearlyFourrierFeatures``."""

    def test_leap_day_capped_to_period(self):
        """Day 366 matches period cap for the same Fourier term."""
        features = SazonalityYearlyFourrierFeatures(
            start_year=2024, end_year=2024,
            n_harmonics=1, functions=["sin"])
        long = features.get_features()
        name = "year_fourier__sin_1"
        dec_31 = long.loc[
            (long["date"] == pd.Timestamp("2024-12-31")) &
            (long["name"] == name), "value"].iloc[0]
        # 2024-12-31 is day-of-year 366, capped to 365.
        expected = calculate_fourrier_series(
            pd.Series([365]), harmonic=1, fun="sin", period=365).iloc[0]
        self.assertTrue(np.isclose(dec_31, expected))

    def test_get_matrix_row_count(self):
        """Matrix has one row per calendar day in the span."""
        features = SazonalityYearlyFourrierFeatures(
            start_year=2024, end_year=2024, n_harmonics=1, functions=["cos"])
        matrix = features.get_matrix()
        self.assertEqual(len(matrix), 366)
        self.assertIn("year_fourier__cos_1", matrix.columns)

    def test_rejects_bad_variable_template_at_init(self):
        """Invalid template fails at construction."""
        with self.assertRaises(ValueError):
            SazonalityYearlyFourrierFeatures(
                start_year=2024, end_year=2024,
                variable_template="missing_placeholders")


class TestSazonalityMonthlyFourrierFeatures(unittest.TestCase):
    """Tests for ``SazonalityMonthlyFourrierFeatures``."""

    def test_day_31_capped_to_period(self):
        """Day 31 uses the same term as day 30 when period is 30."""
        features = SazonalityMonthlyFourrierFeatures(
            start_year=2024, end_year=2024,
            n_harmonics=1, functions=["sin"])
        long = features.get_features()
        name = "month_fourier__sin_1"
        d30 = long.loc[
            (long["date"] == pd.Timestamp("2024-01-30")) &
            (long["name"] == name), "value"].iloc[0]
        d31 = long.loc[
            (long["date"] == pd.Timestamp("2024-01-31")) &
            (long["name"] == name), "value"].iloc[0]
        self.assertTrue(np.isclose(d30, d31))

    def test_long_row_count_scales_with_harmonics_and_functions(self):
        """Long format has days × harmonics × functions rows."""
        features = SazonalityMonthlyFourrierFeatures(
            start_year=2024, end_year=2024,
            n_harmonics=2, functions=["sin", "cos"])
        long = features.get_features()
        self.assertEqual(len(long), 366 * 2 * 2)