import logging
import re
from dataclasses import replace
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from accuracy_metrics.accuracy_metrics import rmse
from accuracy_metrics.comparison import IncompleteDailyIncrementsError, prepare_series
from accuracy_metrics.comparison_config import Comparison

logger = logging.getLogger(__name__)


def save_cumulative_plot(
    hw: pd.Series,
    sensor: pd.Series,
    comparison: Comparison,
    field_id: str,
    plots_folder: Path,
    *,
    dpi: int,
    colors: dict[str, str],
    iw: pd.Series | None = None,
) -> Path | None:
    """Accumulate daily increments over the same shared date range."""
    if (
        comparison.mode != "daily"
        or comparison.hw_representation != "daily_increment"
        or comparison.sensor_representation != "daily_increment"
    ):
        raise ValueError(
            f"{comparison.name}: cumulative companion plots require daily increments"
        )

    shared = hw.dropna().index.intersection(sensor.dropna().index).sort_values()
    if shared.empty:
        logger.warning(
            "%s / %s: skipping cumulative plot; no shared dates",
            field_id,
            comparison.name,
        )
        return None

    start, end = shared[0], shared[-1]
    cumulative = replace(
        comparison,
        mode="cumulative",
        baseline_date=start.date(),
        baseline_dates={},
    )
    return save_variable_plot(
        hw.sort_index().loc[start:end],
        sensor.sort_index().loc[start:end],
        cumulative,
        field_id,
        plots_folder,
        dpi=dpi,
        colors=colors,
        iw=iw.sort_index().loc[start:end] if iw is not None else None,
    )


def save_variable_plot(
    hw: pd.Series,
    sensor: pd.Series,
    comparison: Comparison,
    field_id: str,
    plots_folder: Path,
    *,
    iw: pd.Series | None = None,
    dpi: int,
    colors: dict[str, str],
    
) -> Path | None:
    """Plot source time series independently of metric date alignment."""
    model = hw.dropna().sort_index()
    measured = sensor.dropna().sort_index()

    if model.empty or measured.empty:
        logger.warning(
            "%s / %s: skipping plot; no model or sensor readings",
            field_id,
            comparison.name,
        )
        return None

    if comparison.mode == "cumulative":
        end = min(model.index[-1], measured.index[-1])
        hw = hw.sort_index().loc[:end]
        sensor = sensor.sort_index().loc[:end]
        measured = measured.loc[:end]
        if iw is not None:
            iw = iw.sort_index().loc[:end]
    
    plot_comparison = comparison
    if comparison.mode == "interval":
        covered_readings = measured.loc[model.index[0]:model.index[-1]]
        if len(covered_readings) < 2:
            logger.warning(
                "%s / %s: skipping interval plot; fewer than two sensor readings within model coverage",
                field_id,
                comparison.name,
            )
            return None
        # Metrics collapse this interval to one row; plots retain the counter.
        plot_comparison = replace(
            comparison,
            mode="cumulative",
            baseline_date=covered_readings.index[0].date(),
        )
        start, end = covered_readings.index[0], covered_readings.index[-1]
        hw = hw.loc[start:end].copy()
        hw.loc[start] = 0.0
        measured = covered_readings - covered_readings.iloc[0]
        if iw is not None:
            iw = iw.loc[start:end].copy()
            iw_representation = comparison.iw_representation or comparison.hw_representation
            if iw_representation == "daily_increment" and not iw.dropna().empty:
                iw.loc[start] = 0.0
            elif iw_representation == "cumulative" and not iw.dropna().empty:
                if start in iw.index and pd.notna(iw.loc[start]):
                    iw = iw - iw.loc[start]
                else:
                    logger.warning(
                        "%s / %s: no IW counter reading at interval start; continuing without IW",
                        field_id,
                        comparison.name,
                    )
                    iw = None

    try:
        model = prepare_series(
            hw, comparison.hw_representation, plot_comparison
        )
        if comparison.sensor_representation != "cumulative":
            measured = prepare_series(
                sensor, comparison.sensor_representation, plot_comparison
            )
    except IncompleteDailyIncrementsError as error:
        logger.warning(
            "%s / %s: skipping plot; %s; retaining calculated metrics",
            field_id,
            comparison.name,
            error,
        )
        return None

    iw_values = None
    if iw is not None:
        iw = iw.sort_index()
        valid_iw = iw.dropna()
        if valid_iw.empty:
            logger.warning(
                "%s / %s: no IW readings for plot; continuing without IW",
                field_id,
                comparison.name,
            )
        else:
            iw = iw.loc[:valid_iw.index[-1]]
            iw_representation = comparison.iw_representation or comparison.hw_representation
            iw_comparison = plot_comparison
            if (
                iw_representation == "daily_increment"
                and plot_comparison.mode == "cumulative"
                and plot_comparison.baseline_date is None
            ):
                iw_comparison = replace(
                    plot_comparison,
                    baseline_date=comparison.baseline_dates.get(field_id),
                    baseline_dates={},
                )
            try:
                iw_values = prepare_series(
                    iw,
                    iw_representation,
                    iw_comparison,
                )
            except IncompleteDailyIncrementsError as error:
                logger.warning(
                    "%s / %s: skipping IW overlay; %s; continuing without IW",
                    field_id,
                    comparison.name,
                    error,
                )
            if iw_values is not None and iw_values.empty:
                logger.warning(
                    "%s / %s: no IW readings after baseline; continuing without IW",
                    field_id,
                    comparison.name,
                )
                iw_values = None

    paired = pd.concat(
        [model.rename("Model"), measured.rename("Measured")],
        axis=1,
        join="inner",
    ).dropna()
    if paired.empty:
        logger.warning(
            "%s / %s: plot RMSE unavailable; no matching dates",
            field_id,
            comparison.name,
        )
        rmse_label = "RMSE: N/A (no matching dates)"
    else:
        error = rmse(paired["Model"], paired["Measured"])
        rmse_label = f"RMSE HyWater x Sensor/Measure: {error:.2f} (n={len(paired)})"

    plots_folder.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(
        r"[^A-Za-z0-9._-]+",
        "_",
        f"{field_id}_{comparison.name}_{plot_comparison.mode}",
    )
    plot_path = plots_folder / f"{safe_name}.png"

    fig, ax = plt.subplots(figsize=(16, 6))
    try:
        ax.plot(
            model.index,
            model.to_numpy(dtype=float),
            color=colors["HyWater"],
            linewidth=1.8,
            label="HyWater",
        )
        ax.plot(
            measured.index,
            measured.to_numpy(dtype=float),
            color=colors["Sensor"],
            linewidth=1.8,
            label="Measured/Sensor",
        )
        if iw_values is not None:
            ax.plot(
                iw_values.index,
                iw_values.to_numpy(dtype=float),
                color=colors["IrriWatch"],
                linewidth=1.8,
                label="IrriWatch",
            )
        locator = mdates.AutoDateLocator()
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
        ax.set_title(
            f"{comparison.name} - {field_id} "
            f"({plot_comparison.mode.title()})"
        )
        ax.set_xlabel("Date")
        ax.set_ylabel(comparison.name)
        ax.grid(True, alpha=0.3)
        ax.set_axisbelow(True)
        ax.legend(loc="upper right")
        ax.text(
            0.02,
            0.98,
            rmse_label,
            transform=ax.transAxes,
            ha="left",
            va="top",
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.85},
        )
        fig.tight_layout()
        fig.savefig(plot_path, dpi=dpi, bbox_inches="tight")
    finally:
        plt.close(fig)

    logger.info("Saved plot: %s", plot_path)
    return plot_path