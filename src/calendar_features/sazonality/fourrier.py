"""Sazonality feature engineering for time-series modeling."""
import numpy as np
import pandas as pd

# Local imports
from calendar_features.aux.calendar_grid import CalendarDayGrid


def calculate_fourrier_series(time_index: pd.Series, harmonic: int, fun: str,
                              period: int) -> pd.Series:
    """Compute ``sin`` or ``cos`` for one harmonic over a repeating index.

    Uses ``2π k t / period`` where ``t`` is the position inside the cycle
    (``time_index`` wrapped to ``1 .. period``).

    Args:
        time_index (pd.Series):
            Integer step within the cycle (for example day-of-year ``1..365``).
        harmonic (int):
            Harmonic order ``k`` (``>= 1``), not the count of terms to build.
        fun (str):
            ``"sin"`` or ``"cos"``.
        period (int):
            Seasonal cycle length (for example ``365`` for annual).

    Returns:
        pd.Series:
            Fourier term aligned with ``time_index.index``.

    Raises:
        ValueError:
            If ``period`` or ``harmonic`` is invalid or ``fun`` is not
            ``sin``/``cos``.
    """
    if period <= 0:
        raise ValueError("period must be a positive integer")
    if harmonic < 1:
        raise ValueError("harmonic must be >= 1")

    fun_name = fun.lower()
    if fun_name not in ("sin", "cos"):
        raise ValueError("fun must be 'sin' or 'cos'")

    t = time_index.astype(int)
    cycled = ((t - 1) % period) + 1
    angle = 2 * np.pi * harmonic * cycled / period
    values = np.sin(angle) if fun_name == "sin" else np.cos(angle)
    return pd.Series(values, index=time_index.index)


def validate_functions(functions: list[str]) -> list[str]:
    """Normalize and validate Fourier function names.

    Args:
        functions (list[str]):
            Names of trig functions to emit (``sin``, ``cos``).

    Returns:
        list[str]:
            Lowercase function names.

    Raises:
        ValueError:
            If the list is empty or contains unsupported names.
    """
    if len(functions) == 0:
        raise ValueError("functions must not be empty")
    allowed = {"sin", "cos"}
    normalized = [name.lower() for name in functions]
    unsupported = sorted(set(normalized) - allowed)
    if unsupported:
        msg = (
            "functions must be 'sin' and/or 'cos', got: "
            "{unsupported}").format(unsupported=unsupported)
        raise ValueError(msg)
    return normalized


def validate_variable_template(variable_template: str) -> str:
    """Validate Fourier feature ``name`` template placeholders.

    Args:
        variable_template (str):
            Format string for feature names; must include ``{fun}`` and
            ``{harmonic}``.

    Returns:
        str:
            The same template when valid.

    Raises:
        ValueError:
            If required placeholders are missing or formatting fails.
    """
    required = ("{fun}", "{harmonic}")
    missing = [part for part in required if part not in variable_template]
    if missing:
        msg = (
            "variable_template must contain placeholders: "
            "{missing}").format(missing=", ".join(missing))
        raise ValueError(msg)
    try:
        variable_template.format(fun="sin", harmonic=1)
    except (KeyError, IndexError) as err:
        msg = "variable_template has invalid or extra placeholders"
        raise ValueError(msg) from err
    return variable_template


class SazonalityYearlyFourrierFeatures:
    """Annual Fourier terms from day-of-year (repeats every calendar year)."""

    FEATURE_COLUMNS = ["date", "name", "value"]
    """Columns to return in the feature table."""

    CYCLE_LENGTH = 365
    """Fourier period (day-of-year cycle length)."""

    def __init__(self, start_year: int, end_year: int,
                 n_harmonics: int = 6,
                 functions: list[str] | None = None,
                 variable_template: str = "year_fourier__{fun}_{harmonic}"):
        """Store year span and Fourier harmonic configuration.

        Args:
            start_year (int):
                First calendar year (inclusive).
            end_year (int):
                Last calendar year (inclusive).
            n_harmonics (int):
                Number of harmonic orders ``1 .. n_harmonics`` to emit.
            functions (list[str] | None):
                Trig names (``sin``, ``cos``); default both.
            variable_template (str):
                Feature ``name`` format; must include ``{fun}`` and
                ``{harmonic}``.

        Raises:
            ValueError:
                If ``n_harmonics < 1``, ``functions``, or
                ``variable_template`` is invalid.
        """
        if n_harmonics < 1:
            raise ValueError("n_harmonics must be >= 1")
        self.start_year = start_year
        self.end_year = end_year
        self.n_harmonics = n_harmonics
        raw_functions = ["sin", "cos"] if functions is None else functions
        self.functions = validate_functions(raw_functions)
        self.variable_template = validate_variable_template(
            variable_template)

    def get_features(self) -> pd.DataFrame:
        """Build long-format rows (``date``, ``name``, ``value``).

        Day-of-year is capped to ``CYCLE_LENGTH`` (leap-day fill).

        Returns:
            pd.DataFrame:
                ``FEATURE_COLUMNS``; one row per day per harmonic and
                function.
        """
        all_dates = CalendarDayGrid.create_all_dates(
            start_year=self.start_year, end_year=self.end_year)
        time_index = all_dates["date"].dt.day_of_year\
            .clip(upper=self.CYCLE_LENGTH)
        dates = all_dates["date"]

        parts: list[pd.DataFrame] = []
        for harmonic in range(1, self.n_harmonics + 1):
            for fun in self.functions:
                feature_name = self.variable_template.format(
                    fun=fun, harmonic=harmonic)
                values = calculate_fourrier_series(
                    time_index=time_index, harmonic=harmonic,
                    fun=fun, period=self.CYCLE_LENGTH)
                parts.append(pd.DataFrame({
                    "date": dates, "name": feature_name,
                    "value": values}))

        if len(parts) == 0:
            return pd.DataFrame(columns=self.FEATURE_COLUMNS)
        return pd.concat(parts, ignore_index=True)\
            .loc[:, self.FEATURE_COLUMNS]

    def get_matrix(self) -> pd.DataFrame:
        """Build wide matrix from ``get_features``.

        Returns:
            pd.DataFrame:
                ``date`` plus one column per Fourier term; full daily
                grid with ``0`` fill.
        """
        feature_data = self.get_features()
        if len(feature_data) == 0:
            all_dates = CalendarDayGrid.create_all_dates(
                start_year=self.start_year, end_year=self.end_year)
            return all_dates.loc[:, ["date"]]

        matrix_data = feature_data.pivot_table(
            index="date", columns="name", values="value",
            aggfunc="sum", fill_value=0)
        all_dates = CalendarDayGrid.create_all_dates(
            start_year=self.start_year, end_year=self.end_year)
        return all_dates.loc[:, ["date"]]\
            .merge(matrix_data.reset_index(), on="date", how="left")\
            .fillna(0)


