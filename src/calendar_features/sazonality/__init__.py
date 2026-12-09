"""Sazonality feature engineering for time-series modeling.

Dummy and Fourier calendar features share long ``date``, ``name``, ``value``
tables and optional wide ``get_matrix()`` output.

Example::

    from calendar_features.sazonality import (
        SazonalityYearlyDummyFeatures,
        SazonalityYearlyFourrierFeatures,
    )

    dummies = SazonalityYearlyDummyFeatures(
        start_year=2024, end_year=2024).get_features()
    fourier = SazonalityYearlyFourrierFeatures(
        start_year=2024, end_year=2024, n_harmonics=2).get_matrix()
"""
from calendar_features.sazonality.dummy import (
    SazonalityMonthlyDummyFeatures,
    SazonalityWeeklyDummyFeatures,
    SazonalityYearlyDummyFeatures,
)
from calendar_features.sazonality.fourrier import (
    SazonalityMonthlyFourrierFeatures,
    SazonalityYearlyFourrierFeatures,
    calculate_fourrier_series,
    validate_functions,
    validate_variable_template,
)


__all__ = [
    "SazonalityMonthlyDummyFeatures",
    "SazonalityMonthlyFourrierFeatures",
    "SazonalityWeeklyDummyFeatures",
    "SazonalityYearlyDummyFeatures",
    "SazonalityYearlyFourrierFeatures",
    "calculate_fourrier_series",
    "validate_functions",
    "validate_variable_template",
]