"""Visualization modules for the LADWP Summer Bill Analysis pipeline."""

from ladwp_summer_bill_analysis.plotting.billing_plots import plot_billing_decomposition
from ladwp_summer_bill_analysis.plotting.climate_plots import (
    plot_consecutive_compound_heatwaves,
    plot_cumulative_cdd_trajectory,
    plot_historical_cdd_timeline,
    plot_neighborhood_extremes,
    plot_spatial_cdd_maps,
)
from ladwp_summer_bill_analysis.plotting.conceptual import generate_conceptual_diagrams
from ladwp_summer_bill_analysis.plotting.theme import ThemeName, ThemePalette, apply_matplotlib_theme, get_palette

__all__ = [
    "ThemeName",
    "ThemePalette",
    "apply_matplotlib_theme",
    "generate_conceptual_diagrams",
    "get_palette",
    "plot_billing_decomposition",
    "plot_consecutive_compound_heatwaves",
    "plot_cumulative_cdd_trajectory",
    "plot_historical_cdd_timeline",
    "plot_neighborhood_extremes",
    "plot_spatial_cdd_maps",
]
