"""Sazonality dummy (one-hot) feature builders."""
import pandas as pd

from calendar_features.aux.calendar_grid import CalendarDayGrid


class SazonalityYearlyDummyFeatures:
    """Month-of-year dummies (pattern repeats every calendar year)."""

    FEATURE_COLUMNS = ["date", "name", "value"]
    """Columns to return in the feature table."""

    def __init__(self, start_year: int, end_year: int,
                 drop_value: int | None = 1,
                 dummy_prefix: str = "month_dummy__"):
        """Store year span and optional reference month to omit.

        Args:
            start_year (int):
                First calendar year (inclusive).
            end_year (int):
                Last calendar year (inclusive).
            drop_value (int | None):
                Month number (1–12) omitted from long output; ``None``
                disables dropping (internal sentinel ``-1``).
            dummy_prefix (str):
                Prefix for feature ``name`` (suffix is zero-padded month).
        """
        self.start_year = start_year
        self.end_year = end_year
        self.drop_value = -1 if drop_value is None else drop_value
        self.dummy_prefix = dummy_prefix

    def get_features(self) -> pd.DataFrame:
        """Build long-format month dummy rows.

        Returns:
            pd.DataFrame:
                ``FEATURE_COLUMNS``; one row per day per active dummy,
                ``value`` is ``1``.
        """
        all_dates = CalendarDayGrid.create_all_dates(
            start_year=self.start_year, end_year=self.end_year)
        all_dates["date_month"] = all_dates["date"].dt.month

        is_drop_value = all_dates["date_month"] == self.drop_value
        all_dates = all_dates.loc[~is_drop_value, :].copy()

        month_label = all_dates["date_month"].astype(str).str.zfill(2)
        all_dates["name"] = self.dummy_prefix + month_label
        all_dates["value"] = 1
        return all_dates.loc[:, self.FEATURE_COLUMNS]

    def get_matrix(self) -> pd.DataFrame:
        """Build wide matrix from ``get_features``.

        Returns:
            pd.DataFrame:
                ``date`` plus one column per dummy; all days in the year
                range; ``0`` where the dummy is inactive (including dropped
                reference month days).
        """
        feature_data = self.get_features()
        matrix_data = feature_data.pivot_table(
            index="date", columns="name", values="value",
            aggfunc="sum", fill_value=0)
        all_dates = CalendarDayGrid.create_all_dates(
            start_year=self.start_year, end_year=self.end_year)
        return all_dates.loc[:, ["date"]]\
            .merge(matrix_data.reset_index(), on="date", how="left")\
            .fillna(0)


class SazonalityMonthlyDummyFeatures:
    """Week-of-month dummies (pattern repeats every month; week 4 is capped)."""

    FEATURE_COLUMNS = ["date", "name", "value"]
    """Columns to return in the feature table."""

    def __init__(self, start_year: int, end_year: int,
                 drop_value: int | None = 1,
                 dummy_prefix: str = "week_dummy__"):
        """Store year span and optional reference week-of-month to omit.

        Args:
            start_year (int):
                First calendar year (inclusive).
            end_year (int):
                Last calendar year (inclusive).
            drop_value (int | None):
                Week-of-month (1–4) omitted from long output; ``None``
                disables dropping.
            dummy_prefix (str):
                Prefix for feature ``name`` (suffix is zero-padded week).
        """
        self.start_year = start_year
        self.end_year = end_year
        self.drop_value = -1 if drop_value is None else drop_value
        self.dummy_prefix = dummy_prefix

    def get_features(self) -> pd.DataFrame:
        """Build long-format week-of-month dummy rows.

        Returns:
            pd.DataFrame:
                ``FEATURE_COLUMNS``; week 4 includes month-end fill days.
        """
        all_dates = CalendarDayGrid.create_all_dates(
            start_year=self.start_year, end_year=self.end_year)
        week_of_month = (all_dates["date"].dt.day - 1) // 7 + 1
        all_dates["date_week"] = week_of_month.clip(upper=4)

        is_drop_value = all_dates["date_week"] == self.drop_value
        all_dates = all_dates.loc[~is_drop_value, :].copy()

        week_label = all_dates["date_week"].astype(str).str.zfill(2)
        all_dates["name"] = self.dummy_prefix + week_label
        all_dates["value"] = 1
        return all_dates.loc[:, self.FEATURE_COLUMNS]

    def get_matrix(self) -> pd.DataFrame:
        """Build wide matrix from ``get_features``.

        Returns:
            pd.DataFrame:
                ``date`` plus one column per dummy; full daily grid with
                ``0`` fill.
        """
        feature_data = self.get_features()
        matrix_data = feature_data.pivot_table(
            index="date", columns="name", values="value",
            aggfunc="sum", fill_value=0)
        all_dates = CalendarDayGrid.create_all_dates(
            start_year=self.start_year, end_year=self.end_year)
        return all_dates.loc[:, ["date"]]\
            .merge(matrix_data.reset_index(), on="date", how="left")\
            .fillna(0)


class SazonalityWeeklyDummyFeatures:
    """Day-of-week dummies (pattern repeats every week)."""

    FEATURE_COLUMNS = ["date", "name", "value"]
    """Columns to return in the feature table."""

    def __init__(self, start_year: int, end_year: int,
                 drop_value: int | None = 6,
                 dummy_prefix: str = "weekday_dummy__"):
        """Store year span and optional reference weekday to omit.

        Args:
            start_year (int):
                First calendar year (inclusive).
            end_year (int):
                Last calendar year (inclusive).
            drop_value (int | None):
                ``day_of_week`` label omitted (pandas Mon=0 … Sun=6);
                default ``6`` drops Sunday. ``None`` disables dropping.
            dummy_prefix (str):
                Prefix for feature ``name`` (suffix is weekday index).
        """
        self.start_year = start_year
        self.end_year = end_year
        self.drop_value = -1 if drop_value is None else drop_value
        self.dummy_prefix = dummy_prefix

    def get_features(self) -> pd.DataFrame:
        """Build long-format weekday dummy rows.

        Returns:
            pd.DataFrame:
                ``FEATURE_COLUMNS``; uses ``day_of_week`` from
                ``CalendarDayGrid``.
        """
        all_dates = CalendarDayGrid.create_all_dates(
            start_year=self.start_year, end_year=self.end_year)

        is_drop_value = all_dates["day_of_week"] == self.drop_value
        all_dates = all_dates.loc[~is_drop_value, :].copy()

        weekday_label = all_dates["day_of_week"].astype(str)
        all_dates["name"] = self.dummy_prefix + weekday_label
        all_dates["value"] = 1
        return all_dates.loc[:, self.FEATURE_COLUMNS]

    def get_matrix(self) -> pd.DataFrame:
        """Build wide matrix from ``get_features``.

        Returns:
            pd.DataFrame:
                ``date`` plus one column per weekday dummy; full daily grid
                with ``0`` on dropped weekdays.
        """
        feature_data = self.get_features()
        matrix_data = feature_data.pivot_table(
            index="date", columns="name", values="value",
            aggfunc="sum", fill_value=0)
        all_dates = CalendarDayGrid.create_all_dates(
            start_year=self.start_year, end_year=self.end_year)
        return all_dates.loc[:, ["date"]]\
            .merge(matrix_data.reset_index(), on="date", how="left")\
            .fillna(0)