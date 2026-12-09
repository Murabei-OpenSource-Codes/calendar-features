# calendar-features

Calendar feature tables for time-series modeling: national holidays,
bridge workdays, and adjacent workdays around non-working days.

## Objective and motivation

Build deterministic, long-format calendar features from the `holidays`
package for downstream joins in forecasting and planning pipelines.

### How it is used

Import `WorkDaysFeatures`, configure country and year range, then call
`get_features()` for a `pandas` DataFrame with `date`, `name`, and
`value` columns.

### Scope

This package currently ships the `work_days` submodule only. Holiday
loading, bridges, and adjacent-day helpers live under
`calendar_features.work_days`.

---

## Quick start

```python
from calendar_features.work_days import WorkDaysFeatures

features = WorkDaysFeatures(
    start_year=2024, end_year=2024, country="BR", language="pt_BR")
table = features.get_features()
```

## Design notes

* **Holiday engine:** `holidays.country_holidays` with optional
  `subdiv`, category filters (`PUBLIC`, `OPTIONAL`), and localized
  labels (`language`).
* **Language:** Python symbols and docs are English; holiday names
  follow the calendar locale (for example `pt_BR` for Brazil).

---

## Project structure

```text
calendar-features/
├── pyproject.toml
├── README.md
├── src/
│   └── calendar_features/
│       ├── __init__.py
│       └── work_days/
│           ├── work_days.py
│           ├── bridges.py
│           ├── adjacent_days.py
│           ├── aux/
│           │   └── calendar_grid.py
│           └── tests/
└── tests/
```