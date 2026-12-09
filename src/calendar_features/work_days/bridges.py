"""Detect bridge workdays between non-working days."""
import pandas as pd

# Local imports
from calendar_features.exceptions import CalendarFeaturesValidationError
from calendar_features.work_days.aux.calendar_grid import CalendarDayGrid


class BuildWorkdayBridges:
    """Find workdays sandwiched between two non-workdays."""

    INPUT_COLUMNS = ["date", "name"]
    """Required columns on ``holiday_dates`` at phase entry."""

    OUTPUT_COLUMNS = ["date", "name"]
    """Guaranteed columns at phase exit."""

    _PHASE = "BuildWorkdayBridges"

    @classmethod
    def validate_input(cls, data: pd.DataFrame) -> pd.DataFrame:
        """Validate ``holiday_dates`` before bridge detection.

        Args:
            data (pd.DataFrame):
                Holiday rows; extra columns (for example ``value``) are
                allowed.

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
        """Validate bridge rows before return.

        Args:
            data (pd.DataFrame):
                Bridge rows from ``create_workday_bridges``.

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

        Raises:
            CalendarFeaturesValidationError:
                If input or output validation fails.
        """
        holiday_dates = cls.validate_input(holiday_dates)
        temp_holiday_dates = holiday_dates.loc[:, cls.INPUT_COLUMNS].copy()

        all_dates = CalendarDayGrid.create_all_dates(
            start_year=start_year, end_year=end_year)
        date_with_workday = CalendarDayGrid.set_is_workday(
            date_df=all_dates, holiday_dates=temp_holiday_dates)
        bridges_dates = cls.create_workday_bridges(
            date_with_workday=date_with_workday,
            bridge_name=bridge_name)
        return cls.validate_output(bridges_dates)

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
        is_workday = date_with_workday['is_workday']
        shifted_forward = is_workday.shift(1)
        shifted_forward = shifted_forward.where(
            shifted_forward.notna(), True).astype(bool)
        shifted_backward = is_workday.shift(-1)
        shifted_backward = shifted_backward.where(
            shifted_backward.notna(), True).astype(bool)
        date_with_workday['is_workday_forward'] = shifted_forward
        date_with_workday['is_workday_backward'] = shifted_backward
        is_bridge = (
            date_with_workday['is_workday'] &
            ~date_with_workday['is_workday_forward'] &
            ~date_with_workday['is_workday_backward'])
        bridges_dates = date_with_workday.loc[is_bridge, ["date"]].copy()
        bridges_dates['name'] = bridge_name
        return bridges_dates
