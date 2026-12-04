# LADWP Summer 2026 Climate & Customer Bill Analysis

A standalone, self-contained data acquisition, climatological processing, residential electricity bill decomposition, and visualization pipeline analyzing the August–October 2026 Los Angeles extreme heat event and its impacts on LADWP Schedule R-1A customer bills.

This repository operates completely independently of any local PostgreSQL database or external project directories. All daily 4 km PRISM meteorological observations (1950–2026) are retrieved directly from the public NOAA Regional Climate Centers Applied Climate Information System (ACIS) API and cached locally as NetCDF.

---

## Repository Structure

```text
ladwp_summer_bill_analysis_blog/
├── README.md                          # Project overview, installation, and CLI guide
├── pyproject.toml                     # Package metadata and `ladwp-bill-analysis` CLI entry point
├── requirements.txt                   # Pinned minimum runtime dependencies
├── data/
│   └── README.md                      # Data sources, boundary provenance & CSV data dictionary
├── src/
│   └── ladwp_summer_bill_analysis/
│       ├── README.md                  # Module architecture and Python API reference
│       ├── config.py                  # Constants, API URLs, and PipelinePaths resolver
│       ├── acquisition.py             # NOAA ACIS PRISM daily downloader & boundary loader
│       ├── processing.py              # 77-year CDD65 analytics & compound heatwave streaks
│       ├── billing.py                 # LADWP Schedule R-1A tariffs & 3-factor bill decomposition
│       ├── cli.py                     # Composable command-line interface
│       └── plotting/
│           ├── theme.py               # Light & dark publication palettes
│           ├── conceptual.py          # Conceptual degree-day & tariff SVG/PNG diagrams (Figs 1–3)
│           ├── climate_plots.py       # Timeline, trajectory, spatial & heatwave plots (Figs 4–7)
│           └── billing_plots.py       # Household billing decomposition chart (Fig 8)
└── output/                            # Generated artifacts (gitignored)
    ├── boundaries/                    # Fetched LA city & neighborhood GeoJSONs
    ├── cache/                         # Cached PRISM daily NetCDF
    ├── data/                          # Processed climate & billing CSV tables
    └── figures/                       # Publication PNG & SVG figures
```

---

## Installation

Python 3.10+ is required (tested with Python 3.12). Create a virtual environment and install the package in editable mode:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Or with `uv`:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e .
```

After installation, the composable CLI is available as `.venv/bin/ladwp-bill-analysis` (or `python -m ladwp_summer_bill_analysis`).

---

## Command-Line Interface (CLI)

Every stage of the workflow can be run independently or composed end-to-end. Use `--help` on the root command or any subcommand for full option details:

```bash
ladwp-bill-analysis --help
ladwp-bill-analysis plot --help
```

### 1. Run the Full End-to-End Pipeline

```bash
# Light theme (default, publication/blog layout)
ladwp-bill-analysis run-all

# Dark theme
ladwp-bill-analysis run-all --theme dark
```

### 2. Run Individual Composable Stages

```bash
# Step 1: Acquire and cache 1950–2026 Aug–Oct daily 4 km PRISM NetCDF from NOAA ACIS
ladwp-bill-analysis fetch-data

# Step 2: Compute 77-year climatological rankings, spatial anomalies, and compound heatwaves
ladwp-bill-analysis process-climate

# Step 3: Compute LADWP Schedule R-1A tariff schedule and 3-factor bill decompositions
ladwp-bill-analysis process-billing

