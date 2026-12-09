# calendar-features

A `scikit-learn`-compatible feature engineering library for time-series modeling, starting with Brazilian calendar mechanics, business/non-working day calculations, and cyclic/Fourier seasonality encoding.

## Purpose & Design Philosophy

Time-series models (forecasting, demand planning, energy consumption, financial series) require deterministic calendar features that are leak-free and easy to compose inside `scikit-learn` pipelines.

* **API Standard:** All feature generators must inherit from `sklearn.base.BaseEstimator` and `sklearn.base.TransformerMixin`, accepting a `pd.DatetimeIndex` (or array-like convertible to `DatetimeIndex`) in `transform(X)` and returning a `pd.DataFrame` indexed by those dates.
* **Holiday Engine:** Built on top of the `holidays` library (`country_holidays("BR")`) rather than unmaintained calendar packages, supporting state subdivisions (`subdiv`), optional holidays (`OPTIONAL`), and custom date overrides (`feriados_customizados`).
* **Language Convention:** Package and repository metadata are in English (`calendar-features` / `calendar_features`); Brazilian-specific classes and output column names use clear, consistent domain naming (currently in Portuguese, e.g., `CalendarioBrasilTransformer`, `eh_dia_util`).

---

## Project Structure

```text
calendar-features/
├── pyproject.toml
├── README.md
├── calendar_features/
│   ├── __init__.py
│   └── calendar.py
└── tests/
    └── test_calendar.py