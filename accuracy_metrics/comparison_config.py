"""
Configuration for comparisons and settings used in accuracy evaluations.
"""
from datetime import date
from dataclasses import dataclass
import logging
from config import Config, ComparisonConfig

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Settings:
    hw_prefix: str
    sensor_prefixes: tuple[str, ...]
    hw_date_column: str
    sensor_date_column: str
    duplicate_dates: str
    comparisons: tuple[ComparisonConfig, ...]
    dpi: int
    colors: dict[str, str]
    include_iw: bool = False
    iw_prefix: str = "IW_"
    iw_date_column: str = "date"


def _parse_input(inputs: dict) -> dict:
    if not isinstance(inputs, dict):
        raise ValueError("input must be a TOML table")
    
    expected_inputs = {
        "hw_prefix",
        "sensor_prefixes",
        "hw_date_column",
        "sensor_date_column",
    }
    optional_inputs = {"include_iw", "iw_prefix", "iw_date_column"}
    if (
        not expected_inputs.issubset(inputs)
        or set(inputs) - expected_inputs - optional_inputs
    ):
        raise ValueError(
            f"input requires {sorted(expected_inputs)}; "
            f"optional keys are {sorted(optional_inputs)}"
        )

    include_iw = inputs.get("include_iw", False)
    if not isinstance(include_iw, bool):
        raise ValueError("input.include_iw must be true or false")

    iw_prefix = inputs.get("iw_prefix", "IW_")
    iw_date_column = inputs.get("iw_date_column", "date")
    for key, value in (
        ("iw_prefix", iw_prefix),
        ("iw_date_column", iw_date_column),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"input.{key} must be a nonempty string")

    for key in ("hw_prefix", "hw_date_column", "sensor_date_column"):
        if not isinstance(inputs[key], str) or not inputs[key].strip():
            raise ValueError(f"input.{key} must be a nonempty string")

    prefixes = inputs["sensor_prefixes"]
    if (
        not isinstance(prefixes, list)
        or not prefixes
        or not all(isinstance(item, str) and item.strip() for item in prefixes)
    ):
        raise ValueError("sensor_prefixes must be a nonempty list of strings")

    return {
        "hw_prefix": inputs["hw_prefix"],
        "sensor_prefixes": tuple(prefixes),
        "hw_date_column": inputs["hw_date_column"],
        "sensor_date_column": inputs["sensor_date_column"],
        "include_iw": include_iw,
        "iw_prefix": iw_prefix,
        "iw_date_column": iw_date_column,
    }

def _parse_comparisons(
    items: list[ComparisonConfig],
    season_start: date,
) -> tuple[ComparisonConfig, ...]:
    comparisons = []
    for item in items:
        values = item.model_dump()
        values["baseline_date"] = season_start if item.mode == "cumulative" else None
        comparison = ComparisonConfig.model_validate(values)
        comparisons.append(comparison.validate_ready())
    return tuple(comparisons)

def settings_from_config(config: Config) -> Settings:
    inputs = _parse_input(config.input.model_dump(exclude_none=True))
    plotting = config.plotting.model_dump()
    comparisons = _parse_comparisons(
        config.comparisons,
        config.aws_downloader.START,
    )

    return Settings(
        **inputs,
        **plotting,
        duplicate_dates=config.cleaning.duplicate_dates,
        comparisons=comparisons,
    )

def resolve_comparison(
    comparison: ComparisonConfig,
    field_id: str,
    ) -> ComparisonConfig:
        return comparison