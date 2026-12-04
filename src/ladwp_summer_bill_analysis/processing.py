"""Climatological processing, spatial neighborhood aggregation, and compound heatwave analytics."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point
import xarray as xr

from ladwp_summer_bill_analysis.config import (
    DEFAULT_DAY_THRESHOLDS_F,
    DEFAULT_NIGHT_THRESHOLDS_F,
    DEFAULT_TARGET_YEAR,
    MODERN_BASELINE_YEARS,
    SUBREGION_ORDER,
    WMO_BASELINE_YEARS,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ClimateMetricsBundle:
    """Container for all processed tabular climate analysis outputs.

    Attributes:
        annual_city: Citywide annual Aug–Oct CDD65, temperature, ranking, return
            period, and anomaly series across the full historical record.
        gridcell_target: Target-year (default 2026) metrics, anomalies, and
            historical percentile ranks for each of the 120 municipal grid cells.
        neighborhood_ranking: Target-year metrics aggregated to official City of
            Los Angeles neighborhoods, ranked hottest to coolest.
        subregion_summary: Target-year metrics aggregated across the six primary
            geographic sub-regions of Los Angeles.
    """

    annual_city: pd.DataFrame
    gridcell_target: pd.DataFrame
    neighborhood_ranking: pd.DataFrame
    subregion_summary: pd.DataFrame


def assign_subregion(neighborhood_name: str, lat: float, lon: float) -> str:
    """Classify a Los Angeles neighborhood into one of six geographic sub-regions.

    Uses canonical neighborhood name keyword matching with latitude/longitude
    spatial fallbacks so every grid cell receives a deterministic sub-region.

    Args:
        neighborhood_name: Official City of Los Angeles neighborhood name.
        lat: Grid cell center latitude (degrees north).
        lon: Grid cell center longitude (degrees east).

    Returns:
        Sub-region label from ``SUBREGION_ORDER``.
    """
    n = neighborhood_name.lower()

    sfv_keywords = (
        "woodland hills", "canoga park", "chatsworth", "northridge", "porter ranch",
        "granada hills", "sylmar", "san fernando", "pacoima", "mission hills",
        "arleta", "panorama city", "sun valley", "sunland", "tujunga",
        "north hollywood", "valley glen", "valley village", "studio city",
        "sherman oaks", "encino", "tarzana", "reseda", "winnetka",
        "lake balboa", "van nuys", "toluca lake", "shadow hills",
    )
    if any(k in n for k in sfv_keywords) or lat >= 34.15:
        return "San Fernando Valley"

    west_keywords = (
        "pacific palisades", "brentwood", "bel-air", "westwood", "beverly crest",
        "beverly grove", "beverlywood", "century city", "west los angeles",
        "sawtelle", "rancho park", "cheviot hills", "palms", "mar vista",
        "venice", "playa del rey", "playa vista", "westchester",
    )
    if any(k in n for k in west_keywords) or lon <= -118.43:
        return "Westside / Coastal"

    harbor_keywords = (
        "san pedro", "wilmington", "harbor city", "harbor gateway", "terminal island",
    )
    if any(k in n for k in harbor_keywords) or lat <= 33.85:
        return "Harbor"

    south_keywords = (
        "south los angeles", "south park", "florence", "watts", "green meadows",
        "broadway-manchester", "vermont square", "vermont knolls", "vermont-slawson",
        "vermont vista", "hyde park", "chesterfield square", "harvard park",
        "exposition park", "adams-normandie", "university park", "leimert park",
        "baldwin hills", "crenshaw", "west adams", "jefferson park",
    )
    if any(k in n for k in south_keywords) or (lat <= 34.02 and lon >= -118.35):
        return "South Los Angeles"

    east_keywords = (
        "boyle heights", "el sereno", "lincoln heights", "highland park", "eagle rock",
        "glassell park", "cypress park", "mount washington", "montecito heights", "chinatown",
    )
    if any(k in n for k in east_keywords) or (lon >= -118.23 and lat >= 34.05):
        return "Eastside / Northeast LA"

    return "Central / Mid-City"


def map_grid_cells_to_neighborhoods(
    ds: xr.Dataset,
    gdf_neigh: gpd.GeoDataFrame,
) -> pd.DataFrame:
    """Spatially join all municipal incident PRISM grid cells to LA neighborhoods.

    Projects cell centroids and neighborhood polygons to NAD83 / California
    Zone 5 (EPSG:2229) for accurate intersection and nearest-neighbor fallback
    along coastal and municipal borders.

    Args:
        ds: Daily PRISM xarray Dataset containing ``lat``, ``lon``, and ``incident_mask``.
        gdf_neigh: GeoDataFrame of official LA neighborhood polygons with a ``name`` column.

    Returns:
        DataFrame with columns ``cell_id``, ``r``, ``c``, ``lat``, ``lon``,
        ``neighborhood``, and ``subregion``.
    """
    lats = ds.lat.values
    lons = ds.lon.values
    incident_mask = ds.incident_mask.values.astype(bool)
    gdf_proj = gdf_neigh.to_crs(epsg=2229)

    cells: list[dict[str, object]] = []
    for r in range(len(lats)):
        for c in range(len(lons)):
            if not incident_mask[r, c]:
                continue
            lat = float(lats[r])
            lon = float(lons[c])
            pt_gdf = gpd.GeoDataFrame(geometry=[Point(lon, lat)], crs="EPSG:4326").to_crs(epsg=2229)

            matched = gpd.sjoin(pt_gdf, gdf_proj[["name", "geometry"]], how="left", predicate="intersects")
            neigh_name = (
                str(matched.iloc[0]["name"])
                if not matched.empty and pd.notna(matched.iloc[0]["name"])
                else None
            )
            if neigh_name is None:
                dists = gdf_proj.geometry.distance(pt_gdf.geometry.iloc[0])
                neigh_name = str(gdf_proj.loc[dists.idxmin(), "name"])

            cells.append(
                {
                    "cell_id": f"c_{r:02d}_{c:02d}",
                    "r": r,
                    "c": c,
                    "lat": lat,
                    "lon": lon,
                    "neighborhood": neigh_name,
                    "subregion": assign_subregion(neigh_name, lat, lon),
                }
            )

    logger.info("Mapped %d incident grid cells across %d neighborhoods.", len(cells), len({x["neighborhood"] for x in cells}))
    return pd.DataFrame(cells)


def compute_climatological_metrics(
    ds: xr.Dataset,
    df_cells: pd.DataFrame,
    target_year: int = DEFAULT_TARGET_YEAR,
    wmo_baseline: tuple[int, int] = WMO_BASELINE_YEARS,
    modern_baseline: tuple[int, int] = MODERN_BASELINE_YEARS,
) -> ClimateMetricsBundle:
    """Compute annual time series, climatological normals, anomalies, and spatial rankings.

    Evaluates cumulative Cooling Degree Days (CDD65), mean/peak temperatures,
    extreme heat day counts (Tmax >= 90/95/100/105°F), tropical night counts
    (Tmin >= 70°F), Weibull empirical return periods, and standardized Z-scores
    relative to both the 1981–2010 WMO and 1991–2020 NOAA normals.

    Args:
        ds: Daily PRISM xarray Dataset covering the historical record.
        df_cells: Grid-cell-to-neighborhood mapping table from
            ``map_grid_cells_to_neighborhoods``.
        target_year: Focal season year for spatial anomaly and ranking tables.
            Defaults to 2026.
        wmo_baseline: Inclusive ``(start_year, end_year)`` for WMO normal.
        modern_baseline: Inclusive ``(start_year, end_year)`` for NOAA modern normal.

    Returns:
        ``ClimateMetricsBundle`` containing citywide, gridcell, neighborhood, and
        sub-region DataFrames.
    """
    times = pd.to_datetime(ds.time.values)
    years = np.unique(times.year)
    incident_mask = ds.incident_mask.values.astype(bool)

    cdd_arr = ds["cdd65"].values
    tmax_arr = ds["tmax_f"].values
    tmin_arr = ds["tmin_f"].values
    tmean_arr = ds["tmean_f"].values

    annual_cell_records: list[dict[str, object]] = []
    annual_city_records: list[dict[str, object]] = []

    logger.info("Computing seasonal metrics across %d years (%d–%d)...", len(years), int(years.min()), int(years.max()))
    for yr in years:
        mask_yr = times.year == yr
        cdd_yr = cdd_arr[mask_yr]
        tmax_yr = tmax_arr[mask_yr]
        tmin_yr = tmin_arr[mask_yr]
        tmean_yr = tmean_arr[mask_yr]

        cdd_sum = np.sum(cdd_yr, axis=0)
        tmax_mean = np.mean(tmax_yr, axis=0)
        tmin_mean = np.mean(tmin_yr, axis=0)
        tmean_mean = np.mean(tmean_yr, axis=0)
        tmax_peak = np.max(tmax_yr, axis=0)

        days_ge_90 = np.sum(tmax_yr >= 90.0, axis=0)
        days_ge_95 = np.sum(tmax_yr >= 95.0, axis=0)
        days_ge_100 = np.sum(tmax_yr >= 100.0, axis=0)
        days_ge_105 = np.sum(tmax_yr >= 105.0, axis=0)
        tropical_nights = np.sum(tmin_yr >= 70.0, axis=0)

        for _, cell in df_cells.iterrows():
            r, c = int(cell["r"]), int(cell["c"])
            annual_cell_records.append(
                {
                    "year": int(yr),
                    "cell_id": cell["cell_id"],
                    "neighborhood": cell["neighborhood"],
                    "subregion": cell["subregion"],
                    "lat": float(cell["lat"]),
                    "lon": float(cell["lon"]),
                    "cdd65": float(cdd_sum[r, c]),
                    "tmax_mean": float(tmax_mean[r, c]),
                    "tmin_mean": float(tmin_mean[r, c]),
                    "tmean_mean": float(tmean_mean[r, c]),
                    "tmax_peak": float(tmax_peak[r, c]),
                    "days_ge_90": int(days_ge_90[r, c]),
                    "days_ge_95": int(days_ge_95[r, c]),
                    "days_ge_100": int(days_ge_100[r, c]),
                    "days_ge_105": int(days_ge_105[r, c]),
                    "tropical_nights": int(tropical_nights[r, c]),
                }
            )

        annual_city_records.append(
            {
                "year": int(yr),
                "cdd65_mean": float(np.mean(cdd_sum[incident_mask])),
                "cdd65_min": float(np.min(cdd_sum[incident_mask])),
                "cdd65_max": float(np.max(cdd_sum[incident_mask])),
                "cdd65_std": float(np.std(cdd_sum[incident_mask])),
                "tmax_mean": float(np.mean(tmax_mean[incident_mask])),
                "tmin_mean": float(np.mean(tmin_mean[incident_mask])),
                "tmean_mean": float(np.mean(tmean_mean[incident_mask])),
                "tmax_peak": float(np.max(tmax_peak[incident_mask])),
                "days_ge_90_mean": float(np.mean(days_ge_90[incident_mask])),
                "days_ge_95_mean": float(np.mean(days_ge_95[incident_mask])),
                "days_ge_100_mean": float(np.mean(days_ge_100[incident_mask])),
                "days_ge_105_mean": float(np.mean(days_ge_105[incident_mask])),
                "tropical_nights_mean": float(np.mean(tropical_nights[incident_mask])),
            }
        )

    df_annual_cells = pd.DataFrame(annual_cell_records)
    df_annual_city = pd.DataFrame(annual_city_records)

    # Rankings and Weibull empirical recurrence intervals: T = (N + 1) / rank
    df_annual_city = df_annual_city.sort_values("cdd65_mean", ascending=False).reset_index(drop=True)
    n_years = len(df_annual_city)
    df_annual_city["rank"] = np.arange(1, n_years + 1)
    df_annual_city["return_period_yrs"] = (n_years + 1.0) / df_annual_city["rank"]
    df_annual_city["percentile"] = 100.0 * (1.0 - (df_annual_city["rank"] - 0.5) / n_years)
    df_annual_city = df_annual_city.sort_values("year").reset_index(drop=True)

    mask_wmo = (df_annual_city["year"] >= wmo_baseline[0]) & (df_annual_city["year"] <= wmo_baseline[1])
    wmo_mean = float(df_annual_city.loc[mask_wmo, "cdd65_mean"].mean())
    wmo_std = float(df_annual_city.loc[mask_wmo, "cdd65_mean"].std())

    mask_modern = (df_annual_city["year"] >= modern_baseline[0]) & (df_annual_city["year"] <= modern_baseline[1])
    modern_mean = float(df_annual_city.loc[mask_modern, "cdd65_mean"].mean())
    modern_std = float(df_annual_city.loc[mask_modern, "cdd65_mean"].std())

    df_annual_city["anomaly_wmo_degf"] = df_annual_city["cdd65_mean"] - wmo_mean
    df_annual_city["pct_wmo_departure"] = 100.0 * (df_annual_city["cdd65_mean"] - wmo_mean) / wmo_mean
    df_annual_city["zscore_wmo"] = (df_annual_city["cdd65_mean"] - wmo_mean) / wmo_std

    df_annual_city["anomaly_modern_degf"] = df_annual_city["cdd65_mean"] - modern_mean
    df_annual_city["pct_modern_departure"] = 100.0 * (df_annual_city["cdd65_mean"] - modern_mean) / modern_mean
    df_annual_city["zscore_modern"] = (df_annual_city["cdd65_mean"] - modern_mean) / modern_std

    # Grid-cell level climatology and target-year anomaly mapping
    cell_metrics: list[dict[str, object]] = []
    for cell_id, cell_group in df_annual_cells.groupby("cell_id"):
        cell_info = cell_group.iloc[0]
        c_wmo = cell_group[(cell_group["year"] >= wmo_baseline[0]) & (cell_group["year"] <= wmo_baseline[1])]
        c_mod = cell_group[(cell_group["year"] >= modern_baseline[0]) & (cell_group["year"] <= modern_baseline[1])]
        c_target = cell_group[cell_group["year"] == target_year].iloc[0]

        mod_norm = float(c_mod["cdd65"].mean())
        mod_std = float(c_mod["cdd65"].std())
        wmo_norm = float(c_wmo["cdd65"].mean())

        val_target = float(c_target["cdd65"])
        anom_mod = val_target - mod_norm
        pct_anom = 100.0 * anom_mod / (mod_norm if mod_norm > 0 else 1.0)
        zscore_mod = anom_mod / (mod_std if mod_std > 0 else 1.0)

        rank_target = int((cell_group["cdd65"] > val_target).sum() + 1)
        pct_rank_target = 100.0 * (1.0 - (rank_target - 0.5) / len(cell_group))

        cell_metrics.append(
            {
                "cell_id": cell_id,
                "neighborhood": cell_info["neighborhood"],
                "subregion": cell_info["subregion"],
                "lat": float(cell_info["lat"]),
                "lon": float(cell_info["lon"]),
                "cdd65_2026": val_target,
                "cdd65_normal_1991_2020": mod_norm,
                "cdd65_normal_1981_2010": wmo_norm,
                "cdd65_anomaly_degf": anom_mod,
                "cdd65_pct_departure": pct_anom,
                "cdd65_zscore": zscore_mod,
                "cdd65_rank_1950_2026": rank_target,
                "cdd65_percentile": pct_rank_target,
                "tmax_mean_2026": float(c_target["tmax_mean"]),
                "tmin_mean_2026": float(c_target["tmin_mean"]),
                "tmean_mean_2026": float(c_target["tmean_mean"]),
                "tmax_peak_2026": float(c_target["tmax_peak"]),
                "days_ge_90_2026": int(c_target["days_ge_90"]),
                "days_ge_95_2026": int(c_target["days_ge_95"]),
                "days_ge_100_2026": int(c_target["days_ge_100"]),
                "days_ge_105_2026": int(c_target["days_ge_105"]),
                "tropical_nights_2026": int(c_target["tropical_nights"]),
            }
        )

    df_cells_target = pd.DataFrame(cell_metrics)

    # Neighborhood-level aggregation
    neigh_metrics: list[dict[str, object]] = []
    for neigh, group in df_cells_target.groupby("neighborhood"):
        neigh_metrics.append(
            {
                "neighborhood": neigh,
                "subregion": group.iloc[0]["subregion"],
                "n_grid_cells": len(group),
                "cdd65_2026": float(group["cdd65_2026"].mean()),
                "cdd65_normal_1991_2020": float(group["cdd65_normal_1991_2020"].mean()),
                "cdd65_anomaly_degf": float(group["cdd65_anomaly_degf"].mean()),
                "cdd65_pct_departure": float(group["cdd65_pct_departure"].mean()),
                "cdd65_zscore": float(group["cdd65_zscore"].mean()),
                "cdd65_rank_1950_2026": int(group["cdd65_rank_1950_2026"].min()),
                "tmax_mean_2026": float(group["tmax_mean_2026"].mean()),
                "tmin_mean_2026": float(group["tmin_mean_2026"].mean()),
                "tmax_peak_2026": float(group["tmax_peak_2026"].max()),
                "days_ge_90_2026": float(group["days_ge_90_2026"].mean()),
                "days_ge_95_2026": float(group["days_ge_95_2026"].mean()),
                "days_ge_100_2026": float(group["days_ge_100_2026"].mean()),
                "days_ge_105_2026": float(group["days_ge_105_2026"].mean()),
                "tropical_nights_2026": float(group["tropical_nights_2026"].mean()),
            }
        )

    df_neighborhoods = (
        pd.DataFrame(neigh_metrics)
        .sort_values("cdd65_2026", ascending=False)
        .reset_index(drop=True)
    )
    df_neighborhoods["rank_citywide"] = np.arange(1, len(df_neighborhoods) + 1)

    # Sub-region summary
    subregion_metrics: list[dict[str, object]] = []
    for subreg, group in df_neighborhoods.groupby("subregion"):
        subregion_metrics.append(
            {
                "subregion": subreg,
                "n_neighborhoods": len(group),
                "cdd65_mean": float(group["cdd65_2026"].mean()),
                "cdd65_min": float(group["cdd65_2026"].min()),
                "cdd65_max": float(group["cdd65_2026"].max()),
                "cdd65_normal": float(group["cdd65_normal_1991_2020"].mean()),
                "cdd65_anomaly": float(group["cdd65_anomaly_degf"].mean()),
                "cdd65_pct_departure": float(group["cdd65_pct_departure"].mean()),
                "tmax_peak_max": float(group["tmax_peak_2026"].max()),
                "days_ge_90_mean": float(group["days_ge_90_2026"].mean()),
                "days_ge_100_mean": float(group["days_ge_100_2026"].mean()),
                "tropical_nights_mean": float(group["tropical_nights_2026"].mean()),
            }
        )
    df_subregions = (
        pd.DataFrame(subregion_metrics)
        .sort_values("cdd65_mean", ascending=False)
        .reset_index(drop=True)
    )

    rec_target = df_annual_city[df_annual_city["year"] == target_year].iloc[0]
    logger.info(
        "%d Observed CDD65: %.1f °F-days (Rank #%d/%d, +%0.1f%% vs 1991–2020 normal, Z=+%0.2fσ)",
        target_year,
        rec_target["cdd65_mean"],
        int(rec_target["rank"]),
        n_years,
        rec_target["pct_modern_departure"],
        rec_target["zscore_modern"],
    )

    return ClimateMetricsBundle(
        annual_city=df_annual_city,
        gridcell_target=df_cells_target,
        neighborhood_ranking=df_neighborhoods,
        subregion_summary=df_subregions,
    )


def compute_consecutive_compound_heatwaves(
    ds: xr.Dataset,
    df_cells_target: pd.DataFrame,
    target_year: int = DEFAULT_TARGET_YEAR,
    day_thresholds: tuple[int, ...] = DEFAULT_DAY_THRESHOLDS_F,
    night_thresholds: tuple[int, ...] = DEFAULT_NIGHT_THRESHOLDS_F,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute consecutive-day compound daytime/nighttime heatwave streaks for ``target_year``.

    For each ``(day_threshold, night_threshold)`` pair, evaluates both the longest
    unbroken streak and the total count of days satisfying
    ``Tmax >= day_threshold`` AND ``Tmin >= night_threshold`` at every incident
    grid cell, then summarizes streaks across the six LA geographic sub-regions.

    Args:
        ds: Daily PRISM xarray Dataset.
        df_cells_target: Target-year grid-cell metrics DataFrame.
        target_year: Calendar year to analyze. Defaults to 2026.
        day_thresholds: Daytime maximum temperature thresholds in °F.
        night_thresholds: Nighttime minimum temperature thresholds in °F.

    Returns:
        Tuple of ``(df_compound_cells, df_compound_subregions)``.
    """
    times = pd.to_datetime(ds.time.values)
    mask_target = (times >= f"{target_year}-08-01") & (times <= f"{target_year}-10-31")
    ds_target = ds.sel(time=mask_target)

    tmax_f = ds_target["tmax_f"].values
    tmin_f = ds_target["tmin_f"].values
    lats = ds_target["lat"].values
    lons = ds_target["lon"].values

    df_compound_cells = df_cells_target.copy()
    cell_streaks: dict[tuple[int, int], np.ndarray] = {}
    cell_totals: dict[tuple[int, int], np.ndarray] = {}

    for t_d in day_thresholds:
        for t_n in night_thresholds:
            runs: list[int] = []
            totals: list[int] = []
            for _, row in df_cells_target.iterrows():
                y_idx = int(np.abs(lats - float(row["lat"])).argmin())
                x_idx = int(np.abs(lons - float(row["lon"])).argmin())
                mask = (tmax_f[:, y_idx, x_idx] >= t_d) & (tmin_f[:, y_idx, x_idx] >= t_n)

                max_run = 0
                cur_run = 0
                for is_exceedance in mask:
                    if is_exceedance:
                        cur_run += 1
                        if cur_run > max_run:
                            max_run = cur_run
                    else:
                        cur_run = 0
                runs.append(max_run)
                totals.append(int(np.sum(mask)))

            cell_streaks[(t_d, t_n)] = np.array(runs)
            cell_totals[(t_d, t_n)] = np.array(totals)
            df_compound_cells[f"max_consecutive_d{t_d}_n{t_n}"] = runs
            df_compound_cells[f"total_days_d{t_d}_n{t_n}"] = totals

    subreg_rows: list[dict[str, object]] = []
    for sr in SUBREGION_ORDER:
        sr_mask = (df_compound_cells["subregion"] == sr).values
        n_cells = int(np.sum(sr_mask))
        if n_cells == 0:
            continue
        subreg_rows.append(
            {
                "subregion": sr,
                "grid_cells": n_cells,
                "max_streak_90_70": int(np.max(cell_streaks[(90, 70)][sr_mask])),
                "mean_streak_90_70": float(np.mean(cell_streaks[(90, 70)][sr_mask])),
                "max_streak_95_70": int(np.max(cell_streaks[(95, 70)][sr_mask])),
                "mean_streak_95_70": float(np.mean(cell_streaks[(95, 70)][sr_mask])),
                "max_streak_100_70": int(np.max(cell_streaks[(100, 70)][sr_mask])),
                "mean_streak_100_70": float(np.mean(cell_streaks[(100, 70)][sr_mask])),
                "max_streak_90_68": int(np.max(cell_streaks[(90, 68)][sr_mask])),
                "max_streak_90_72": int(np.max(cell_streaks[(90, 72)][sr_mask])),
                "max_streak_90_75": int(np.max(cell_streaks[(90, 75)][sr_mask])),
                "mean_total_days_90_70": float(np.mean(cell_totals[(90, 70)][sr_mask])),
                "mean_total_days_100_70": float(np.mean(cell_totals[(100, 70)][sr_mask])),
            }
        )

    return df_compound_cells, pd.DataFrame(subreg_rows)


