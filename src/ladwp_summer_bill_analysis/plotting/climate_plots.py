"""Publication-grade climate visualizations for the August–October 2026 Los Angeles heat analysis.

Includes:
  - ``plot_historical_cdd_timeline``         (Figure 4)
  - ``plot_cumulative_cdd_trajectory``       (Figure 5)
  - ``plot_spatial_cdd_maps``                (Figure 6)
  - ``plot_consecutive_compound_heatwaves``  (Figure 7)
  - ``plot_neighborhood_extremes``           (Supplemental multi-panel diagnostic)
"""

from __future__ import annotations

import logging
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.dates as mdates
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from shapely.geometry import box
import xarray as xr

from ladwp_summer_bill_analysis.config import (
    DEFAULT_TARGET_YEAR,
    HEATWAVE_MAP_ANCHORS,
    SPATIAL_MAP_ANCHORS,
    SUBREGION_ORDER,
)
from ladwp_summer_bill_analysis.plotting.theme import ThemeName, apply_matplotlib_theme

logger = logging.getLogger(__name__)


def _build_cell_geodataframe(df_cells: pd.DataFrame, dlat: float = 0.04167, dlon: float = 0.04167) -> gpd.GeoDataFrame:
    """Convert a grid-cell metrics DataFrame into a GeoDataFrame of 4 km cell boxes."""
    polys = [
        box(float(row["lon"]) - dlon / 2.0, float(row["lat"]) - dlat / 2.0, float(row["lon"]) + dlon / 2.0, float(row["lat"]) + dlat / 2.0)
        for _, row in df_cells.iterrows()
    ]
    return gpd.GeoDataFrame(df_cells.copy(), geometry=polys, crs="EPSG:4326")


def plot_historical_cdd_timeline(
    df_annual: pd.DataFrame,
    output_path: Path,
    theme: ThemeName = "light",
    target_year: int = DEFAULT_TARGET_YEAR,
    dpi: int = 300,
) -> Path:
    """Render Figure 4: 77-Year Historical August–October Cooling Degree Day Timeline.

    Args:
        df_annual: Citywide annual CDD65 DataFrame (1950–2026).
        output_path: Destination PNG file path.
        theme: Color theme (``"light"`` or ``"dark"``).
        target_year: Highlighted focal year. Defaults to 2026.
        dpi: Output resolution in DPI.

    Returns:
        Path to the saved PNG figure.
    """
    palette = apply_matplotlib_theme(theme=theme, dpi=dpi)
    is_light = theme == "light"
    df = df_annual.copy()

    fig, ax1 = plt.subplots(figsize=(15, 7.5), dpi=dpi, facecolor=palette.bg_color)
    ax1.set_facecolor(palette.panel_bg)
    ax1.grid(True, linestyle=":", alpha=0.6, color=palette.grid_color)
    for spine in ax1.spines.values():
        spine.set_color(palette.grid_color)

    years = df["year"].values
    cdd = df["cdd65_mean"].values

    norm = mcolors.Normalize(vmin=400, vmax=900)
    cmap = matplotlib.colormaps["YlOrRd"]
    bar_colors = [cmap(norm(v)) for v in cdd]

    bars = ax1.bar(years, cdd, color=bar_colors, edgecolor=palette.grid_color, linewidth=0.8, width=0.82, zorder=3)
    target_matches = np.where(years == target_year)[0]
    if len(target_matches) > 0:
        idx_target = int(target_matches[0])
        bars[idx_target].set_edgecolor(palette.accent_cyan)
        bars[idx_target].set_linewidth(2.6)

    wmo_mean = float(df.loc[(df["year"] >= 1981) & (df["year"] <= 2010), "cdd65_mean"].mean())
    mod_mean = float(df.loc[(df["year"] >= 1991) & (df["year"] <= 2020), "cdd65_mean"].mean())

    ax1.axhline(
        mod_mean, color=palette.accent_cyan, linestyle="--", linewidth=1.8, zorder=4,
        label=f"1991–2020 Modern Normal ({mod_mean:.1f} °F-days)",
    )
    ax1.axhline(
        wmo_mean, color=palette.accent_green, linestyle=":", linewidth=1.6, zorder=4,
        label=f"1981–2010 Historical Baseline ({wmo_mean:.1f} °F-days)",
    )

    df["roll_10"] = df["cdd65_mean"].rolling(10, min_periods=5, center=True).mean()
    ax1.plot(
        df["year"], df["roll_10"], color=palette.rolling_color, linewidth=2.2, zorder=5,
        label="10-Year Centered Rolling Mean",
    )

    top_years = [target_year, 2020, 2015, 2003, 1997, 1984, 1967, 1958]
    for yr in top_years:
        row = df[df["year"] == yr]
        if row.empty:
            continue
        r0 = row.iloc[0]
        y_val = float(r0["cdd65_mean"])
        rk = int(r0["rank"])
        txt_col = palette.accent_cyan if yr == target_year else (palette.text_color if is_light else "#ffffff")
        edge_col = palette.accent_cyan if yr == target_year else palette.accent_orange

        ax1.annotate(
            f"{yr}\n#{rk} ({y_val:.0f})",
            xy=(yr, y_val),
            xytext=(0, 12 if yr != 2015 else 22),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=txt_col,
            path_effects=[pe.withStroke(linewidth=2.5, foreground=palette.label_stroke)],
            bbox=dict(boxstyle="round,pad=0.25", facecolor=palette.box_bg, edgecolor=edge_col, alpha=0.95, lw=1.2),
            arrowprops=dict(arrowstyle="->", color=edge_col, lw=1.2),
            zorder=6,
        )

    ax1.set_xlim(int(years.min()) - 2, int(years.max()) + 2)
    ax1.set_ylim(300, 1030)
    ax1.set_xlabel("Year", fontsize=11, color=palette.text_color, labelpad=8)
    ax1.set_ylabel("Citywide Mean Cooling Degree Days (CDD65, Base 65°F)", fontsize=11, color=palette.text_color, labelpad=8)
    ax1.set_title(
        f"Historical Trajectory of August–October Cooling Degree Days: City of Los Angeles ({int(years.min())}–{int(years.max())})\n"
        "Observed Climatology from Daily Gridded PRISM Across 120 Municipal Grid Cells",
        fontsize=13,
        fontweight="bold",
        pad=12,
        color=palette.text_color,
    )
    ax1.legend(
        loc="upper left", framealpha=0.95, facecolor=palette.panel_bg, edgecolor=palette.grid_color,
        fontsize=9.5, labelcolor=palette.text_color,
    )
    ax1.tick_params(colors=palette.text_color, labelsize=9.5)

    plt.subplots_adjust(top=0.91, bottom=0.10, left=0.07, right=0.96)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=dpi, facecolor=palette.bg_color, edgecolor=palette.bg_color)
    plt.close(fig)
    logger.info("Saved %s Figure 4 -> %s", theme, output_path)
    return output_path


