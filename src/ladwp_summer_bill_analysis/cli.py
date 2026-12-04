"""Composable command-line interface for the LADWP Summer 2026 Bill Analysis pipeline.

Subcommands:
  - ``fetch-data``       Acquire/cache City of LA boundaries and daily 4 km PRISM observations (NOAA ACIS).
  - ``process-climate``  Compute 77-year climatological rankings, anomalies, and compound heatwave streaks.
  - ``process-billing``  Compute LADWP Schedule R-1A tariff schedule and three-factor bill decompositions.
  - ``plot``             Generate individual or all publication figures in light or dark theme.
  - ``run-all``          Execute the full end-to-end pipeline sequentially.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
import sys
from typing import Sequence

import pandas as pd
import xarray as xr

from ladwp_summer_bill_analysis.acquisition import (
    fetch_prism_aug_oct_daily,
    load_or_fetch_city_boundary,
    load_or_fetch_neighborhood_boundaries,
)
from ladwp_summer_bill_analysis.billing import (
    build_tariff_schedule_table,
    compute_billing_decomposition,
    export_billing_tables,
)
from ladwp_summer_bill_analysis.config import (
    DEFAULT_DEGREE_DAY_BASE_F,
    DEFAULT_END_YEAR,
    DEFAULT_START_YEAR,
    DEFAULT_TARGET_YEAR,
    PipelinePaths,
)
from ladwp_summer_bill_analysis.plotting import (
    generate_conceptual_diagrams,
    plot_billing_decomposition,
    plot_consecutive_compound_heatwaves,
    plot_cumulative_cdd_trajectory,
    plot_historical_cdd_timeline,
    plot_neighborhood_extremes,
    plot_spatial_cdd_maps,
)
from ladwp_summer_bill_analysis.processing import (
    compute_climatological_metrics,
    compute_consecutive_compound_heatwaves,
    export_climate_tables,
    map_grid_cells_to_neighborhoods,
)

AVAILABLE_FIGURES: tuple[str, ...] = (
    "conceptual",
    "timeline",
    "trajectory",
    "spatial",
    "heatwaves",
    "neighborhoods",
    "billing",
)


def _configure_logging(verbose: bool = False) -> None:
    """Configure root logging format and level."""
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def _resolve_paths(args: argparse.Namespace) -> PipelinePaths:
    """Build ``PipelinePaths`` from parsed CLI arguments and create output dirs."""
    paths = PipelinePaths.from_root(
        boundaries_dir=Path(args.boundaries_dir) if args.boundaries_dir else None,
        output_dir=Path(args.output_dir) if args.output_dir else None,
    )
    paths.ensure_output_dirs()
    return paths


def cmd_fetch_data(args: argparse.Namespace) -> int:
    """Execute the ``fetch-data`` subcommand."""
    paths = _resolve_paths(args)
    gdf_boundary = load_or_fetch_city_boundary(paths.city_boundary_geojson, force=args.force)
    load_or_fetch_neighborhood_boundaries(paths.neighborhoods_geojson, force=args.force)
    cache_path = paths.prism_cache_netcdf(args.start_year, args.end_year)
    fetch_prism_aug_oct_daily(
        gdf_boundary=gdf_boundary,
        cache_path=cache_path,
        start_year=args.start_year,
        end_year=args.end_year,
        base_temp_f=args.base_temp_f,
        force=args.force,
    )
    return 0


def cmd_process_climate(args: argparse.Namespace) -> int:
    """Execute the ``process-climate`` subcommand."""
    paths = _resolve_paths(args)
    gdf_boundary = load_or_fetch_city_boundary(paths.city_boundary_geojson)
    gdf_neigh = load_or_fetch_neighborhood_boundaries(paths.neighborhoods_geojson)
    cache_path = paths.prism_cache_netcdf(args.start_year, args.end_year)

    ds = fetch_prism_aug_oct_daily(
        gdf_boundary=gdf_boundary,
        cache_path=cache_path,
        start_year=args.start_year,
        end_year=args.end_year,
        base_temp_f=args.base_temp_f,
        force=False,
    )
    df_cells = map_grid_cells_to_neighborhoods(ds, gdf_neigh)
    bundle = compute_climatological_metrics(ds, df_cells, target_year=args.target_year)
    df_compound_cells, df_compound_subregions = compute_consecutive_compound_heatwaves(
        ds, bundle.gridcell_target, target_year=args.target_year
    )
    export_climate_tables(bundle, df_compound_cells, df_compound_subregions, paths.data_dir)
    return 0


def cmd_process_billing(args: argparse.Namespace) -> int:
    """Execute the ``process-billing`` subcommand."""
    paths = _resolve_paths(args)
    df_rates = build_tariff_schedule_table()
    df_decomp = compute_billing_decomposition()
    export_billing_tables(df_rates, df_decomp, paths.data_dir)
    return 0


def cmd_plot(args: argparse.Namespace) -> int:
    """Execute the ``plot`` subcommand for selected or all visualizations."""
    paths = _resolve_paths(args)
    requested = list(AVAILABLE_FIGURES) if "all" in args.figures else args.figures
    theme = args.theme
    dpi = args.dpi

    if "conceptual" in requested:
        generate_conceptual_diagrams(
            figures_dir=paths.figures_dir,
            theme=theme,
            render_png=not args.no_png,
        )

    needs_ds = any(fig in requested for fig in ("trajectory", "heatwaves"))
    needs_geo = any(fig in requested for fig in ("spatial", "heatwaves", "neighborhoods"))

    gdf_boundary = load_or_fetch_city_boundary(paths.city_boundary_geojson) if needs_geo else None
    gdf_neigh = load_or_fetch_neighborhood_boundaries(paths.neighborhoods_geojson) if any(f in requested for f in ("spatial", "heatwaves")) else None

    ds: xr.Dataset | None = None
    if needs_ds:
        cache_path = paths.prism_cache_netcdf(args.start_year, args.end_year)
        if not cache_path.exists():
            raise FileNotFoundError(
                f"Cached PRISM dataset not found at {cache_path}. Run 'fetch-data' first."
            )
        ds = xr.open_dataset(cache_path)

    if "timeline" in requested:
        df_annual = pd.read_csv(paths.data_dir / "citywide_annual_aug_oct_cdd_1950_2026.csv")
        plot_historical_cdd_timeline(
            df_annual=df_annual,
            output_path=paths.figures_dir / "fig4_historical_cdd_timeline_and_rankings_1950_2026.png",
            theme=theme,
            target_year=args.target_year,
            dpi=dpi,
        )

    if "trajectory" in requested:
        assert ds is not None
        plot_cumulative_cdd_trajectory(
            ds=ds,
            output_path=paths.figures_dir / "fig5_cumulative_cdd_trajectory_2026.png",
            theme=theme,
            target_year=args.target_year,
            dpi=dpi,
        )

    if "spatial" in requested:
        assert gdf_boundary is not None and gdf_neigh is not None
        df_cells = pd.read_csv(paths.data_dir / "gridcell_aug_oct_2026_metrics.csv")
        plot_spatial_cdd_maps(
            df_cells=df_cells,
            gdf_boundary=gdf_boundary,
            gdf_neigh=gdf_neigh,
            output_path=paths.figures_dir / "fig6_spatial_cdd_and_anomaly_maps.png",
            theme=theme,
            dpi=dpi,
        )

    if "heatwaves" in requested:
        assert ds is not None and gdf_boundary is not None and gdf_neigh is not None
        df_compound = pd.read_csv(paths.data_dir / "consecutive_compound_heat_metrics.csv")
        plot_consecutive_compound_heatwaves(
            ds=ds,
            df_compound_cells=df_compound,
            gdf_boundary=gdf_boundary,
            gdf_neigh=gdf_neigh,
            output_path=paths.figures_dir / "fig7_consecutive_compound_heatwaves_2026.png",
            theme=theme,
            target_year=args.target_year,
            dpi=dpi,
        )

    if "neighborhoods" in requested:
        assert gdf_boundary is not None
        df_neigh = pd.read_csv(paths.data_dir / "neighborhood_aug_oct_2026_heat_ranking.csv")
        df_cells = pd.read_csv(paths.data_dir / "gridcell_aug_oct_2026_metrics.csv")
        plot_neighborhood_extremes(
            df_neighborhoods=df_neigh,
            df_cells=df_cells,
            gdf_boundary=gdf_boundary,
            output_path=paths.figures_dir / "fig_neighborhood_extremes_2026.png",
            theme=theme,
            dpi=dpi,
        )

    if "billing" in requested:
        billing_csv = paths.data_dir / "billing_decomposition_2025_vs_2026.csv"
        df_billing = pd.read_csv(billing_csv) if billing_csv.exists() else compute_billing_decomposition()
        plot_billing_decomposition(
            df_billing=df_billing,
            output_path=paths.figures_dir / "fig8_household_billing_decomposition.png",
            theme=theme,
            dpi=dpi,
        )

    return 0


def cmd_run_all(args: argparse.Namespace) -> int:
    """Execute the full end-to-end pipeline: fetch -> climate -> billing -> plot."""
    cmd_fetch_data(args)
    cmd_process_climate(args)
    cmd_process_billing(args)
    cmd_plot(args)
    return 0


def _add_shared_path_args(parser: argparse.ArgumentParser) -> None:
    """Attach common path and logging arguments to a subparser."""
    parser.add_argument(
        "--boundaries-dir",
        type=str,
        default=None,
        help="Override directory containing la_city_boundary.geojson and la_neighborhoods.geojson.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Override output root directory (default: <repo>/output).",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose debug logging.",
    )


def _add_climate_window_args(parser: argparse.ArgumentParser) -> None:
    """Attach historical year range and degree-day base arguments to a subparser."""
    parser.add_argument(
        "--start-year",
        type=int,
        default=DEFAULT_START_YEAR,
        help=f"Start year of PRISM historical record (default: {DEFAULT_START_YEAR}).",
    )
    parser.add_argument(
        "--end-year",
        type=int,
        default=DEFAULT_END_YEAR,
        help=f"End year of PRISM historical record (default: {DEFAULT_END_YEAR}).",
    )
    parser.add_argument(
        "--target-year",
        type=int,
        default=DEFAULT_TARGET_YEAR,
        help=f"Focal analysis year (default: {DEFAULT_TARGET_YEAR}).",
    )
    parser.add_argument(
        "--base-temp-f",
        type=float,
        default=DEFAULT_DEGREE_DAY_BASE_F,
        help=f"Degree-day balance point temperature in °F (default: {DEFAULT_DEGREE_DAY_BASE_F}).",
    )


def _add_plot_args(parser: argparse.ArgumentParser) -> None:
    """Attach figure selection, theme, and DPI arguments to a subparser."""
    parser.add_argument(
        "--figures",
        nargs="+",
        choices=("all", *AVAILABLE_FIGURES),
        default=["all"],
        help="Figures to render (default: all).",
    )
    parser.add_argument(
        "--theme",
        choices=("light", "dark"),
        default="light",
        help="Visualization color theme (default: light).",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="Output PNG resolution in dots per inch (default: 300).",
    )
    parser.add_argument(
        "--no-png",
        action="store_true",
        help="Skip PNG rasterization for conceptual SVG diagrams.",
    )


def build_parser() -> argparse.ArgumentParser:
    """Construct and return the top-level CLI ``ArgumentParser``."""
    parser = argparse.ArgumentParser(
        prog="ladwp-bill-analysis",
        description=(
            "Self-contained data acquisition, climate processing, residential billing "
            "decomposition, and visualization CLI for the Aug–Oct 2026 Los Angeles heat analysis."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    # 1. fetch-data
    p_fetch = subparsers.add_parser(
        "fetch-data",
        help="Fetch/cache City of LA boundary and daily 4 km PRISM observations from NOAA ACIS.",
    )
    _add_shared_path_args(p_fetch)
    _add_climate_window_args(p_fetch)
    p_fetch.add_argument("--force", action="store_true", help="Re-download PRISM NetCDF even if cached.")
    p_fetch.set_defaults(func=cmd_fetch_data)

    # 2. process-climate
    p_clim = subparsers.add_parser(
        "process-climate",
        help="Compute 77-year climatological rankings, anomalies, and compound heatwave tables.",
    )
    _add_shared_path_args(p_clim)
    _add_climate_window_args(p_clim)
    p_clim.set_defaults(func=cmd_process_climate)

    # 3. process-billing
    p_bill = subparsers.add_parser(
        "process-billing",
        help="Compute LADWP Schedule R-1A tariff schedule and three-factor bill decompositions.",
    )
    _add_shared_path_args(p_bill)
    p_bill.set_defaults(func=cmd_process_billing)

    # 4. plot
    p_plot = subparsers.add_parser(
        "plot",
        help="Render conceptual diagrams, climate charts/maps, and billing decomposition figures.",
    )
    _add_shared_path_args(p_plot)
    _add_climate_window_args(p_plot)
    _add_plot_args(p_plot)
    p_plot.set_defaults(func=cmd_plot)

    # 5. run-all
    p_all = subparsers.add_parser(
        "run-all",
        help="Run the complete end-to-end pipeline (fetch-data -> process-climate -> process-billing -> plot).",
    )
    _add_shared_path_args(p_all)
    _add_climate_window_args(p_all)
    _add_plot_args(p_all)
    p_all.add_argument("--force", action="store_true", help="Re-download PRISM NetCDF even if cached.")
    p_all.set_defaults(func=cmd_run_all)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the ``ladwp-bill-analysis`` CLI.

    Args:
        argv: Optional argument list; defaults to ``sys.argv[1:]``.

    Returns:
        Process exit status code (``0`` on success).
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    _configure_logging(verbose=getattr(args, "verbose", False))
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
