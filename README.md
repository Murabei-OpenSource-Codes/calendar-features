# calendar-features

Calendar feature tables for time-series modeling: national holidays, bridge
workdays, and adjacent workdays (`calendar_features.work_days`), plus cyclical
sazonality dummies and Fourier terms (`calendar_features.sazonality`).

For work-day features, the package turns a country calendar from the
[`holidays`](https://pypi.org/project/holidays/) library into deterministic
`pandas` tables you can join to sales, demand, or planning series. Sazonality
builders emit the same long/wide shapes over a daily grid without holiday
logic.

---

## Table of contents

- [Installation](#installation)
- [Quick start](#quick-start)
- [Usage examples](#usage-examples)
- [How the pipeline works](#how-the-pipeline-works)
- [Configuration reference](#configuration-reference)
- [Discovering holiday names](#discovering-holiday-names)
- [Custom and filtered holidays](#custom-and-filtered-holidays)
- [Weekend holidays](#weekend-holidays)
- [Output shapes](#output-shapes)
- [Errors and validation](#errors-and-validation)
- [Advanced building blocks](#advanced-building-blocks)
- [Sazonality features](#sazonality-features)
- [Combining feature tables](#combining-feature-tables)
- [Development and tests](#development-and-tests)
- [Project layout](#project-layout)

---

## Installation

Requires **Python 3.12+**, `pandas`, and `holidays` (see `pyproject.toml`).

From a monorepo checkout, install the package in editable mode with your
usual tool (for example Poetry), or add it as a path dependency.

```bash
pip install pandas holidays
# then install this package from its directory
```

---

## Quick start

Brazilian public calendar, Portuguese labels, single year:

```python
from calendar_features.work_days import WorkDaysFeatures

features = WorkDaysFeatures(
    start_year=2024,
    end_year=2024,
    country="BR",
    language="pt_BR",
)

long_table = features.get_features()
# columns: date, name, value
```

Wide daily matrix (one column per feature name, all days filled with 0 where
absent):

```python
wide_table = features.get_matrix()
# columns: date, <feature_name_1>, <feature_name_2>, ...
```

---

## Usage examples

### Holidays, bridges, adjacent days, and month workdays

```python
from calendar_features.work_days import WorkDaysFeatures

features = WorkDaysFeatures(
    start_year=2024,
    end_year=2024,
    country="BR",
    language="pt_BR",
    business_days=[1, -1],           # 1st and last workday of month
    business_days_prefix="bd__",
    bridge_name="non_workday_bridge",
    adjacent_days_prefix_before="day_before__",
    adjacent_days_prefix_after="day_after__",
)

long_table = features.get_features()
# e.g. name "bd__01", "bd__m01", holiday labels, bridge, day_before__*
```

### Join feature matrix to a daily sales series

```python
import pandas as pd

sales = pd.read_csv("daily_sales.csv", parse_dates=["date"])
# must have a datetime column "date"

calendar_wide = features.get_matrix()
model_df = sales.merge(calendar_wide, on="date", how="left").fillna(0)
```

### Month workdays only (`MonthBusinessDay`)

```python
from calendar_features.work_days import MonthBusinessDay, WorkDaysFeatures

holidays = WorkDaysFeatures(
    start_year=2024, end_year=2024, country="BR", language="pt_BR",
).weekday_holidays()

rows = MonthBusinessDay.run(
    start_year=2024,
    end_year=2024,
    holiday_dates=holidays,
    business_days=[1, 5, -5, -1],
    prefix="business_day__",
)
# names: business_day__01, business_day__05, business_day__m05, business_day__m01
```

### End-to-end calendar + seasonality for modeling

```python
from calendar_features.transform import MergeData
from calendar_features.work_days import WorkDaysFeatures
from calendar_features.sazonality import (
    SazonalityYearlyDummyFeatures,
    SazonalityYearlyFourrierFeatures,
)

work = WorkDaysFeatures(
    start_year=2024, end_year=2024, country="BR", language="pt_BR",
    business_days=[1, -1],
)
saz_dummy = SazonalityYearlyDummyFeatures(
    start_year=2024, end_year=2024, drop_value=1)
saz_fourier = SazonalityYearlyFourrierFeatures(
    start_year=2024, end_year=2024, n_harmonics=2)

X_calendar = MergeData.merge_matrixes([
    work.get_matrix(),
    saz_dummy.get_matrix(),
    saz_fourier.get_matrix(),
])
# one row per day, sorted by date; join X_calendar to your target on "date"
```

---

## How the pipeline works

`WorkDaysFeatures.get_features()` composes several phases:

```text
holidays.country_holidays  →  raw_holidays()
       │                      (filter / exclude / extend / map)
       ▼
weekday_holidays()  ← optional non_workday_holidays_keep
       │
       ├─► BuildWorkdayBridges  (if bridge_name is not None)
       ├─► MonthBusinessDay  (if business_days is not None)
       └─► BuildAdjacentDays  (if before/after prefix is set)
       ▼
validate_features_output  →  long table (date, name, value)
```

- **Holidays** come from the `holidays` package for `country`, optional
  `subdiv`, `non_working_categories`, and `language`.
- **Weekday filter** drops rows on Saturday/Sunday unless the holiday
  `name` is listed in `non_workday_holidays_keep`.
- **Bridges** are workdays sandwiched between two non-workdays (for example
  emendas). They get a separate `name` (`bridge_name`) and `bridge_value`.
- **Month business days** mark the Nth workday of each month from the start
  (`1`, `2`, …) or from the last workday (`-1` → feature suffix `m01`, `-5`
  → `m05`). Controlled by `business_days`, `business_days_prefix`, and
  `business_days_value`.
- **Adjacent days** are the nearest workdays before/after each holiday row;
  feature names are `prefix + original_holiday_name`.

Bridges and adjacent rows are included in the same long table as holidays;
distinguish them by the `name` column.

---

## Configuration reference

Constructor arguments on `WorkDaysFeatures`:

| Parameter | Default | Role |
|-----------|---------|------|
| `start_year`, `end_year` | required | Inclusive year window for features and `raw_holidays`. |
| `country` | required | ISO code passed to `holidays.country_holidays` (for example `"BR"`). |
| `subdiv` | `None` | State/region for subdivided calendars. |
| `non_working_categories` | `PUBLIC`, `OPTIONAL` | Categories from `holidays.constants`. |
| `language` | `None` | Localized holiday labels (for example `"pt_BR"`). |
| `calendar_map` | `None` | Rename library `name` values to grouped feature names. Unmapped names can map to `__other__` via sentinel `OTHER_HOLIDAY_MAP`. |
| `filter_holidays` | `None` | If set, keep only these library names (before extend). |
| `exclude_holidays` | `None` | Remove these names after filter. |
| `extend_holidays` | `None` | Extra rows (`date`, `name`); see [Custom holidays](#custom-and-filtered-holidays). |
| `holiday_value` | `1.0` | `value` for holiday rows in `get_features`. |
| `non_workday_holidays_keep` | `None` | Keep these names even when the date is on a weekend. |
| `business_days` | `None` | Month workday ordinals (for example `[1, -1]`); `None` skips. |
| `business_days_prefix` | `"business_day__"` | Prefix for month workday feature names. |
| `business_days_value` | `1.0` | `value` for month workday rows. |
| `bridge_name` | `"non_workday_bridge"` | Bridge feature name; `None` disables bridges. |
| `bridge_value` | `1.0` | `value` for bridge rows. |
| `adjacent_days_prefix_before` | `"day_before__"` | Prefix for day-before features; `None` skips. |
| `adjacent_days_prefix_after` | `"day_after__"` | Prefix for day-after features; `None` skips. |
| `adjacent_value` | `1.0` | `value` for adjacent rows. |
| `adjacent_skip_before` | `[bridge_name]` | Holiday names ignored when finding “before” anchors. |
| `adjacent_skip_after` | `[bridge_name]` | Same for “after”. |

### Example: filter, group, and custom day

```python
from calendar_features.work_days.sentinels import OTHER_HOLIDAY_MAP

features = WorkDaysFeatures(
    start_year=2024,
    end_year=2024,
    country="BR",
    language="pt_BR",
    filter_holidays=["Natal", "Confraternização Universal"],
    calendar_map={
        "Natal": "Christmas",
        "Confraternização Universal": "NewYear",
        OTHER_HOLIDAY_MAP: "Other",
    },
    extend_holidays=[
        {"date": "2024-12-24", "name": "Company shutdown"},
    ],
    bridge_name=None,
    adjacent_days_prefix_before=None,
    adjacent_days_prefix_after=None,
)
```

---

## Discovering holiday names

Use `list_holiday_names()` to inspect labels before configuring
`filter_holidays`, `exclude_holidays`, or `calendar_map`.

- Scans the **full year span** supported by the `holidays` entity for your
  `country` / `subdiv` / categories / `language` (not limited to
  `start_year` / `end_year`).
- Does **not** apply `filter_holidays`, `exclude_holidays`, or
  `calendar_map`.
- Includes **all** `name` values from validated `extend_holidays` input,
  even rows dropped because their year is outside `[start_year, end_year]`.

```python
names = features.list_holiday_names()
# sorted list of str
```

For names that actually appear in your feature window (after filter,
exclude, extend, and map), use:

```python
features.raw_holidays()["name"].unique()
```

---

## Custom and filtered holidays

### `extend_holidays`

Accepted shapes:

- `list[dict]` with keys `date` and `name`
- `pandas.DataFrame` with columns `date` and `name`

Validated at **construction** (type, columns, parseable dates, non-blank
names, unique `(date, name)` among in-range rows). Rows whose calendar year
is **outside** `[start_year, end_year]` are **dropped** silently; their
names still appear in `list_holiday_names()` via `extend_holiday_names`.

In-range custom rows are appended in `raw_holidays()` after library filter
and exclude. Duplicate `(date, name)` between library and custom data raises
`CalendarFeaturesValidationError`.

### `filter_holidays` / `exclude_holidays`

Apply only to library rows. Custom `extend_holidays` are always appended
when in range.

---

## Weekend holidays

By default, `weekday_holidays()` **removes** holiday rows that fall on
Saturday or Sunday before bridges and adjacent features are built.

Keep specific labels on weekends (for example fixed-date holidays that
matter for retail):

```python
features = WorkDaysFeatures(
    start_year=2024,
    end_year=2024,
    country="BR",
    language="pt_BR",
    non_workday_holidays_keep=[
        "Natal",
        "Véspera de Ano-Novo",
        "Véspera de Natal",
        "Confraternização Universal",
    ],
)
```

Names must match the localized strings from `holidays` (use
`list_holiday_names()` to confirm spelling).

---

## Output shapes

### Long features (`get_features`)

| Column | Description |
|--------|-------------|
| `date` | `datetime64`; calendar day of the feature. |
| `name` | Holiday label, bridge name, or prefixed adjacent name. |
| `value` | Numeric indicator (`holiday_value`, `bridge_value`, or `adjacent_value`). |

Duplicate `(date, name)` pairs are rejected at validation.

Constants: `WorkDaysFeatures.FEATURE_COLUMNS`.

### Wide matrix (`get_matrix`)

Pivots long features, merges every day in `[start_year, end_year]`, fills
missing cells with `0`. Suitable for direct use as model columns indexed by
`date`.

### Intermediate tables

| Method | Columns | Notes |
|--------|---------|--------|
| `raw_holidays()` | `date`, `name` | Library + extend; filter/exclude/map applied. |
| `weekday_holidays()` | `date`, `name` | Weekend filter + `non_workday_holidays_keep`. |

---

## Errors and validation

```python
from calendar_features.exceptions import (
    CalendarFeaturesError,
    CalendarFeaturesValidationError,
)
```

- **`CalendarFeaturesValidationError`**: invalid constructor config,
  `extend_holidays` input, or DataFrame schema / duplicate keys at phase
  boundaries.
- **`CalendarFeaturesError`**: base class with `message`, `payload`, and
  `to_dict()` for logging or APIs.

Example handling:

```python
try:
    table = features.get_features()
except CalendarFeaturesValidationError as err:
    print(err.message)
    print(err.payload)  # phase, boundary, duplicate keys sample, etc.
```

Lower-level builders (`BuildWorkdayBridges`, `BuildAdjacentDays`) raise the
same validation error type on missing columns or bad dtypes.

---

## Advanced building blocks

The main export is `WorkDaysFeatures` from `calendar_features.work_days`
(also `MonthBusinessDay` on that package). You can also call the phases
directly:

| Symbol | Module | Purpose |
|--------|--------|---------|
| `BuildWorkdayBridges` | `calendar_features.work_days.bridges` | Bridge detection on a holiday table. |
| `MonthBusinessDay` | `calendar_features.work_days.month_business_day` | Nth workday of month (from start or end). |
| `BuildAdjacentDays` | `calendar_features.work_days.adjacent_days` | Before/after workday features. |
| `CalendarDayGrid` | `calendar_features.aux.calendar_grid` | Daily grid and `is_workday` flags. |
| `OTHER_HOLIDAY_MAP` | `calendar_features.work_days.sentinels` | Sentinel for unmapped `calendar_map` keys. |
| `MergeData` | `calendar_features.transform` | Merge wide or long feature tables on `date`. |

Phase builders expose `run(...)`, `validate_input`, and `validate_output` for
custom pipelines that do not use `WorkDaysFeatures`.

---

## Sazonality features

Import from `calendar_features.sazonality`. All builders use
`get_features()` (long) and `get_matrix()` (wide, full daily grid).

| Class | Cycle | Long `name` pattern |
|--------|--------|---------------------|
| `SazonalityYearlyDummyFeatures` | month-of-year | `month_dummy__MM` |
| `SazonalityMonthlyDummyFeatures` | week-of-month (4 capped) | `week_dummy__WW` |
| `SazonalityWeeklyDummyFeatures` | day-of-week | `weekday_dummy__D` |
| `SazonalityYearlyFourrierFeatures` | day-of-year (365) | `year_fourier__{fun}_{harmonic}` |
| `SazonalityMonthlyFourrierFeatures` | day-of-month (30) | `month_fourier__{fun}_{harmonic}` |

Dummy classes support `drop_value` (reference level omitted in long format).
Fourier classes use `n_harmonics`, `functions` (`sin`/`cos`), and
`variable_template` with `{fun}` and `{harmonic}`.

```python
from calendar_features.sazonality import (
    SazonalityYearlyFourrierFeatures,
    SazonalityMonthlyDummyFeatures,
)

long_rows = SazonalityMonthlyDummyFeatures(
    start_year=2024, end_year=2024).get_features()
wide = SazonalityYearlyFourrierFeatures(
    start_year=2024, end_year=2024, n_harmonics=3).get_matrix()
```

---

## Combining feature tables

Use `MergeData` from `calendar_features.transform` to join **work_days** and
**sazonality** outputs (or any builders that share a `date` column). Call
methods on the class; do not instantiate it.

**Wide matrices** (for example each builder’s `get_matrix()`):

```python
from calendar_features.transform import MergeData
from calendar_features.work_days import WorkDaysFeatures
from calendar_features.sazonality import SazonalityYearlyDummyFeatures

work_wide = WorkDaysFeatures(
    start_year=2024, end_year=2024, country="BR", language="pt_BR",
).get_matrix()
saz_wide = SazonalityYearlyDummyFeatures(
    start_year=2024, end_year=2024).get_matrix()

combined = MergeData.merge_matrixes([work_wide, saz_wide])
```

**Long tables** (`date`, `name`, `value`) pivot and merge in one step:

```python
long_parts = [
    WorkDaysFeatures(
        start_year=2024, end_year=2024, country="BR", language="pt_BR",
    ).get_features(),
    SazonalityYearlyDummyFeatures(
        start_year=2024, end_year=2024).get_features(),
]
combined = MergeData.merge_and_build_matrix(long_parts)
```

Validation rejects duplicate `(date, name)` in long input, duplicate `date`
rows per wide table, overlapping feature column names across wide tables, and
missing or non-datetime `date` columns. Results are sorted by `date`.

---

## Development and tests

Install dev dependencies:

```bash
pip install -r dev_requirements.txt
```

Run tests (pytest, from package root):

```bash
./run_tests.bash
```

Or unittest discover:

```bash
PYTHONPATH=src python3 -m unittest discover -s src/calendar_features/work_days/tests -v
PYTHONPATH=src python3 -m unittest discover -s src/calendar_features/sazonality/tests -v
PYTHONPATH=src python3 -m unittest discover -s src/calendar_features/transform/tests -v
```

---

## Project layout

```text
calendar-features/
├── pyproject.toml
├── README.md
├── dev_requirements.txt
├── run_tests.bash
└── src/
    └── calendar_features/
        ├── __init__.py
        ├── exceptions.py
        ├── aux/
        │   └── calendar_grid.py     # CalendarDayGrid
        ├── transform/
        │   ├── merge_data.py        # MergeData
        │   └── tests/
        ├── sazonality/
        │   ├── dummy.py
        │   ├── fourrier.py
        │   └── tests/
        └── work_days/
            ├── __init__.py          # WorkDaysFeatures, MonthBusinessDay
            ├── work_days.py         # WorkDaysFeatures
            ├── bridges.py
            ├── month_business_day.py
            ├── adjacent_days.py
            ├── sentinels.py
            └── tests/
```

**Language note:** Python symbols and this README are in English. Holiday
`name` values follow the calendar locale (for example Brazilian Portuguese
when `language="pt_BR"`).