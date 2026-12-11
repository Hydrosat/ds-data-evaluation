"""
Functions for preparing and comparing model and measured time series data.
"""
import numpy as np
import pandas as pd
from accuracy_initial.config import ComparisonConfig



class IncompleteDailyIncrementsError(ValueError):
    """Daily increments do not fully cover the requested accumulation period."""


def _clean_series(series: pd.Series) -> pd.Series:
    if not isinstance(series.index, pd.DatetimeIndex):
        raise ValueError("Comparison series require a DatetimeIndex")
    if series.index.hasnans or series.index.has_duplicates:
        raise ValueError("Comparison dates must be valid and unique")
    if series.index.tz is not None or not series.index.equals(series.index.normalize()):
        raise ValueError("Comparison dates must be timezone-naive daily dates")
    values = pd.to_numeric(series, errors="raise").astype(float).sort_index()
    if np.isinf(values.to_numpy()).any():
        raise ValueError("Comparison values must not be infinite")
    return values


def _accumulate_daily(
    series: pd.Series,
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.Series:
    required_dates = pd.date_range(start, end, name=series.index.name)
    increments = series.reindex(required_dates)
    missing = increments.index[increments.isna()]
    if not missing.empty:
        raise IncompleteDailyIncrementsError(
            f"Missing {len(missing)} daily increments; first missing date: "
            f"{missing[0].date()}"
        )
    return increments.cumsum()


def prepare_series(
    series: pd.Series,
    representation: str,
    comparison: ComparisonConfig,
) -> pd.Series:
    """Prepare daily values or cumulative totals, including the baseline day.

    Existing cumulative readings retain their original counter offset. Daily
    increments are summed without interpolation or filling missing days.
    Interval mode requires both sources and is handled by prepare_comparison.
    """
    values = _clean_series(series)
    if representation not in {"daily_value", "daily_increment", "cumulative"}:
        raise ValueError(f"Invalid representation {representation!r}")
    if comparison.mode == "interval":
        raise ValueError("Interval mode requires prepare_comparison")
    if comparison.mode == "daily":
        if representation == "cumulative":
            raise ValueError("Daily mode cannot use cumulative readings")
        return values.dropna()
    if representation == "daily_value":
        raise ValueError("Daily values cannot be accumulated")
    if representation == "cumulative":
        values = values.dropna()
        if comparison.baseline_date is not None:
            values = values.loc[pd.Timestamp(comparison.baseline_date):]
        return values
    if comparison.baseline_date is None:
        raise ValueError("Resolve a baseline_date before accumulating increments")
    valid = values.dropna()
    if valid.empty:
        return valid
    return _accumulate_daily(
        values, pd.Timestamp(comparison.baseline_date), valid.index[-1]
    )


def prepare_comparison(
    model: pd.Series,
    measured: pd.Series,
    comparison: ComparisonConfig,
) -> pd.DataFrame:
    """Pair daily/cumulative readings, or compare one sensor-counter interval.

    Interval increments cover (first sensor date, last sensor date]; the result
    is one row at the last sensor date, with the sensor's counter delta.
    """
    model = _clean_series(model)
    measured = _clean_series(measured)
    empty = pd.DataFrame(
        {"Model": pd.Series(dtype=float), "Measured": pd.Series(dtype=float)},
        index=pd.DatetimeIndex([], name="Date"),
    )
    valid_model = model.dropna()
    valid_measured = measured.dropna()
    if valid_model.empty or valid_measured.empty:
        return empty

    if comparison.mode == "interval":
        readings = valid_measured.loc[valid_model.index[0]:valid_model.index[-1]]
        if len(readings) < 2:
            return empty
        if readings.diff().dropna().lt(0).any():
            raise ValueError("Sensor counter decreases within the comparison interval")
        start, end = readings.index[0], readings.index[-1]
        accumulated = _accumulate_daily(model, start + pd.Timedelta(days=1), end)
        return pd.DataFrame(
            {
                "Model": [float(accumulated.iloc[-1])],
                "Measured": [float(readings.iloc[-1] - readings.iloc[0])],
            },
            index=pd.DatetimeIndex([end], name="Date"),
        )

    end = min(valid_model.index[-1], valid_measured.index[-1])
    paired = pd.concat(
        [
            prepare_series(model.loc[:end], comparison.hw_representation, comparison)
            .rename("Model"),
            prepare_series(measured.loc[:end], comparison.sensor_representation, comparison)
            .rename("Measured"),
        ],
        axis=1,
        join="inner",
    ).dropna().sort_index()
    paired.index.name = "Date"
    return paired