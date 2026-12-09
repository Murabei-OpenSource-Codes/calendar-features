"""Work-day calendar feature builders."""
import holidays
import pandas as pd
from holidays.constants import OPTIONAL, PUBLIC


# Local imports
from calendar_features.exceptions import CalendarFeaturesValidationError
from calendar_features.work_days.sentinels import OTHER_HOLIDAY_MAP
from calendar_features.work_days.bridges import BuildWorkdayBridges
from calendar_features.work_days.adjacent_days import BuildAdjacentDays


class WorkDaysFeatures:
    """Compose holiday, bridge, and adjacent-day feature tables.

    Uses the ``holidays`` package for national calendars. ``get_features``
    returns long-format rows with ``date``, ``name``, and ``value`` (see
    ``FEATURE_COLUMNS``).
    """

    FEATURE_COLUMNS = ["date", "name", "value"]
    """Columns to return in the feature table."""

    WEEKDAY_HOLIDAYS_COLUMNS = ["date", "name"]
    """Columns to return in the weekday holidays table."""

    def __init__(self, start_year: int, end_year: int, country: str,
                 subdiv: str | None = None,
                 non_working_categories: list | None = None,
                 language: str | None = None,
                 filter_holidays: list[str] | None = None,
                 calendar_map: dict[str, str] | None = None,
                 exclude_holidays: list[str] | None = None,
                 holiday_value: float = 1.0,
                 weekday_holidays_keep_list: list[str] | None = None,
                 bridge_value: float = 1.0,
                 bridge_name: str | None = "non_workday_bridge",
                 adjacent_value: float = 1.0,
                 adjacent_days_prefix_before: str | None = "day_before__",
                 adjacent_days_prefix_after: str | None = "day_after__",
                 adjacent_skip_before: list[str] | None = None,
                 adjacent_skip_after: list[str] | None = None):
        """Store configuration for ``get_features`` and helpers.

        Args:
            start_year (int):
                First year loaded from the holiday calendar (inclusive).
            end_year (int):
                Last year loaded from the holiday calendar (inclusive).
            country (str):
                Country code passed to ``holidays.country_holidays``.
            subdiv (str | None):
                State or region code for subdivided holidays.
            non_working_categories (list | None):
                ``holidays`` category list; defaults to public and
                optional holidays.
            language (str | None):
                Holiday label language (for example ``"pt_BR"``).
            calendar_map (dict[str, str] | None):
                Maps source holiday names to feature group names.
            filter_holidays (list[str] | None):
                If set, keep only these holiday names from the calendar.
            exclude_holidays (list[str] | None):
                Holiday names removed after filtering.
            weekday_holidays_keep_list (list[str] | None):
                Weekend holiday names kept in ``weekday_holidays``.
            bridge_name (str | None):
                ``name`` label for bridge workdays; ``None`` skips
                bridges in ``get_features``.
            adjacent_days_prefix_before (str | None):
                Prefix for the day-before feature ``name``; ``None``
                skips before rows in ``get_features``.
            adjacent_days_prefix_after (str | None):
                Prefix for the day-after feature ``name``; ``None``
                skips after rows in ``get_features``.
            adjacent_skip_before (list[str] | None):
                Holiday names excluded when building before-adjacent
                rows; defaults to ``[bridge_name]``.
            adjacent_skip_after (list[str] | None):
                Holiday names excluded when building after-adjacent
                rows; defaults to ``[bridge_name]``.

        Raises:
            CalendarFeaturesValidationError:
                If ``start_year`` is after ``end_year`` or ``country``
                is missing or blank.
        """
        self.validate_config(
            start_year=start_year, end_year=end_year, country=country)
        self.start_year = start_year
        self.end_year = end_year
        self.country = country
        self.subdiv = subdiv
        self.non_working_categories = \
            non_working_categories or [PUBLIC, OPTIONAL]
        self.language = language
        self.calendar_map = calendar_map
        self.filter_holidays = filter_holidays
        self.exclude_holidays = exclude_holidays
        self.weekday_holidays_keep_list = weekday_holidays_keep_list
        self.holiday_value = holiday_value
        self.bridge_value = bridge_value
        self.adjacent_value = adjacent_value

        # Bridges args
        self.bridge_name = bridge_name

        # Adjacent days args
        self.adjacent_days_prefix_before = adjacent_days_prefix_before
        self.adjacent_days_prefix_after = adjacent_days_prefix_after

        # Do not create adjacent days for the dates, but consider them on
        # the working to calculate the days before and after the holidays.
        self.adjacent_skip_before = adjacent_skip_before or [bridge_name]
        self.adjacent_skip_after = adjacent_skip_after or [bridge_name]

    @classmethod
    def validate_config(cls, start_year: int, end_year: int,
                        country: str) -> None:
        """Validate constructor arguments for year range and country.

        Args:
            start_year (int):
                First calendar year (inclusive).
            end_year (int):
                Last calendar year (inclusive).
            country (str):
                Country code for ``holidays.country_holidays``.

        Raises:
            CalendarFeaturesValidationError:
                If the year range is inverted or ``country`` is invalid.
        """
        if end_year < start_year:
            msg = (
                "Invalid year range: start_year={start_year} is after "
                "end_year={end_year}.").format(
                start_year=start_year, end_year=end_year)
            raise CalendarFeaturesValidationError(
                message=msg,
                payload={
                    "start_year": start_year,
                    "end_year": end_year})

        if not isinstance(country, str) or not country.strip():
            msg = (
                "Invalid country: expected a non-empty string, got "
                "{country!r}.").format(country=country)
            raise CalendarFeaturesValidationError(
                message=msg,
                payload={"country": country})

    @classmethod
    def validate_raw_holidays_output(cls, data: pd.DataFrame) -> pd.DataFrame:
        """Validate ``raw_holidays`` output schema.

        Args:
            data (pd.DataFrame):
                Holiday rows before weekday filtering.

        Returns:
            pd.DataFrame:
                ``data`` with ``WEEKDAY_HOLIDAYS_COLUMNS``.

        Raises:
            CalendarFeaturesValidationError:
                If output columns or dtypes are invalid.
        """
        phase = "WorkDaysFeatures.raw_holidays"
        missing = set(cls.WEEKDAY_HOLIDAYS_COLUMNS) - set(data.columns)
        if missing:
            msg = (
                "{phase} output validation failed. Missing columns: "
                "{missing}").format(phase=phase, missing=sorted(missing))
            raise CalendarFeaturesValidationError(
                message=msg,
                payload={
                    "phase": phase,
                    "boundary": "output",
                    "missing_columns": sorted(missing),
                })
        result = data.loc[:, cls.WEEKDAY_HOLIDAYS_COLUMNS]
        if len(result) != 0:
            date_series = result["date"]
            if not pd.api.types.is_datetime64_any_dtype(date_series):
                msg = (
                    "{phase} output validation failed. Column date must "
                    "be datetime64.").format(phase=phase)
                raise CalendarFeaturesValidationError(
                    message=msg,
                    payload={
                        "phase": phase,
                        "boundary": "output",
                        "column": "date",
                    })
        return result

    @classmethod
    def validate_features_output(cls, data: pd.DataFrame) -> pd.DataFrame:
        """Validate ``get_features`` output schema.

        Args:
            data (pd.DataFrame):
                Composed feature table.

        Returns:
            pd.DataFrame:
                ``data`` with ``FEATURE_COLUMNS``.

        Raises:
            CalendarFeaturesValidationError:
                If output columns, dtypes, or unique ``(date, name)``
                keys are invalid.
        """
        phase = "WorkDaysFeatures.get_features"
        missing = set(cls.FEATURE_COLUMNS) - set(data.columns)
        if missing:
            msg = (
                "{phase} output validation failed. Missing columns: "
                "{missing}").format(phase=phase, missing=sorted(missing))
            raise CalendarFeaturesValidationError(
                message=msg,
                payload={
                    "phase": phase,
                    "boundary": "output",
                    "missing_columns": sorted(missing),
                })
        result = data.loc[:, cls.FEATURE_COLUMNS]
        if len(result) != 0:
            date_series = result["date"]
            if not pd.api.types.is_datetime64_any_dtype(date_series):
                msg = (
                    "{phase} output validation failed. Column date must "
                    "be datetime64.").format(phase=phase)
                raise CalendarFeaturesValidationError(
                    message=msg,
                    payload={
                        "phase": phase,
                        "boundary": "output",
                        "column": "date",
                    })
            value_series = result["value"]
            if not pd.api.types.is_numeric_dtype(value_series):
                msg = (
                    "{phase} output validation failed. Column value must "
                    "be numeric.").format(phase=phase)
                raise CalendarFeaturesValidationError(
                    message=msg,
                    payload={
                        "phase": phase,
                        "boundary": "output",
                        "column": "value",
                    })
            is_duplicate = result.duplicated(
                subset=["date", "name"], keep=False)
            if is_duplicate.any():
                dup_keys = result.loc[is_duplicate, ["date", "name"]]\
                    .drop_duplicates()
                sample = []
                for _, row in dup_keys.head(10).iterrows():
                    sample.append({
                        "date": row["date"].isoformat(),
                        "name": row["name"],
                    })
                dupe_count = int(is_duplicate.sum())
                msg = (
                    "{phase} output validation failed. Duplicate "
                    "(date, name) rows: {count}.").format(
                    phase=phase, count=dupe_count)
                raise CalendarFeaturesValidationError(
                    message=msg,
                    payload={
                        "phase": phase,
                        "boundary": "output",
                        "duplicate_row_count": dupe_count,
                        "duplicate_keys_sample": sample,
                    })
        return result

    def get_features(self) -> pd.DataFrame:
        """Build weekday holidays, bridges, and adjacent-day rows.

        Raises if the composed table contains duplicate ``(date, name)``
        keys (see ``validate_features_output``).

        Returns:
            pd.DataFrame:
                Long-format table with ``date``, ``name``, and ``value``.

        Raises:
            CalendarFeaturesValidationError:
                If a sub-phase or output validation fails.
        """
        all_holidays = self.weekday_holidays()
        all_holidays['value'] = self.holiday_value

        # Workdays between non-workdays ("bridges"); often modeled
        # separately from a normal weekday.
        if self.bridge_name is not None:
            bridges_dates = BuildWorkdayBridges.run(
                start_year=self.start_year, end_year=self.end_year,
                holiday_dates=all_holidays, bridge_name=self.bridge_name)
            bridges_dates['value'] = self.bridge_value
            all_holidays = pd.concat([
                all_holidays, bridges_dates], ignore_index=True)

        add_adjacent_days = (
            self.adjacent_days_prefix_before is not None or
            self.adjacent_days_prefix_after is not None)
        if add_adjacent_days:
            adjacent_days_dates = BuildAdjacentDays.run(
                start_year=self.start_year,
                end_year=self.end_year,
                holiday_dates=all_holidays,
                prefix_before=self.adjacent_days_prefix_before,
                prefix_after=self.adjacent_days_prefix_after,
                skip_before=self.adjacent_skip_before,
                skip_after=self.adjacent_skip_after)
            adjacent_days_dates['value'] = self.adjacent_value
            all_holidays = pd.concat([
                all_holidays, adjacent_days_dates], ignore_index=True)

        features = all_holidays.reset_index(drop=True)
        return self.validate_features_output(features)

    def raw_holidays(self) -> pd.DataFrame:
        """Load holidays for the configured years and filters.

        Returns:
            pd.DataFrame:
                Columns ``date`` (datetime) and ``name`` after filter,
                exclude, and optional ``calendar_map``.

        Raises:
            CalendarFeaturesValidationError:
                If output validation fails.
        """
        range_years = list(range(self.start_year, self.end_year + 1))

        cal = holidays.country_holidays(
            country=self.country, subdiv=self.subdiv, years=range_years,
            categories=self.non_working_categories,
            language=self.language)
        df_cal = pd.DataFrame(cal.items(), columns=["date", "name"])

        # Filter and exclude the holidays that will not be used
        if self.filter_holidays is not None:
            index_filter_holidays = df_cal['name'].isin(self.filter_holidays)
        else:
            index_filter_holidays = pd.Series([True] * len(df_cal))
        if self.exclude_holidays is not None:
            index_exclude_holidays = df_cal['name'].isin(self.exclude_holidays)
        else:
            index_exclude_holidays = pd.Series([False] * len(df_cal))
        df_cal = df_cal\
            .loc[index_filter_holidays & ~index_exclude_holidays, :]

        # If a map dictionary is provided, group the holidays by the map key
        # if not mapped, it will be grouped as `OTHER_HOLIDAY_MAP`.
        if self.calendar_map is not None:
            # Fallback sentinel for holidays not mapped to a category.
            sentinel_other = self.calendar_map\
                .get(OTHER_HOLIDAY_MAP, OTHER_HOLIDAY_MAP)
            df_cal['name'] = df_cal['name']\
                .map(self.calendar_map).fillna(sentinel_other)

        # Parse dates as datetime for day-of-week and related properties.
        df_cal['date'] = pd.to_datetime(df_cal['date'])
        return self.validate_raw_holidays_output(df_cal)

    def weekday_holidays(self) -> pd.DataFrame:
        """Return holidays that fall on a weekday (Mon–Fri).

        Rows on a weekend are dropped unless the holiday name is in
        ``weekday_holidays_keep_list``.

        Returns:
            pd.DataFrame:
                Columns ``date`` and ``name``; weekend rows only if
                kept via ``weekday_holidays_keep_list``.
        """
        raw_holidays = self.raw_holidays().copy()

        day_of_week = raw_holidays['date'].dt.day_of_week
        is_on_weekend = day_of_week.isin([5, 6])

        keep_names = self.weekday_holidays_keep_list or []
        is_keep_on_weekend = raw_holidays['name'].isin(keep_names)
        return raw_holidays\
            .loc[~is_on_weekend | is_keep_on_weekend,
                 self.WEEKDAY_HOLIDAYS_COLUMNS]\
            .reset_index(drop=True)
