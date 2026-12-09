"""Calendar days immediately before and after holidays."""
import pandas as pd
from typing import Literal

# Local imports
from calendar_features.exceptions import CalendarFeaturesValidationError
from calendar_features.work_days.aux.calendar_grid import CalendarDayGrid


class BuildAdjacentDays:
    """Find the nearest workday before or after each holiday row."""

    INPUT_COLUMNS = ["date", "name"]
    """Required columns on ``holiday_dates`` at phase entry."""

    OUTPUT_COLUMNS = ["date", "name"]
    """Guaranteed columns at phase exit."""

    _PHASE = "BuildAdjacentDays"

    @classmethod
    def validate_input(cls, data: pd.DataFrame) -> pd.DataFrame:
        """Validate ``holiday_dates`` before adjacency build.

        Args:
            data (pd.DataFrame):
                Holiday and bridge rows; extra columns are allowed.

        Returns:
            pd.DataFrame:
                The same frame when validation passes.

        Raises:
            CalendarFeaturesValidationError:
                If required columns or ``date`` dtype are invalid.
        """
        missing = set(cls.INPUT_COLUMNS) - set(data.columns)
        if missing:
            msg = (
                "{phase} input validation failed. Missing columns: "
                "{missing}").format(
                phase=cls._PHASE, missing=sorted(missing))
            raise CalendarFeaturesValidationError(
                message=msg,
                payload={
                    "phase": cls._PHASE,
                    "boundary": "input",
                    "missing_columns": sorted(missing),
                })
        if len(data) != 0:
            date_series = data["date"]
            if not pd.api.types.is_datetime64_any_dtype(date_series):
                msg = (
                    "{phase} input validation failed. Column date must "
                    "be datetime64.").format(phase=cls._PHASE)
                raise CalendarFeaturesValidationError(
                    message=msg,
                    payload={
                        "phase": cls._PHASE,
                        "boundary": "input",
                        "column": "date",
                    })
        return data

    @classmethod
    def validate_output(cls, data: pd.DataFrame) -> pd.DataFrame:
        """Validate adjacent-day rows before return.

        Args:
            data (pd.DataFrame):
                Adjacent workday rows.

        Returns:
            pd.DataFrame:
                ``data`` with columns ``OUTPUT_COLUMNS``.

        Raises:
            CalendarFeaturesValidationError:
                If output schema is invalid.
        """
        missing = set(cls.OUTPUT_COLUMNS) - set(data.columns)
        if missing:
            msg = (
                "{phase} output validation failed. Missing columns: "
                "{missing}").format(
                phase=cls._PHASE, missing=sorted(missing))
            raise CalendarFeaturesValidationError(
                message=msg,
                payload={
                    "phase": cls._PHASE,
                    "boundary": "output",
                    "missing_columns": sorted(missing),
                })
        result = data.loc[:, cls.OUTPUT_COLUMNS]
        if len(result) != 0:
            date_series = result["date"]
            if not pd.api.types.is_datetime64_any_dtype(date_series):
                msg = (
                    "{phase} output validation failed. Column date must "
                    "be datetime64.").format(phase=cls._PHASE)
                raise CalendarFeaturesValidationError(
                    message=msg,
                    payload={
                        "phase": cls._PHASE,
                        "boundary": "output",
                        "column": "date",
                    })
        return result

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
                ``OUTPUT_COLUMNS`` when nothing is produced.

        Raises:
            CalendarFeaturesValidationError:
                If input or output validation fails.
        """
        holiday_dates = cls.validate_input(holiday_dates)
        temp_holiday_dates = holiday_dates.loc[:, cls.INPUT_COLUMNS].copy()

        all_new_dates = []
        date_df = CalendarDayGrid.create_all_dates(
            start_year=start_year, end_year=end_year)
        date_df = CalendarDayGrid.set_is_workday(
            date_df=date_df, holiday_dates=temp_holiday_dates)

        # Create the workday dates before the holidays
        if prefix_before is not None:
            adjacent_dates = cls.add_adjacent_days(
                date_df=date_df, holiday_dates=temp_holiday_dates,
                prefix=prefix_before, date_type="before",
                skip_holidays=skip_before)
            all_new_dates.append(adjacent_dates)

        # Create the workday dates after the holidays
        if prefix_after is not None:
            adjacent_dates = cls.add_adjacent_days(
                date_df=date_df, holiday_dates=temp_holiday_dates,
                prefix=prefix_after, date_type="after",
                skip_holidays=skip_after)
            all_new_dates.append(adjacent_dates)

        # Fallback to an empty DataFrame if no new dates were created.
        if len(all_new_dates) != 0:
            combined = pd.concat(all_new_dates, ignore_index=True)
            return cls.validate_output(combined)
        empty = pd.DataFrame(columns=cls.OUTPUT_COLUMNS)
        return cls.validate_output(empty)

    @classmethod
    def add_adjacent_days(cls, date_df: pd.DataFrame,
                          holiday_dates: pd.DataFrame,
                          prefix: str,
                          date_type: Literal["before", "after"],
                          skip_holidays: list[str] | None) -> pd.DataFrame:
        """Map each holiday to the nearest workday before or after.

        Args:
            date_df (pd.DataFrame):
                Daily grid with ``is_workday`` from ``CalendarDayGrid``.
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
            CalendarFeaturesValidationError:
                If ``date_type`` is not ``"before"`` or ``"after"``.
        """
        shift_days = None
        if date_type == "before":
            shift_days = 1
        elif date_type == "after":
            shift_days = -1
        else:
            msg = (
                "{phase} invalid date_type: {date_type}.").format(
                phase=cls._PHASE, date_type=date_type)
            raise CalendarFeaturesValidationError(
                message=msg,
                payload={
                    "phase": cls._PHASE,
                    "date_type": date_type,
                })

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
        shifted_is_workday = df_with_shifted_data["shifted_is_workday"]
        df_with_shifted_data["shifted_is_workday"] = shifted_is_workday\
            .where(shifted_is_workday.notna(), False).astype(bool)

        # Keep rows where the shifted neighbor is a workday (not a holiday).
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
