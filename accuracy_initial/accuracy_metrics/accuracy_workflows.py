"""
Accuracy calculations for processing input data, calculating accuracy metrics, and generating plots.
"""
import logging
from pathlib import Path
import pandas as pd
import numpy as np
from accuracy_initial.accuracy_metrics.accuracy_metrics import relative_accuracy, mape
from accuracy_initial.plotting.accuracy_plots import save_cumulative_plot, save_variable_plot
from accuracy_initial.accuracy_metrics.comparison import prepare_comparison
from accuracy_initial.config import Settings

logger = logging.getLogger(__name__)

def get_series(df, column):
    """Extract numeric series without interpolation or aggregation."""
    if df.empty or column not in df.columns:
        return None

    values = pd.to_numeric(df[column], errors="coerce")
    values = values.dropna().sort_index()

    return values if not values.empty else None

def find_source_file(
    folder: Path,
    prefixes: tuple[str, ...],
) -> Path | None:
    prefixes = tuple(prefix.lower() for prefix in prefixes)
    matches = sorted(
        path
        for path in folder.iterdir()
        if path.is_file()
        and path.suffix.lower() == ".csv"
        and path.name.lower().startswith(prefixes)
    )

    if len(matches) > 1:
        names = ", ".join(path.name for path in matches)
        raise ValueError(f"Ambiguous source files in {folder}: {names}")

    return matches[0] if matches else None

def read_clean_csv(
    path: Path,
    date_column: str,
    numeric_columns: list[str],
    duplicate_dates: str,
) -> pd.DataFrame:
    raw = pd.read_csv(path)

    if date_column not in raw.columns:
        raise ValueError(f"{path}: missing date column {date_column!r}")

    numeric_columns = [
        column for column in numeric_columns
        if column in raw.columns
    ]
    dates = pd.to_datetime(raw[date_column], errors="coerce", utc=True)
    if dates.isna().any():
        raise ValueError(f"{path}: {dates.isna().sum()} invalid or missing dates")

    clean = raw[numeric_columns].apply(pd.to_numeric, errors="coerce")

    invalid_numbers = raw[numeric_columns].notna() & clean.isna()
    if invalid_numbers.any().any():
        raise ValueError(f"{path}: nonnumeric values in selected columns")

    if np.isinf(clean.to_numpy(dtype=float)).any():
        raise ValueError(f"{path}: infinite values in selected columns")

    clean.index = pd.DatetimeIndex(
        dates.dt.tz_convert(None).dt.normalize()
    )
    clean.index.name = "Date"

    if clean.index.has_duplicates:
        if duplicate_dates == "error":
            raise ValueError(f"{path}: duplicate daily dates")
        if duplicate_dates != "mean":
            raise ValueError(f"Unsupported duplicate policy: {duplicate_dates}")
        clean = clean.groupby(level=0).mean()

    return clean.sort_index()


def find_csv(folder: Path, prefixes: tuple[str, ...]) -> Path:
    lowered = tuple(prefix.lower() for prefix in prefixes)
    path = find_source_file(folder, lowered)

    if path is None:
        logger.warning(
            "%s: expected one CSV for %s, found 0; skipping field",
            folder,
            prefixes,
        )

    return path

def load_field_data(folder: Path, settings: Settings):
    """Load HW, sensor, and optional IW data for one field."""
    hw_path = find_source_file(folder, (settings.hw_prefix,))
    if hw_path is None:
        logger.info("Skipping folder without HW CSV: %s", folder)
        return None

    sensor_path = find_source_file(folder, settings.sensor_prefixes)
    if sensor_path is None:
        logger.warning("%s: no sensor CSV found; skipping field", folder.name)
        return None

    hw = read_clean_csv(
        hw_path,
        settings.hw_date_column,
        sorted({item.hw_column for item in settings.comparisons}),
        settings.duplicate_dates,
    )
    sensor = read_clean_csv(
        sensor_path,
        settings.sensor_date_column,
        sorted({item.sensor_column for item in settings.comparisons}),
        settings.duplicate_dates,
    )

    iw = None
    if settings.include_iw:
        iw_path = find_source_file(folder, (settings.iw_prefix,))
        if iw_path is None:
            logger.warning(
                "%s: IW requested but no %s CSV found",
                folder.name,
                settings.iw_prefix,
            )
        else:
            iw_columns = {
                item.iw_column or item.hw_column
                for item in settings.comparisons
            }
            iw = read_clean_csv(
                iw_path,
                settings.iw_date_column,
                sorted(iw_columns),
                settings.duplicate_dates,
            )

    return hw, sensor, iw

