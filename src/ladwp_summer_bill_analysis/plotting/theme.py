"""Shared light and dark color palettes and Matplotlib rcParams helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ThemeName = Literal["light", "dark"]


@dataclass(frozen=True)
class ThemePalette:
    """Color tokens for publication-grade light and dark figure themes."""

    name: ThemeName
    bg_color: str
    panel_bg: str
    text_color: str
    muted_text: str
    grid_color: str
    accent_cyan: str
    accent_green: str
    accent_orange: str
    accent_red: str
    accent_purple: str
    accent_yellow: str
    neigh_boundary_color: str
    city_boundary_color: str
    label_color: str
    label_stroke: str
    cell_edge: str
    box_bg: str
    rolling_color: str


LIGHT_PALETTE = ThemePalette(
    name="light",
    bg_color="#ffffff",
    panel_bg="#ffffff",
    text_color="#0f172a",
    muted_text="#64748b",
    grid_color="#cbd5e1",
    accent_cyan="#0284c7",
    accent_green="#059669",
    accent_orange="#ea580c",
    accent_red="#dc2626",
    accent_purple="#9333ea",
    accent_yellow="#ca8a04",
    neigh_boundary_color="#64748b",
    city_boundary_color="#0f172a",
    label_color="#0f172a",
    label_stroke="#ffffff",
    cell_edge="#cbd5e1",
    box_bg="#ffffff",
    rolling_color="#1e293b",
)

DARK_PALETTE = ThemePalette(
    name="dark",
    bg_color="#0f1319",
    panel_bg="#181f2a",
    text_color="#e5e7eb",
    muted_text="#9ca3af",
    grid_color="#2c384a",
    accent_cyan="#00f0ff",
    accent_green="#10b981",
    accent_orange="#f59e0b",
    accent_red="#ef4444",
    accent_purple="#a855f7",
    accent_yellow="#facc15",
    neigh_boundary_color="#374151",
    city_boundary_color="#4b5563",
    label_color="#ffffff",
    label_stroke="#0f1319",
    cell_edge="#2c384a",
    box_bg="#0f1319",
    rolling_color="#ffffff",
)


def get_palette(theme: ThemeName = "light") -> ThemePalette:
    """Return the ``ThemePalette`` corresponding to ``theme`` (``'light'`` or ``'dark'``).

    Args:
        theme: Theme identifier (``"light"`` or ``"dark"``).

    Returns:
        Matching ``ThemePalette`` instance.
    """
    return LIGHT_PALETTE if theme == "light" else DARK_PALETTE


def apply_matplotlib_theme(theme: ThemeName = "light", dpi: int = 300) -> ThemePalette:
    """Apply consistent Matplotlib typography and theme rcParams and return the palette.

    Args:
        theme: Theme identifier (``"light"`` or ``"dark"``).
        dpi: Figure output resolution in dots per inch.

    Returns:
        Active ``ThemePalette`` instance.
    """
    palette = get_palette(theme)
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.size": 10,
            "axes.titlesize": 11,
            "axes.labelsize": 10,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "figure.titlesize": 13,
            "figure.dpi": dpi,
            "figure.facecolor": palette.bg_color,
            "figure.edgecolor": palette.bg_color,
            "axes.facecolor": palette.panel_bg,
            "axes.edgecolor": palette.grid_color,
            "axes.labelcolor": palette.text_color,
            "axes.titlecolor": palette.text_color,
            "xtick.color": palette.text_color,
            "ytick.color": palette.text_color,
            "text.color": palette.text_color,
            "grid.color": palette.grid_color,
            "legend.facecolor": palette.panel_bg,
            "legend.edgecolor": palette.grid_color,
            "legend.labelcolor": palette.text_color,
        }
    )
    return palette
