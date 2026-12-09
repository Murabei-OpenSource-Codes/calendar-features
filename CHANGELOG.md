# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/), and
this project follows [Semantic Versioning](https://semver.org/).

Earlier entries described another package and were removed.

## [Unreleased]

### Added

- `MonthBusinessDay` and `WorkDaysFeatures` options `business_days`,
  `business_days_prefix`, and `business_days_value` (month workday ordinals
  from start or last workday of month)
- `calendar_features.transform.MergeData` — `merge_matrixes` and
  `merge_and_build_matrix` to combine wide or long feature tables on
  `date` (validation, sorted rows, full calendar fill on the long path)

### Changed

- `CalendarFeaturesValidationError` formats `message` from `payload` when
  placeholders match

## [0.0.3] - 2026-12-09

### Added

- `calendar_features.work_days` — `WorkDaysFeatures`, `BuildWorkdayBridges`,
  and `BuildAdjacentDays`
- `calendar_features.aux.calendar_grid` — `CalendarDayGrid` (shared daily
  grid and `is_workday` flags)
- `WorkDaysFeatures.list_holiday_names()`, `get_matrix()`, custom
  `extend_holidays` (out-of-range years dropped at init), and
  `non_workday_holidays_keep` for weekend holiday rows
- `calendar_features.sazonality` — yearly/monthly/weekly dummy builders and
  yearly/monthly Fourier builders (`calculate_fourrier_series`,
  `validate_functions`, `validate_variable_template`)
- `calendar_features.exceptions` — `CalendarFeaturesError` and
  `CalendarFeaturesValidationError` with config and DataFrame boundary
  checks

### Changed

- README documents `WorkDaysFeatures`, sazonality APIs, `src/` layout, and
  test entry points
- Runtime dependencies are `pandas` and `holidays` only
- CI publish job no longer runs `pip install -r requirements.txt` (file not
  present; Poetry build only)

### Removed

- Unused `loguru` dependency
- `tests/test_calendar.py` and sklearn `calendar.py` documentation that were
  not implemented in this package