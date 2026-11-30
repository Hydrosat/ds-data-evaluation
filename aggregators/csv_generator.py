import logging
import os
import tomllib
from pathlib import Path

import geopandas as gpd
import pandas as pd
import rasterio
from rasterstats import zonal_stats

from downloaders.aws_downloaders import load_downloader_settings
from downloaders.variable_mapping import get_data_type

logger = logging.getLogger(__name__)

VECTOR_CATEGORY = "vector-results"
PREFIXED_TYPES = ("static", "daily_preprocessed")  # files named <tile_id>_<variable>.tif


def load_csv_settings(config_path: Path) -> tuple[bool, str]:
    """(EXTRA_STATS of [csv_generator], hw_prefix of [input])."""
    with config_path.open("rb") as f:
        cfg = tomllib.load(f)
    extra_stats = cfg.get("csv_generator", {}).get("EXTRA_STATS", False)
    return extra_stats, cfg.get("input", {}).get("hw_prefix", "HW_")

#TODO change, maybe no need to get latest generation because the files are already downloaded by the latest generation
def latest_generation_file(folder: Path, filename: str) -> Path | None:
    """Newest <folder>/generations/<generation_id>/<filename>; ids start with a UTC timestamp."""
    matches = sorted(folder.glob(f"generations/*/{filename}"), key=lambda p: p.parent.name)
    return matches[-1] if matches else None


def find_vector_results(tile_dir: Path, tile_id: str) -> list[Path]:
    """Latest geoparquet per product and date under vector-results/<product>/<date>/."""
    root = tile_dir / "daily_science_outputs" / VECTOR_CATEGORY
    files = (
        latest_generation_file(date_dir, f"{tile_id}_vector_results.geoparquet")
        for date_dir in sorted(root.glob("*/*"))
        if date_dir.is_dir()
    )
    return [path for path in files if path]


def load_tile_fields(tile_dir: Path, tile_id: str) -> gpd.GeoDataFrame | None:
    """One row per field and day with the field-averaged variables and the field geometry."""
    paths = find_vector_results(tile_dir, tile_id)
    if not paths:
        logger.warning("No vector-results geoparquet found for %s", tile_id)
        return None

    gdf = pd.concat([gpd.read_parquet(p) for p in paths], ignore_index=True)
    gdf = gpd.GeoDataFrame(gdf, geometry="geometry", crs=gpd.read_parquet(paths[0]).crs)
    geometries = gdf.drop_duplicates("field_id").set_index("field_id").geometry

    # products of the same field and day become one row
    attrs = (
        pd.DataFrame(gdf.drop(columns="geometry"))
        .groupby(["field_id", "result_date"], as_index=False)
        .first()
    )
    attrs["geometry"] = attrs["field_id"].map(geometries)
    attrs["_day"] = attrs["result_date"].astype(str).str[:10]
    if "vegetation_cover" in attrs:
        attrs["vegetation_cover"] = attrs["vegetation_cover"] * 100
    return gpd.GeoDataFrame(attrs, geometry="geometry", crs=gdf.crs)

# TODO maybe change to find variables different than the downloaders? 
# But it is meant to be run in sequence with the downloaders and accuracy metrics.
def tif_variables(tile_dir: Path, tile_id: str, category: str, variables: list[str]) -> list[str]:
    """Configured variables, or every downloaded tif of the category when none are listed."""
    if variables:
        return variables
    data_type = get_data_type(category)
    root = tile_dir / data_type / category
    pattern = "generations/*/*.tif" if data_type == "static" else "*/generations/*/*.tif"
    prefix = f"{tile_id}_" if data_type in PREFIXED_TYPES else ""
    return sorted({p.stem.removeprefix(prefix) for p in root.glob(pattern)})


def find_tif(tile_dir: Path, tile_id: str, category: str, variable: str, day: str) -> Path | None:
    data_type = get_data_type(category)
    name = f"{tile_id}_{variable}.tif" if data_type in PREFIXED_TYPES else f"{variable}.tif"
    folder = tile_dir / data_type / category
    if data_type != "static":
        folder = folder / day
    return latest_generation_file(folder, name)