# Step 4: Render all figures or a selected subset
ladwp-bill-analysis plot --figures all --theme light
ladwp-bill-analysis plot --figures timeline spatial billing --theme dark --dpi 300
```

### Subcommand Reference

| Subcommand | Purpose | Key Options |
| :--- | :--- | :--- |
| `fetch-data` | Fetches City of LA & neighborhood boundaries (Census TIGERweb & LA GeoHub) and daily 4 km PRISM `maxt`/`mint` (Aug–Oct) from NOAA ACIS into `output/`. | `--start-year`, `--end-year`, `--base-temp-f`, `--force` |
| `process-climate` | Maps 120 municipal grid cells to LA neighborhoods/sub-regions, computes CDD65 rankings, WMO/NOAA anomalies, return periods, and consecutive compound heatwave streaks. | `--start-year`, `--end-year`, `--target-year`, `--base-temp-f` |
| `process-billing` | Generates Schedule R-1A tariff comparison table and three-factor Summer 2025 vs. 2026 residential bill decomposition CSVs. | `--output-dir` |
| `plot` | Renders selected visualizations (`all`, `conceptual`, `timeline`, `trajectory`, `spatial`, `heatwaves`, `neighborhoods`, `billing`). | `--figures`, `--theme {light,dark}`, `--dpi`, `--no-png` |
| `run-all` | Executes `fetch-data` → `process-climate` → `process-billing` → `plot` sequentially. | All options above |

---

## Generated Outputs

### Tabular Data (`output/data/`)

| File | Description |
| :--- | :--- |
| `citywide_annual_aug_oct_cdd_1950_2026.csv` | 77-year annual citywide CDD65, temperature means/peaks, Weibull return periods, and WMO/NOAA anomalies. |
| `gridcell_aug_oct_2026_metrics.csv` | 2026 seasonal metrics, 1991–2020 departures, Z-scores, and 77-year percentile ranks across all 120 municipal grid cells. |
| `neighborhood_aug_oct_2026_heat_ranking.csv` | Neighborhood-aggregated 2026 heat burden ranked hottest to coolest. |
| `subregion_aug_oct_2026_summary.csv` | Summary statistics across the six primary Los Angeles geographic sub-regions. |
| `consecutive_compound_heat_metrics.csv` | Longest consecutive-day streaks and total exceedance days across 25 daytime/nighttime threshold pairs per grid cell. |
| `subregion_consecutive_compound_summary.csv` | Sub-regional maximum and mean compound heatwave streaks. |
| `ladwp_schedule_r1a_rates.csv` | LADWP Residential Schedule R-1A volumetric tariff comparison (Summer & Autumn, 2025 vs. 2026). |
| `billing_decomposition_2025_vs_2026.csv` | Three-factor monthly bill decomposition across three residential housing archetypes. |

### Visualizations (`output/figures/`)

| File | CLI `--figures` Key | Description |
| :--- | :--- | :--- |
| `fig1_seasonal_temperature_trajectory.{svg,png}` | `conceptual` | Seasonal temperature trajectory and CDD/HDD area integrals. |
| `fig2_daily_degree_day_calculation.{svg,png}` | `conceptual` | 24-hour diurnal cycle, midpoint formulation, and worked examples. |
| `fig3_building_equilibrium_and_rates.{svg,png}` | `conceptual` | 65°F building balance point, HVAC physics, and LADWP Schedule R-1A tiers. |
| `fig4_historical_cdd_timeline_and_rankings_1950_2026.png` | `timeline` | 77-year citywide Aug–Oct CDD65 bar chart with 10-year rolling mean and historical normals. |
| `fig5_cumulative_cdd_trajectory_2026.png` | `trajectory` | Intra-seasonal cumulative CDD65 accumulation (Aug 1–Oct 31) vs. benchmark heat seasons. |
| `fig6_spatial_cdd_and_anomaly_maps.png` | `spatial` | Two-panel spatial map of relative CDD65 % departure and 77-year percentile rank. |
| `fig7_consecutive_compound_heatwaves_2026.png` | `heatwaves` | Four-panel map + exemplar time series of daytime (≥90°F) and tropical night (≥70°F) streaks. |
| `fig8_household_billing_decomposition.png` | `billing` | Two-panel Summer 2025 vs. 2026 bill jump and three-factor dollar decomposition. |
| `fig_neighborhood_extremes_2026.png` | `neighborhoods` | Supplemental four-panel diagnostic of top-20 neighborhoods, sub-region boxplots, ≥100°F days, and tropical nights. |

> **Note on SVG Rasterization**: Conceptual diagrams (Figures 1–3) are always written as vector `.svg` files. High-resolution `.png` rasterization automatically uses `rsvg-convert` if installed, or macOS QuickLook (`qlmanage`) + Pillow on macOS. Pass `--no-png` to emit SVG files only.

---

## Methodology & Data Provenance

- **Meteorological Observations**: Oregon State University PRISM Climate Group 4 km (2.5-arcmin) daily gridded maximum (`maxt`) and minimum (`mint`) air temperatures accessed via the NOAA RCC-ACIS GridData API (`grid=1`).
- **Degree-Day Formulation**: Daily mean temperature $T_{\text{mean}} = (T_{\max} + T_{\min}) / 2$, with $CDD_{65} = \max(0, T_{\text{mean}} - 65^\circ\text{F})$.
- **Climatological Baselines**: 1981–2010 WMO normal and 1991–2020 NOAA/NWS official modern normal; empirical recurrence intervals follow the Weibull plotting position $T = (N + 1) / \text{rank}$.
- **Billing Decomposition**: Evaluates LADWP Schedule R-1A Summer 2025 vs. Summer 2026 pro-rated single-month bills via $\Delta\text{Bill} = \Delta\text{Bill}_{\text{rate}} + \Delta\text{Bill}_{\text{volume}} + \Delta\text{Bill}_{\text{tier\_interaction}}$.
