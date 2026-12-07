from datetime import date
from dataclasses import dataclass, field, replace
from matplotlib.colors import is_color_like
import logging
from config import Config, ComparisonConfig

logger = logging.getLogger(__name__)

@dataclass(frozen=True)
class Comparison:
    name: str
    hw_column: str
    sensor_column: str
    hw_representation: str
    sensor_representation: str
    mode: str
    baseline_date: date | None = None
    iw_column: str | None = None
    iw_representation: str | None = None

    def __post_init__(self):
        if not all(
            isinstance(value, str) and value.strip()
            for value in (self.name, self.hw_column, self.sensor_column)
        ):
            raise ValueError("Comparison names and columns must be nonempty strings")

        representations = {"daily_value", "daily_increment", "cumulative"}
        if self.iw_column is not None and (
            not isinstance(self.iw_column, str) or not self.iw_column.strip()
        ):
            raise ValueError(f"{self.name}: iw_column must be a nonempty string")
        if self.iw_representation is not None and self.iw_representation not in representations:
            raise ValueError(f"{self.name}: invalid IW representation {self.iw_representation!r}")
        for representation in (
            self.hw_representation,
            self.sensor_representation,
        ):
            if representation not in representations:
                raise ValueError(f"{self.name}: invalid representation {representation!r}")

        if self.mode not in {"daily", "cumulative", "interval"}:
            raise ValueError(f"{self.name}: invalid mode {self.mode!r}")

        if self.mode == "interval":
            if (
                self.hw_representation != "daily_increment"
                or self.sensor_representation != "cumulative"
            ):
                raise ValueError(
                    f"{self.name}: interval mode requires daily HW increments "
                    "and cumulative sensor readings"
                )
            if self.baseline_date is not None:
                raise ValueError(
                    f"{self.name}: interval mode uses the first sensor date, "
                    "not baseline_date"
                )
            if self.iw_representation == "daily_value":
                raise ValueError(f"{self.name}: interval plots require IW increments or cumulative values")
        elif self.mode == "daily":
            if "cumulative" in (
                self.hw_representation,
                self.sensor_representation,
                self.iw_representation,
            ):
                raise ValueError(
                    f"{self.name}: cumulative inputs require cumulative mode"
                )
            if self.baseline_date is not None:
                raise ValueError(f"{self.name}: daily mode does not use a baseline")
        else:
            representations = (
                self.hw_representation,
                self.sensor_representation,
            )

            if "daily_value" in representations or self.iw_representation == "daily_value":
                raise ValueError(
                    f"{self.name}: daily values cannot be accumulated"
                )

            if (
                "daily_increment" in representations
                and self.baseline_date is None

            ):
                raise ValueError(
                    f"{self.name}: accumulating daily increments "
                    "requires baseline_date"
                )

            if (
                self.baseline_date is not None
                and type(self.baseline_date) is not date
            ):
                raise ValueError(
                    f"{self.name}: baseline_date must be a date"
                )

@dataclass(frozen=True)
class Settings:
    hw_prefix: str
    sensor_prefixes: tuple[str, ...]
    hw_date_column: str
    sensor_date_column: str
    duplicate_dates: str
    comparisons: tuple[Comparison, ...]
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
) -> tuple[Comparison, ...]:
    comparisons = []
    for item in items:
        values = item.model_dump()
        values["baseline_date"] = season_start if item.mode == "cumulative" else None
        comparisons.append(Comparison(**values))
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
    comparison: Comparison,
    field_id: str,
    ) -> Comparison:
        return comparison