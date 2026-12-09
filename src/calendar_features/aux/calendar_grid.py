"""Daily calendar grid shared by bridge and adjacent-day builders."""
import pandas as pd


class CalendarDayGrid:
    """One row per calendar day with weekend and work-day flags."""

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
        """Add ``is_holiday`` and ``is_workday`` to a daily grid.

        Args:
            date_df (pd.DataFrame):
                Daily grid with ``date`` and ``is_weekend``.
            holiday_dates (pd.DataFrame):
                Non-working days with a ``date`` column.

        Returns:
            pd.DataFrame:
                Copy of ``date_df`` with ``is_holiday`` and
                ``is_workday`` columns.
        """
        temp_df = date_df.copy()
        is_holiday = temp_df['date'].isin(holiday_dates['date'])
        temp_df['is_holiday'] = is_holiday
        temp_df['is_workday'] = ~(temp_df['is_weekend'] | is_holiday)
        return temp_df