def plot_cumulative_cdd_trajectory(
    ds: xr.Dataset,
    output_path: Path,
    theme: ThemeName = "light",
    target_year: int = DEFAULT_TARGET_YEAR,
    dpi: int = 300,
) -> Path:
    """Render Figure 5: Cumulative Intra-Seasonal CDD65 Trajectory (Aug 1 – Oct 31).

    Compares ``target_year`` against notable historical heat seasons and the
    1991–2020 climatological median and 10th–90th percentile envelope.

    Args:
        ds: Daily PRISM xarray Dataset.
        output_path: Destination PNG file path.
        theme: Color theme (``"light"`` or ``"dark"``).
        target_year: Focal year to highlight. Defaults to 2026.
        dpi: Output resolution in DPI.

    Returns:
        Path to the saved PNG figure.
    """
    palette = apply_matplotlib_theme(theme=theme, dpi=dpi)
    is_light = theme == "light"

    times = pd.to_datetime(ds.time.values)
    incident_mask = ds.incident_mask.values.astype(bool)
    cdd_arr = ds["cdd65"].values

    records = [
        {
            "date": dt,
            "year": dt.year,
            "day_of_season": (dt - pd.Timestamp(f"{dt.year}-08-01")).days + 1,
            "cdd65": float(np.mean(cdd_arr[idx, incident_mask])),
        }
        for idx, dt in enumerate(times)
    ]
    df_daily = pd.DataFrame(records)
    cal_dates = pd.date_range(f"{target_year}-08-01", f"{target_year}-10-31", freq="D")

    median_color = "#1e293b" if is_light else "#ffffff"
    envelope_color = "#94a3b8" if is_light else "#9ca3af"

    fig, ax = plt.subplots(figsize=(14, 5.2), dpi=dpi, facecolor=palette.bg_color)
    ax.set_facecolor(palette.panel_bg)
    ax.grid(True, linestyle=":", alpha=0.55, color=palette.grid_color)
    for spine in ax.spines.values():
        spine.set_color(palette.grid_color)

    # Compute dynamic historical rank for target_year
    annual_totals = df_daily.groupby("year")["cdd65"].sum().sort_values(ascending=False)
    target_rank = int(annual_totals.index.get_loc(target_year)) + 1 if target_year in annual_totals.index else 1
    target_rank_label = "Record All-Time" if target_rank == 1 else f"Rank #{target_rank} All-Time"

    comparison_years = [target_year, 2020, 2015, 2017, 1997, 1984]
    if is_light:
        year_styles = {
            target_year: {"color": "#0284c7", "lw": 3.2, "label": f"{target_year} ({target_rank_label})", "z": 6},
            2020: {"color": "#dc2626", "lw": 2.0, "label": "2020 (Heat Season)", "z": 5},
            2015: {"color": "#ea580c", "lw": 1.8, "label": "2015 (El Niño Heat)", "z": 4},
            2017: {"color": "#9333ea", "lw": 1.6, "label": "2017 Heat Season", "z": 4},
            1997: {"color": "#059669", "lw": 1.5, "label": "1997 Heat Season", "z": 3},
            1984: {"color": "#0891b2", "lw": 1.4, "label": "1984 Heat Season", "z": 3},
        }
    else:
        year_styles = {
            target_year: {"color": "#00f0ff", "lw": 3.0, "label": f"{target_year} ({target_rank_label})", "z": 6},
            2020: {"color": "#ef4444", "lw": 2.0, "label": "2020 (Heat Season)", "z": 5},
            2015: {"color": "#f59e0b", "lw": 1.8, "label": "2015 (El Niño Heat)", "z": 4},
            2017: {"color": "#facc15", "lw": 1.6, "label": "2017 Heat Season", "z": 4},
            1997: {"color": "#a855f7", "lw": 1.4, "label": "1997 Heat Season", "z": 3},
            1984: {"color": "#10b981", "lw": 1.4, "label": "1984 Heat Season", "z": 3},
        }

    clim_cum_cdd = [
        np.cumsum(df_daily[df_daily["year"] == yr].sort_values("day_of_season")["cdd65"].values)
        for yr in range(1991, 2021)
    ]
    arr_clim_cum = np.array(clim_cum_cdd)
    med_cum = np.median(arr_clim_cum, axis=0)
    q10_cum = np.percentile(arr_clim_cum, 10, axis=0)
    q90_cum = np.percentile(arr_clim_cum, 90, axis=0)

    ax.fill_between(
        cal_dates, q10_cum, q90_cum, color=envelope_color, alpha=0.18 if is_light else 0.15,
        label="1991–2020 Climatological Envelope (10th–90th Percentile)",
    )
    ax.plot(
        cal_dates, med_cum, color=median_color, linestyle="--", linewidth=1.6,
        label="1991–2020 Climatological Median",
    )

    for yr in comparison_years:
        df_y = df_daily[df_daily["year"] == yr].sort_values("day_of_season")
        if df_y.empty:
            continue
        cum = np.cumsum(df_y["cdd65"].values)
        style = year_styles[yr]
        ax.plot(cal_dates[: len(cum)], cum, color=style["color"], linewidth=style["lw"], zorder=style["z"], label=style["label"])

    cum_target_final = float(np.cumsum(df_daily[df_daily["year"] == target_year].sort_values("day_of_season")["cdd65"].values)[-1])
    ax.annotate(
        f"{target_year}: {cum_target_final:.0f} CDD\n({target_rank_label})",
        xy=(cal_dates[-1], cum_target_final),
        xytext=(-85, 12),
        textcoords="offset points",
        fontsize=8.5,
        fontweight="bold",
        color=palette.text_color if is_light else "#ffffff",
        path_effects=[pe.withStroke(linewidth=2.5, foreground=palette.label_stroke)],
        bbox=dict(boxstyle="round,pad=0.25", facecolor=palette.box_bg, edgecolor=palette.accent_cyan, alpha=0.95, lw=1.2),
        arrowprops=dict(arrowstyle="->", color=palette.accent_cyan, lw=1.2),
        zorder=7,
    )

    ax.set_ylabel("Cumulative CDD65 (°F-days)", fontsize=10.5, color=palette.text_color, labelpad=8)
    ax.set_xlabel("Calendar Date", fontsize=10.5, color=palette.text_color, labelpad=8)
    ax.set_title(
        f"Cumulative Cooling Degree Day Trajectory: {target_year} vs. Notable Historical Heat Seasons",
        fontsize=12,
        fontweight="bold",
        pad=24,
        color=palette.text_color,
    )
    ax.text(
        0.5, 1.022,
        "(Steepness reflects accelerated utility cooling energy demand accumulation)",
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=10,
        fontweight="normal",
        color=palette.text_color,
    )
    ax.legend(
        loc="upper left", framealpha=0.95, facecolor=palette.panel_bg, edgecolor=palette.grid_color,
        fontsize=8.5, ncol=2, labelcolor=palette.text_color,
    )
    ax.set_ylim(-20, 980)
    ax.tick_params(colors=palette.text_color, labelsize=9)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=10))

    plt.tight_layout()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=dpi, facecolor=palette.bg_color, edgecolor=palette.bg_color)
    plt.close(fig)
    logger.info("Saved %s Figure 5 -> %s", theme, output_path)
    return output_path


