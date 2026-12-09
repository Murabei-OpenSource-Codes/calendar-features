# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/), and
this project follows [Semantic Versioning](https://semver.org/).

Earlier entries described another package and were removed.

## [Unreleased] - 2026-12-09

### Added

- `calendar_features.work_days` — `WorkDaysFeatures`,
  `BuildWorkdayBridges`, `BuildAdjacentDays`, and
  `aux.calendar_grid.CalendarDayGrid`
- `calendar_features.exceptions` — `CalendarFeaturesError` and
  `CalendarFeaturesValidationError` with config and DataFrame boundary
  checks

### Changed

- README documents the `WorkDaysFeatures` API and `src/` layout
- Runtime dependencies are `pandas` and `holidays` only

### Removed

- Unused `loguru` dependency
- `tests/test_calendar.py` and sklearn `calendar.py` documentation
  that were not implemented in this package