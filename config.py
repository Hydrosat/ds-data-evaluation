import tomllib

from pathlib import Path
from datetime import date
from typing import Literal, Self
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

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
    model_config = ConfigDict(extra="forbid")

    PROJECT_ID: str
    SEASON_ID: str
    TILE_IDS: list[str]
    START: date
    END: date
    OVERWRITE: bool = False
    DATA_EXTENSIONS: list[str]
    DOWNLOAD_FULL_SEASON: bool = False
    DATA_TO_DOWNLOAD: dict[str, list[str]]

    @model_validator(mode="after")
    def validate_project_id(self) -> Self:
        if not self.PROJECT_ID.strip() or not self.SEASON_ID.strip():
            raise ValueError("PROJECT_ID and SEASON_ID cannot be empty")
        return self

    @model_validator(mode="after")
    def validate_tile_ids(self) -> Self:
        if any(not tile_id for tile_id in self.TILE_IDS):
            raise ValueError("TILE_IDS cannot be empty")
        return self

    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        if self.START > self.END:
            raise ValueError("START date cannot be after END date")
        return self
    
    @model_validator(mode="after")
    def validate_data_to_download(self) -> Self:
        if not self.DATA_TO_DOWNLOAD:
            raise ValueError("DATA_TO_DOWNLOAD cannot be empty")
        return self

    @model_validator(mode="after")
    def validate_data_extensions(self) -> Self:
        if not self.DATA_EXTENSIONS:
            raise ValueError("DATA_EXTENSIONS cannot be empty")
        return self
    
    @model_validator(mode="after")
    def validate_overwrite_download(self) -> Self:
        if not isinstance(self.OVERWRITE, bool) or not isinstance(self.DOWNLOAD_FULL_SEASON, bool):
            raise ValueError("OVERWRITE and DOWNLOAD_FULL_SEASON must be a boolean")
        return self

class CSVGeneratorConfig(BaseConfig):
    model_config = ConfigDict(extra="forbid")
    EXTRA_STATS: bool = False

    @model_validator(mode="after")
    def validate_extra_stats(self) -> Self:
        if not isinstance(self.EXTRA_STATS, bool):
            raise ValueError("EXTRA_STATS must be a boolean")
        return self

class CleaningConfig(BaseConfig):
    model_config = ConfigDict(extra="forbid")
    duplicate_dates: str



Representation = Literal["daily_value", "daily_increment", "cumulative"]
class ComparisonConfig(BaseConfig):
    name: str
    hw_column: str
    sensor_column: str
    hw_representation: Representation
    sensor_representation: Representation
    mode: Literal["daily", "cumulative", "interval"]
    iw_column: str | None = None
    iw_representation: Representation | None = None

    @model_validator(mode="after")
    def validate_hw_column(self) -> Self:
        if not self.hw_column.strip():
            raise ValueError("hw_column cannot be empty")
        return self

    @model_validator(mode="after")
    def validate_sensor_column(self) -> Self:
        if not self.sensor_column.strip():
            raise ValueError("sensor_column cannot be empty")
        return self

    @model_validator(mode="after")
    def validate_mode(self) -> Self:
        if self.mode not in ["daily", "cumulative", "interval"]:
            raise ValueError("mode must be one of 'daily', 'cumulative', or 'interval'")
        return self

class PlottingConfig(BaseConfig):
    model_config = ConfigDict(extra="forbid")

    dpi: int = 300
    colors: dict[str, str]

    @model_validator(mode="after")
    def validate_colors(self) -> Self:
        if not isinstance(self.colors, dict):
            raise ValueError("colors must be a dictionary")
        return self

    @model_validator(mode="after")
    def validate_dpi(self) -> Self:
        if not isinstance(self.dpi, int) or self.dpi <= 0:
            raise ValueError("dpi must be a positive integer")
        return self


class Config(BaseConfig):
    input: InputConfig
    aws_downloader: AWSConfig
    csv_generator: CSVGeneratorConfig
    cleaning: CleaningConfig
    comparisons: list[ComparisonConfig]
    plotting: PlottingConfig

    @classmethod
    def from_toml(cls, path: str | Path) -> Self:
        with Path(path).open("rb") as file:
            return cls.model_validate(tomllib.load(file))

    