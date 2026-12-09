"""Nth workday-of-month feature rows."""
import pandas as pd

# Local imports
from calendar_features.exceptions import CalendarFeaturesValidationError
from calendar_features.aux.calendar_grid import CalendarDayGrid


class MonthBusinessDay:
    """Tag calendar dates that are the Nth workday of their month."""

    INPUT_COLUMNS = ["date", "name"]
    """Required columns on ``holiday_dates`` at phase entry."""

    OUTPUT_COLUMNS = ["date", "name"]
    """Guaranteed columns at phase exit."""

    _PHASE = "MonthBusinessDay"
    """Phase name."""

    @classmethod
    def validate_input(cls, data: pd.DataFrame) -> pd.DataFrame:
        """Validate ``holiday_dates`` before business-day indexing.

        Args:
            data (pd.DataFrame):
                Holiday rows; must include ``date`` and ``name``.

        Returns:
            pd.DataFrame:
                Copy with columns ``INPUT_COLUMNS`` only.

        Raises:
            CalendarFeaturesValidationError:
                If required columns or ``date`` dtype are invalid.
        """
        missing = set(cls.INPUT_COLUMNS) - set(data.columns)
        if missing:
            msg = (
                "{phase} input validation failed. Missing columns: "
                "{missing}.").format(
                phase=cls._PHASE, missing=sorted(missing))
            raise CalendarFeaturesValidationError(
                message=msg,
                payload={
                    "phase": cls._PHASE,
                    "boundary": "input",
                    "missing_columns": sorted(missing),
                })
        if len(data) != 0:
            if not pd.api.types.is_datetime64_any_dtype(data["date"]):
                msg = (
                    "{phase} input validation failed. date column must be "
                    "a datetime.").format(phase=cls._PHASE)
                raise CalendarFeaturesValidationError(
                    message=msg,
                    payload={
                        "phase": cls._PHASE,
                        "boundary": "input",
                        "column": "date",
                    })
        return data.loc[:, cls.INPUT_COLUMNS].copy()

    @classmethod
    def validate_output(cls, data: pd.DataFrame) -> pd.DataFrame:
        """Validate feature rows before return.

        Args:
            data (pd.DataFrame):
                Candidate output rows.

        Returns:
            pd.DataFrame:
                ``data`` restricted to ``OUTPUT_COLUMNS``.

        Raises:
            CalendarFeaturesValidationError:
                If output schema is invalid.
        """
        missing = set(cls.OUTPUT_COLUMNS) - set(data.columns)
        if missing:
            msg = (
                "{phase} output validation failed. Missing columns: "
                "{missing}.").format(
                phase=cls._PHASE, missing=sorted(missing))
            raise CalendarFeaturesValidationError(
                message=msg,
                payload={
                    "phase": cls._PHASE,
                    "boundary": "output",
                    "missing_columns": sorted(missing),
                })
        return data.loc[:, cls.OUTPUT_COLUMNS]

    @staticmethod
    def _feature_name(prefix: str, ordinal: int) -> str:
        if ordinal > 0:
            return prefix + str(ordinal).zfill(2)
        else:
            return prefix + "m" + str(-ordinal).zfill(2)

    @classmethod
    def run(cls, start_year: int, end_year: int, holiday_dates: pd.DataFrame,
            business_days: list[int], prefix: str = "business_day__"
            ) -> pd.DataFrame:
        """Return one row per (date, name) for selected month workday ordinals.

        Positive values count from the first ``is_workday`` of the month
        (``1``, ``2``, …). Negative values count back from the last workday
        (``-1`` = last, ``-5`` = fifth from the end). Negative ordinals
        use feature names ``{prefix}m05`` (``m`` + zero-padded count from
        end).

        Args:
            start_year (int):
                First year in the daily calendar grid (inclusive).
            end_year (int):
                Last year in the daily calendar grid (inclusive).
            holiday_dates (pd.DataFrame):
                Non-working days with columns ``date`` and ``name``.
            business_days (list[int]):
                Ordinals to emit (positive from month start, negative from
                last workday).
            prefix (str):
                Prefix for the ``name`` column on each row.

        Returns:
            pd.DataFrame:
                Columns ``date`` and ``name`` for each selected workday.

        Raises:
            CalendarFeaturesValidationError:
                If input or output validation fails.
        """
        holiday_dates = cls.validate_input(holiday_dates)
        allowed = set(business_days)
        if not allowed:
            empty = pd.DataFrame(columns=cls.OUTPUT_COLUMNS)
            return cls.validate_output(empty)

        date_df = CalendarDayGrid.create_all_dates(
            start_year=start_year, end_year=end_year)
        date_df = CalendarDayGrid.set_is_workday(
            date_df=date_df, holiday_dates=holiday_dates)

        # Calculate the work day of the month
        date_df = date_df.sort_values("date").reset_index(drop=True)
        month_key = date_df["date"].dt.to_period("M")
        work_flag = date_df["is_workday"].astype(int)
        date_df["workday_of_month"] = work_flag\
            .groupby(month_key).cumsum()

        # Calculate the work day from the end of the month
        work = date_df.loc[date_df["is_workday"]].copy()
        month_key_work = work["date"].dt.to_period("M")
        month_max = work\
            .groupby(month_key_work)["workday_of_month"]\
            .transform("max")
        work["workday_from_end"] = work["workday_of_month"] - month_max - 1

        from_start = {d for d in allowed if d > 0}
        from_end = {d for d in allowed if d < 0}
        mask = pd.Series(False, index=work.index)
        if from_start:
            mask = mask | work["workday_of_month"].isin(from_start)
        if from_end:
            mask = mask | work["workday_from_end"].isin(from_end)
        work = work.loc[mask, :].copy()

        ordinal = work["workday_of_month"].where(
            work["workday_of_month"].isin(from_start),
            work["workday_from_end"],
        )
        work["name"] = ordinal.astype(int).map(
            lambda n: cls._feature_name(prefix, n))

        result = work.loc[:, cls.OUTPUT_COLUMNS].copy()
        return cls.validate_output(result)
