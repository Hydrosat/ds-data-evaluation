"""Configuration for input, AWS, CSV generation, cleaning, comparison, and plotting.

This module defines Pydantic models for validating and managing configuration
settings used throughout the data evaluation workflow.
"""
import tomllib
from typing import Annotated
from matplotlib.colors import is_color_like
from pathlib import Path
from datetime import date
from typing import Literal, Self
from accuracy_initial.downloaders.variable_mapping import get_data_type, MAPPINGS
from dataclasses import dataclass

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
    StringConstraints,
    field_validator,
    
)
NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

class BaseConfig(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        validate_default=True,
        frozen=True,
    )

class InputConfig(BaseConfig):
    model_config = ConfigDict(extra="forbid")

    hw_prefix: str
    sensor_prefixes:list[str]
    hw_date_column: str
    sensor_date_column: str
    include_iw: bool = False
    iw_prefix: str | None = None
    iw_date_column: str | None = None

    @model_validator(mode="after")
    def validate_iw(self) -> Self:
        if self.include_iw:
            if not self.iw_prefix or not self.iw_date_column:
                raise ValueError(
                    "iw_prefix and iw_date_column are required "
                    "when include_iw = True"
                )
        return self

class AWSConfig(BaseConfig):
    PROJECT_ID: NonEmpty
    SEASON_ID: NonEmpty
    TILE_IDS: list[NonEmpty] = Field(min_length=1)
    START: date
    END: date
    OVERWRITE: bool = Field(default=False, strict=True)
    DOWNLOAD_FULL_SEASON: bool = Field(default=False, strict=True)
    DATA_EXTENSIONS: list[NonEmpty] = Field(min_length=1)
    DATA_TO_DOWNLOAD: dict[str, list[str]] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        if self.START > self.END:
            raise ValueError("START date cannot be after END date")
        return self

    @field_validator("DATA_TO_DOWNLOAD")
    @classmethod
    def validate_data_to_download(
        cls, selections: dict[str, list[str]]
    ) -> dict[str, list[str]]:
        for category, variables in selections.items():
            try:
                known = MAPPINGS[get_data_type(category)][category]
            except KeyError as error:
                raise ValueError(f"Unknown category: {category!r}") from error

            unknown = set(variables) - set(known) if known else set()
            if unknown:
                raise ValueError(f"Unknown variables for {category!r}: {sorted(unknown)}")
        return selections

class CSVGeneratorConfig(BaseConfig):
    model_config = ConfigDict(extra="forbid")
    EXTRA_STATS: bool = False

class CleaningConfig(BaseConfig):
    model_config = ConfigDict(extra="forbid")
    duplicate_dates: Literal["error", "mean"]

Representation = Literal["daily_value", "daily_increment", "cumulative"]
class ComparisonConfig(BaseConfig):
    name: NonEmpty
    hw_column: NonEmpty
    sensor_column: NonEmpty
    iw_column: NonEmpty | None = None
    hw_representation: Representation
    sensor_representation: Representation
    mode: Literal["daily", "cumulative", "interval"]
    iw_representation: Representation | None = None
    baseline_date: date | None = None

    @model_validator(mode="after")
    def validate_mode(self) -> Self:
        representations = (
            self.hw_representation,
            self.sensor_representation,
            self.iw_representation,
        )

        if self.mode == "interval":
            if self.hw_representation != "daily_increment" or self.sensor_representation != "cumulative":
                raise ValueError("Interval mode requires HW increments and a cumulative sensor")
            if self.iw_representation == "daily_value":
                raise ValueError("Interval mode requires IW increments or cumulative values")
        elif self.mode == "daily":
            if "cumulative" in representations:
                raise ValueError("Daily mode cannot use cumulative values")
        elif "daily_value" in representations:
            raise ValueError("Cumulative mode cannot accumulate daily values")

        if self.mode in {"daily", "interval"} and self.baseline_date is not None:
            raise ValueError(f"{self.mode} mode does not use a baseline date")

        return self

    def validate_ready(self) -> Self:
        representations = (
            self.hw_representation,
            self.sensor_representation,
            self.iw_representation,
        )
        if (
            self.mode == "cumulative"
            and "daily_increment" in representations
            and self.baseline_date is None
        ):
            raise ValueError("Accumulating daily increments requires baseline_date")
        return self

class PlottingConfig(BaseConfig):
    model_config = ConfigDict(extra="forbid")

    dpi: int = Field(default=300, gt=0, strict=True)
    colors: dict[str, str]

    @field_validator("colors")
    @classmethod
    def validate_colors(cls, colors: dict[str, str]) -> dict[str, str]:
        if set(colors) != {"HyWater", "Sensor", "IrriWatch"}:
            raise ValueError("colors requires HyWater, Sensor, and IrriWatch")
        if not all(is_color_like(color) for color in colors.values()):
            raise ValueError("colors must contain valid Matplotlib colors")
        return colors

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


class Config(BaseConfig):
    input: InputConfig
    aws_downloader: AWSConfig
    csv_generator: CSVGeneratorConfig
    cleaning: CleaningConfig
    comparisons: list[ComparisonConfig] = Field(min_length=1)
    plotting: PlottingConfig

    @classmethod
    def from_toml(cls, path: str | Path) -> Self:
        with Path(path).open("rb") as file:
            return cls.model_validate(tomllib.load(file))

    @field_validator("comparisons")
    @classmethod
    def unique_comparison_names(
        cls, comparisons: list[ComparisonConfig]
    ) -> list[ComparisonConfig]:
        names = [item.name for item in comparisons]
        if len(names) != len(set(names)):
            raise ValueError("Comparison names must be unique")
        return comparisons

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
