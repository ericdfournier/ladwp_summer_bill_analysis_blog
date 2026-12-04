"""Visualization of LADWP residential electricity bill decomposition (Summer 2025 vs. 2026)."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ladwp_summer_bill_analysis.plotting.theme import ThemeName, apply_matplotlib_theme

logger = logging.getLogger(__name__)


def plot_billing_decomposition(
    df_billing: pd.DataFrame,
    output_path: Path,
    theme: ThemeName = "light",
    dpi: int = 300,
) -> Path:
    """Render the two-panel household electricity billing decomposition chart.

    Panel A compares Summer 2025 vs. Summer 2026 monthly bills across three
    residential archetypes. Panel B presents the stacked three-factor
    decomposition into base rate tariff adjustments, weather-driven volumetric
    consumption, and inverted block tier progression.

    Args:
        df_billing: DataFrame produced by ``compute_billing_decomposition``.
        output_path: Destination PNG path.
        theme: Color theme (``"light"`` or ``"dark"``). Defaults to ``"light"``.
        dpi: Output resolution in DPI. Defaults to 300.

    Returns:
        Path to the saved PNG figure.
    """
    palette = apply_matplotlib_theme(theme=theme, dpi=dpi)
    is_light = theme == "light"
    scenarios = df_billing.to_dict(orient="records")

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(14, 5.8), gridspec_kw={"width_ratios": [1.1, 1.3]}
    )

    x = np.arange(len(scenarios))
    bar_width = 0.32

    color_2025 = "#0284c7"
    color_2026 = "#dc2626"
    edge_2025 = "#0369a1" if is_light else "#38bdf8"
    edge_2026 = "#b91c1c" if is_light else "#f87171"

    ax1.bar(
        x - bar_width / 2,
        [s["bill_2025"] for s in scenarios],
        width=bar_width,
        color=color_2025,
        edgecolor=edge_2025,
        linewidth=1,
        label="Summer 2025 Monthly Bill",
    )
    ax1.bar(
        x + bar_width / 2,
        [s["bill_2026"] for s in scenarios],
        width=bar_width,
        color=color_2026,
        edgecolor=edge_2026,
        linewidth=1,
        label="Summer 2026 Monthly Bill",
    )

    for i, s in enumerate(scenarios):
        lbl_2025_col = "#0369a1" if is_light else "#7dd3fc"
        lbl_2026_col = "#b91c1c" if is_light else "#fca5a5"
        ax1.text(
            i - bar_width / 2,
            s["bill_2025"] + 8,
            f"${s['bill_2025']:.2f}\n({int(s['kwh_2025'])} kWh)",
            ha="center",
            va="bottom",
            fontsize=8.5,
            color=lbl_2025_col,
            fontweight="bold",
        )
        ax1.text(
            i + bar_width / 2,
            s["bill_2026"] + 8,
            f"${s['bill_2026']:.2f}\n({int(s['kwh_2026'])} kWh)",
            ha="center",
            va="bottom",
            fontsize=8.5,
            color=lbl_2026_col,
            fontweight="bold",
        )

        pct_jump = ((s["bill_2026"] - s["bill_2025"]) / s["bill_2025"]) * 100.0
        box_face = "#ffffff" if is_light else "#1f2937"
        box_edge = "#d97706" if is_light else "#facc15"
        box_text = "#92400e" if is_light else "#facc15"

        ax1.annotate(
            f"+{pct_jump:.1f}%\n(+${s['delta_total']:.2f})",
            xy=(i + bar_width / 2, s["bill_2026"] * 0.55),
            xytext=(i, s["bill_2026"] * 0.60),
            ha="center",
            va="center",
            fontsize=9,
            fontweight="bold",
            color=box_text,
            bbox=dict(boxstyle="round,pad=0.25", facecolor=box_face, edgecolor=box_edge, alpha=0.95, lw=1.2),
        )

    ax1.set_title("A. Monthly Electricity Bill Impact (2025 vs. 2026)", fontweight="bold", pad=12)
    ax1.set_ylabel("Monthly Electricity Bill ($ / Month)")
    ax1.set_xticks(x)
    ax1.set_xticklabels([s["name"] for s in scenarios], fontsize=9)
    ax1.set_ylim(0, 650)
    ax1.grid(True, linestyle="--", alpha=0.45, axis="y")
    ax1.legend(loc="upper left", framealpha=0.95, fontsize=8.5)

    # Subplot 2: Stacked three-factor decomposition
    rate_amts = [s["rate_amt"] for s in scenarios]
    vol_amts = [s["vol_amt"] for s in scenarios]
    inter_amts = [s["inter_amt"] for s in scenarios]

    col_rate = "#0284c7"
    col_vol = "#ea580c"
    col_inter = "#9333ea" if is_light else "#a855f7"
    edge_rate = "#0369a1" if is_light else "#38bdf8"
    edge_vol = "#c2410c" if is_light else "#fb923c"
    edge_inter = "#7e22ce" if is_light else "#c084fc"

    ax2.bar(
        x, rate_amts, width=0.48, color=col_rate, edgecolor=edge_rate, linewidth=1,
        label="Base Rate Increase (Pass-through Adjustments)",
    )
    ax2.bar(
        x, vol_amts, width=0.48, bottom=rate_amts, color=col_vol, edgecolor=edge_vol, linewidth=1,
        label="Weather-Driven Consumption (Physical CDD Load)",
    )
    bottom_inter = [r + v for r, v in zip(rate_amts, vol_amts)]
    ax2.bar(
        x, inter_amts, width=0.48, bottom=bottom_inter, color=col_inter, edgecolor=edge_inter, linewidth=1,
        label="Tier Multiplier Interaction (High-Cost Brackets)",
    )

    for i, s in enumerate(scenarios):
        tot = s["delta_total"]
        if s["rate_amt"] > 10:
            ax2.text(
                i, s["rate_amt"] / 2, f"${s['rate_amt']:.2f}\n({s['rate_pct']:.1f}%)",
                ha="center", va="center", fontsize=8, color="#ffffff", fontweight="bold",
            )
        else:
            ax2.text(
                i, s["rate_amt"] / 2, f"${s['rate_amt']:.1f} ({s['rate_pct']:.0f}%)",
                ha="center", va="center", fontsize=7.5, color="#ffffff", fontweight="bold",
            )

        ax2.text(
            i, s["rate_amt"] + s["vol_amt"] / 2, f"${s['vol_amt']:.2f}\n({s['vol_pct']:.1f}%)",
            ha="center", va="center", fontsize=8.5, color="#ffffff", fontweight="bold",
        )

        if s["inter_amt"] > 6:
            ax2.text(
                i,
                s["rate_amt"] + s["vol_amt"] + s["inter_amt"] / 2,
                f"${s['inter_amt']:.2f} ({s['inter_pct']:.1f}%)",
                ha="center",
                va="center",
                fontsize=8,
                color="#ffffff",
                fontweight="bold",
            )

        top_tot_col = "#0f172a" if is_light else "#ffd60a"
        ax2.text(
            i,
            tot + 6,
            f"Total Jump: +${tot:.2f}\n(Weather & Tiers: {s['vol_pct'] + s['inter_pct']:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=top_tot_col,
        )

    ax2.set_title("B. Mathematical Decomposition of Billing Increase ($)", fontweight="bold", pad=12)
    ax2.set_ylabel("Dollar Increase in Monthly Bill ($ / Month)")
    ax2.set_xticks(x)
    ax2.set_xticklabels([s["short"] for s in scenarios], fontsize=9)
    ax2.set_ylim(0, 240)
    ax2.grid(True, linestyle="--", alpha=0.45, axis="y")
    ax2.legend(loc="upper left", framealpha=0.95, fontsize=8.5)

    title_col = "#0f172a" if is_light else "#f8fafc"
    fig.suptitle(
        "Decomposition of Extreme Heat Billing Impacts: Base Tariff Hikes vs. Weather-Driven Consumption & Tier Progression",
        fontsize=12,
        fontweight="bold",
        y=0.98,
        color=title_col,
    )

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=dpi, facecolor=palette.bg_color, edgecolor=palette.bg_color)
    plt.close(fig)
    logger.info("Saved %s billing decomposition figure -> %s", theme, output_path)
    return output_path
