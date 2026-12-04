# Package Architecture & Python API Reference

`ladwp_summer_bill_analysis` is organized as a modular, type-annotated Python package with clear separation between configuration, data acquisition, scientific processing, billing analytics, visualization, and CLI orchestration.

---

## Module Overview

| Module | Responsibility |
| :--- | :--- |
| `config.py` | Centralized constants (`ACIS_GRID_DATA_URL`, baseline year ranges, map label anchors) and the `PipelinePaths` path resolver. |
| `acquisition.py` | Automated Census TIGERweb & LA City GeoHub boundary downloaders, municipal grid-cell incident masking, and chunked NOAA ACIS 4 km PRISM daily NetCDF caching. |
| `processing.py` | EPSG:2229 spatial grid-cell-to-neighborhood joins, six-zone LA sub-region classification, 77-year CDD65 ranking/anomaly computation, and 25-pair compound heatwave streak detection. |
| `billing.py` | LADWP Schedule R-1A tariff schedule construction and three-factor Summer 2025 vs. 2026 residential bill decomposition with accounting-identity validation. |
| `plotting/theme.py` | Shared light and dark `ThemePalette` tokens and `apply_matplotlib_theme()`. |
| `plotting/conceptual.py` | Vector SVG generators and optional retina PNG rasterizers for Figures 1–3. |
| `plotting/climate_plots.py` | Publication Matplotlib/GeoPandas visualizations for Figures 4–7 and the supplemental neighborhood extremes diagnostic. |
| `plotting/billing_plots.py` | Two-panel Summer 2025 vs. 2026 residential bill decomposition visualization (Figure 8). |
| `cli.py` | `argparse` subcommand interface (`fetch-data`, `process-climate`, `process-billing`, `plot`, `run-all`). |

---

## Programmatic Usage Example

```python
from pathlib import Path
from ladwp_summer_bill_analysis import (
    PipelinePaths,
    compute_billing_decomposition,
    compute_climatological_metrics,
    compute_consecutive_compound_heatwaves,
    export_billing_tables,
    export_climate_tables,
    fetch_prism_aug_oct_daily,
    load_or_fetch_city_boundary,
    load_or_fetch_neighborhood_boundaries,
    map_grid_cells_to_neighborhoods,
    build_tariff_schedule_table,
)
from ladwp_summer_bill_analysis.plotting import (
    plot_billing_decomposition,
    plot_historical_cdd_timeline,
)

paths = PipelinePaths.from_root()
paths.ensure_output_dirs()

gdf_city = load_or_fetch_city_boundary(paths.city_boundary_geojson)
gdf_neigh = load_or_fetch_neighborhood_boundaries(paths.neighborhoods_geojson)
ds = fetch_prism_aug_oct_daily(gdf_city, paths.prism_cache_netcdf())

df_cells = map_grid_cells_to_neighborhoods(ds, gdf_neigh)
bundle = compute_climatological_metrics(ds, df_cells)
df_compound_cells, df_compound_subreg = compute_consecutive_compound_heatwaves(ds, bundle.gridcell_target)
export_climate_tables(bundle, df_compound_cells, df_compound_subreg, paths.data_dir)

df_rates = build_tariff_schedule_table()
df_billing = compute_billing_decomposition()
export_billing_tables(df_rates, df_billing, paths.data_dir)

plot_historical_cdd_timeline(bundle.annual_city, paths.figures_dir / "fig4_historical_cdd_timeline_and_rankings_1950_2026.png")
plot_billing_decomposition(df_billing, paths.figures_dir / "fig8_household_billing_decomposition.png")
```
