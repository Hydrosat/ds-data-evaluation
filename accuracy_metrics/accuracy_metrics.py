"""
The actual equations for accuracy metrics for evaluating model performance against measured data.
"""
import numpy as np
import pandas as pd
import logging

logger = logging.getLogger(__name__)


def rmse(model: pd.Series, measured: pd.Series) -> float:
    """Root mean squared error for paired observations, in the input units."""
    if not model.index.equals(measured.index):
        raise ValueError("Model and measurement indexes differ")

    if model.empty:
        raise ValueError("RMSE requires at least one paired observation")

    model_values = model.to_numpy(dtype=float)
    measured_values = measured.to_numpy(dtype=float)
    if not np.isfinite(model_values).all():
        raise ValueError("Model values must be finite")
    if not np.isfinite(measured_values).all():
        raise ValueError("Measured values must be finite")

    return float(np.sqrt(np.mean(np.square(model_values - measured_values))))


def relative_accuracy(
    model: pd.Series,
    measured: pd.Series,
) -> pd.Series:
    if not model.index.equals(measured.index):
        raise ValueError("Model and measurement indexes differ")

    if not np.isfinite(model.to_numpy(dtype=float)).all():
        raise ValueError("Model values must be finite")

    if not np.isfinite(measured.to_numpy(dtype=float)).all():
        raise ValueError("Measured values must be finite")

    zero_measurements = measured.eq(0)
    if zero_measurements.any():
        logger.warning(
            "Skipping percentage metrics for %d zero measurements",
            int(zero_measurements.sum()),
        )

    denominator = measured.abs().replace(0, np.nan)
    return 100 * (1 - (model - measured).abs() / denominator)

def mape( model: pd.Series,
    measured: pd.Series,
    ) -> pd.Series:
    """Mean Absolute Percentage Error"""

    if not model.index.equals(measured.index):
        raise ValueError("Model and measurement indexes differ")

    if not np.isfinite(model.to_numpy(dtype=float)).all():
        raise ValueError("Model values must be finite")

    if not np.isfinite(measured.to_numpy(dtype=float)).all():
        raise ValueError("Measured values must be finite")
    
    return (model - measured).abs() / measured.abs().replace(0, np.nan) * 100 
      
