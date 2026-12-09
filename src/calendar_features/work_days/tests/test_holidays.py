"""Tests for the WorkDaysFeatures class."""
import unittest
from calendar_features.work_days.work_days import WorkDaysFeatures


class TestWorkDaysFeatures(unittest.TestCase):
    """Tests for the WorkDaysFeatures class."""

    def test_raw_holidays(self):
        """Test the raw_holidays method."""
        self = WorkDaysFeatures(
            start_year=2024, end_year=2026,
            country="BR", language="pt_BR")
        raw_holidays = self.raw_holidays()

    def test_raw_holidays_with_filter(self):
        """Test the raw_holidays method with filter."""
        filter_holidays = [
            'Confraternização Universal',
            'Tiradentes',
            'Sexta-feira Santa',
            'Tiradentes']
        self = WorkDaysFeatures(
            start_year=2024, end_year=2026,
            country="BR", language="pt_BR", filter_holidays=filter_holidays)
        raw_holidays = self.raw_holidays()
        set_raw_holidays = set(raw_holidays['name'])
        set_filter_holidays = set(filter_holidays)
        self.assertEqual(set_raw_holidays, set_filter_holidays)

    def test_raw_holidays_with_exclude(self):
        """Test the raw_holidays method with exclude."""
        exclude_holidays = [
            'Confraternização Universal',
            'Sexta-feira Santa',
            'Tiradentes']
        self = WorkDaysFeatures(
            start_year=2024, end_year=2026,
            country="BR", language="pt_BR", filter_holidays=exclude_holidays)
        raw_holidays = self.raw_holidays()
        set_raw_holidays = set(raw_holidays['name'])
        set_exclude_holidays = set(exclude_holidays)
        self.assertNotEqual(
            set_raw_holidays, set_raw_holidays - set_exclude_holidays)

    def test_raw_holidays_with_filter_and_exclude(self):
        """Test filter and exclude together."""
        filter_holidays = [
            'Confraternização Universal',
            'Sexta-feira Santa',
            'Tiradentes']
        exclude_holidays = [
            'Tiradentes']
        self = WorkDaysFeatures(
            start_year=2024, end_year=2026,
            country="BR", language="pt_BR",
            filter_holidays=filter_holidays, exclude_holidays=exclude_holidays)
        raw_holidays = self.raw_holidays()
        set_raw_holidays = set(raw_holidays['name'])
        set_exclude_holidays = set(exclude_holidays)
        set_filter_holidays = set(filter_holidays)
        self.assertNotEqual(
            set_raw_holidays, set_filter_holidays - set_exclude_holidays)

    def test_raw_holidays_with_calendar_map(self):
        """Test calendar_map grouping."""
        filter_holidays = [
            'Confraternização Universal',
            'Sexta-feira Santa',
            'Tiradentes',
            'Dia do Trabalhador']
        exclude_holidays = [
            'Tiradentes']
        calendar_map = {
            'Confraternização Universal': 'Ano novo',
            'Sexta-feira Santa': 'Feriado',
            'Tiradentes': 'Feriado'}
        self = WorkDaysFeatures(
            country="BR", language="pt_BR",
            filter_holidays=filter_holidays, exclude_holidays=exclude_holidays,
            calendar_map=calendar_map)
        raw_holidays = self.raw_holidays()
        set_raw_holidays = set(raw_holidays['name'])
        set_expected = set(['Ano novo', 'Feriado', '__other__'])
        self.assertNotEqual(set_raw_holidays, set_expected)

    def test_weekday_holidays(self):
        """Test weekday_holidays drops weekend rows."""
        self = WorkDaysFeatures(
            start_year=2022,
            end_year=2026,
            country="BR",
            language="pt_BR")
        weekday_holidays = self.weekday_holidays()
        available_days = set(weekday_holidays['date'].dt.dayofweek)
        expected_days = set([0, 1, 2, 3, 4])
        self.assertEqual(available_days, expected_days)

    def test_weekday_holidays_with_keep_list(self):
        """Test weekday_holidays_keep_list keeps weekend names."""
        keep_list = [
            'Dia do Trabalhador', 'Confraternização Universal',
            'Nossa Senhora Aparecida']
        self = WorkDaysFeatures(
            start_year=2022, end_year=2026,
            country="BR", language="pt_BR",
            weekday_holidays_keep_list=keep_list)
        weekday_holidays = self.weekday_holidays()

        day_of_week = weekday_holidays['date'].dt.dayofweek
        is_weekday = day_of_week.isin([0, 1, 2, 3, 4])
        not_weekday_holidays = weekday_holidays.loc[~is_weekday, :]

        set_name = set(not_weekday_holidays.loc[:, "name"])
        self.assertEqual(set_name, set(keep_list))

    def test_get_features(self):
        holiday_obj = WorkDaysFeatures(
            start_year=2022, end_year=2026,
            country="BR", language="pt_BR")
        holiday_obj.get_features()