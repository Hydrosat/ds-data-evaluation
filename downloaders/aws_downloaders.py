from datetime import date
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

from variable_mapping import get_all_variables, get_enabled_variables


# Define which region and season for running the pipeline
project_id = "serbia-83c2ef56" 
season_id = "2026-04-01-2026-09-15-01-a1a6ee"
# Leave empty to download all tiles, or specify a list of tile ids to download
tile_ids = ["utm_20km_z34N_r251_c-8"] 

# Define which dates to download data for (only applicable for daily preprocessed data)
download_full_season = False  # True to download all dates, False to download specific date ranges
overwrite = False  # True to redownload all files

start_date = "2026-05-01"
end_date = "2026-05-02"

START_DATE = date.fromisoformat(start_date)
END_DATE = date.fromisoformat(end_date)

OUTPUT_FOLDER = Path("YOUR-PATH")
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

# category to download (water-balance, thermal-energy-balance, etc.)
categories = ["water-balance"]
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
BUCKET = "hy-hw-pipeline-gold-staging"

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
    destination = OUTPUT_FOLDER / tile_id / relative_key
    if destination.exists() and not overwrite:
        print(f"Skipped existing {destination}")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    s3.download_file(
        BUCKET, key, str(destination), Config=transfer_config
    )
    print(f"Downloaded {tile_id}/{relative_key}")


# Function to find the newest matching keys in the S3 bucket within the date range
def matching_keys(prefix: str, filename: str):
    paginator = s3.get_paginator("list_objects_v2")
    newest_by_day = {}

    for page in paginator.paginate(Bucket=BUCKET, Prefix=prefix):
        for item in page.get("Contents", []):
            key = item["Key"]
            parts = key[len(prefix):].split("/")

            if (
                len(parts) != 4
                or parts[1] != "generations"
                or parts[3] != filename
            ):
                continue

            try:
                observation_date = date.fromisoformat(parts[0])
            except ValueError:
                continue

            if not download_full_season and not START_DATE <= observation_date <= END_DATE:
                continue

            #TODO triple check that it is downloading the correct generation 
            previous = newest_by_day.get(observation_date)
            if previous is None or (
                item["LastModified"], key
            ) > (
                previous["LastModified"], previous["Key"]
            ):
                newest_by_day[observation_date] = item

    for observation_date, item in sorted(newest_by_day.items()):
        print(
            f"Selected {observation_date}: {item['Key']} "
            f"(modified {item['LastModified']})"
        )
        yield item["Key"]


downloaded = 0
with ThreadPoolExecutor(max_workers=8) as executor:
    for tile_id in tile_ids:
        for category in categories:
            prefix = build_prefix(project_id, season_id, tile_id, category)
            variables = (
                get_enabled_variables(category)
                if per_variable
                else get_all_variables(category)
            )
            for variable in variables:
                print(f"--- {tile_id} / {category} / {variable} ---")
                keys = list(matching_keys(prefix, f"{variable}.tif"))
                downloaded += sum(
                    1
                    for _ in executor.map(
                        lambda key: download_file(key, prefix, tile_id), keys
                    )
                )

print(f"Downloaded {downloaded} files to {OUTPUT_FOLDER.resolve()}")

