import logging
from pathlib import Path

from accuracy_metrics.accuracy_workflows import run_accuracy
from accuracy_metrics.comparison_config import load_settings
from downloaders.aws_downloaders import run_download
import dotenv
import os
dotenv.load_dotenv()

def main():
    logging.basicConfig(level=logging.INFO)

    input_dir = Path(os.environ["INPUT_FOLDER"]) / "KGS"
    output_dir = Path(os.getenv("OUTPUT_FOLDER"))
    config_path = Path(os.environ["CONFIG_TOML"])

    run_download(config_path)

    settings = load_settings(config_path)
    outputs = run_accuracy(input_dir, output_dir, settings)

    for name, path in outputs.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()