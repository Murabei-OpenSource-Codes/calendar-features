"""Work-day calendar features (holidays, bridges, month ordinals, adjacent days).

Example:
    ::
        from calendar_features.work_days import WorkDaysFeatures

        rows = WorkDaysFeatures(
            start_year=2024, end_year=2024, country="BR",
            language="pt_BR").get_features()
"""

from calendar_features.work_days.month_business_day import MonthBusinessDay
from calendar_features.work_days.work_days import WorkDaysFeatures

__all__ = ["MonthBusinessDay", "WorkDaysFeatures"]