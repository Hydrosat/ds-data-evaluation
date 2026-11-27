import os
import tomllib
from dataclasses import dataclass
from boto3.s3.transfer import TransferConfig
from pathlib import Path
from datetime import date

import boto3
from botocore.config import Config
from concurrent.futures import ThreadPoolExecutor

from dotenv import load_dotenv
load_dotenv()

from downloaders.variable_mapping import MAPPINGS, get_data_type


@dataclass(frozen=True)
class DownloaderSettings:
    project_id: str
    season_id: str
    tile_ids: list[str]
    start_date: date
    end_date: date
    data_to_download: dict[str, list[str]]
    data_extensions: tuple[str, ...]
    overwrite: bool = False
    download_full_season: bool = False

def load_downloader_settings(path: Path | None = None) -> DownloaderSettings:
    """Load the [aws_downloader] section of the TOML config (defaults to $CONFIG_TOML)."""
    config_path = Path(path or os.environ["CONFIG_TOML"])
    with config_path.open("rb") as f:
        cfg = tomllib.load(f)["aws_downloader"]

    # category -> variables; an empty list downloads the whole category
    data_to_download = {
        category: list(variables)
        for category, variables in cfg["DATA_TO_DOWNLOAD"].items()
    }
    for category, variables in data_to_download.items():
        known = MAPPINGS[get_data_type(category)][category]  # KeyError for unknown categories
        unknown = set(variables) - set(known) if known else set()
        if unknown:
            raise ValueError(f"Unknown variables for {category!r}: {sorted(unknown)}")

    return DownloaderSettings(
        project_id=cfg["PROJECT_ID"],
        season_id=cfg["SEASON_ID"],
        tile_ids=list(cfg["TILE_IDS"]),
        start_date=cfg["START"],
        end_date=cfg["END"],
        data_to_download=data_to_download,
        data_extensions=tuple(ext.lower() for ext in cfg["DATA_EXTENSIONS"]),
        overwrite=cfg.get("OVERWRITE", False),
        download_full_season=cfg.get("DOWNLOAD_FULL_SEASON", False),
    )


def build_prefix(
    project_id: str,
    season_id: str,
    tile_id: str,
    category: str,
) -> str:
    return (
        f"projects/{project_id}/seasons/{season_id}/"
        f"tiles/{tile_id}/{category}/"
    )


def download_file(
    s3,
    bucket: str,
    key: str,
    prefix: str,
    destination_dir: Path,
    overwrite: bool,
    transfer_config: TransferConfig,
) -> None:
    relative_key = key[len(prefix):]
    destination = destination_dir / relative_key
    if destination.exists() and not overwrite:
        print(f"Skipped existing {destination}")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    s3.download_file(bucket, key, str(destination), Config=transfer_config)
    print(f"Downloaded {relative_key}")


def expected_names(
    variable: str, tile_id: str, data_type: str, scope: str, data_extensions: tuple[str, ...]
) -> set[str]:
    """File (or .zarr directory) names a variable can have, following the pipeline naming."""
    if scope:  # pre-mosaicking layout: <tile_id>_<sentinel_tile_id>_<variable>
        stem = f"{tile_id}_{scope}_{variable}"
    elif data_type in ("static", "daily_preprocessed"):
        stem = f"{tile_id}_{variable}"  # e.g. <tile_id>_slope.tif
    else:
        stem = variable
    return {stem + extension for extension in data_extensions}


def selected_variable(
    content: list[str],
    tile_id: str,
    data_type: str,
    scope: str,
    variables: list[str],
    data_extensions: tuple[str, ...],
) -> str | None:
    """Variable a file belongs to ('' for whole category), or None if it must be skipped.

    content is the path after generations/<generation_id>/; content[0] is the file or .zarr directory.
    """
    if content[-1] == "":  # S3 "folder" placeholder object
        return None
    if not variables:
        # zarr chunks have no extension, so any object inside a .zarr directory is kept
        is_data = any(part.endswith(".zarr") for part in content) or content[-1].lower().endswith(
            data_extensions
        )
        return "" if is_data else None
    for variable in variables:
        if content[0] in expected_names(
            variable, tile_id, data_type, scope, data_extensions
        ):
            return variable
    return None


