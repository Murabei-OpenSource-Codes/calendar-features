"""Tests for ``WorkDaysFeatures``."""
import unittest
import pandas as pd


# Local imports
from calendar_features.exceptions import CalendarFeaturesValidationError
from calendar_features.work_days.adjacent_days import BuildAdjacentDays
from calendar_features.aux.calendar_grid import CalendarDayGrid
from calendar_features.work_days.bridges import BuildWorkdayBridges
from calendar_features.work_days.work_days import WorkDaysFeatures


class TestWorkDaysFeatures(unittest.TestCase):
    """Tests for ``WorkDaysFeatures``."""

    def test_invalid_year_range_raises(self):
        """start_year after end_year is rejected at construction."""
        with self.assertRaises(CalendarFeaturesValidationError) as ctx:
            WorkDaysFeatures(
                start_year=2026, end_year=2024, country="BR")
        self.assertIn("start_year", ctx.exception.payload)

    def test_empty_country_raises(self):
        """Blank country is rejected at construction."""
        with self.assertRaises(CalendarFeaturesValidationError):
            WorkDaysFeatures(
                start_year=2024, end_year=2024, country="")

    def test_raw_holidays(self):
        """Test the raw_holidays method."""
        features = WorkDaysFeatures(
            start_year=2024, end_year=2026, country="BR",
            language="pt_BR")
        features.raw_holidays()

    def test_get_features_month_business_days(self):
        """business_days adds month workday ordinals to get_features."""
        features = WorkDaysFeatures(
            start_year=2024, end_year=2024, country="BR",
            language="pt_BR",
            business_days=[1, -1],
            business_days_prefix="bd__",
            business_days_value=2.0,
            bridge_name=None,
            adjacent_days_prefix_before=None,
            adjacent_days_prefix_after=None,
        )
        rows = features.get_features()
        bd = rows[rows["name"].str.startswith("bd__")]
        self.assertFalse(bd.empty)
        self.assertTrue((bd["value"] == 2.0).all())
        names = set(bd["name"])
        self.assertIn("bd__01", names)
        self.assertIn("bd__m01", names)

    def test_raw_holidays_with_filter(self):
        """Test raw_holidays with filter."""
        filter_holidays = [
            'Confraternização Universal',
            'Tiradentes',
            'Sexta-feira Santa',
            'Tiradentes']
        features = WorkDaysFeatures(
            start_year=2024, end_year=2026,
            country="BR", language="pt_BR", filter_holidays=filter_holidays)
        raw_holidays = features.raw_holidays()
        self.assertEqual(set(raw_holidays['name']), set(filter_holidays))

    def test_raw_holidays_with_exclude(self):
        """exclude_holidays removes matching names."""
        exclude_holidays = [
            'Confraternização Universal',
            'Sexta-feira Santa',
            'Tiradentes']
        features = WorkDaysFeatures(
            start_year=2024, end_year=2026,
            country="BR", language="pt_BR",
            exclude_holidays=exclude_holidays)
        raw_holidays = features.raw_holidays()
        names = set(raw_holidays['name'])
        self.assertFalse(names & set(exclude_holidays))

    def test_raw_holidays_extend_holidays(self):
        """extend_holidays appends rows after library filter/exclude."""
        extend_holidays = [
            {"date": "2024-06-10", "name": "Custom company day"},
        ]
        features = WorkDaysFeatures(
            start_year=2024, end_year=2024,
            country="BR", language="pt_BR",
            extend_holidays=extend_holidays)
        raw_holidays = features.raw_holidays()
        custom = raw_holidays.loc[
            raw_holidays["name"] == "Custom company day", :]
        self.assertEqual(len(custom), 1)
        self.assertEqual(
            custom.iloc[0]["date"], pd.Timestamp("2024-06-10"))

    def test_extend_holidays_drops_out_of_range_at_init(self):
        """extend_holidays outside the year range are dropped."""
        features = WorkDaysFeatures(
            start_year=2024, end_year=2024, country="BR",
            extend_holidays=[
                {"date": "2023-01-01", "name": "Out of range"},
                {"date": "2024-06-10", "name": "In range"},
            ])
        self.assertEqual(len(features.extend_holidays), 1)
        self.assertEqual(
            features.extend_holidays.iloc[0]["name"], "In range")

    def test_list_holiday_names_includes_library_and_extend(self):
        """Catalog names ignore feature year window; extend names kept."""
        features = WorkDaysFeatures(
            start_year=2024, end_year=2024,
            country="BR", language="pt_BR",
            extend_holidays=[
                {"date": "2023-01-01", "name": "Custom catalog only"}])
        names = features.list_holiday_names()
        self.assertIn("Natal", names)
        self.assertIn("Custom catalog only", names)

    def test_extend_holidays_rejects_duplicate_keys_at_init(self):
        """Duplicate custom (date, name) fails at construction."""
        rows = [
            {"date": "2024-06-10", "name": "Same"},
            {"date": "2024-06-10", "name": "Same"},
        ]
        with self.assertRaises(CalendarFeaturesValidationError) as ctx:
            WorkDaysFeatures(
                start_year=2024, end_year=2024, country="BR",
                extend_holidays=rows)
        self.assertIn("duplicate_row_count", ctx.exception.payload)

    def test_extend_holidays_rejects_invalid_type_at_init(self):
        """extend_holidays must be list[dict] or DataFrame."""
        with self.assertRaises(CalendarFeaturesValidationError):
            WorkDaysFeatures(
                start_year=2024, end_year=2024, country="BR",
                extend_holidays=["only-a-name"])

    def test_extend_holidays_flows_to_get_features(self):
        """Custom holidays participate in composed features."""
        features = WorkDaysFeatures(
            start_year=2024, end_year=2024,
            country="BR", language="pt_BR",
            extend_holidays=[
                {"date": "2024-06-10", "name": "Custom company day"},
            ],
            bridge_name=None,
            adjacent_days_prefix_before=None,
            adjacent_days_prefix_after=None)
        names = set(features.get_features()["name"])
        self.assertIn("Custom company day", names)

    def test_raw_holidays_with_filter_and_exclude(self):
        """filter and exclude apply together."""
        filter_holidays = [
            'Confraternização Universal',
            'Sexta-feira Santa',
            'Tiradentes']
        exclude_holidays = ['Tiradentes']
        features = WorkDaysFeatures(
            start_year=2024, end_year=2026,
            country="BR", language="pt_BR",
            filter_holidays=filter_holidays,
            exclude_holidays=exclude_holidays)
        raw_holidays = features.raw_holidays()
        expected = set(filter_holidays) - set(exclude_holidays)
        self.assertEqual(set(raw_holidays['name']), expected)

    def test_raw_holidays_with_calendar_map(self):
        """calendar_map renames holidays; unmapped use sentinel."""
        filter_holidays = [
            'Confraternização Universal',
            'Sexta-feira Santa',
            'Tiradentes',
            'Dia do Trabalhador']
        exclude_holidays = ['Tiradentes']
        calendar_map = {
            'Confraternização Universal': 'Ano novo',
            'Sexta-feira Santa': 'Feriado',
            'Tiradentes': 'Feriado'}
        features = WorkDaysFeatures(
            start_year=2024, end_year=2024,
            country="BR", language="pt_BR",
            filter_holidays=filter_holidays,
            exclude_holidays=exclude_holidays,
            calendar_map=calendar_map)
        raw_holidays = features.raw_holidays()
        expected = {'Ano novo', 'Feriado', '__other__'}
        self.assertEqual(set(raw_holidays['name']), expected)

    def test_weekday_holidays(self):
        """Test weekday_holidays drops weekend rows."""
        features = WorkDaysFeatures(
            start_year=2022,
            end_year=2026,
            country="BR",
            language="pt_BR")
        weekday_holidays = features.weekday_holidays()
        available_days = set(weekday_holidays['date'].dt.day_of_week)
        self.assertEqual(available_days, {0, 1, 2, 3, 4})

    def test_weekday_holidays_with_keep_list(self):
        """Weekend rows are kept only when the name is in keep_list."""
        keep_list = [
            'Dia do Trabalhador', 'Confraternização Universal',
            'Nossa Senhora Aparecida']
        features = WorkDaysFeatures(
            start_year=2022, end_year=2026,
            country="BR", language="pt_BR",
            non_workday_holidays_keep=keep_list)
        weekday_holidays = features.weekday_holidays()
        day_of_week = weekday_holidays['date'].dt.day_of_week
        is_weekend = day_of_week.isin([5, 6])
        if is_weekend.any():
            weekend_names = set(
                weekday_holidays.loc[is_weekend, 'name'])
            self.assertTrue(weekend_names.issubset(set(keep_list)))

    def test_non_workday_holidays_keep_named_weekend_holidays(self):
        """Listed names stay in weekday_holidays when they fall on a weekend."""
        keep_list = [
            'Natal',
            'Véspera de Ano-Novo',
            'Véspera de Natal',
            'Confraternização Universal',
        ]
        kwargs = dict(
            start_year=1990, end_year=2030,
            country="BR", language="pt_BR")
        with_keep = WorkDaysFeatures(
            **kwargs, non_workday_holidays_keep=keep_list)
        without_keep = WorkDaysFeatures(**kwargs)

        raw = with_keep.raw_holidays()
        is_weekend = raw['date'].dt.day_of_week.isin([5, 6])
        weekend_keep = raw.loc[
            is_weekend & raw['name'].isin(keep_list),
            ['date', 'name']]
        self.assertGreater(
            len(weekend_keep), 0,
            "fixture must include weekend rows for keep_list names")

        weekday_with = with_keep.weekday_holidays()
        weekday_without = without_keep.weekday_holidays()
        for _, row in weekend_keep.iterrows():
            key = (row['date'], row['name'])
            kept = weekday_with.loc[
                (weekday_with['date'] == key[0]) &
                (weekday_with['name'] == key[1])]
            self.assertEqual(
                len(kept), 1,
                msg="Expected weekend row {0!r} on {1}".format(
                    key[1], key[0]))
            dropped = weekday_without.loc[
                (weekday_without['date'] == key[0]) &
                (weekday_without['name'] == key[1])]
            self.assertEqual(
                len(dropped), 0,
                msg="Without keep, weekend row should be removed")

    def test_get_features(self):
        """Smoke test for composed feature table."""
        features = WorkDaysFeatures(
            start_year=2022, end_year=2022,
            country="BR", language="pt_BR")
        result = features.get_features()
        self.assertListEqual(
            list(result.columns), WorkDaysFeatures.FEATURE_COLUMNS)
        dupes = result.duplicated(subset=["date", "name"], keep=False)
        self.assertFalse(dupes.any())

    def test_validate_features_output_raises_on_duplicate_keys(self):
        """Duplicate (date, name) pairs fail output validation."""
        frame = pd.DataFrame({
            "date": pd.to_datetime(["2024-01-01", "2024-01-01"]),
            "name": ["same", "same"],
            "value": [1.0, 2.0],
        })
        with self.assertRaises(CalendarFeaturesValidationError) as ctx:
            WorkDaysFeatures.validate_features_output(frame)
        self.assertIn("duplicate_row_count", ctx.exception.payload)

    def test_build_bridges_rejects_missing_columns(self):
        """Bridge phase validates required input columns."""
        bad = pd.DataFrame({"date": pd.to_datetime(["2024-01-01"])})
        with self.assertRaises(CalendarFeaturesValidationError) as ctx:
            BuildWorkdayBridges.run(
                start_year=2024, end_year=2024, holiday_dates=bad)
        self.assertIn("missing_columns", ctx.exception.payload)

    def test_add_adjacent_days_rejects_invalid_date_type(self):
        """add_adjacent_days raises for unknown date_type."""
        holiday_dates = pd.DataFrame({
            "date": pd.to_datetime(["2024-12-25"]),
            "name": ["Christmas"],
        })
        date_df = CalendarDayGrid.create_all_dates(
            start_year=2024, end_year=2024)
        date_df = CalendarDayGrid.set_is_workday(
            date_df=date_df, holiday_dates=holiday_dates)
        with self.assertRaises(CalendarFeaturesValidationError) as ctx:
            BuildAdjacentDays.add_adjacent_days(
                date_df=date_df,
                holiday_dates=holiday_dates,
                prefix="day_before__",
                date_type="sideways",
                skip_holidays=None)
        self.assertEqual(ctx.exception.payload["date_type"], "sideways")