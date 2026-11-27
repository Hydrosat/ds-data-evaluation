# DS Data Evaluation

Evaluate HyWater outputs against sensor measurements using daily, cumulative,
or interval comparisons. The tool exports observation-level metrics, field
aggregates, overall summaries, and PNG time-series plots. IrriWatch can be
included as a plot overlay; it is not included in the exported accuracy metrics.

## How to Use This Tool

1. Install the dependencies using the Quick Start instructions.
2. Copy `example_env` to `.env` and set `INPUT_FOLDER`, `OUTPUT_FOLDER`,
   and `CONFIG_TOML` to the correct paths. `INPUT_FOLDER` must point
   to the parent of the `KGS` directory.
3. Organize your CSV files into one folder per field under `KGS`.
4. Edit `config.toml` to match your filenames, date columns, and exact
   value column names. Choose the comparison modes and representations,
   and provide baseline dates where daily increments are accumulated.
5. Enable IrriWatch only if you want its optional plot overlay.
6. Run the tool from the project root:

   ```bash
   .venv/bin/python main.py
    ```
## Quick Start

Requires Python 3.13 or newer. The commands below use [uv](https://docs.astral.sh/uv/)
to install the dependencies declared in [pyproject.toml](pyproject.toml).
Run them from the project root:

```bash
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -r pyproject.toml
```

For the existing workspace environment, install dependencies with:

```bash
uv pip install --python ./ds-data-evaluation/bin/python -r pyproject.toml
```

Create a `.env` file in the project root with these values:

```dotenv
INPUT_FOLDER=/absolute/path/to/input
OUTPUT_FOLDER=/absolute/path/to/output
CONFIG_TOML=/absolute/path/to/ds-data-evaluation/config.toml
```

[main.py](main.py) loads these variables using dotenv. Existing environment
variables take precedence over values in `.env`. All three variables are
required. 

You can use the `example_env` file with pre-filles dummy values. Simply rename the file to `.env` and modify the correct values.

## Input Layout
**This will change as soon as we get the field database running. Instead of the ground data, the user will be providing access to the DB**

Organize CSVs into one directory per field currently:

```text
input/
  KGS/
    19325095529/
      HW_results.csv
      sensor_measurements.csv
      IW_results.csv
    another_field_id/
      HW_results.csv
      sensors_measurements.csv
```

Field directory names become `Field_ID` values and must match keys in any
field-specific baseline table. CSV filenames are examples: discovery uses
the configured prefixes, case-insensitively, and accepts `.csv` extensions
case-insensitively. More than one matching file for a source is an error.

With the supplied configuration, HW dates come from `result_date`; sensor and
IW dates come from `date`. Value column names must match the configuration
exactly, including units and identifiers. The workflow does not perform
sensor-prefix column matching or unit conversion. Ensure compared values use
compatible units.

### Cleaning Rules

The strict reader in [accuracy_metrics/loaders.py](accuracy_metrics/loaders.py):

- Selects configured numeric columns that exist in the source.
- Parses dates as UTC, removes the timezone, and normalizes to daily dates.
  Offset timestamps can therefore map to a different UTC calendar day.
- Rejects invalid or missing dates, nonnumeric nonempty values, and infinities.
- Keeps missing numeric values for subsequent comparison handling.
- Sorts readings by date.
- Rejects duplicate daily dates with `duplicate_dates = "error"`, or averages
  selected numeric readings by day with `duplicate_dates = "mean"`.

## Configuration

[config.toml](config.toml) is the runtime configuration selected by `CONFIG_TOML`.
It requires `input`, `cleaning`, `plotting`, and at least one comparison. **This needs to be modified by the user**

| Section | Purpose |
| --- | --- |
| `[input]` | File prefixes, source date columns, and optional IW loading |
| `[cleaning]` | Duplicate-date policy: `error` or `mean` |
| `[[comparisons]]` | Column names, source representations, mode, and baselines |
| `[plotting]` | Positive integer `dpi` |
| `[plotting.colors]` | Valid Matplotlib colors for `HyWater`, `Sensor`, and `IrriWatch` |

Comparison names must be unique. Each comparison requires `name`, `hw_column`,
`sensor_column`, `hw_representation`, `sensor_representation`, and `mode`.

### Representations and Modes

Representations describe the source values:

- `daily_value`: a reading for one day, not an increment to accumulate.
- `daily_increment`: an amount contributed on that day.
- `cumulative`: an existing running total or counter.

Modes define how HW and sensor values are paired:

| Mode | Behavior |
| --- | --- |
| `daily` | Compare nonmissing readings on matching dates; cumulative sources are not allowed. |
| `cumulative` | Accumulate daily increments and/or use existing counters, then compare matching dates. Daily values cannot be accumulated. |
| `interval` | Compare one total of HW daily increments with the change in a sensor cumulative counter. |

For cumulative comparisons, increments are summed from the resolved baseline
day **inclusively**. Existing cumulative counters retain their original offset;
they are not automatically reset to zero. Daily and cumulative metrics are
limited to the earlier of the last valid HW and sensor dates. Only dates with
values in both prepared sources contribute to metrics; no interpolation is used.

For interval comparisons, the first and last valid sensor readings within HW
coverage define the interval. HW increments cover `(first sensor date, last
sensor date]`, excluding the first day. The sensor total is its last reading
minus its first reading. This produces one observation at the last sensor date.
At least two sensor readings are needed, and decreasing counters are rejected.
Interval comparisons do not accept configured baselines.

### Baselines

Cumulative HW/sensor comparisons involving daily increments require a baseline.
Use `baseline_date` for a common baseline, or a table immediately beneath its
comparison for field-specific dates:

```toml
[comparisons.baseline_dates]
"19325095529" = 2026-07-25
"19325095489" = 2026-07-10
```

A field-specific date overrides the common baseline. Dates can be TOML dates
or ISO date strings. Every day required for accumulation must have an increment;
missing days are not filled with zero. A missing required field baseline or
incomplete accumulation period raises an error during metric preparation.

### Optional IrriWatch Overlay

Set `include_iw = true` under `[input]` to load IW files. Configure `iw_column`
when its column differs from HW; otherwise the HW column name is used.
`iw_representation` defaults to the HW representation when omitted.

A missing IW file, column, or usable series is logged and plotting continues
without that overlay. Incomplete IW daily increments during plot preparation
also omit the overlay. Invalid data in an IW CSV still follows the strict reader's
error policy. IW does not change HW/sensor alignment or the percentage metrics.

The supplied comparisons are Applied Water (interval), Fresh Yield (cumulative),
Daily ETa (daily), and DMP (cumulative with field-specific baselines).

## How the Tool Works

1. The entry point reads environment variables and loads validated TOML settings.
2. The workflow scans field directories under `INPUT_FOLDER/KGS` in sorted order.
3. It finds and cleans HW, sensor, and optionally IW CSVs.
4. For each comparison, it checks required columns, resolves its field baseline,
   and prepares paired HW/sensor observations according to the comparison mode.
5. It calculates percentage metrics, attaches field/comparison metadata, and
   appends each comparison's observations once.
6. It saves source time-series plots and, for daily ETa increments, an additional
   cumulative companion plot.
7. It combines observations, calculates field means and overall medians, and
   writes three CSV tables to `OUTPUT_FOLDER`.

The main implementation modules are:

| Module | Responsibility |
| --- | --- |
| [main.py](main.py) | Environment setup and execution |
| [accuracy_metrics/comparison_config.py](accuracy_metrics/comparison_config.py) | Configuration parsing, validation, and baseline resolution |
| [accuracy_metrics/loaders.py](accuracy_metrics/loaders.py) | Source discovery and strict CSV cleaning |
| [accuracy_metrics/comparison.py](accuracy_metrics/comparison.py) | Daily alignment, accumulation, and interval totals |
| [accuracy_metrics/accuracy_metrics.py](accuracy_metrics/accuracy_metrics.py) | Percentage metrics and RMSE |
| [accuracy_metrics/accuracy_workflows.py](accuracy_metrics/accuracy_workflows.py) | Field processing, aggregation, and CSV export |
| [plotting/accuracy_plots.py](plotting/accuracy_plots.py) | PNG plots and optional IW overlays |

## Metrics and Outputs

For model value $M$ and sensor measurement $S$, the per-observation absolute
percentage error and SAT accuracy are:

$$
\mathrm{APE} = 100\frac{|M-S|}{|S|}, \qquad
\mathrm{SAT\ Accuracy} = 100-\mathrm{APE}
$$

The observation export calls APE `MAPE`; the field-level `Mean_MAPE` is its
arithmetic mean. SAT accuracy is not clipped and can be negative.

Zero sensor measurements are logged and retained in the observation table with
undefined percentage metrics, written as empty CSV cells. Means and valid counts
exclude these values. Zero measurements remain valid for plot RMSE:

$$
\mathrm{RMSE} = \sqrt{\frac{1}{n}\sum_{i=1}^{n}(M_i-S_i)^2}
$$

| Output | Contents |
| --- | --- |
| `observations.csv` | `Date`, `Model`, `Measured`, `SAT_Accuracy`, `MAPE`, `Field_ID`, `Comparison`, `Mode` |
| `fields.csv` | One row per field/comparison/mode with `SAT_Observations_Used`, `MAPE_Observations_Used`, `Mean_SAT_Accuracy`, and `Mean_MAPE` |
| `summary.csv` | One row per comparison/mode with `Fields_Used`, `Median_SAT_Accuracy`, and `Median_MAPE` |
| `plots/` | PNG time-series plots named from field ID, comparison name, and plot mode |

Overall medians are calculated across field means, not across all observations,
and are not weighted by observation count. `Fields_Used` counts field rows even
when their percentage metrics are all undefined; those undefined means do not
contribute to the medians. A run with no observation rows writes empty tables.
Generated files with the same names are overwritten; old unrelated plots are not
automatically removed.

### Plot Interpretation

Plots show each source independently of metric date pairing. Daily plots can
display readings without a matching reading in the other source. Cumulative
plots stop at the shared end date. Interval plots display the running HW total
and sensor counter change from a zero starting point, rather than just the single
interval observation used for percentage metrics.

Daily ETa companion plots accumulate increments from the first to the last
shared valid date, including the first day. Their cumulative totals are for
visual comparison; they do not add rows to the exported accuracy tables.

RMSE labels use matching dates from the plotted series, in the source units.
Consequently, an interval plot's RMSE describes its cumulative trajectory, not
the single total used in the interval metric table. Without matching dates,
the plot labels RMSE as unavailable. RMSE is not exported in the CSV tables.

## Warnings and Errors

- Directories without a matching HW CSV are skipped.
- Missing HW/sensor value columns skip the affected comparison with a warning.
- Zero sensor measurements do not stop the run; only their percentage metrics
  are undefined.
- No usable readings, too few interval sensor readings, or incomplete daily
  increments during plot preparation can skip a plot while retaining metrics.
- A missing sensor file, ambiguous source files, invalid CSV data, invalid
  configuration, or failed metric accumulation stops the run. Errors are not
  generally caught per field. CSV exports occur at the end, so a failed run may
  leave some generated plots without fresh summary tables.

When a comparison is skipped unexpectedly, check the logged field and comparison
name, exact CSV column spelling, file prefixes, and configured baseline dates.


# Downloaders

## aws_downloaders

[downloaders/aws_downloaders.py](downloaders/aws_downloaders.py) downloads HyWater
pipeline outputs from AWS S3 buckets. Which data exists per category is listed in
[downloaders/variable_mapping.py](downloaders/variable_mapping.py).

### Setup

1. Set the downloader values in your `.env` (see `example_env`):

   | Variable | Purpose |
   | --- | --- |
   | `CONFIG_TOML` | Path to `config.toml`, which holds the `[aws_downloader]` section |
   | `OUTPUT_FOLDER_RESULTS` | Local destination folder |
   | `AWS_PROFILE` | AWS SSO profile name |
   | `STATIC_BUCKET` | Bucket for `static` data |
   | `PREPROCESSED_BUCKET` | Bucket for `daily_preprocessed` data |
   | `DAILY_SCIENCE_OUTPUTS_BUCKET` | Bucket for `daily_science_outputs` data |

2. Log in with the same profile (automatic login is not done by the script):

   ```bash
   aws sso login --profile <AWS_PROFILE>
   ```

3. Run from the project root:

   ```bash
   .venv/bin/python -m downloaders.aws_downloaders
   ```

### Configuration

Edit the `[aws_downloader]` section of [config.toml](config.toml):

| Key | Description |
| --- | --- |
| `PROJECT_ID`, `SEASON_ID` | Project and season to download |
| `TILE_IDS` | List of tile IDs; each tile is downloaded in turn |
| `DOWNLOAD_FULL_SEASON` | `true` downloads all dates and ignores `START`/`END` |
| `START`, `END` | Inclusive date range (`YYYY-MM-DD`) used when `DOWNLOAD_FULL_SEASON = false` |
| `OVERWRITE` | `false` skips files that already exist locally; `true` re-downloads them |
| `DATA_EXTENSIONS` | File types kept when a category has no variables listed, e.g. `.tif`, `.zarr`, `.geoparquet`. |

Choose the data under `[aws_downloader.DATA_TO_DOWNLOAD]` as
`category = ["variable_name", ...]`:

```toml
[aws_downloader.DATA_TO_DOWNLOAD]
terrain = []                                 # every file of the category
water-balance = ["wb-core-soil-moisture"]    # only this variable
```

- An empty list downloads every file of the category that matches `DATA_EXTENSIONS`.
- Selection is by category because the same variable name can occur in different
  categories or processing stages. The category decides the data type (`static`,
  `daily_preprocessed`, or `daily_science_outputs`) and therefore the bucket.
- Unknown categories or variables raise an error before any download starts.
- `vector-results` is organized by product first (`<product>/<date>/...`);
  products are always filtered by date, never by `StartAfter` listing.

### Behavior

- Only the latest generation (newest S3 `LastModified`) is downloaded for each
  date and variable. Static data has no dates and is downloaded once.
- Dates outside `START`/`END` are skipped, and listing stops once the end date
  is passed.
- A warning is printed when no files are found for a requested variable.
- Downloads run in parallel (8 workers).

### Output Layout

```text
<OUTPUT_FOLDER_RESULTS>/<project_id>/<season_id>/<tile_id>/<data_type>/<category>/
  <date>/generations/<generation_id>/<file>      # dated data
  generations/<generation_id>/<file>             # static data
```

The script prints each selected generation, skipped or downloaded file, and the
total number of files downloaded.