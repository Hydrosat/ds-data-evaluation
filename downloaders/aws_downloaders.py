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

from variable_mapping import MAPPINGS, get_data_type

@dataclass(frozen=True)
class DownloaderSettings:
    project_id: str
    season_id: str
    tile_ids: list[str]
    start_date: date
    end_date: date
    data_to_download: dict[str, list[str]]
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
        overwrite=cfg.get("OVERWRITE", False),
        download_full_season=cfg.get("DOWNLOAD_FULL_SEASON", False),
    )


settings = load_downloader_settings()

project_id = settings.project_id
season_id = settings.season_id
tile_ids = settings.tile_ids
data_to_download = settings.data_to_download
overwrite = settings.overwrite
download_full_season = settings.download_full_season
START_DATE = settings.start_date
END_DATE = settings.end_date

OUTPUT_FOLDER = Path(os.getenv("OUTPUT_FOLDER_RESULTS"))
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)


# Initialize the boto3 session and S3 client with the specified AWS profile
os.environ["AWS_PROFILE"] = "hywater-pipelines-staging"
session = boto3.Session(profile_name=os.environ["AWS_PROFILE"])
s3 = session.client("s3", config=Config(max_pool_connections=16))
transfer_config = TransferConfig(use_threads=False)

# Set up S3 bucket and prefix for downloading files
s3_buckets = {
    "static": os.getenv("STATIC_BUCKET"),
    "daily_preprocessed": os.getenv("PREPROCESSED_BUCKET"),
    "daily_science_outputs": os.getenv("DAILY_SCIENCE_OUTPUTS_BUCKET"),
}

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


# Function to download a single file from S3
def download_file(key: str, prefix: str, tile_id: str) -> None:
    relative_key = key[len(prefix):]
    destination = OUTPUT_FOLDER / project_id / season_id / tile_id / data_type / category / relative_key
    if destination.exists() and not overwrite:
        print(f"Skipped existing {destination}")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    s3.download_file(
        BUCKET, key, str(destination), Config=transfer_config
    )
    print(f"Downloaded {relative_key}")


DATA_EXTENSIONS = (".tif", ".zarr", ".json", ".parquet")


def expected_names(variable: str, tile_id: str, data_type: str, scope: str) -> set[str]:
    """File (or .zarr directory) names a variable can have, following the pipeline naming."""
    if scope:  # pre-mosaicking layout: <tile_id>_<sentinel_tile_id>_<variable>
        stem = f"{tile_id}_{scope}_{variable}"
    elif data_type in ("static", "daily_preprocessed"):
        stem = f"{tile_id}_{variable}"  # e.g. <tile_id>_slope.tif
    else:
        stem = variable
    return {stem + extension for extension in DATA_EXTENSIONS}


def selected_variable(
    content: list[str], tile_id: str, data_type: str, scope: str, variables: list[str]
) -> str | None:
    """Variable a file belongs to ('' for whole category), or None if it must be skipped.

    content is the path after generations/<generation_id>/; content[0] is the file or .zarr directory.
    """
    if content[-1] == "":  # S3 "folder" placeholder object
        return None
    if not variables:
        # zarr chunks have no extension, so any object inside a .zarr directory is kept
        is_data = any(part.endswith(".zarr") for part in content) or content[-1].lower().endswith(
            DATA_EXTENSIONS
        )
        return "" if is_data else None
    for variable in variables:
        if content[0] in expected_names(variable, tile_id, data_type, scope):
            return variable
    return None


def latest_generation_keys(prefix: str, data_type: str, tile_id: str, variables: list[str]):
    """Yield the keys of the newest generation per day (static: once) within the date range.

    With variables, only their files are listed (newest generation per variable);
    without variables, every tif/zarr/json/parquet file of the category is listed.
    """
    paginator = s3.get_paginator("list_objects_v2")

    list_kwargs = {"Bucket": BUCKET, "Prefix": prefix}
    if data_type != "static" and not download_full_season:
        # list the dates starting from the given start date
        list_kwargs["StartAfter"] = f"{prefix}{START_DATE.isoformat()}"

    # (day, sentinel tile scope, variable) -> generation id -> S3 objects
    groups: dict[tuple[str, str, str], dict[str, list[dict]]] = {}
    past_end = False
    for page in paginator.paginate(**list_kwargs):
        for item in page.get("Contents", []):
            key = item["Key"]
            parts = key[len(prefix):].split("/")

            if data_type == "static":
                day, rest = "", parts  # no date for static files
            else:
                try:
                    observation_date = date.fromisoformat(parts[0])
                except ValueError:
                    continue

                if not download_full_season:
                    if observation_date > END_DATE:
                        # General-purpose S3 buckets list ISO-date prefixes in date order.
                        past_end = True
                        break
                    if observation_date < START_DATE:
                        continue
                day, rest = observation_date.isoformat(), parts[1:]

            # rest = [<sentinel_tile_id>/]generations/<generation_id>/<content...>
            if "generations" not in rest:
                continue
            g = rest.index("generations")
            if len(rest) < g + 3:
                continue
            scope, generation, content = "/".join(rest[:g]), rest[g + 1], rest[g + 2:]

            variable = selected_variable(content, tile_id, data_type, scope, variables)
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


downloaded = 0
with ThreadPoolExecutor(max_workers=8) as executor:
    for tile_id in tile_ids:
        for category, variables in data_to_download.items():
            data_type = get_data_type(category)
            BUCKET = s3_buckets[data_type]
            prefix = build_prefix(project_id, season_id, tile_id, category)
            print(f"--- {tile_id} / {category} ({', '.join(variables) or 'all'}) ---")
            keys = list(latest_generation_keys(prefix, data_type, tile_id, variables))
            downloaded += sum(
                1
                for _ in executor.map(
                    lambda key: download_file(key, prefix, tile_id), keys
                )
            )
print(f"Downloaded {downloaded} files to {OUTPUT_FOLDER.resolve()}")

