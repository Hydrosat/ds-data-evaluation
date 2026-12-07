"""
Loaders for reading and cleaning CSV files containing sensor and hardware data.
"""
import pandas as pd
import numpy as np
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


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