def plot_spatial_cdd_maps(
    df_cells: pd.DataFrame,
    gdf_boundary: gpd.GeoDataFrame,
    gdf_neigh: gpd.GeoDataFrame,
    output_path: Path,
    theme: ThemeName = "light",
    dpi: int = 300,
) -> Path:
    """Render Figure 6: Two-panel Spatial Anatomy of Relative CDD Departure & Percentile Rank.

    Args:
        df_cells: Grid-cell metrics DataFrame (``gridcell_aug_oct_2026_metrics.csv``).
        gdf_boundary: City of Los Angeles municipal boundary GeoDataFrame.
        gdf_neigh: Los Angeles neighborhoods GeoDataFrame.
        output_path: Destination PNG file path.
        theme: Color theme (``"light"`` or ``"dark"``).
        dpi: Output resolution in DPI.

    Returns:
        Path to the saved PNG figure.
    """
    palette = apply_matplotlib_theme(theme=theme, dpi=dpi)
    fig, axes = plt.subplots(nrows=1, ncols=2, figsize=(16.8, 9.4), dpi=dpi, facecolor=palette.bg_color)

    boundary_proj = gdf_boundary.to_crs(epsg=4326)
    neigh_proj = gdf_neigh.to_crs(epsg=4326)
    gdf_cells_geo = _build_cell_geodataframe(df_cells)

    configs = [
        {
            "col": "cdd65_pct_departure",
            "title": "(a) Relative CDD65 Percent Departure from Normal\nPercentage Above 1991–2020 Baseline (%)",
            "cmap": "rainbow",
            "vmin": 20,
            "vmax": 90,
            "cbar_label": "Percent Above Normal (%)",
        },
        {
            "col": "cdd65_percentile",
            "title": "(b) Climatological Percentile Rank (1950–2026)\nHistorical Severity Across 77 Years",
            "cmap": "rainbow",
            "vmin": 90,
            "vmax": 100,
            "cbar_label": "Historical Percentile Rank (1950–2026)",
        },
    ]

    for ax, cfg in zip(axes, configs):
        ax.set_facecolor(palette.panel_bg)
        ax.grid(True, linestyle=":", alpha=0.45, color=palette.grid_color)

        gdf_cells_geo.plot(
            column=cfg["col"],
            ax=ax,
            cmap=cfg["cmap"],
            vmin=cfg["vmin"],
            vmax=cfg["vmax"],
            edgecolor=palette.cell_edge,
            linewidth=0.5,
            alpha=0.92,
            legend=False,
            zorder=3,
        )
        neigh_proj.boundary.plot(ax=ax, color=palette.neigh_boundary_color, linewidth=0.6, alpha=0.85, zorder=4)
        boundary_proj.boundary.plot(ax=ax, color=palette.city_boundary_color, linewidth=1.8, zorder=5)

        for item in SPATIAL_MAP_ANCHORS:
            ax.text(
                float(item["lon"]),
                float(item["lat"]),
                str(item["name"]),
                fontsize=float(item["size"]),
                color=palette.label_color,
                fontweight="bold",
                ha=str(item["ha"]),
                va=str(item["va"]),
                alpha=0.95,
                path_effects=[pe.withStroke(linewidth=2.8, foreground=palette.label_stroke)],
                zorder=10,
            )

        ax.set_xlim(-118.72, -118.12)
        ax.set_ylim(33.68, 34.36)
        ax.set_title(cfg["title"], fontsize=11, fontweight="bold", pad=10, color=palette.text_color)
        ax.set_xlabel("Longitude (Degrees)", fontsize=9.5, color=palette.text_color, labelpad=6)
        ax.set_ylabel("Latitude (Degrees)", fontsize=9.5, color=palette.text_color, labelpad=6)
        ax.tick_params(colors=palette.text_color, labelsize=8.5)

        sm = plt.cm.ScalarMappable(
            cmap=matplotlib.colormaps[cfg["cmap"]],
            norm=mcolors.Normalize(vmin=cfg["vmin"], vmax=cfg["vmax"]),
        )
        sm._A = []
        cbar = fig.colorbar(sm, ax=ax, fraction=0.046, pad=0.03)
        cbar.ax.tick_params(colors=palette.text_color, labelsize=8.5)
        cbar.set_label(cfg["cbar_label"], color=palette.text_color, fontsize=9.5, fontweight="bold", labelpad=8)
        cbar.outline.set_edgecolor(palette.grid_color)

    plt.suptitle(
        "Spatial Anatomy of the August–October 2026 Extreme Heat Event Across Los Angeles\n"
        "Relative Thermal Departure and 77-Year Climatological Percentile Ranks (PRISM 1950–2026)",
        fontsize=13.5,
        fontweight="bold",
        color=palette.text_color,
        y=0.985,
    )
    plt.subplots_adjust(top=0.88, bottom=0.08, left=0.06, right=0.95, wspace=0.18)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=dpi, facecolor=palette.bg_color, edgecolor=palette.bg_color)
    plt.close(fig)
    logger.info("Saved %s Figure 6 -> %s", theme, output_path)
    return output_path


