"""Detect bridge workdays between non-working days."""

import pandas as pd


class BuildWorkdayBridges:
    """Find workdays sandwiched between two non-workdays."""

    @classmethod
    def run(cls, start_year: int, end_year: int,
            holiday_dates: pd.DataFrame,
            bridge_name: str = "non_workday_bridge") -> pd.DataFrame:
        """Build bridge rows for the given year range.

        Args:
            start_year (int):
                First year in the daily calendar grid (inclusive).
            end_year (int):
                Last year in the daily calendar grid (inclusive).
            holiday_dates (pd.DataFrame):
                Non-working days with columns ``date`` and ``name``.
            bridge_name (str):
                Label written to ``name`` for each bridge row.

        Returns:
            pd.DataFrame:
                Columns ``date`` and ``name`` for each bridge workday.
        """
        all_dates = cls.create_all_dates(
            start_year=start_year, end_year=end_year)
        date_with_workday = cls.set_is_workday(
            date_df=all_dates, holiday_dates=holiday_dates)
        bridges_dates = cls.create_workday_bridges(
            date_with_workday=date_with_workday,
            bridge_name=bridge_name)
        return bridges_dates

    @classmethod
    def create_all_dates(cls, start_year: int, end_year: int) -> pd.DataFrame:
        """Create one calendar row per day in the year range.

        Args:
            start_year (int):
                First year (inclusive).
            end_year (int):
                Last year (inclusive).

        Returns:
            pd.DataFrame:
                Columns ``date``, ``day_of_week``, and ``is_weekend``.
        """
        start_date = pd.Timestamp(year=start_year, month=1, day=1)
        end_date = pd.Timestamp(year=end_year, month=12, day=31)
        date_df = pd.DataFrame({
            'date': pd.date_range(start=start_date, end=end_date, freq='D')})
        date_df['day_of_week'] = date_df['date'].dt.day_of_week
        date_df['is_weekend'] = date_df['day_of_week'].isin([5, 6])
        return date_df

    @classmethod
    def set_is_workday(cls, date_df: pd.DataFrame,
                       holiday_dates: pd.DataFrame) -> pd.DataFrame:
        """Add ``is_holyday`` and ``is_workday`` to a daily grid.

        Args:
            date_df (pd.DataFrame):
                Daily grid with ``date`` and ``is_weekend``.
            holiday_dates (pd.DataFrame):
                Non-working days with a ``date`` column.

        Returns:
            pd.DataFrame:
                Copy of ``date_df`` with ``is_holyday`` and
                ``is_workday`` (weekday and not a listed holiday).
        """
        temp_df = date_df.copy()
        is_holyday = temp_df['date'].isin(holiday_dates['date'])
        temp_df['is_holyday'] = is_holyday
        temp_df['is_workday'] = ~(temp_df['is_weekend'] | is_holyday)
        return temp_df

    @classmethod
    def create_workday_bridges(cls, date_with_workday: pd.DataFrame,
                               bridge_name: str) -> pd.DataFrame:
        """Select workdays whose neighbors are both non-workdays.

        Args:
            date_with_workday (pd.DataFrame):
                Daily grid with an ``is_workday`` column.
            bridge_name (str):
                Value for the ``name`` column on each bridge row.

        Returns:
            pd.DataFrame:
                Columns ``date`` and ``name`` for bridge workdays only.
        """
        shifted_forward = date_with_workday['is_workday']\
            .shift(1).fillna(True).astype(bool)
        shifted_backward = date_with_workday['is_workday']\
            .shift(-1).fillna(True).astype(bool)
        date_with_workday['is_workday_forward'] = shifted_forward
        date_with_workday['is_workday_backward'] = shifted_backward
        is_bridge = (
            date_with_workday['is_workday'] &
            ~date_with_workday['is_workday_forward'] &
            ~date_with_workday['is_workday_backward'])
        bridges_dates = date_with_workday.loc[is_bridge, ["date"]].copy()
        bridges_dates['name'] = bridge_name
        return bridges_dates