def latest_generation_keys(
    s3,
    bucket: str,
    prefix: str,
    data_type: str,
    tile_id: str,
    variables: list[str],
    settings: DownloaderSettings,
):
    """Yield the keys of the newest generation per day (static: once) within the date range.

    With variables, only their files are listed (newest generation per variable);
    without variables, every tif/zarr/json/parquet/geoparquet file of the category is listed.
    """
    paginator = s3.get_paginator("list_objects_v2")

    list_kwargs = {"Bucket": bucket, "Prefix": prefix}
    product_first = prefix.rstrip("/").endswith(f"/vector-results")
    if data_type != "static" and not settings.download_full_season and not product_first:
        # list the dates starting from the given start date
        list_kwargs["StartAfter"] = f"{prefix}{settings.start_date.isoformat()}"

    # (day, scope, variable) -> generation id -> S3 objects
    groups: dict[tuple[str, str, str], dict[str, list[dict]]] = {}
    past_end = False
    for page in paginator.paginate(**list_kwargs):
        for item in page.get("Contents", []):
            key = item["Key"]
            parts = key[len(prefix):].split("/")

            if data_type == "static":
                day, rest = "", parts  # no date for static files
            else:
                # vector-results: <product>/<date>/..., the product acts as the scope
                product = parts.pop(0) if product_first and parts else ""
                try:
                    observation_date = date.fromisoformat(parts[0])
                except (ValueError, IndexError):
                    continue

                if not settings.download_full_season:
                    if observation_date > settings.end_date:
                        if product_first:
                            continue  # dates are only ordered within a product
                        # General-purpose S3 buckets list ISO-date prefixes in date order.
                        past_end = True
                        break
                    if observation_date < settings.start_date:
                        continue
                day, rest = observation_date.isoformat(), ([product] if product else []) + parts[1:]

            # rest = [<sentinel_tile_id or product>/]generations/<generation_id>/<content...>
            if "generations" not in rest:
                continue
            g = rest.index("generations")
            if len(rest) < g + 3:
                continue
            scope, generation, content = "/".join(rest[:g]), rest[g + 1], rest[g + 2:]

            variable = selected_variable(
                content, tile_id, data_type, scope, variables, settings.data_extensions
            )
            if variable is None:
                continue
            groups.setdefault((day, scope, variable), {}).setdefault(generation, []).append(item)
        if past_end:
            break

    for variable in variables:
        if not any(group[2] == variable for group in groups):
            print(f"WARNING: no files found for variable '{variable}' under {prefix}")

    for (day, scope, variable), generations in sorted(groups.items()):
        latest = max(
            generations,
            key=lambda generation: (max(i["LastModified"] for i in generations[generation]), generation),
        )
        print(
            f"Selected {' / '.join(p for p in (day, scope, variable) if p) or 'all'}: "
            f"generation {latest} ({len(generations[latest])} files)"
        )
        for item in generations[latest]:
            yield item["Key"]


def run_download(config_path: Path | None = None) -> int:
    """Download the data selected in the [aws_downloader] config section; returns the file count."""
    settings = load_downloader_settings(config_path)

    output_folder = Path(os.environ["OUTPUT_FOLDER_RESULTS"])
    output_folder.mkdir(parents=True, exist_ok=True)

    session = boto3.Session(profile_name=os.environ["AWS_PROFILE"])
    s3 = session.client("s3", config=Config(max_pool_connections=16))
    transfer_config = TransferConfig(use_threads=False)

    s3_buckets = {
        "static": os.getenv("STATIC_BUCKET"),
        "daily_preprocessed": os.getenv("PREPROCESSED_BUCKET"),
        "daily_science_outputs": os.getenv("DAILY_SCIENCE_OUTPUTS_BUCKET"),
    }

    downloaded = 0
    with ThreadPoolExecutor(max_workers=8) as executor:
        for tile_id in settings.tile_ids:
            for category, variables in settings.data_to_download.items():
                data_type = get_data_type(category)
                bucket = s3_buckets[data_type]
                prefix = build_prefix(settings.project_id, settings.season_id, tile_id, category)
                destination_dir = (
                    output_folder / settings.project_id / settings.season_id
                    / tile_id / data_type / category
                )
                print(f"--- {tile_id} / {category} ({', '.join(variables) or 'all'}) ---")
                keys = list(
                    latest_generation_keys(
                        s3, bucket, prefix, data_type, tile_id, variables, settings
                    )
                )
                downloaded += sum(
                    1
                    for _ in executor.map(
                        lambda key: download_file(
                            s3, bucket, key, prefix, destination_dir,
                            settings.overwrite, transfer_config,
                        ),
                        keys,
                    )
                )

    print(f"Downloaded {downloaded} files to {output_folder.resolve()}")
    return downloaded


if __name__ == "__main__":
    run_download()

