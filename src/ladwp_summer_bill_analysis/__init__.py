"""LADWP Summer 2026 Climate & Residential Electricity Bill Analysis Pipeline."""

from ladwp_summer_bill_analysis.acquisition import (
    build_municipal_incident_mask,
    fetch_prism_aug_oct_daily,
    load_or_fetch_city_boundary,
    load_or_fetch_neighborhood_boundaries,
)
from ladwp_summer_bill_analysis.billing import (
    CustomerArchetype,
    TariffRateRow,
    build_tariff_schedule_table,
    compute_billing_decomposition,
    export_billing_tables,
)
from ladwp_summer_bill_analysis.config import PipelinePaths
from ladwp_summer_bill_analysis.processing import (
    ClimateMetricsBundle,
    assign_subregion,
    compute_climatological_metrics,
    compute_consecutive_compound_heatwaves,
    export_climate_tables,
    map_grid_cells_to_neighborhoods,
)

__version__ = "1.0.0"

__all__ = [
    "ClimateMetricsBundle",
    "CustomerArchetype",
    "PipelinePaths",
    "TariffRateRow",
    "assign_subregion",
    "build_municipal_incident_mask",
    "build_tariff_schedule_table",
    "compute_billing_decomposition",
    "compute_climatological_metrics",
    "compute_consecutive_compound_heatwaves",
    "export_billing_tables",
    "export_climate_tables",
    "fetch_prism_aug_oct_daily",
    "load_or_fetch_city_boundary",
    "load_or_fetch_neighborhood_boundaries",
    "map_grid_cells_to_neighborhoods",
]
