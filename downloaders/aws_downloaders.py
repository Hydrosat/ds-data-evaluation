from datetime import date
from fileinput import filename
import os
from boto3.s3.transfer import TransferConfig
from pathlib import Path

import boto3
import numpy as np
from botocore.client import BaseClient
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from concurrent.futures import ThreadPoolExecutor
from joblib import Parallel, delayed

from variable_mapping import get_all_variables, get_enabled_variables, get_data_type


# Define which region and season for running the pipeline
project_id = "serbia-83c2ef56" 
season_id = "2026-04-01-2026-09-15-01-a1a6ee"
# Leave empty to download all tiles, or specify a list of tile ids to download
tile_ids = ["utm_20km_z34N_r251_c-8"] 

# Define which dates to download data for (only applicable for daily preprocessed data)
download_full_season = False  # True to download all dates, False to download specific date ranges
overwrite = False  # True to redownload all files

start_date = "2026-05-01"
end_date = "2026-05-15"

START_DATE = date.fromisoformat(start_date)
END_DATE = date.fromisoformat(end_date)

OUTPUT_FOLDER = Path("YOUR-PATH")
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

# category to download (water-balance, thermal-energy-balance, etc.)
categories = ["thermal-sharpening"]
# Set per variable True if you'd like to download specific variables within the category
# go to `variable_mapping.py` and set as True the variables you want to download within the category
# If False, all variables within the category are downloaded
per_variable = True


# Initialize the boto3 session and S3 client with the specified AWS profile
os.environ["AWS_PROFILE"] = "hywater-pipelines-staging"
session = boto3.Session(profile_name=os.environ["AWS_PROFILE"])
s3 = session.client("s3", config=Config(max_pool_connections=16))
transfer_config = TransferConfig(use_threads=False)

# Set up S3 bucket and prefix for downloading files
s3_buckets = {
    "static": "hy-hw-pipeline-static-data-staging",
    "daily_preprocessed": "hy-hw-pipeline-silver-staging",
    "daily_science_outputs": "hy-hw-pipeline-gold-staging",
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


# Find the newest matching static key, or daily keys within the date range
def matching_keys(prefix: str, filename: str, data_type: str, tile_id: str, variable: str):
    paginator = s3.get_paginator("list_objects_v2")
    newest_by_day = {}

    list_kwargs = {"Bucket": BUCKET, "Prefix": prefix}
    if data_type != "static" and not download_full_season:
        # list the dates starting from the given start date
        list_kwargs["StartAfter"] = f"{prefix}{START_DATE.isoformat()}"

    past_end = False
    for page in paginator.paginate(**list_kwargs):
        for item in page.get("Contents", []):
            key = item["Key"]
            parts = key[len(prefix):].split("/")

            if data_type == "static":
                if len(parts) != 3 or parts[0] != "generations" or parts[2] != filename:
                    continue
                observation = ("static", "") # no date for static files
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

                # standard layout after mosaicking
                if len(parts) == 4:
                    if parts[1] != "generations" or parts[3] != filename:
                        continue
                # pre-mosaicking layout date/sentinel_tile_id/generations/generation/filename
                elif len(parts) == 5:
                    expected_filename = f"{tile_id}_{parts[1]}_{variable}.tif"
                    if parts[2] != "generations" or parts[4] != expected_filename:
                        continue
                else:
                    continue

                observation = (observation_date.isoformat(), parts[1] if len(parts) == 5 else "")

            previous = newest_by_day.get(observation)
            if previous is None or (
                item["LastModified"], key
            ) > (
                previous["LastModified"], previous["Key"]
            ):
                newest_by_day[observation] = item

        if past_end:
            break

    for observation, item in sorted(newest_by_day.items()):
        print(
            f"Selected {' / '.join(part for part in observation if part)}: {item['Key']} "
            f"(modified {item['LastModified']})"
        )
        yield item["Key"]


downloaded = 0
with ThreadPoolExecutor(max_workers=8) as executor:
    for tile_id in tile_ids:
        for category in categories:
            data_type = get_data_type(category)
            BUCKET = s3_buckets[data_type]
            prefix = build_prefix(project_id, season_id, tile_id, category)
            variables = (
                get_enabled_variables(category)
                if per_variable
                else get_all_variables(category)
            )
            for variable in variables:
                if data_type == 'static' or data_type == 'daily_preprocessed':
                    # Static filenames are prefixed with the tile id, e.g. <tile_id>_slope.tif
                    FILENAME = f"{tile_id}_{variable}.tif"
                else:
                    FILENAME = f"{variable}.tif"
                print(f"--- {tile_id} / {category} / {variable} ---")
                keys = list(matching_keys(prefix, FILENAME, data_type, tile_id, variable))
                downloaded += sum(
                    1
                    for _ in executor.map(
                        lambda key: download_file(key, prefix, tile_id), keys
                    )
                )
print(f"Downloaded {downloaded} files to {OUTPUT_FOLDER.resolve()}")