def resolve_columns(
    tile_dir: Path,
    tile_id: str,
    data_to_download: dict[str, list[str]],
    reserved: set[str],
) -> list[tuple[str, str, str]]:
    """(category, variable, column_name); the category is prefixed only when the variable name is the same across categories."""
    pairs = [
        (category, variable)
        for category, variables in data_to_download.items()
        if category != VECTOR_CATEGORY
        for variable in tif_variables(tile_dir, tile_id, category, variables)
    ]
    categories: dict[str, list[str]] = {}
    for category, variable in pairs:
        categories.setdefault(variable, []).append(category)

    columns = []
    for category, variable in pairs:
        ambiguous = len(categories[variable]) > 1
        clashes_with_parquet = variable in reserved
        if ambiguous and categories[variable][0] == category:  # warn once per variable
            logger.warning(
                "Variable %r exists in several categories (%s); columns are prefixed with the category",
                variable,
                ", ".join(categories[variable]),
            )
        if clashes_with_parquet:
            logger.warning(
                "Variable %r from %s has the same name as a geoparquet column; "
                "column is prefixed with the category",
                variable,
                category,
            )
        name = f"{category}_{variable}" if ambiguous or clashes_with_parquet else variable
        columns.append((category, variable, name))
    return columns


def zonal_columns(
    fields: gpd.GeoDataFrame, tif: Path, column: str, extra_stats: bool = False
) -> pd.DataFrame:
    """Mean of the tif inside each field geometry; optionally min, max and valid pixel count."""
    with rasterio.open(tif) as src:
        crs = src.crs
    names = ["mean", "min", "max", "count"] if extra_stats else ["mean"]
    stats = pd.DataFrame(
        zonal_stats(fields.to_crs(crs), str(tif), stats=names), index=fields.index
    )
    result = pd.DataFrame({column: stats["mean"]})
    if extra_stats:
        result[f"{column}_min_value"] = stats["min"]
        result[f"{column}_max_value"] = stats["max"]
        result[f"{column}_valid_pixel_count"] = stats["count"]
    return result


def add_zonal_stats(
    fields: gpd.GeoDataFrame,
    tile_dir: Path,
    tile_id: str,
    data_to_download: dict[str, list[str]],
    extra_stats: bool = False,
) -> gpd.GeoDataFrame:
    """Append zonal statistics of every downloaded tif next to the geoparquet variables."""
    reserved = set(fields.columns)
    for category, variable, column in resolve_columns(tile_dir, tile_id, data_to_download, reserved):
        if get_data_type(category) == "static":  # one raster for the season: compute once per field
            tif = find_tif(tile_dir, tile_id, category, variable, "")
            if tif is None:
                logger.warning("TIFF not found: %s/%s (%s)", category, variable, tile_id)
                continue
            unique = fields.drop_duplicates("field_id")
            stats = zonal_columns(unique, tif, column, extra_stats).set_index(unique["field_id"])
            fields = fields.join(stats, on="field_id")
            continue

        parts = []
        for day, day_fields in fields.groupby("_day"):
            tif = find_tif(tile_dir, tile_id, category, variable, day)
            if tif is None:
                logger.warning("TIFF not found: %s/%s on %s (%s)", category, variable, day, tile_id)
                continue
            parts.append(zonal_columns(day_fields, tif, column, extra_stats))
        if parts:
            fields = fields.join(pd.concat(parts))
    return fields


def write_field_csvs(fields: pd.DataFrame, output_dir: Path, hw_prefix: str) -> list[Path]:
    """Write <output_dir>/<field_id>/<hw_prefix><field_id>.csv, the layout run_accuracy reads."""
    table = pd.DataFrame(fields.drop(columns=["geometry", "_day"]))
    written = []
    for field_id, field_df in table.groupby("external_field_id"):
        path = output_dir / field_id / f"{hw_prefix}{field_id}.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        field_df.set_index("result_date").sort_index().to_csv(path)
        written.append(path)
    return written


def run_csv_generation(config_path: Path, output_dir: Path) -> list[Path]:
    """Build the HW_ CSVs from the data fetched by run_download."""
    # get downloaded data output directories 
    settings = load_downloader_settings(config_path)
    # load settings for CSV generation
    extra_stats, hw_prefix = load_csv_settings(config_path)
    season_dir = Path(os.environ["OUTPUT_FOLDER_RESULTS"]) / settings.project_id / settings.season_id

    frames = []
    for tile_id in settings.tile_ids:
        tile_dir = season_dir / tile_id
        fields = load_tile_fields(tile_dir, tile_id)
        if fields is not None:
            frames.append(
                add_zonal_stats(fields, tile_dir, tile_id, settings.data_to_download, extra_stats)
            )
    if not frames:
        return []

    written = write_field_csvs(pd.concat(frames, ignore_index=True), output_dir, hw_prefix)
    print(f"Wrote {len(written)} CSVs to {output_dir}")
    return written