def plot_consecutive_compound_heatwaves(
    ds: xr.Dataset,
    df_compound_cells: pd.DataFrame,
    gdf_boundary: gpd.GeoDataFrame,
    gdf_neigh: gpd.GeoDataFrame,
    output_path: Path,
    theme: ThemeName = "light",
    target_year: int = DEFAULT_TARGET_YEAR,
    dpi: int = 300,
) -> Path:
    """Render Figure 7: Four-panel Thermal Exceedance Anatomy & Continuous Heatwave Spells.

    Panels:
      (a) Map of total days with Tmax >= 90°F
      (b) Daily Tmax time series for 4 exemplar cells with shaded multi-day streaks
      (c) Map of total tropical nights with Tmin >= 70°F
      (d) Daily Tmin time series for 4 exemplar cells with shaded tropical-night streaks

    Args:
        ds: Daily PRISM xarray Dataset.
        df_compound_cells: Compound heat metrics DataFrame for all 120 municipal cells.
        gdf_boundary: City of Los Angeles municipal boundary GeoDataFrame.
        gdf_neigh: Los Angeles neighborhoods GeoDataFrame.
        output_path: Destination PNG file path.
        theme: Color theme (``"light"`` or ``"dark"``).
        target_year: Focal season year. Defaults to 2026.
        dpi: Output resolution in DPI.

    Returns:
        Path to the saved PNG figure.
    """
    palette = apply_matplotlib_theme(theme=theme, dpi=dpi)
    is_light = theme == "light"

    times = pd.to_datetime(ds.time.values)
    mask_target = (times >= f"{target_year}-08-01") & (times <= f"{target_year}-10-31")
    ds_target = ds.sel(time=mask_target)

    tmax_f = ds_target["tmax_f"].values
    tmin_f = ds_target["tmin_f"].values
    lats = ds_target["lat"].values
    lons = ds_target["lon"].values

    gdf_cells_geo = _build_cell_geodataframe(df_compound_cells)
    boundary_proj = gdf_boundary.to_crs(epsg=4326)
    neigh_proj = gdf_neigh.to_crs(epsg=4326)

    if is_light:
        exemplars = [
            {"name": "Woodland Hills", "sub": "West SFV", "lat": 34.160, "lon": -118.602, "color": "#c026d3", "marker": "o"},
            {"name": "Tujunga", "sub": "SFV Foothills", "lat": 34.250, "lon": -118.290, "color": "#059669", "marker": "s"},
            {"name": "Downtown LA", "sub": "Central Basin", "lat": 34.039, "lon": -118.251, "color": "#0f172a", "marker": "^"},
            {"name": "San Pedro", "sub": "Coastal Harbor", "lat": 33.745, "lon": -118.297, "color": "#0284c7", "marker": "D"},
        ]
    else:
        exemplars = [
            {"name": "Woodland Hills", "sub": "West SFV", "lat": 34.160, "lon": -118.602, "color": "#e879f9", "marker": "o"},
            {"name": "Tujunga", "sub": "SFV Foothills", "lat": 34.250, "lon": -118.290, "color": "#34d399", "marker": "s"},
            {"name": "Downtown LA", "sub": "Central Basin", "lat": 34.039, "lon": -118.251, "color": "#ffffff", "marker": "^"},
            {"name": "San Pedro", "sub": "Coastal Harbor", "lat": 33.745, "lon": -118.297, "color": "#38bdf8", "marker": "D"},
        ]

    for ex in exemplars:
        y_idx = int(np.abs(lats - ex["lat"]).argmin())
        x_idx = int(np.abs(lons - ex["lon"]).argmin())
        ex["tmax_series"] = tmax_f[:, y_idx, x_idx]
        ex["tmin_series"] = tmin_f[:, y_idx, x_idx]

    fig = plt.figure(figsize=(16.5, 11.2), dpi=dpi, facecolor=palette.bg_color)
    gs = fig.add_gridspec(
        2, 2,
        width_ratios=[0.72, 2.0],
        height_ratios=[1.0, 1.0],
        left=0.055, right=0.985, top=0.875, bottom=0.060,
        wspace=0.18, hspace=0.22,
    )
    ax_map_top = fig.add_subplot(gs[0, 0])
    ax_ts_top = fig.add_subplot(gs[0, 1])
    ax_map_bot = fig.add_subplot(gs[1, 0])
    ax_ts_bot = fig.add_subplot(gs[1, 1])

    for ax in (ax_map_top, ax_ts_top, ax_map_bot, ax_ts_bot):
        ax.set_facecolor(palette.panel_bg)
        ax.grid(True, linestyle=":", alpha=0.45, color=palette.grid_color)
        for spine in ax.spines.values():
            spine.set_color(palette.grid_color)

    # Map Top: Days >= 90°F
    gdf_cells_geo.plot(
        column="days_ge_90_2026", ax=ax_map_top, cmap="YlOrRd", vmin=30, vmax=55,
        edgecolor=palette.cell_edge, linewidth=0.5, alpha=0.92, zorder=3,
    )
    neigh_proj.boundary.plot(ax=ax_map_top, color=palette.neigh_boundary_color, linewidth=0.6, alpha=0.85, zorder=4)
    boundary_proj.boundary.plot(ax=ax_map_top, color=palette.city_boundary_color, linewidth=1.8, zorder=5)
    for item in HEATWAVE_MAP_ANCHORS:
        ax_map_top.text(
            float(item["lon"]), float(item["lat"]), str(item["name"]),
            fontsize=float(item["size"]), color=palette.label_color, fontweight="bold",
            ha=str(item["ha"]), va=str(item["va"]), alpha=0.92,
            path_effects=[pe.withStroke(linewidth=2.5, foreground=palette.label_stroke)],
            zorder=10,
        )
    for ex in exemplars:
        ax_map_top.scatter(ex["lon"], ex["lat"], s=130, color=ex["color"], marker=ex["marker"], edgecolor="#ffffff", linewidth=1.8, zorder=15)

    ax_map_top.set_xlim(-118.72, -118.10)
    ax_map_top.set_ylim(33.66, 34.37)
    ax_map_top.set_title(
        f"(a) Total Days Exceeding 90°F Daytime Heat\n(August 1 – October 31, {target_year}: 92 Total Days)",
        fontsize=9.5, fontweight="bold", pad=8, color=palette.text_color,
    )
    ax_map_top.set_xlabel("Longitude (Degrees)", fontsize=9, color=palette.text_color, labelpad=4)
    ax_map_top.set_ylabel("Latitude (Degrees)", fontsize=9, color=palette.text_color, labelpad=4)
    ax_map_top.tick_params(colors=palette.text_color, labelsize=8.5)

    sm_top = plt.cm.ScalarMappable(cmap="YlOrRd", norm=mcolors.Normalize(vmin=30, vmax=55))
    sm_top._A = []
    cbar_top = fig.colorbar(sm_top, ax=ax_map_top, fraction=0.046, pad=0.03)
    cbar_top.ax.tick_params(colors=palette.text_color, labelsize=8.5)
    cbar_top.set_label("Total Days Tmax ≥ 90°F", color=palette.text_color, fontsize=9.5, fontweight="bold", labelpad=8)
    cbar_top.outline.set_edgecolor(palette.grid_color)

    # Map Bottom: Tropical Nights >= 70°F
    gdf_cells_geo.plot(
        column="tropical_nights_2026", ax=ax_map_bot, cmap="inferno", vmin=0, vmax=28,
        edgecolor=palette.cell_edge, linewidth=0.5, alpha=0.92, zorder=3,
    )
    neigh_proj.boundary.plot(ax=ax_map_bot, color=palette.neigh_boundary_color, linewidth=0.6, alpha=0.85, zorder=4)
    boundary_proj.boundary.plot(ax=ax_map_bot, color=palette.city_boundary_color, linewidth=1.8, zorder=5)
    for item in HEATWAVE_MAP_ANCHORS:
        ax_map_bot.text(
            float(item["lon"]), float(item["lat"]), str(item["name"]),
            fontsize=float(item["size"]), color=palette.label_color, fontweight="bold",
            ha=str(item["ha"]), va=str(item["va"]), alpha=0.92,
            path_effects=[pe.withStroke(linewidth=2.5, foreground=palette.label_stroke)],
            zorder=10,
        )
    for ex in exemplars:
        ax_map_bot.scatter(ex["lon"], ex["lat"], s=130, color=ex["color"], marker=ex["marker"], edgecolor="#ffffff", linewidth=1.8, zorder=15)

    ax_map_bot.set_xlim(-118.72, -118.10)
    ax_map_bot.set_ylim(33.66, 34.37)
    ax_map_bot.set_title(
        f"(c) Total Tropical Nights Exceeding 70°F\n(August 1 – October 31, {target_year}: Relief Failure)",
        fontsize=9.5, fontweight="bold", pad=8, color=palette.text_color,
    )
    ax_map_bot.set_xlabel("Longitude (Degrees)", fontsize=9, color=palette.text_color, labelpad=4)
    ax_map_bot.set_ylabel("Latitude (Degrees)", fontsize=9, color=palette.text_color, labelpad=4)
    ax_map_bot.tick_params(colors=palette.text_color, labelsize=8.5)

    sm_bot = plt.cm.ScalarMappable(cmap="inferno", norm=mcolors.Normalize(vmin=0, vmax=28))
    sm_bot._A = []
    cbar_bot = fig.colorbar(sm_bot, ax=ax_map_bot, fraction=0.046, pad=0.03)
    cbar_bot.ax.tick_params(colors=palette.text_color, labelsize=8.5)
    cbar_bot.set_label("Total Nights Tmin ≥ 70°F", color=palette.text_color, fontsize=9.5, fontweight="bold", labelpad=8)
    cbar_bot.outline.set_edgecolor(palette.grid_color)

    # Time series Top: Daytime Tmax
    cal_dates = pd.to_datetime(ds_target.time.values)
    if is_light:
        ax_ts_top.axvspan(pd.Timestamp(f"{target_year}-09-08"), pd.Timestamp(f"{target_year}-09-12 23:59"), color="#fde047", alpha=0.25, zorder=1)
        ax_ts_top.axvspan(pd.Timestamp(f"{target_year}-10-01"), pd.Timestamp(f"{target_year}-10-10 23:59"), color="#fb923c", alpha=0.25, zorder=1)
        ax_ts_top.axvspan(pd.Timestamp(f"{target_year}-08-01"), pd.Timestamp(f"{target_year}-08-12 23:59"), color="#ef4444", alpha=0.22, zorder=1)
        ax_ts_top.axvspan(pd.Timestamp(f"{target_year}-08-17"), pd.Timestamp(f"{target_year}-08-31 23:59"), color="#dc2626", alpha=0.28, zorder=1)
        thresh_90_col = "#dc2626"
    else:
        ax_ts_top.axvspan(pd.Timestamp(f"{target_year}-09-08"), pd.Timestamp(f"{target_year}-09-12 23:59"), color="#fde047", alpha=0.13, zorder=1)
        ax_ts_top.axvspan(pd.Timestamp(f"{target_year}-10-01"), pd.Timestamp(f"{target_year}-10-10 23:59"), color="#fb923c", alpha=0.18, zorder=1)
        ax_ts_top.axvspan(pd.Timestamp(f"{target_year}-08-01"), pd.Timestamp(f"{target_year}-08-12 23:59"), color="#ef4444", alpha=0.22, zorder=1)
        ax_ts_top.axvspan(pd.Timestamp(f"{target_year}-08-17"), pd.Timestamp(f"{target_year}-08-31 23:59"), color="#991b1b", alpha=0.28, zorder=1)
        thresh_90_col = "#cbd5e1"

    ax_ts_top.axhline(90.0, color=thresh_90_col, linestyle="--", linewidth=1.4, alpha=0.85, zorder=4, label="90°F Daytime Heat Threshold")
    for ex in exemplars:
        ax_ts_top.plot(cal_dates, ex["tmax_series"], color=ex["color"], linewidth=1.9, label=f"{ex['name']} ({ex['sub']})", zorder=5)

    ax_ts_top.set_ylim(65, 118)
    streak_boxes = [
        {"dt": f"{target_year}-08-06 12:00", "txt": "12 Day Streak\nAug, 1 - 12", "edge": "#ef4444"},
        {"dt": f"{target_year}-08-24 12:00", "txt": "15 Day Streak\nAug, 17 - 31", "edge": "#b91c1c"},
        {"dt": f"{target_year}-09-10 12:00", "txt": "5 Day Streak\nSep, 8 - 12", "edge": "#ca8a04" if is_light else "#fde047"},
        {"dt": f"{target_year}-10-05 12:00", "txt": "10 Day Streak\nOct, 1 - 10", "edge": "#ea580c" if is_light else "#fb923c"},
    ]
    for sb in streak_boxes:
        ax_ts_top.text(
            pd.Timestamp(sb["dt"]), 111.0, sb["txt"],
            fontsize=8.5, fontweight="bold",
            color=palette.text_color if is_light else "#ffffff",
            ha="center", va="center",
            path_effects=[pe.withStroke(linewidth=2.5, foreground=palette.label_stroke)],
            bbox=dict(boxstyle="round,pad=0.35", facecolor=palette.panel_bg, edgecolor=sb["edge"], alpha=0.95, lw=1.2),
            zorder=8,
        )

    ax_ts_top.legend(loc="upper right", framealpha=0.95, facecolor=palette.panel_bg, edgecolor=palette.grid_color, fontsize=8, labelcolor=palette.text_color)
    ax_ts_top.set_ylabel("Daily Maximum Temperature (°F)", fontsize=10, color=palette.text_color, labelpad=6)
    ax_ts_top.set_title(
        "(b) Daily Maximum Daytime Temperatures for Exemplar Grid Cells\n"
        "Shaded Bands Call Attention to Continuous Multi-Day Threshold Exceedances (Tmax ≥ 90°F)",
        fontsize=10.5, fontweight="bold", pad=8, color=palette.text_color,
    )
    ax_ts_top.tick_params(colors=palette.text_color, labelsize=8.5)

    # Time series Bottom: Nighttime Tmin
    if is_light:
        ax_ts_bot.axvspan(pd.Timestamp(f"{target_year}-08-21"), pd.Timestamp(f"{target_year}-08-30 23:59"), color="#c084fc", alpha=0.30, zorder=1)
        ax_ts_bot.axvspan(pd.Timestamp(f"{target_year}-09-08"), pd.Timestamp(f"{target_year}-09-12 23:59"), color="#e9d5ff", alpha=0.35, zorder=1)
        thresh_70_col = "#d97706"
    else:
        ax_ts_bot.axvspan(pd.Timestamp(f"{target_year}-08-21"), pd.Timestamp(f"{target_year}-08-30 23:59"), color="#7e22ce", alpha=0.28, zorder=1)
        ax_ts_bot.axvspan(pd.Timestamp(f"{target_year}-09-08"), pd.Timestamp(f"{target_year}-09-12 23:59"), color="#c084fc", alpha=0.15, zorder=1)
        thresh_70_col = "#cbd5e1"

    ax_ts_bot.axhline(70.0, color=thresh_70_col, linestyle="--", linewidth=1.4, alpha=0.85, zorder=4, label="70°F Tropical Night Threshold (Relief Failure)")
    for ex in exemplars:
        ax_ts_bot.plot(cal_dates, ex["tmin_series"], color=ex["color"], linewidth=1.9, label=f"{ex['name']} ({ex['sub']})", zorder=5)

    ax_ts_bot.set_ylim(48, 85)
    night_boxes = [
        {"dt": f"{target_year}-08-25 12:00", "txt": "10 Day Streak\nAug, 21 - 30", "edge": "#7e22ce"},
        {"dt": f"{target_year}-09-10 12:00", "txt": "5 Day Streak\nSep, 8 - 12", "edge": "#a855f7"},
    ]
    for nb in night_boxes:
        ax_ts_bot.text(
            pd.Timestamp(nb["dt"]), 80.5, nb["txt"],
            fontsize=8.5, fontweight="bold",
            color=palette.text_color if is_light else "#ffffff",
            ha="center", va="center",
            path_effects=[pe.withStroke(linewidth=2.5, foreground=palette.label_stroke)],
            bbox=dict(boxstyle="round,pad=0.35", facecolor=palette.panel_bg, edgecolor=nb["edge"], alpha=0.95, lw=1.2),
            zorder=8,
        )

    ax_ts_bot.legend(loc="upper right", framealpha=0.95, facecolor=palette.panel_bg, edgecolor=palette.grid_color, fontsize=8, labelcolor=palette.text_color)
    ax_ts_bot.set_ylabel("Daily Minimum Temperature (°F)", fontsize=10, color=palette.text_color, labelpad=6)
    ax_ts_bot.set_xlabel(f"Calendar Date ({target_year})", fontsize=10, color=palette.text_color, labelpad=6)
    ax_ts_bot.set_title(
        "(d) Daily Minimum Nighttime Temperatures for Exemplar Grid Cells\n"
        "Shaded Bands Call Attention to Continuous Multi-Night Tropical Exceedances (Tmin ≥ 70°F)",
        fontsize=10.5, fontweight="bold", pad=8, color=palette.text_color,
    )
    ax_ts_bot.tick_params(colors=palette.text_color, labelsize=8.5)

    for ax in (ax_ts_top, ax_ts_bot):
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=10))
        ax.set_xlim(pd.Timestamp(f"{target_year}-07-31"), pd.Timestamp(f"{target_year}-11-01"))

    plt.suptitle(
        f"Thermal Exceedance Anatomy and Continuous Heatwave Spells: August 1 – October 31, {target_year}\n"
        "Spatial Days Exceeding Daytime (90°F) and Nocturnal (70°F) Thresholds with Continuous Exceedance Time Series for Exemplar Cells",
        fontsize=13.0,
        fontweight="bold",
        color=palette.text_color,
        y=0.982,
        va="top",
    )

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=dpi, facecolor=palette.bg_color, edgecolor=palette.bg_color)
    plt.close(fig)
    logger.info("Saved %s Figure 7 -> %s", theme, output_path)
    return output_path


