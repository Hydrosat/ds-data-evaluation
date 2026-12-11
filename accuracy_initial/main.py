import logging
from pathlib import Path

from accuracy_initial.accuracy_metrics.accuracy_workflows import run_accuracy
from accuracy_initial.config import settings_from_config
from accuracy_initial.aggregators.aggregation import run_csv_generation
from accuracy_initial.downloaders.aws_downloaders import run_download
from accuracy_initial.config import Config
import argparse

import dotenv
import os
dotenv.load_dotenv()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "step",
        nargs="?",
        choices=("all", "download", "aggregate", "accuracy"),
        default="all",
    )
    args = parser.parse_args()

    dotenv.load_dotenv()
    config = Config.from_toml(Path(os.environ["CONFIG_TOML"]))

    if args.step in ("all", "download"):
        run_download(config.aws_downloader)

    if args.step in ("all", "aggregate"):
        input_dir = Path(os.environ["INPUT_FOLDER"]) 
        run_csv_generation(config, input_dir)

    if args.step in ("all", "accuracy"):
        input_dir = Path(os.environ["INPUT_FOLDER"])
        output_dir = Path(os.environ["OUTPUT_FOLDER"])
        outputs = run_accuracy(
            input_dir, output_dir, settings_from_config(config)
        )
        for name, path in outputs.items():
            print(f"{name}: {path}")



if __name__ == "__main__":
    main()