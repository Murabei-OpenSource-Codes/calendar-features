"""Calendar days immediately before and after holidays."""
import pandas as pd
from typing import Literal


class BuildAdjacentDays:
    """Find the nearest workday before or after each holiday row."""

    RETURN_COLUMNS = ["date", "name"]
    """Columns to return."""

    @classmethod
    def run(cls, start_year: int, end_year: int, holiday_dates: pd.DataFrame,
            prefix_before: str = "day_before__",
            prefix_after: str = "day_after__",
            skip_before: list[str] | None = None,
            skip_after: list[str] | None = None) -> pd.DataFrame:
        """Build before/after workday rows for each holiday.

        Args:
            start_year (int):
                First year in the daily calendar grid (inclusive).
            end_year (int):
                Last year in the daily calendar grid (inclusive).
            holiday_dates (pd.DataFrame):
                Rows with ``date`` and ``name`` (holidays and bridges).
            prefix_before (str | None):
                Prepended to ``name`` for before rows; ``None`` skips
                before side.
            prefix_after (str | None):
                Prepended to ``name`` for after rows; ``None`` skips
                after side.
            skip_before (list[str] | None):
                Holiday names ignored when building before rows.
            skip_after (list[str] | None):
                Holiday names ignored when building after rows.

        Returns:
            pd.DataFrame:
                Columns ``date`` and ``name``, or empty with
                ``RETURN_COLUMNS`` when nothing is produced.
        """
        all_new_dates = []
        date_df = cls.create_all_dates(
            start_year=start_year, end_year=end_year)
        date_df = cls.set_is_workday(
            date_df=date_df, holiday_dates=holiday_dates)

        # Create the workday dates before the holidays
        if prefix_before is not None:
            adjacent_dates = cls.add_adjacent_days(
                date_df=date_df, holiday_dates=holiday_dates,
                prefix=prefix_before, date_type="before",
                skip_holidays=skip_before)
            all_new_dates.append(adjacent_dates)

        # Create the workday dates after the holidays
        if prefix_after is not None:
            adjacent_dates = cls.add_adjacent_days(
                date_df=date_df, holiday_dates=holiday_dates,
                prefix=prefix_after, date_type="after",
                skip_holidays=skip_after)
            all_new_dates.append(adjacent_dates)

        # Fall back to an empty dataframe if no new dates were created.
        if len(all_new_dates) != 0:
            return pd.concat(all_new_dates, ignore_index=True)
        else:
            return pd.DataFrame(columns=cls.RETURN_COLUMNS)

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
                ``is_workday`` columns.
        """
        temp_df = date_df.copy()
        is_holyday = temp_df['date'].isin(holiday_dates['date'])
        temp_df['is_holyday'] = is_holyday
        temp_df['is_workday'] = ~(temp_df['is_weekend'] | is_holyday)
        return temp_df

    @classmethod
    def add_adjacent_days(cls, date_df: pd.DataFrame,
                          holiday_dates: pd.DataFrame,
                          prefix: str,
                          date_type: Literal["before", "after"],
                          skip_holidays: list[str] | None) -> pd.DataFrame:
        """Map each holiday to the nearest workday before or after.

        Args:
            date_df (pd.DataFrame):
                Daily grid with ``is_workday`` from ``set_is_workday``.
            holiday_dates (pd.DataFrame):
                Rows with ``date`` and ``name`` to anchor adjacency.
            prefix (str):
                Prepended to ``name`` on each output row.
            date_type (Literal["before", "after"]):
                Whether to take the next workday before or after the
                holiday along the calendar.
            skip_holidays (list[str] | None):
                Holiday names excluded from anchoring.

        Returns:
            pd.DataFrame:
                Columns ``date`` (adjacent workday) and ``name``.

        Raises:
            ValueError:
                If ``date_type`` is not ``"before"`` or ``"after"``.
        """
        shift_days = None
        if date_type == "before":
            shift_days = 1
        elif date_type == "after":
            shift_days = -1
        else:
            msg = "Invalid date_type: {date_type}"\
                .format(date_type=date_type)
            raise ValueError(msg)

        temp_holiday_dates = holiday_dates.copy()
        if skip_holidays is not None:
            temp_holiday_dates = temp_holiday_dates\
                .loc[~temp_holiday_dates['name'].isin(skip_holidays)].copy()

        date_df_with_dates = date_df\
            .merge(temp_holiday_dates, on='date', how='left')
        date_df_with_dates['is_holiday'] = \
            ~date_df_with_dates['name'].isna()

        # Filter only the results that are holidays and working days.
        # This way the shift of the date will be the next working day or
        # a holiday. The holidays will be filtered out.
        is_holiday_working_day = (
            date_df_with_dates['is_holiday'] |
            date_df_with_dates['is_workday'])
        holiday_working_day = date_df_with_dates\
            .loc[is_holiday_working_day, :]

        # Shift the date to get the adjacent day.
        shifted_data = \
            holiday_working_day[["is_workday", "date"]]\
            .shift(shift_days)\
            .add_prefix("shifted_")
        df_with_shifted_data = pd.concat([
            holiday_working_day, shifted_data], axis=1)
        df_with_shifted_data["shifted_is_workday"] = \
            df_with_shifted_data["shifted_is_workday"]\
            .fillna(False)\
            .astype(bool)

        # Filter the adjacent day that is a work day (it will elimite the
        # holidays).
        is_to_filter = (
            df_with_shifted_data["shifted_is_workday"] &
            df_with_shifted_data["is_holiday"])
        data_to_return = df_with_shifted_data\
            .loc[is_to_filter, :]\
            .loc[:, ["shifted_date", "name"]]\
            .rename(columns={"shifted_date": "date", "name": "name"})

        # Add the prefix to the name
        data_to_return["name"] = \
            prefix + data_to_return["name"].astype(str)
        return data_to_return