def plot_neighborhood_extremes(
    df_neighborhoods: pd.DataFrame,
    df_cells: pd.DataFrame,
    gdf_boundary: gpd.GeoDataFrame,
    output_path: Path,
    theme: ThemeName = "light",
    dpi: int = 300,
) -> Path:
    """Render supplemental 4-panel Neighborhood & Sub-Regional Heat Extremes diagnostic figure.

    Panels:
      (a) Top 20 hottest LA neighborhoods by Aug–Oct 2026 CDD65 vs. 1991–2020 normal
      (b) Sub-regional CDD65 boxplot distributions
      (c) Spatial map of triple-digit heat days (Tmax >= 100°F)
      (d) Spatial map of tropical nights (Tmin >= 70°F)

    Args:
        df_neighborhoods: Neighborhood ranking DataFrame.
        df_cells: Grid-cell metrics DataFrame.
        gdf_boundary: City of Los Angeles municipal boundary GeoDataFrame.
        output_path: Destination PNG file path.
        theme: Color theme (``"light"`` or ``"dark"``).
        dpi: Output resolution in DPI.

    Returns:
        Path to the saved PNG figure.
    """
    palette = apply_matplotlib_theme(theme=theme, dpi=dpi)
    is_light = theme == "light"

    fig = plt.figure(figsize=(16, 13), dpi=dpi, facecolor=palette.bg_color)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.25, 1.25], hspace=0.28, wspace=0.22)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, 0])
    ax4 = fig.add_subplot(gs[1, 1])

    for ax in (ax1, ax2, ax3, ax4):
        ax.set_facecolor(palette.panel_bg)
        ax.grid(True, linestyle=":", alpha=0.45, color=palette.grid_color)
        for spine in ax.spines.values():
            spine.set_color(palette.grid_color)

    # Panel 1: Top 20 hottest neighborhoods
    top20 = df_neighborhoods.head(20).iloc[::-1]
    y_pos = np.arange(len(top20))
    ax1.barh(
        y_pos, top20["cdd65_2026"], color=palette.accent_red, alpha=0.88, edgecolor=palette.grid_color,
        height=0.68, label="Aug–Oct 2026 Observed CDD65", zorder=3,
    )
    ax1.scatter(
        top20["cdd65_normal_1991_2020"], y_pos, color=palette.accent_cyan, s=55, marker="|", linewidth=2.6,
        zorder=4, label="1991–2020 Normal",
    )
    for p_cdd, y in zip(top20["cdd65_2026"], y_pos):
        ax1.text(
            p_cdd + 12, y, f"{p_cdd:.0f}", color=palette.text_color, va="center", ha="left",
            fontsize=8, fontweight="bold", zorder=6,
        )
    ax1.set_xlim(0, 1280)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(top20["neighborhood"], fontsize=8.5, color=palette.text_color, fontweight="bold")
    ax1.set_xlabel("Cooling Degree Days (CDD65, °F-days)", fontsize=10, color=palette.text_color, labelpad=6)
    ax1.set_title(
        "Top 20 Hottest Neighborhoods: Aug–Oct 2026 CDD vs Normal\nRanked by Absolute Cumulative Cooling Load Burden",
        fontsize=11, fontweight="bold", pad=8, color=palette.text_color,
    )
    ax1.legend(loc="lower right", framealpha=0.92, facecolor=palette.panel_bg, edgecolor=palette.grid_color, fontsize=8.5)
    ax1.tick_params(colors=palette.text_color, labelsize=8.5)

    # Panel 2: Sub-region boxplot
    box_data = [df_neighborhoods[df_neighborhoods["subregion"] == s]["cdd65_2026"].values for s in SUBREGION_ORDER]
    norm_data = [df_neighborhoods[df_neighborhoods["subregion"] == s]["cdd65_normal_1991_2020"].mean() for s in SUBREGION_ORDER]

    bp = ax2.boxplot(box_data, orientation="vertical", patch_artist=True, widths=0.55, zorder=3)
    box_palette = [
        palette.accent_red, palette.accent_orange, palette.accent_yellow,
        palette.accent_purple, palette.accent_cyan, palette.accent_green,
    ]
    line_col = "#1e293b" if is_light else "#ffffff"
    for patch, color in zip(bp["boxes"], box_palette):
        patch.set_facecolor(color)
        patch.set_alpha(0.75)
        patch.set_edgecolor(line_col)
        patch.set_linewidth(1.3)
    for median in bp["medians"]:
        median.set_color(line_col)
        median.set_linewidth(2.2)
    for element in ("whiskers", "caps"):
        plt.setp(bp[element], color=line_col, linewidth=1.4)

    ax2.scatter(
        range(1, len(SUBREGION_ORDER) + 1), norm_data, color="#ffffff", marker="D", s=50,
        edgecolor=line_col, linewidth=1.0, zorder=5, label="Sub-region 1991–2020 Normal Mean",
    )
    ax2.set_xticks(range(1, len(SUBREGION_ORDER) + 1))
    ax2.set_xticklabels([s.replace(" / ", "\n") for s in SUBREGION_ORDER], fontsize=8.5, color=palette.text_color, fontweight="bold")
    ax2.set_ylabel("Aug–Oct 2026 CDD65 (°F-days)", fontsize=10, color=palette.text_color, labelpad=6)
    ax2.set_title(
        "Geographic Thermal Contrast Across Los Angeles Sub-Regions\nInland Thermal Trapping vs. Marine Layer Moderation",
        fontsize=11, fontweight="bold", pad=8, color=palette.text_color,
    )
    ax2.legend(loc="upper right", framealpha=0.92, facecolor=palette.panel_bg, edgecolor=palette.grid_color, fontsize=8.5)
    ax2.tick_params(colors=palette.text_color, labelsize=8.5)

    # Spatial panels 3 & 4
    gdf_cells_geo = _build_cell_geodataframe(df_cells)
    boundary_proj = gdf_boundary.to_crs(epsg=4326)
    anchors_brief = [
        {"name": "Woodland Hills", "lat": 34.160, "lon": -118.602, "ha": "left", "dx": 0.012},
        {"name": "Downtown", "lat": 34.039, "lon": -118.251, "ha": "right", "dx": -0.014},
        {"name": "San Pedro", "lat": 33.745, "lon": -118.297, "ha": "left", "dx": 0.012},
    ]

    for ax, col, cmap_name, vmax, title, cb_lbl in (
        (ax3, "days_ge_100_2026", "YlOrRd", 18, "(c) Triple-Digit Days: Daily Maximum Temperature ≥ 100°F\nAugust 1 – October 31, 2026", "Days with Tmax ≥ 100°F"),
        (ax4, "tropical_nights_2026", "magma", 25, "(d) Tropical Nights: Daily Minimum Temperature ≥ 70°F\nAbsence of Nocturnal Thermal Relief", "Nights with Tmin ≥ 70°F"),
    ):
        gdf_cells_geo.plot(
            column=col, ax=ax, cmap=cmap_name, vmin=0, vmax=vmax,
            edgecolor=palette.cell_edge, linewidth=0.5, alpha=0.92, zorder=3,
        )
        boundary_proj.boundary.plot(ax=ax, color=palette.city_boundary_color, linewidth=1.4, zorder=5)
        for item in anchors_brief:
            ax.plot(item["lon"], item["lat"], marker="o", markersize=3.8, color="#ffffff", markeredgecolor="#0f172a", zorder=6)
            ax.text(
                item["lon"] + item["dx"], item["lat"], item["name"],
                fontsize=7.5, color=palette.label_color, fontweight="bold",
                ha=item["ha"], va="center",
                path_effects=[pe.withStroke(linewidth=2.5, foreground=palette.label_stroke)],
                bbox=dict(boxstyle="round,pad=0.18", facecolor=palette.box_bg, edgecolor=palette.accent_cyan, alpha=0.9, lw=0.8),
                zorder=7,
            )
        ax.set_xlim(-118.72, -118.12)
        ax.set_ylim(33.68, 34.36)
        ax.set_title(title, fontsize=10.5, fontweight="bold", pad=8, color=palette.text_color)
        ax.set_xlabel("Longitude (Degrees)", fontsize=9, color=palette.text_color, labelpad=5)
        ax.set_ylabel("Latitude (Degrees)", fontsize=9, color=palette.text_color, labelpad=5)
        ax.tick_params(colors=palette.text_color, labelsize=8)

        sm = plt.cm.ScalarMappable(cmap=matplotlib.colormaps[cmap_name], norm=mcolors.Normalize(vmin=0, vmax=vmax))
        sm._A = []
        cb = fig.colorbar(sm, ax=ax, fraction=0.046, pad=0.03)
        cb.ax.tick_params(colors=palette.text_color, labelsize=8)
        cb.set_label(cb_lbl, color=palette.text_color, fontsize=9, fontweight="bold")
        cb.outline.set_edgecolor(palette.grid_color)

    plt.suptitle(
        "Acuteness of Extreme Heat and Physiological Heat Burden Across Los Angeles (Aug–Oct 2026)",
        fontsize=13.5,
        fontweight="bold",
        color=palette.text_color,
        y=0.98,
    )
    plt.subplots_adjust(top=0.93, bottom=0.05, left=0.06, right=0.95)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=dpi, facecolor=palette.bg_color, edgecolor=palette.bg_color)
    plt.close(fig)
    logger.info("Saved %s Neighborhood Extremes figure -> %s", theme, output_path)
    return output_path