class SazonalityMonthlyFourrierFeatures:
    """Monthly Fourier terms from day-of-month (30-day cycle)."""

    FEATURE_COLUMNS = ["date", "name", "value"]
    """Columns to return in the feature table."""

    CYCLE_LENGTH = 30
    """Fourier period (day-of-month cycle length)."""

    def __init__(self, start_year: int, end_year: int,
                 n_harmonics: int = 4,
                 functions: list[str] | None = None,
                 variable_template: str = "month_fourier__{fun}_{harmonic}"):
        """Store year span and Fourier harmonic configuration.

        Args:
            start_year (int):
                First calendar year (inclusive).
            end_year (int):
                Last calendar year (inclusive).
            n_harmonics (int):
                Number of harmonic orders ``1 .. n_harmonics`` to emit.
            functions (list[str] | None):
                Trig names (``sin``, ``cos``); default both.
            variable_template (str):
                Feature ``name`` format; must include ``{fun}`` and
                ``{harmonic}``.

        Raises:
            ValueError:
                If ``n_harmonics < 1``, ``functions``, or
                ``variable_template`` is invalid.
        """
        if n_harmonics < 1:
            raise ValueError("n_harmonics must be >= 1")

        self.start_year = start_year
        self.end_year = end_year
        self.n_harmonics = n_harmonics
        raw_functions = ["sin", "cos"] if functions is None else functions
        self.functions = validate_functions(raw_functions)
        self.variable_template = validate_variable_template(
            variable_template)

    def get_features(self) -> pd.DataFrame:
        """Build long-format rows (``date``, ``name``, ``value``).

        Day-of-month is capped to ``CYCLE_LENGTH`` (month-end fill).

        Returns:
            pd.DataFrame:
                ``FEATURE_COLUMNS``; one row per day per harmonic and
                function.
        """
        all_dates = CalendarDayGrid.create_all_dates(
            start_year=self.start_year, end_year=self.end_year)
        time_index = all_dates["date"].dt.day\
            .clip(upper=self.CYCLE_LENGTH)
        dates = all_dates["date"]

        parts: list[pd.DataFrame] = []
        for harmonic in range(1, self.n_harmonics + 1):
            for fun in self.functions:
                feature_name = self.variable_template.format(
                    fun=fun, harmonic=harmonic)
                values = calculate_fourrier_series(
                    time_index=time_index, harmonic=harmonic,
                    fun=fun, period=self.CYCLE_LENGTH)
                parts.append(pd.DataFrame({
                    "date": dates, "name": feature_name,
                    "value": values}))

        if len(parts) == 0:
            return pd.DataFrame(columns=self.FEATURE_COLUMNS)
        return pd.concat(parts, ignore_index=True)\
            .loc[:, self.FEATURE_COLUMNS]

    def get_matrix(self) -> pd.DataFrame:
        """Build wide matrix from ``get_features``.

        Returns:
            pd.DataFrame:
                ``date`` plus one column per Fourier term; full daily
                grid with ``0`` fill.
        """
        feature_data = self.get_features()
        if len(feature_data) == 0:
            all_dates = CalendarDayGrid.create_all_dates(
                start_year=self.start_year, end_year=self.end_year)
            return all_dates.loc[:, ["date"]]

        matrix_data = feature_data.pivot_table(
            index="date", columns="name", values="value",
            aggfunc="sum", fill_value=0)
        all_dates = CalendarDayGrid.create_all_dates(
            start_year=self.start_year, end_year=self.end_year)
        return all_dates.loc[:, ["date"]]\
            .merge(matrix_data.reset_index(), on="date", how="left")\
            .fillna(0)
