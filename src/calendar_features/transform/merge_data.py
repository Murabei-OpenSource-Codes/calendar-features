"""Merge data from different sources."""
import pandas as pd
from functools import reduce


# Local imports
from calendar_features.aux.calendar_grid import CalendarDayGrid
from calendar_features.exceptions import CalendarFeaturesValidationError


class MergeData:
    """Auxiliary merge helpers; call ``merge_matrixes`` / ``merge_and_build_matrix`` on the class."""

    LONG_COLUMNS = ["date", "name", "value"]
    """The columns of a long table."""

    _DATE_COLUMN = "date"
    """The name of the date column."""

    @classmethod
    def _order_by_date(cls, data: pd.DataFrame) -> pd.DataFrame:
        if len(data) == 0:
            return data
        return data.sort_values(by=cls._DATE_COLUMN).reset_index(drop=True)

    @classmethod
    def _normalize_date_column(cls, data: pd.DataFrame,
                               phase: str, table_index: int) -> pd.DataFrame:
        if cls._DATE_COLUMN not in data.columns:
            raise CalendarFeaturesValidationError(
                message=(
                    "{phase} failed. Table at index {table_index} missing "
                    "column date."),
                payload={
                    "phase": phase,
                    "table_index": table_index,
                    "missing_columns": [cls._DATE_COLUMN]})
        result = data.copy()

        try:
            result[cls._DATE_COLUMN] = pd.to_datetime(result[cls._DATE_COLUMN])
        except (TypeError, ValueError) as err:
            raise CalendarFeaturesValidationError(
                message=(
                    "{phase} failed. Table at index {table_index}: date could "
                    "not be parsed as datetime."),
                payload={
                    "phase": phase,
                    "table_index": table_index,
                    "column": cls._DATE_COLUMN,
                    "error": str(err)})

        if not pd.api.types.is_datetime64_any_dtype(result[cls._DATE_COLUMN]):
            raise CalendarFeaturesValidationError(
                message=(
                    "{phase} failed. Table at index {table_index}: date must "
                    "be datetime64."),
                payload={
                    "phase": phase,
                    "table_index": table_index,
                    "column": cls._DATE_COLUMN})
        return result

    @classmethod
    def _assert_unique_date_name(cls, data: pd.DataFrame, phase: str) -> None:
        if len(data) == 0:
            return
        is_duplicate = data.duplicated(subset=["date", "name"], keep=False)
        if not is_duplicate.any():
            return
        dup_keys = data.loc[is_duplicate, ["date", "name"]].drop_duplicates()
        sample = [
            {
                "date": pd.Timestamp(row["date"]).isoformat(),
                "name": row["name"],
            }
            for _, row in dup_keys.head(10).iterrows()
        ]
        count = int(is_duplicate.sum())
        raise CalendarFeaturesValidationError(
            message="{phase} failed. Duplicate (date, name) rows: {count}.",
            payload={
                "phase": phase,
                "count": count,
                "duplicate_row_count": count,
                "duplicate_keys_sample": sample})

    @classmethod
    def _assert_unique_dates(cls, data: pd.DataFrame, phase: str,
                             table_index: int) -> None:
        if len(data) == 0:
            return None

        is_duplicate = data.duplicated(subset=[cls._DATE_COLUMN], keep=False)
        if not is_duplicate.any():
            return None

        dup_dates = data.loc[is_duplicate, cls._DATE_COLUMN].drop_duplicates()
        sample = [
            pd.Timestamp(value).isoformat()
            for value in dup_dates.head(10)]
        count = int(is_duplicate.sum())
        raise CalendarFeaturesValidationError(
            message=(
                "{phase} failed. Table at index {table_index} has duplicate "
                "date rows: {count}."),
            payload={
                "phase": phase,
                "table_index": table_index,
                "count": count,
                "duplicate_row_count": count,
                "duplicate_dates_sample": sample})

    @classmethod
    def _feature_columns(cls, data: pd.DataFrame) -> list[str]:
        return [col for col in data.columns if col != cls._DATE_COLUMN]

    @classmethod
    def _assert_no_overlapping_feature_columns(cls, frames: list[pd.DataFrame],
                                               phase: str) -> None:
        seen: set[str] = set()
        for index, frame in enumerate(frames):
            columns = set(cls._feature_columns(frame))
            overlap = seen & columns
            if overlap:
                overlap_sorted = sorted(overlap)
                raise CalendarFeaturesValidationError(
                    message=(
                        "{phase} failed. Overlapping feature column names "
                        "between tables: {overlap}."),
                    payload={
                        "phase": phase,
                        "table_index": index,
                        "overlap": overlap_sorted,
                        "overlapping_columns": overlap_sorted})
            seen |= columns

    @classmethod
    def _validate_long_table(cls, data: pd.DataFrame, phase: str,
                             table_index: int) -> pd.DataFrame:
        missing = set(cls.LONG_COLUMNS) - set(data.columns)
        if missing:
            missing_sorted = sorted(missing)
            raise CalendarFeaturesValidationError(
                message=(
                    "{phase} failed. Table at index {table_index} missing "
                    "columns: {missing}."),
                payload={
                    "phase": phase,
                    "table_index": table_index,
                    "missing": missing_sorted,
                    "missing_columns": missing_sorted})
        return cls._normalize_date_column(
            data=data.loc[:, cls.LONG_COLUMNS].copy(),
            phase=phase,
            table_index=table_index,
        )

    @classmethod
    def _prepare_wide_table(cls, data: pd.DataFrame, phase: str,
                            table_index: int) -> pd.DataFrame:
        normalized = cls._normalize_date_column(
            data=data.copy(), phase=phase, table_index=table_index)
        cls._assert_unique_dates(
            data=normalized, phase=phase, table_index=table_index)
        return normalized

    @classmethod
    def merge_and_build_matrix(cls, list_of_features: list[pd.DataFrame]
                              ) -> pd.DataFrame:
        """Merge long tables and pivot to a wide matrix.

        Args:
            list_of_features (list[pd.DataFrame]):
                Long tables with columns ``date``, ``name``, and ``value``.

        Returns:
            pd.DataFrame:
                ``date`` plus one column per feature ``name``; every
                calendar day from min to max year in the inputs;
                rows sorted by ``date``; missing cells ``0``.

        Raises:
            CalendarFeaturesValidationError:
                If schema, ``date`` dtype, or duplicate ``(date, name)``
                keys are invalid.
        """
        phase = "MergeData.merge_and_build_matrix"
        if len(list_of_features) == 0:
            return pd.DataFrame(columns=[cls._DATE_COLUMN])

        validated = [
            cls._validate_long_table(
                data=frame, phase=phase, table_index=index)
            for index, frame in enumerate(list_of_features)
        ]
        merged_features = pd.concat(validated, ignore_index=True)
        cls._assert_unique_date_name(data=merged_features, phase=phase)
        matrix = merged_features.pivot_table(
            index=cls._DATE_COLUMN,
            columns="name",
            values="value",
            aggfunc="sum",
            fill_value=0,
        ).reset_index()
        years = merged_features[cls._DATE_COLUMN].dt.year
        start_year = int(years.min())
        end_year = int(years.max())
        all_dates = CalendarDayGrid.create_all_dates(
            start_year=start_year, end_year=end_year)
        result = all_dates.loc[:, [cls._DATE_COLUMN]].merge(
            matrix, on=cls._DATE_COLUMN, how="left").fillna(0)
        return cls._order_by_date(result)

    @classmethod
    def merge_matrixes(cls, list_of_matrix: list[pd.DataFrame]
                      ) -> pd.DataFrame:
        """Merge wide matrices on ``date``.

        Args:
            list_of_matrix (list[pd.DataFrame]):
                Wide tables each with a ``date`` column and feature columns.

        Returns:
            pd.DataFrame:
                Outer join on ``date``; rows sorted by ``date``; missing
                cells ``0``.

        Raises:
            CalendarFeaturesValidationError:
                If ``date`` is missing, dtypes differ, dates repeat within
                a table, or feature column names overlap across tables.
        """
        phase = "MergeData.merge_matrixes"
        if len(list_of_matrix) == 0:
            return pd.DataFrame(columns=[cls._DATE_COLUMN])

        prepared = [
            cls._prepare_wide_table(
                data=frame, phase=phase, table_index=index)
            for index, frame in enumerate(list_of_matrix)]
        if len(prepared) == 1:
            return cls._order_by_date(prepared[0])

        cls._assert_no_overlapping_feature_columns(
            frames=prepared, phase=phase)
        merged = reduce(
            lambda left, right: left.merge(
                right=right, on=cls._DATE_COLUMN, how="outer"),
            prepared)
        merged = merged.fillna(0)
        return cls._order_by_date(merged)
