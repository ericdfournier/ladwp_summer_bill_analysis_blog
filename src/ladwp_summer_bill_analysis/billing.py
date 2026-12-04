"""LADWP Schedule R-1A tariff benchmarks and residential electricity bill decomposition.

Quantifies the three-factor mathematical decomposition separating Summer 2025 to
Summer 2026 residential bill increases into:
  1. Base rate tariff adjustments (prior-year kWh x YoY volumetric rate change)
  2. Weather-driven volumetric consumption growth (incremental cooling kWh)
  3. Inverted block tier progression & rate-volume interaction
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TariffRateRow:
    """Single tier entry in LADWP Residential Schedule R-1A."""

    billing_season: str
    rate_tier: str
    rate_2025_cents_kwh: float
    rate_2026_cents_kwh: float

    @property
    def yoy_abs_change_cents_kwh(self) -> float:
        """Year-over-year absolute tariff change in cents/kWh."""
        return round(self.rate_2026_cents_kwh - self.rate_2025_cents_kwh, 2)

    @property
    def yoy_pct_change(self) -> float:
        """Year-over-year percentage tariff change."""
        return round(100.0 * self.yoy_abs_change_cents_kwh / self.rate_2025_cents_kwh, 1)


@dataclass(frozen=True)
class CustomerArchetype:
    """Residential customer archetype spanning LA climate zones and Schedule R-1A tiers.

    All consumption values, baseline allowances, and dollar amounts represent
    pro-rated single-month equivalents of LADWP bi-monthly billing cycles.
    """

    name: str
    short_label: str
    climate_zone: str
    baseline_allowance_kwh: int
    kwh_2025: float
    kwh_2026: float
    bill_2025_usd: float
    bill_2026_usd: float
    rate_effect_usd: float
    volume_effect_usd: float
    tier_interaction_usd: float


DEFAULT_R1A_TARIFF_SCHEDULE: tuple[TariffRateRow, ...] = (
    TariffRateRow("Summer (July–September)", "Tier 1 (Baseline)", 24.31, 26.41),
    TariffRateRow("Summer (July–September)", "Tier 2 (Intermediate)", 30.17, 32.27),
    TariffRateRow("Summer (July–September)", "Tier 3 (High-Use)", 38.87, 40.97),
    TariffRateRow("Autumn (October)", "Tier 1 (Baseline)", 24.60, 27.29),
    TariffRateRow("Autumn (October)", "Tier 2 (Intermediate)", 30.46, 33.15),
    TariffRateRow("Autumn (October)", "Tier 3 (High-Use)", 30.46, 33.15),
)

DEFAULT_CUSTOMER_ARCHETYPES: tuple[CustomerArchetype, ...] = (
    CustomerArchetype(
        name="Coastal / Basin\nApartment (Zone 1)",
        short_label="Multi-Family (Zone 1)",
        climate_zone="Zone 1",
        baseline_allowance_kwh=350,
        kwh_2025=380.0,
        kwh_2026=460.0,
        bill_2025_usd=108.25,
        bill_2026_usd=147.10,
        rate_effect_usd=7.98,
        volume_effect_usd=28.25,
        tier_interaction_usd=2.62,
    ),
    CustomerArchetype(
        name="Central Basin / South LA\nPre-1980 SF (Zone 1)",
        short_label="Older SF Home (Zone 1)",
        climate_zone="Zone 1",
        baseline_allowance_kwh=350,
        kwh_2025=650.0,
        kwh_2026=765.0,
        bill_2025_usd=201.85,
        bill_2026_usd=257.65,
        rate_effect_usd=13.65,
        volume_effect_usd=37.10,
        tier_interaction_usd=5.05,
    ),
    CustomerArchetype(
        name="San Fernando Valley\nSuburban SF (Zone 2)",
        short_label="Valley SF (Zone 2)",
        climate_zone="Zone 2",
        baseline_allowance_kwh=500,
        kwh_2025=1100.0,
        kwh_2026=1550.0,
        bill_2025_usd=347.95,
        bill_2026_usd=546.50,
        rate_effect_usd=23.10,
        volume_effect_usd=160.85,
        tier_interaction_usd=14.60,
    ),
)


def build_tariff_schedule_table(
    schedule: tuple[TariffRateRow, ...] = DEFAULT_R1A_TARIFF_SCHEDULE,
) -> pd.DataFrame:
    """Build a tabular DataFrame of LADWP Schedule R-1A volumetric tariffs (2025 vs. 2026).

    Args:
        schedule: Sequence of ``TariffRateRow`` records.

    Returns:
        DataFrame with 2025/2026 tier rates and year-over-year absolute and percentage changes.
    """
    rows = [
        {
            "billing_season": r.billing_season,
            "rate_tier": r.rate_tier,
            "rate_2025_cents_kwh": r.rate_2025_cents_kwh,
            "rate_2026_cents_kwh": r.rate_2026_cents_kwh,
            "yoy_abs_change_cents_kwh": r.yoy_abs_change_cents_kwh,
            "yoy_pct_change": r.yoy_pct_change,
        }
        for r in schedule
    ]
    return pd.DataFrame(rows)


def compute_billing_decomposition(
    archetypes: tuple[CustomerArchetype, ...] = DEFAULT_CUSTOMER_ARCHETYPES,
) -> pd.DataFrame:
    """Compute three-factor Summer 2025 vs. Summer 2026 bill decomposition across customer archetypes.

    Verifies exact accounting identity ``delta_total == rate_amt + vol_amt + inter_amt``
    (within floating-point rounding tolerance) and derives percentage shares for
    base-rate, weather-volume, tier-interaction, and combined weather-plus-tier drivers.

    Args:
        archetypes: Sequence of ``CustomerArchetype`` definitions.

    Returns:
        DataFrame with one row per customer archetype and full decomposition metrics.
    """
    records: list[dict[str, object]] = []
    for arch in archetypes:
        delta_total = round(arch.bill_2026_usd - arch.bill_2025_usd, 2)
        component_sum = round(arch.rate_effect_usd + arch.volume_effect_usd + arch.tier_interaction_usd, 2)
        if abs(delta_total - component_sum) > 0.02:
            raise ValueError(
                f"Billing decomposition identity failed for {arch.short_label}: "
                f"delta={delta_total} != sum={component_sum}"
            )

        kwh_pct_change = round(100.0 * (arch.kwh_2026 - arch.kwh_2025) / arch.kwh_2025, 1)
        bill_pct_change = round(100.0 * delta_total / arch.bill_2025_usd, 1)
        rate_pct = round(100.0 * arch.rate_effect_usd / delta_total, 1)
        vol_pct = round(100.0 * arch.volume_effect_usd / delta_total, 1)
        inter_pct = round(100.0 - rate_pct - vol_pct, 1)
        weather_and_tier_pct = round(vol_pct + inter_pct, 1)

        records.append(
            {
                "name": arch.name,
                "short": arch.short_label,
                "climate_zone": arch.climate_zone,
                "baseline_allowance_kwh": arch.baseline_allowance_kwh,
                "kwh_2025": int(arch.kwh_2025),
                "kwh_2026": int(arch.kwh_2026),
                "pct_kwh": f"+{kwh_pct_change:.1f}%",
                "bill_2025": arch.bill_2025_usd,
                "bill_2026": arch.bill_2026_usd,
                "bill_pct_jump": bill_pct_change,
                "delta_total": delta_total,
                "rate_amt": arch.rate_effect_usd,
                "rate_pct": rate_pct,
                "vol_amt": arch.volume_effect_usd,
                "vol_pct": vol_pct,
                "inter_amt": arch.tier_interaction_usd,
                "inter_pct": inter_pct,
                "weather_and_tier_pct": weather_and_tier_pct,
            }
        )

    return pd.DataFrame(records)


def export_billing_tables(
    df_rates: pd.DataFrame,
    df_decomposition: pd.DataFrame,
    data_dir: Path,
) -> dict[str, Path]:
    """Export LADWP tariff schedule and household billing decomposition tables as CSVs.

    Args:
        df_rates: Tariff schedule DataFrame from ``build_tariff_schedule_table``.
        df_decomposition: Archetype decomposition DataFrame from ``compute_billing_decomposition``.
        data_dir: Output directory for CSV files.

    Returns:
        Mapping of logical table names to written CSV ``Path`` objects.
    """
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    rates_path = data_dir / "ladwp_schedule_r1a_rates.csv"
    decomp_path = data_dir / "billing_decomposition_2025_vs_2026.csv"

    df_rates.to_csv(rates_path, index=False)
    df_decomposition.to_csv(decomp_path, index=False)

    logger.info("Exported tariff schedule (%d rows) -> %s", len(df_rates), rates_path)
    logger.info("Exported billing decomposition (%d rows) -> %s", len(df_decomposition), decomp_path)
    return {
        "tariff_schedule": rates_path,
        "billing_decomposition": decomp_path,
    }
