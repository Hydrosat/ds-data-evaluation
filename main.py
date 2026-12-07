import logging
from pathlib import Path

from accuracy_metrics.accuracy_workflows import run_accuracy
from accuracy_metrics.comparison_config import settings_from_config
from aggregators.csv_generator import run_csv_generation
from downloaders.aws_downloaders import run_download
from config import Config


import dotenv
import os
dotenv.load_dotenv()

def main():
    config_path = Path(os.environ["CONFIG_TOML"])
    config = Config.from_toml(config_path)


    #TODO create a .log file and save the logging output there for reference
    input_dir = Path(os.environ["INPUT_FOLDER"]) / "KGS"
    output_dir = Path(os.getenv("OUTPUT_FOLDER"))
    config_path = Path(os.environ["CONFIG_TOML"])

    #TODO option to output fpaths from run_download to be used directly by run_csv_generation
    # instead of all the functions to find the files?
    run_download(config.aws_downloader)
    run_csv_generation(config, input_dir)
    outputs = run_accuracy(input_dir, output_dir, settings_from_config(config))
    
    for name, path in outputs.items():
       print(f"{name}: {path}")


if __name__ == "__main__":
    main()