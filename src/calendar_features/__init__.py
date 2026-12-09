"""Calendar feature engineering for time-series modeling.

Builds work-day and holiday feature tables from national calendars.

Example:
    Brazilian work-day features::

        from calendar_features.work_days import WorkDaysFeatures

        features = WorkDaysFeatures(
            start_year=2024, end_year=2024, country="BR",
            language="pt_BR")
        table = features.get_features()
"""