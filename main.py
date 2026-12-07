import logging
from pathlib import Path

from accuracy_metrics.accuracy_workflows import run_accuracy
from config import settings_from_config
from aggregators.csv_generator import run_csv_generation
from downloaders.aws_downloaders import run_download
from config import Config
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
        input_dir = Path(os.environ["INPUT_FOLDER"]) / "KGS"
        run_csv_generation(config, input_dir)

    if args.step in ("all", "accuracy"):
        input_dir = Path(os.environ["INPUT_FOLDER"]) / "KGS"
        output_dir = Path(os.environ["OUTPUT_FOLDER"])
        outputs = run_accuracy(
            input_dir, output_dir, settings_from_config(config)
        )
        for name, path in outputs.items():
            print(f"{name}: {path}")



if __name__ == "__main__":
    main()