def export_climate_tables(
    bundle: ClimateMetricsBundle,
    df_compound_cells: pd.DataFrame,
    df_compound_subregions: pd.DataFrame,
    data_dir: Path,
) -> dict[str, Path]:
    """Write all six processed climate analysis CSV tables to ``data_dir``.

    Args:
        bundle: ``ClimateMetricsBundle`` returned by ``compute_climatological_metrics``.
        df_compound_cells: Grid-cell compound heatwave streak table.
        df_compound_subregions: Sub-regional compound heatwave summary table.
        data_dir: Output directory for CSV files.

    Returns:
        Mapping of logical table names to written CSV ``Path`` objects.
    """
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    outputs: dict[str, tuple[Path, pd.DataFrame]] = {
        "citywide_annual": (data_dir / "citywide_annual_aug_oct_cdd_1950_2026.csv", bundle.annual_city),
        "gridcell_metrics": (data_dir / "gridcell_aug_oct_2026_metrics.csv", bundle.gridcell_target),
        "neighborhood_ranking": (data_dir / "neighborhood_aug_oct_2026_heat_ranking.csv", bundle.neighborhood_ranking),
        "subregion_summary": (data_dir / "subregion_aug_oct_2026_summary.csv", bundle.subregion_summary),
        "compound_heat_cells": (data_dir / "consecutive_compound_heat_metrics.csv", df_compound_cells),
        "compound_heat_subregions": (data_dir / "subregion_consecutive_compound_summary.csv", df_compound_subregions),
    }

    written: dict[str, Path] = {}
    for key, (path, df) in outputs.items():
        df.to_csv(path, index=False)
        written[key] = path
        logger.info("Exported %s (%d rows) -> %s", key, len(df), path)

    return written
