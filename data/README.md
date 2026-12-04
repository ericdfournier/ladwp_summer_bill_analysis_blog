# Data & Geospatial Boundaries Documentation

All geospatial boundary files, meteorological NetCDF caches, and processed CSV tables are acquired and generated reproducibly under `output/` via the CLI—no data files are committed to this repository.

---

## Automated Geospatial Boundaries (`output/boundaries/`)

| File | CRS | Provenance | Usage |
| :--- | :--- | :--- | :--- |
| `la_city_boundary.geojson` | EPSG:4326 | US Census Bureau TIGERweb Places API (`NAME='Los Angeles' AND STATE='06'`). Automatically fetched by `fetch-data`. | Defines the bounding box for NOAA ACIS PRISM queries and constructs the 120-cell municipal incident mask. |
| `la_neighborhoods.geojson` | EPSG:4326 | LA City GeoHub ArcGIS REST API (`LA_Times_City_Neighborhood_Boundaries`, filtered to `city == 'los-angeles'`). Automatically fetched by `fetch-data`. | Used for EPSG:2229 spatial joins mapping each PRISM grid cell centroid to its neighborhood and geographic sub-region, and for map overlays. |

---

## Generated Data Dictionary (`output/data/`)

### 1. `citywide_annual_aug_oct_cdd_1950_2026.csv`
One row per calendar year (1950–2026) summarizing area-weighted citywide August–October conditions across the 120 municipal grid cells:
- `year`: Calendar year.
- `cdd65_mean`, `cdd65_min`, `cdd65_max`, `cdd65_std`: Spatial mean, min, max, and standard deviation of seasonal cumulative CDD65 (°F-days).
- `tmax_mean`, `tmin_mean`, `tmean_mean`, `tmax_peak`: Seasonal mean daily max/min/mean and absolute peak Tmax (°F).
- `days_ge_90_mean`, `days_ge_95_mean`, `days_ge_100_mean`, `days_ge_105_mean`, `tropical_nights_mean`: Citywide average exceedance day/night counts.
- `rank`, `return_period_yrs`, `percentile`: Historical rank (`1` = hottest), Weibull recurrence interval $(N+1)/\text{rank}$, and empirical percentile.
- `anomaly_wmo_degf`, `pct_wmo_departure`, `zscore_wmo`: Departures relative to the 1981–2010 WMO normal.
- `anomaly_modern_degf`, `pct_modern_departure`, `zscore_modern`: Departures relative to the 1991–2020 NOAA modern normal.

### 2. `gridcell_aug_oct_2026_metrics.csv`
One row per incident 4 km PRISM grid cell (`cell_id` = `c_{r:02d}_{c:02d}`) containing its coordinates, assigned `neighborhood` and `subregion`, 2026 CDD65, 1991–2020 and 1981–2010 normals, anomalies, Z-scores, historical rank/percentile, temperature means/peaks, and threshold exceedance counts.

### 3. `neighborhood_aug_oct_2026_heat_ranking.csv`
Grid-cell metrics aggregated by `neighborhood` and sorted descending by `cdd65_2026` with `rank_citywide`.

### 4. `subregion_aug_oct_2026_summary.csv`
Neighborhood metrics aggregated across the six Los Angeles geographic sub-regions (`San Fernando Valley`, `Eastside / Northeast LA`, `Central / Mid-City`, `South Los Angeles`, `Westside / Coastal`, `Harbor`).

### 5. `consecutive_compound_heat_metrics.csv` & `subregion_consecutive_compound_summary.csv`
Extends `gridcell_aug_oct_2026_metrics.csv` with `max_consecutive_d{Td}_n{Tn}` (longest unbroken streak of days where `Tmax >= Td` and `Tmin >= Tn`) and `total_days_d{Td}_n{Tn}` for all 25 combinations of `Td ∈ {85, 90, 95, 100, 105}°F` and `Tn ∈ {65, 68, 70, 72, 75}°F`, plus sub-regional summary aggregations.

### 6. `ladwp_schedule_r1a_rates.csv` & `billing_decomposition_2025_vs_2026.csv`
LADWP Schedule R-1A Summer/Autumn volumetric tier rates (2025 vs. 2026) and three-factor monthly residential bill decomposition (`rate_amt`, `vol_amt`, `inter_amt` and percentage shares) across three customer housing archetypes.
