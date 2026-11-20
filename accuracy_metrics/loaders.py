import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

def read_csv(path, date_column):
    """Read CSV using its source-specific date column."""
    if path is None or not path.exists():
        return pd.DataFrame()

    df = pd.read_csv(path, low_memory=False)

    if date_column not in df.columns:
        print(f"Missing date column in {path.name}")
        return pd.DataFrame()

    df["date"] = (
        pd.to_datetime(df[date_column], errors="coerce", utc=True)
        .dt.tz_localize(None)
        .dt.normalize()
    )

    df = df.dropna(subset=["date"]).sort_values("date")

    if df["date"].duplicated().any():
        print(f"Duplicate dates in {path.name}; skipping")
        return pd.DataFrame()

    return df.set_index("date")


def find_file(folder, prefix):
    """Find source CSV with the configured prefix."""
    files = sorted(
        f for f in folder.glob("*.csv")
        if f.name.lower().startswith(prefix.lower())
    )

    if len(files) > 1:
        print(f"Multiple {prefix} files in {folder.name}; using first")

    return files[0] if files else None


def get_series(df, column):
    """Extract numeric series without interpolation or aggregation."""
    if df.empty or column not in df.columns:
        return None

    values = pd.to_numeric(df[column], errors="coerce")
    values = values.dropna().sort_index()

    return values if not values.empty else None


def sensor_series(df, prefix):
    """Find sensor columns with optional sensor identifiers."""
    if df.empty:
        return []

    result = []

    for column in df.columns:
        if column == prefix or column.startswith(prefix + " "):
            series = get_series(df, column)
            if series is not None:
                result.append((column, series))

    return result


import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def find_source_file(
    folder: Path,
    prefixes: tuple[str, ...],
) -> Path | None:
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


def iter_matching_file_pairs(input_dir: Path):
    for field_dir in sorted(input_dir.iterdir()):
        if not field_dir.is_dir():
            continue

        hw_file = find_source_file(field_dir, ("hw_",))
        sensor_file = find_source_file(
            field_dir, ("sensor_", "sensors_")
        )

        if hw_file is None or sensor_file is None:
            logger.warning(
                "Skipping accuracy for %s: HW and sensor CSVs are required",
                field_dir.name,
            )
            continue

        yield field_dir.name, hw_file, sensor_file

def read_daily_csv(path, date_column):
    df = pd.read_csv(path)
    if date_column not in df.columns:
        raise KeyError(f"{date_column!r} not found in {path}")
    df[date_column] = (
        pd.to_datetime(df[date_column], errors="coerce", utc=True)
        .dt.tz_localize(None)
        .dt.normalize()
    )
    return df.dropna(subset=[date_column]).set_index(date_column)
