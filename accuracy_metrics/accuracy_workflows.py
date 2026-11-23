import logging
from pathlib import Path
import numpy as np
import pandas as pd

from accuracy_metrics.accuracy_metrics import relative_accuracy, mape
from plotting.accuracy_plots import save_cumulative_plot, save_variable_plot
from accuracy_metrics.comparison import prepare_comparison
from accuracy_metrics.comparison_config import Settings, resolve_comparison
from config import IW_MATCHES
from accuracy_metrics.loaders import find_source_file


logger = logging.getLogger(__name__)


def find_csv(folder: Path, prefixes: tuple[str, ...]) -> Path:
    lowered = tuple(prefix.lower() for prefix in prefixes)
    path = find_source_file(folder, lowered)

    if path is None:
        raise ValueError(
            f"{folder}: expected one CSV for {prefixes}, found 0"
        )

    return path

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


def run_accuracy(
    input_dir: Path,
    output_dir: Path,
    settings: Settings,
) -> dict[str, Path]:
    if not input_dir.is_dir():
        raise FileNotFoundError(input_dir)

    observation_frames = []
    paths = {}
    iw_columns = {
        item.name: item.iw_column or IW_MATCHES.get(item.hw_column, item.hw_column)
        for item in settings.comparisons
    }

    for folder in sorted(input_dir.iterdir()):
        if not folder.is_dir():
            continue

        hw_path = find_source_file(folder, (settings.hw_prefix.lower(),))
        if hw_path is None:
            logger.info("Skipping non-source folder without HW CSVs: %s", folder)
            continue

        sensor_path = find_csv(folder, settings.sensor_prefixes)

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
            iw_path = find_source_file(folder, (settings.iw_prefix.lower(),))
            if iw_path is None:
                logger.warning(
                    "%s: IW requested but no %s CSV found; continuing without IW",
                    folder.name,
                    settings.iw_prefix,
                )
            else:
                iw = read_clean_csv(
                    iw_path,
                    settings.iw_date_column,
                    sorted(set(iw_columns.values())),
                    settings.duplicate_dates,
                )

        for item in settings.comparisons:
            missing = []

            if item.hw_column not in hw.columns:
                missing.append(f"HW column {item.hw_column!r}")

            if item.sensor_column not in sensor.columns:
                missing.append(f"sensor column {item.sensor_column!r}")

            if missing:
                logger.warning(
                    "%s / %s: skipping comparison; missing %s",
                    folder.name,
                    item.name,
                    ", ".join(missing),
                )
                continue
            resolved = resolve_comparison(item, folder.name)
            aligned = prepare_comparison(
            hw[item.hw_column],
            sensor[item.sensor_column],
            resolved,
        )

            # Continue with the existing accuracy calculation.
            aligned["SAT_Accuracy"] = relative_accuracy(
                    aligned["Model"], aligned["Measured"]
                    )
            aligned["Field_ID"] = folder.name
            aligned["Comparison"] = item.name
            aligned["Mode"] = item.mode
            observation_frames.append(aligned.reset_index(names="Date"))

            iw_series = None
            if iw is not None:
                iw_column = iw_columns[item.name]
                if iw_column not in iw.columns:
                    logger.warning(
                        "%s / %s: IW column %r missing; plotting without IW",
                        folder.name,
                        item.name,
                        iw_column,
                    )
                else:
                    iw_series = iw[iw_column]

            plot_path = save_variable_plot(
                hw[item.hw_column],
                sensor[item.sensor_column],
                resolved,
                folder.name,
                output_dir / "plots",
                iw=iw_series,
                dpi=settings.dpi,
                colors=settings.colors,

            )
            if plot_path is not None:
                paths[f"plot:{folder.name}:{item.name}"] = plot_path

            if (
                item.hw_column == "evapotranspiration_actual"
                and item.mode == "daily"
                and item.hw_representation == "daily_increment"
                and item.sensor_representation == "daily_increment"
            ):
                cumulative_path = save_cumulative_plot(
                    hw[item.hw_column],
                    sensor[item.sensor_column],
                    resolved,
                    folder.name,
                    output_dir / "plots",
                    iw=iw_series,
                    dpi=settings.dpi,
                    colors=settings.colors,
                )
                if cumulative_path is not None:
                    paths[f"plot:{folder.name}:{item.name}:cumulative"] = cumulative_path

            aligned["MAPE"] = mape(
                aligned["Model"], aligned["Measured"]
            )
            aligned["Field_ID"] = folder.name
            aligned["Comparison"] = item.name
            aligned["Mode"] = item.mode
            observation_frames.append(aligned.reset_index(names="Date"))

    if observation_frames:
        observations = pd.concat(observation_frames, ignore_index=True)
    else:
        logger.warning(
            "No comparison results produced in %s; writing empty output tables",
            input_dir,
        )
        observations = pd.DataFrame({
            "Date": pd.Series(dtype="datetime64[ns]"),
            "Model": pd.Series(dtype=float),
            "Measured": pd.Series(dtype=float),
            "SAT_Accuracy": pd.Series(dtype=float),
            "MAPE": pd.Series(dtype=float),
            "Field_ID": pd.Series(dtype=str),
            "Comparison": pd.Series(dtype=str),
            "Mode": pd.Series(dtype=str),
        })

    fields = (
        observations.groupby(
            ["Field_ID", "Comparison", "Mode"], as_index=False
        )
        .agg(
            Observations_Used=("SAT_Accuracy", "count"),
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