def process_comparison(folder, hw, sensor, iw, item, settings, output_dir):
    """Calculate metrics and create plots for one field comparison."""
    
    plot_dir = output_dir / "plots"
    plot_dir.mkdir(parents=True, exist_ok=True)
    
    missing = [
        label
        for label, column, frame in (
            ("HW", item.hw_column, hw),
            ("sensor", item.sensor_column, sensor),
        )
        if column not in frame.columns
    ]
    if missing:
        logger.warning(
            "%s / %s: missing %s column(s); skipping comparison",
            folder.name,
            item.name,
            ", ".join(missing),
        )
        return None, {}

    aligned = prepare_comparison(
        hw[item.hw_column],
        sensor[item.sensor_column],
        item,
    )
    
    aligned["SAT_Accuracy"] = relative_accuracy(
        aligned["Model"], aligned["Measured"]
    )
    aligned["MAPE"] = mape(aligned["Model"], aligned["Measured"])
    aligned["Field_ID"] = folder.name
    aligned["Comparison"] = item.name
    aligned["Mode"] = item.mode
    observations = aligned.reset_index(names="Date")

    iw_series = None
    if iw is not None:
        iw_column = item.iw_column or item.hw_column
        if iw_column in iw.columns:
            iw_series = iw[iw_column]
        else:
            logger.warning(
                "%s / %s: IW column %r missing; plotting without IW",
                folder.name,
                item.name,
                iw_column,
            )

    plot_args = {
        "iw": iw_series,
        "dpi": settings.dpi,
        "colors": settings.colors,
    }
    
    paths = {}
    plot_path = save_variable_plot(
        hw[item.hw_column],
        sensor[item.sensor_column],
        item,
        folder.name,
        plot_dir,
        **plot_args,
    )
    if plot_path:
        paths[f"plot:{folder.name}:{item.name}"] = plot_path

    is_daily_et = (
        item.hw_column == "evapotranspiration_actual"
        and item.mode == "daily"
        and item.hw_representation == "daily_increment"
        and item.sensor_representation == "daily_increment"
    )
    if is_daily_et:
        cumulative_path = save_cumulative_plot(
            hw[item.hw_column],
            sensor[item.sensor_column],
            item,
            folder.name,
            plot_dir,
            **plot_args,
        )
        if cumulative_path:
            paths[f"plot:{folder.name}:{item.name}:cumulative"] = cumulative_path

    return observations, paths

def summarize_observations(observations):
    """Return per-field and overall summary tables."""
    if observations.empty:
        empty_fields = pd.DataFrame(columns=[
            "Field_ID", "Comparison", "Mode",
            "SAT_Observations_Used", "MAPE_Observations_Used",
            "Mean_SAT_Accuracy", "Mean_MAPE",
        ])
        empty_summary = pd.DataFrame(columns=[
            "Comparison", "Mode", "Fields_Used",
            "Median_SAT_Accuracy", "Median_MAPE",
        ])
        return empty_fields, empty_summary

    fields = (
        observations.groupby(["Field_ID", "Comparison", "Mode"], as_index=False)
        .agg(
            SAT_Observations_Used=("SAT_Accuracy", "count"),
            MAPE_Observations_Used=("MAPE", "count"),
            Mean_SAT_Accuracy=("SAT_Accuracy", "mean"),
            Mean_MAPE=("MAPE", "mean"),
        )
    )

    summary = (
        fields.groupby(["Comparison", "Mode"], as_index=False)
        .agg(
            Fields_Used=("Field_ID", "count"),
            Median_SAT_Accuracy=("Mean_SAT_Accuracy", "median"),
            Median_MAPE=("Mean_MAPE", "median"),
        )
    )
    return fields, summary

def run_accuracy(
    input_dir: Path,
    output_dir: Path,
    settings: Settings,
) -> dict[str, Path]:
    if not input_dir.is_dir():
        raise FileNotFoundError(input_dir)



    observations = []
    paths = {}

    for folder in sorted(input_dir.iterdir()):
        if not folder.is_dir():
            continue

        field_data = load_field_data(folder, settings)
        if field_data is None:
            continue

        hw, sensor, iw = field_data
        for item in settings.comparisons:
            result, plot_paths = process_comparison(
                folder, hw, sensor, iw, item, settings, output_dir
            )
            if result is not None:
                observations.append(result)
            paths.update(plot_paths)

    observations = (
        pd.concat(observations, ignore_index=True)
        if observations
        else pd.DataFrame(columns=[
            "Date", "Model", "Measured", "SAT_Accuracy", "MAPE",
            "Field_ID", "Comparison", "Mode",
        ])
    )
    fields, summary = summarize_observations(observations)

    output_dir.mkdir(parents=True, exist_ok=True)
    for name, frame in (
        ("observations", observations),
        ("fields", fields),
        ("summary", summary),
    ):
        path = output_dir / f"{name}.csv"
        frame.to_csv(path, index=False)
        paths[name] = path

    return paths