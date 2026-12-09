"""Work-day calendar feature builders."""
import holidays
import pandas as pd
from holidays.constants import OPTIONAL, PUBLIC


# Local imports
from calendar_features.work_days.sentinels import OTHER_HOLIDAY_MAP
from calendar_features.work_days.bridges import BuildWorkdayBridges
from calendar_features.work_days.adjacent_days import BuildAdjacentDays


class WorkDaysFeatures:
    """Compose holiday, bridge, and adjacent-day feature tables.

    Uses the ``holidays`` package for national calendars, then emits
    long-format rows with ``date`` and ``name`` columns.
    """

    def __init__(
            self,
            start_year: int,
            end_year: int,
            country: str,
            subdiv: str | None = None,
            non_working_categories: list | None = None,
            language: str | None = None,
            calendar_map: dict[str, str] | None = None,
            filter_holidays: list[str] | None = None,
            exclude_holidays: list[str] | None = None,
            weekday_holidays_keep_list: list[str] | None = None,
            bridge_name: str | None = "non_workday_bridge",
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
        """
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

        # Bridges args
        self.bridge_name = bridge_name

        # Adjacent days args
        self.adjacent_days_prefix_before = adjacent_days_prefix_before
        self.adjacent_days_prefix_after = adjacent_days_prefix_after

        # Do not create adjacent days for the dates, but consider them on
        # the working to calculate the days before and after the holidays.
        self.adjacent_skip_before = adjacent_skip_before or [bridge_name]
        self.adjacent_skip_after = adjacent_skip_after or [bridge_name]

    def get_features(self) -> pd.DataFrame:
        """Build weekday holidays, bridges, and adjacent-day rows.

        Returns:
            pd.DataFrame:
                Long-format table with columns ``date`` and ``name``.
        """
        all_holidays = self.weekday_holidays()

        # Add workday days that can be considered "bridges", between
        # non-workdays usually theses have a different behavior from a
        # "normal" workday.
        if self.bridge_name is not None:
            bridges_dates = BuildWorkdayBridges.run(
                start_year=self.start_year, end_year=self.end_year,
                holiday_dates=all_holidays, bridge_name=self.bridge_name)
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
            all_holidays = pd.concat([
                all_holidays, adjacent_days_dates], ignore_index=True)
        return all_holidays.reset_index(drop=True)

    def raw_holidays(self) -> pd.DataFrame:
        """Load holidays for the configured years and filters.

        Returns:
            pd.DataFrame:
                Columns ``date`` (datetime) and ``name`` after filter,
                exclude, and optional ``calendar_map``.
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
            # Allow the user to set a fall back sentinel for holidays
            # that are not mapped to a specific category.
            sentinel_other = self.calendar_map\
                .get(OTHER_HOLIDAY_MAP, OTHER_HOLIDAY_MAP)
            df_cal['name'] = df_cal['name']\
                .map(self.calendar_map).fillna(sentinel_other)

        # Convert the date column to a datetime object, it will allow
        # extract the day of week and other datetime properties.
        df_cal['date'] = pd.to_datetime(df_cal['date'])
        return df_cal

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

        day_of_week = raw_holidays['date'].dt.dayofweek
        is_on_weekend = day_of_week.isin([5, 6])

        keep_names = self.weekday_holidays_keep_list or []
        is_keep_on_weekend = raw_holidays['name'].isin(keep_names)
        return raw_holidays\
            .loc[~is_on_weekend | is_keep_on_weekend]\
            .reset_index(drop=True)
