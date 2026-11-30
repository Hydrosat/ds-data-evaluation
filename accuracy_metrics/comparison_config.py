from datetime import date
from pathlib import Path
import tomllib
from dataclasses import dataclass, field, replace
from matplotlib.colors import is_color_like
import logging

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
    baseline_dates: dict[str, date] = field(default_factory=dict)
    iw_column: str | None = None
    iw_representation: str | None = None

    def __post_init__(self):
        if not all(
            isinstance(value, str) and value.strip()
            for value in (self.name, self.hw_column, self.sensor_column)
        ):
            raise ValueError("Comparison names and columns must be nonempty strings")

        for field_id, baseline in self.baseline_dates.items():
            if not isinstance(field_id, str) or not field_id.strip():
                raise ValueError(f"{self.name}: field IDs must be nonempty strings")

            if type(baseline) is not date:
                raise ValueError(
                    
                f"{self.name}: invalid baseline date for field {field_id}"
            )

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
            if self.baseline_date is not None or self.baseline_dates:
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
                and not self.baseline_dates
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

def _parse_plotting(plotting: dict) -> dict:
    if not isinstance(plotting, dict) or set(plotting) != {"dpi", "colors"}:
        raise ValueError("plotting must contain only dpi and colors")

    dpi = plotting["dpi"]
    if type(dpi) is not int or dpi <= 0:
        raise ValueError("plotting.dpi must be a positive integer")

    colors = plotting["colors"]
    if not isinstance(colors, dict) or set(colors) != {
        "HyWater", "Sensor", "IrriWatch"
    }:
        raise ValueError("plotting.colors requires HyWater, Sensor, and IrriWatch")
    if not all(
        isinstance(color, str) and is_color_like(color)
        for color in colors.values()
    ):
        raise ValueError("plotting.colors values must be valid Matplotlib colors")

    return {"dpi": dpi, "colors": dict(colors)}


def _parse_comparisons(items: list[dict]) -> tuple[Comparison, ...]:
    if not isinstance(items, list) or not items:
        raise ValueError("comparisons must be a nonempty array of TOML tables")

    comparisons = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Each comparison must be a TOML table")
        values = dict(item)
        if isinstance(values.get("baseline_date"), str):
            values["baseline_date"] = date.fromisoformat(values["baseline_date"])

        baselines = values.get("baseline_dates", {})
        if not isinstance(baselines, dict):
            raise ValueError("baseline_dates must be a field-to-date table")
        values["baseline_dates"] = {
            field_id: date.fromisoformat(value) if isinstance(value, str) else value
            for field_id, value in baselines.items()
        }
        comparisons.append(Comparison(**values))

    if len({item.name for item in comparisons}) != len(comparisons):
        raise ValueError("Comparison names must be unique")
    return tuple(comparisons)

def load_settings(path: Path) -> Settings:
    with path.open("rb") as stream:
        raw = tomllib.load(stream)

    required = {"input", "cleaning", "comparisons", "plotting"}
    missing = required - set(raw)
    if missing:
        raise ValueError(
            f"Missing required configuration sections: {', '.join(sorted(missing))}"
        )

    plotting = _parse_plotting(raw["plotting"])
    
    inputs = _parse_input(raw["input"])

    if set(raw["cleaning"]) != {"duplicate_dates"}:
        raise ValueError("cleaning must contain only duplicate_dates")
    duplicate_dates = raw["cleaning"]["duplicate_dates"]
    if duplicate_dates not in {"error", "mean"}:
        raise ValueError("duplicate_dates must be 'error' or 'mean'")

    comparisons = _parse_comparisons(raw["comparisons"])

    return Settings(
        **inputs,
        **plotting,
        duplicate_dates=duplicate_dates,
        comparisons=comparisons,
    )

def resolve_comparison(
    comparison: Comparison,
    field_id: str,
) -> Comparison | None:
    needs_baseline = (
        comparison.mode == "cumulative"
        and "daily_increment" in (
            comparison.hw_representation,
            comparison.sensor_representation,
        )
    )

    if not needs_baseline:
        return comparison

    baseline = comparison.baseline_dates.get(
        field_id,
        comparison.baseline_date,
    )

    if baseline is None:
        logger.warning(
            "%s: no accumulation baseline configured for field %r; "
            "skipping comparison",
            comparison.name,
            field_id,
        )
        return None
    
    return replace(
        comparison,
        baseline_date=baseline,
        baseline_dates={},
    )