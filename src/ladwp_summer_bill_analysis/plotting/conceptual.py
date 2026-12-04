"""Conceptual SVG & PNG diagrams illustrating Cooling/Heating Degree Days and rate tiers.

Generates three publication-grade diagrams:
  1. ``fig1_seasonal_temperature_trajectory`` (Seasonal Temperature Wave & Area Integrals)
  2. ``fig2_daily_degree_day_calculation``    (24-Hour Diurnal Cycle, Formulas & Worked Examples)
  3. ``fig3_building_equilibrium_and_rates``  (65°F Building Balance Point, HVAC Physics & Rate Tiers)
"""

from __future__ import annotations

import logging
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image

from ladwp_summer_bill_analysis.plotting.theme import ThemeName

logger = logging.getLogger(__name__)


def build_svg_defs(theme: ThemeName = "light") -> str:
    """Return shared SVG ``<defs>`` gradients, hatch patterns, and arrow markers.

    Args:
        theme: Color theme (``"light"`` or ``"dark"``).

    Returns:
        SVG ``<defs>...</defs>`` XML snippet.
    """
    if theme == "light":
        return """  <defs>
    <linearGradient id="cddGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#ef4444" stop-opacity="0.45"/>
      <stop offset="55%" stop-color="#f59e0b" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0.06"/>
    </linearGradient>
    <linearGradient id="hddGrad" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stop-color="#0284c7" stop-opacity="0.45"/>
      <stop offset="55%" stop-color="#06b6d4" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#06b6d4" stop-opacity="0.06"/>
    </linearGradient>
    <linearGradient id="neutralBandGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#10b981" stop-opacity="0.08"/>
      <stop offset="50%" stop-color="#10b981" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0.08"/>
    </linearGradient>

    <pattern id="cddHatch" width="10" height="10" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="10" stroke="#ea580c" stroke-width="1.2" stroke-opacity="0.22" />
    </pattern>
    <pattern id="hddHatch" width="10" height="10" patternTransform="rotate(-45 0 0)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="10" stroke="#0284c7" stroke-width="1.2" stroke-opacity="0.22" />
    </pattern>
    <pattern id="canvasGrid" width="25" height="25" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="25" y2="0" stroke="#f1f5f9" stroke-width="0.8"/>
      <line x1="0" y1="0" x2="0" y2="25" stroke="#f1f5f9" stroke-width="0.8"/>
    </pattern>

    <marker id="arrowCyan" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0284c7"/>
    </marker>
    <marker id="arrowAmber" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#ea580c"/>
    </marker>
    <marker id="arrowRed" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#dc2626"/>
    </marker>
    <marker id="arrowGreen" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669"/>
    </marker>
  </defs>"""
    return """  <defs>
    <linearGradient id="cddGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#ef4444" stop-opacity="0.65"/>
      <stop offset="55%" stop-color="#f59e0b" stop-opacity="0.40"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0.08"/>
    </linearGradient>
    <linearGradient id="hddGrad" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stop-color="#0284c7" stop-opacity="0.65"/>
      <stop offset="55%" stop-color="#06b6d4" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#06b6d4" stop-opacity="0.08"/>
    </linearGradient>
    <linearGradient id="neutralBandGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#10b981" stop-opacity="0.06"/>
      <stop offset="50%" stop-color="#10b981" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0.06"/>
    </linearGradient>

    <pattern id="cddHatch" width="10" height="10" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="10" stroke="#f97316" stroke-width="1.2" stroke-opacity="0.28" />
    </pattern>
    <pattern id="hddHatch" width="10" height="10" patternTransform="rotate(-45 0 0)" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="0" y2="10" stroke="#38bdf8" stroke-width="1.2" stroke-opacity="0.28" />
    </pattern>
    <pattern id="canvasGrid" width="25" height="25" patternUnits="userSpaceOnUse">
      <line x1="0" y1="0" x2="25" y2="0" stroke="#1e293b" stroke-width="0.7" stroke-opacity="0.55"/>
      <line x1="0" y1="0" x2="0" y2="25" stroke="#1e293b" stroke-width="0.7" stroke-opacity="0.55"/>
    </pattern>

    <marker id="arrowCyan" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8"/>
    </marker>
    <marker id="arrowAmber" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#f59e0b"/>
    </marker>
    <marker id="arrowRed" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#ef4444"/>
    </marker>
    <marker id="arrowGreen" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#10b981"/>
    </marker>
  </defs>"""


def create_seasonal_trajectory_svg(theme: ThemeName = "light") -> str:
    """Build Figure 1 SVG: Seasonal Temperature Trajectory & Degree-Day Area Integrals."""
    width, height = 1080, 334
    is_light = theme == "light"

    bg = "#ffffff" if is_light else "#0f1319"
    canvas_bg = "#ffffff" if is_light else "#0c1118"
    grid_line = "#e2e8f0" if is_light else "#1e293b"
    grid_text = "#64748b"
    curve_stroke = "#1e293b" if is_light else "#f8fafc"
    divider_line = "#cbd5e1" if is_light else "#334155"

    base_line = "#059669" if is_light else "#00f0ff"
    base_box_bg = "#ecfdf5" if is_light else "#082f49"
    base_box_stroke = "#059669" if is_light else "#00f0ff"
    base_box_text = "#065f46" if is_light else "#00f0ff"

    badge_90_bg = "#fef2f2" if is_light else "#221115"
    badge_90_stroke = "#ef4444"
    badge_90_text = "#991b1b" if is_light else "#fca5a5"

    badge_70_bg = "#fffbeb" if is_light else "#231a10"
    badge_70_stroke = "#d97706" if is_light else "#f59e0b"
    badge_70_text = "#92400e" if is_light else "#fcd34d"

    hdd_box_bg = "#f0f9ff" if is_light else "#081e36"
    hdd_box_stroke = "#0284c7"
    hdd_box_title = "#0369a1" if is_light else "#38bdf8"
    hdd_box_code = "#082f49" if is_light else "#e0f2fe"
    hdd_box_sub = "#075985" if is_light else "#93c5fd"

    cdd_box_bg = "#fff7ed" if is_light else "#2d120a"
    cdd_box_stroke = "#ea580c" if is_light else "#f97316"
    cdd_box_title = "#9a3412" if is_light else "#fb923c"
    cdd_box_code = "#7c2d12" if is_light else "#ffedd5"
    cdd_box_sub = "#7c2d12" if is_light else "#fdba74"

    bal_box_bg = "#ecfdf5" if is_light else "#06261c"
    bal_box_stroke = "#10b981"
    bal_box_title = "#065f46" if is_light else "#34d399"
    bal_box_sub = "#047857" if is_light else "#a7f3d0"

    peak_box_bg = "#fef2f2" if is_light else "#3b0808"
    peak_box_stroke = "#ef4444"
    peak_box_title = "#991b1b" if is_light else "#fca5a5"
    peak_box_val = "#7f1d1d" if is_light else "#ffffff"

    trop_box_bg = "#fffbeb" if is_light else "#241407"
    trop_box_stroke = "#d97706" if is_light else "#f59e0b"
    trop_box_title = "#92400e" if is_light else "#fcd34d"
    trop_box_val = "#78350f" if is_light else "#fde68a"
    trop_box_sub = "#78350f" if is_light else "#fed7aa"

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="100%" '
        f'style="background:{bg}; font-family:\'Inter\', -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif;">',
        build_svg_defs(theme),
        f'''  <g transform="translate(0, 0)">
    <rect x="0" y="0" width="1080" height="334" rx="6" fill="{canvas_bg}" stroke="none"/>
    <rect x="0" y="0" width="1080" height="334" rx="6" fill="url(#canvasGrid)"/>

    <line x1="56" y1="58" x2="910" y2="58" stroke="{grid_line}" stroke-width="1" stroke-dasharray="3,3"/>
    <text x="46" y="62" fill="{grid_text}" font-size="9.5" font-family="'JetBrains Mono', monospace" text-anchor="end">100°F</text>

    <line x1="56" y1="98" x2="910" y2="98" stroke="#ef4444" stroke-width="1.2" stroke-dasharray="4,4" stroke-opacity="0.75"/>
    <text x="46" y="102" fill="#ef4444" font-size="9.5" font-family="'JetBrains Mono', monospace" font-weight="600" text-anchor="end">90°F</text>
    <rect x="918" y="88" width="148" height="20" rx="4" fill="{badge_90_bg}" stroke="{badge_90_stroke}" stroke-width="0.9"/>
    <text x="992" y="101" fill="{badge_90_text}" font-size="8.5" font-weight="600" text-anchor="middle">Tmax ≥ 90°F Extreme Day</text>

    <line x1="56" y1="138" x2="910" y2="138" stroke="{grid_line}" stroke-width="1" stroke-dasharray="3,3"/>
    <text x="46" y="142" fill="{grid_text}" font-size="9.5" font-family="'JetBrains Mono', monospace" text-anchor="end">80°F</text>

    <line x1="56" y1="174" x2="910" y2="174" stroke="#d97706" stroke-width="1.2" stroke-dasharray="4,4" stroke-opacity="0.75"/>
    <text x="46" y="178" fill="#d97706" font-size="9.5" font-family="'JetBrains Mono', monospace" font-weight="600" text-anchor="end">70°F</text>
    <rect x="918" y="164" width="148" height="20" rx="4" fill="{badge_70_bg}" stroke="{badge_70_stroke}" stroke-width="0.9"/>
    <text x="992" y="177" fill="{badge_70_text}" font-size="8.5" font-weight="600" text-anchor="middle">Tmin ≥ 70°F Tropical Night</text>

    <rect x="56" y="190" width="854" height="16" fill="url(#neutralBandGrad)"/>

    <line x1="56" y1="198" x2="910" y2="198" stroke="{base_line}" stroke-width="2.2" stroke-dasharray="6,4"/>
    <text x="46" y="202" fill="{base_line}" font-size="10.5" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="end">65°F</text>
    <rect x="918" y="189" width="148" height="20" rx="4" fill="{base_box_bg}" stroke="{base_box_stroke}" stroke-width="1.1"/>
    <text x="992" y="202" fill="{base_box_text}" font-size="8.5" font-weight="700" text-anchor="middle">T_base = 65°F Balance</text>

    <line x1="56" y1="258" x2="910" y2="258" stroke="{grid_line}" stroke-width="1" stroke-dasharray="3,3"/>
    <text x="46" y="262" fill="{grid_text}" font-size="9.5" font-family="'JetBrains Mono', monospace" text-anchor="end">50°F</text>

    <line x1="340" y1="15" x2="340" y2="302" stroke="{divider_line}" stroke-width="1" stroke-dasharray="4,4" opacity="0.6"/>
    <line x1="530" y1="15" x2="530" y2="302" stroke="{divider_line}" stroke-width="1" stroke-dasharray="4,4" opacity="0.6"/>

    <path d="M 60 198 C 90 220, 115 282, 150 282 C 185 282, 200 232, 225 232 C 250 232, 270 274, 295 270 C 315 266, 330 218, 340 198 Z" fill="url(#hddGrad)"/>
    <path d="M 60 198 C 90 220, 115 282, 150 282 C 185 282, 200 232, 225 232 C 250 232, 270 274, 295 270 C 315 266, 330 218, 340 198 Z" fill="url(#hddHatch)"/>

    <path d="M 340 198 C 365 210, 410 210, 435 198 Z" fill="url(#hddGrad)" opacity="0.45"/>
    <path d="M 435 198 C 460 186, 505 186, 530 198 Z" fill="url(#cddGrad)" opacity="0.45"/>

    <path d="M 530 198 C 560 170, 585 110, 620 110 C 650 110, 670 168, 695 168 C 725 168, 755 46, 790 46 C 825 46, 840 162, 862 162 C 880 162, 892 106, 905 198 Z" fill="url(#cddGrad)"/>
    <path d="M 530 198 C 560 170, 585 110, 620 110 C 650 110, 670 168, 695 168 C 725 168, 755 46, 790 46 C 825 46, 840 162, 862 162 C 880 162, 892 106, 905 198 Z" fill="url(#cddHatch)"/>

    <path d="M 60 198 C 90 220, 115 282, 150 282 C 185 282, 200 232, 225 232 C 250 232, 270 274, 295 270 C 315 266, 330 218, 340 198 C 365 210, 410 210, 435 198 C 460 186, 505 186, 530 198 C 560 170, 585 110, 620 110 C 650 110, 670 168, 695 168 C 725 168, 755 46, 790 46 C 825 46, 840 162, 862 162 C 880 162, 892 106, 905 198"
          fill="none" stroke="{curve_stroke}" stroke-width="2.8" stroke-linecap="round"/>

    <g transform="translate(72, 34)">
      <rect x="0" y="0" width="246" height="78" rx="6" fill="{hdd_box_bg}" stroke="{hdd_box_stroke}" stroke-width="1.2"/>
      <text x="12" y="19" fill="{hdd_box_title}" font-size="11.5" font-weight="800" letter-spacing="0.3">HEATING DEGREE DAYS (HDD)</text>
      <text x="12" y="37" fill="{hdd_box_code}" font-size="10.5" font-family="'JetBrains Mono', monospace" font-weight="700">HDD = 65°F - T_mean</text>
      <text x="12" y="54" fill="{hdd_box_sub}" font-size="9.5">Outdoor temperature falls below 65°F:</text>
      <text x="12" y="67" fill="{hdd_box_sub}" font-size="9.5">Blue area = space heating energy demand</text>
    </g>
    <line x1="150" y1="198" x2="150" y2="275" stroke="{hdd_box_stroke}" stroke-width="1.8" marker-end="url(#arrowCyan)"/>
    <circle cx="150" cy="198" r="3" fill="{base_line}"/>
    <rect x="123" y="226" width="54" height="17" rx="3" fill="{hdd_box_bg}" stroke="{hdd_box_stroke}" stroke-width="0.9"/>
    <text x="150" y="238" fill="{hdd_box_title}" font-size="8.5" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">-ΔT HDD</text>

    <g transform="translate(352, 82)">
      <rect x="0" y="0" width="166" height="68" rx="6" fill="{bal_box_bg}" stroke="{bal_box_stroke}" stroke-width="1.1"/>
      <text x="12" y="18" fill="{bal_box_title}" font-size="10.5" font-weight="800">COMFORT BALANCE</text>
      <text x="12" y="34" fill="{bal_box_sub}" font-size="9.5" font-family="'JetBrains Mono', monospace">T_mean ≈ 65°F</text>
      <text x="12" y="48" fill="{bal_box_sub}" font-size="9">0 CDD / 0 HDD Accumulated</text>
      <text x="12" y="60" fill="{bal_box_sub}" font-size="9">No active heating or cooling</text>
    </g>
    <line x1="435" y1="150" x2="435" y2="190" stroke="{bal_box_stroke}" stroke-width="1.3" stroke-dasharray="3,2" marker-end="url(#arrowGreen)"/>

    <g transform="translate(548, 214)">
      <rect x="0" y="0" width="248" height="78" rx="6" fill="{cdd_box_bg}" stroke="{cdd_box_stroke}" stroke-width="1.2"/>
      <text x="12" y="19" fill="{cdd_box_title}" font-size="11.5" font-weight="800" letter-spacing="0.3">COOLING DEGREE DAYS (CDD)</text>
      <text x="12" y="37" fill="{cdd_box_code}" font-size="10.5" font-family="'JetBrains Mono', monospace" font-weight="700">CDD = T_mean - 65°F</text>
      <text x="12" y="54" fill="{cdd_box_sub}" font-size="9.5">Outdoor temperature rises above 65°F:</text>
      <text x="12" y="67" fill="{cdd_box_sub}" font-size="9.5">Orange area = A/C compressor load</text>
    </g>
    <line x1="620" y1="198" x2="620" y2="117" stroke="{cdd_box_stroke}" stroke-width="1.8" marker-end="url(#arrowAmber)"/>
    <circle cx="620" cy="198" r="3" fill="{base_line}"/>
    <rect x="593" y="148" width="54" height="17" rx="3" fill="{cdd_box_bg}" stroke="{cdd_box_stroke}" stroke-width="0.9"/>
    <text x="620" y="160" fill="{cdd_box_title}" font-size="8.5" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">+ΔT CDD</text>

    <g transform="translate(555, 18)">
      <rect x="0" y="0" width="186" height="48" rx="6" fill="{peak_box_bg}" stroke="{peak_box_stroke}" stroke-width="1.2"/>
      <text x="12" y="17" fill="{peak_box_title}" font-size="9.5" font-weight="800">EXTREME HEAT DOME PEAK</text>
      <text x="12" y="32" fill="{peak_box_val}" font-size="11" font-family="'JetBrains Mono', monospace" font-weight="800">Tmax = 103°F <tspan fill="{peak_box_title}" font-size="9" font-weight="600">(+23.5 CDD)</tspan></text>
      <text x="12" y="43" fill="{peak_box_title}" font-size="8.5">Intense afternoon solar heat gain</text>
    </g>
    <line x1="741" y1="42" x2="780" y2="46" stroke="{peak_box_stroke}" stroke-width="1.4" marker-end="url(#arrowRed)"/>
    <circle cx="790" cy="46" r="4.5" fill="{peak_box_stroke}" stroke="#ffffff" stroke-width="1.5"/>

    <g transform="translate(812, 220)">
      <rect x="0" y="0" width="196" height="66" rx="6" fill="{trop_box_bg}" stroke="{trop_box_stroke}" stroke-width="1.1"/>
      <text x="10" y="17" fill="{trop_box_title}" font-size="9.5" font-weight="800">TROPICAL NIGHT (Tmin ≥ 70°F)</text>
      <text x="10" y="33" fill="{trop_box_val}" font-size="10" font-family="'JetBrains Mono', monospace" font-weight="700">Overnight Low = 74°F</text>
      <text x="10" y="47" fill="{trop_box_sub}" font-size="8.5">Nocturnal cooling relief fails;</text>
      <text x="10" y="59" fill="{trop_box_sub}" font-size="8.5">forces 24-hour A/C operation</text>
    </g>
    <circle cx="862" cy="162" r="4" fill="{trop_box_stroke}" stroke="#ffffff" stroke-width="1.2"/>
    <line x1="862" y1="168" x2="862" y2="218" stroke="{trop_box_stroke}" stroke-width="1.3" stroke-dasharray="3,2" marker-end="url(#arrowAmber)"/>

    <g transform="translate(0, 304)">
      <line x1="56" y1="0" x2="910" y2="0" stroke="{divider_line}" stroke-width="1"/>
      <text x="195" y="19" fill="{hdd_box_title}" font-size="10" font-weight="700" text-anchor="middle">WINTER REGIME (HDD Dominant)</text>
      <text x="435" y="19" fill="{bal_box_title}" font-size="10" font-weight="700" text-anchor="middle">SHOULDER REGIME (Zero HVAC)</text>
      <text x="720" y="19" fill="{cdd_box_title}" font-size="10" font-weight="700" text-anchor="middle">SUMMER / AUTUMN REGIME (CDD Dominant &amp; Compound Heat)</text>
    </g>
  </g>
</svg>''',
    ]
    return "\n".join(svg)


def create_daily_calculation_svg(theme: ThemeName = "light") -> str:
    """Build Figure 2 SVG: 24-Hour Diurnal Cycle, Formulas & Worked Examples."""
    width, height = 1080, 236
    is_light = theme == "light"

    bg = "#ffffff" if is_light else "#0f1319"
    canvas_bg = "#f8fafc" if is_light else "#111827"
    curve_stroke = "#1e293b" if is_light else "#f8fafc"
    axis_line = "#cbd5e1" if is_light else "#334155"
    axis_text = "#64748b" if is_light else "#94a3b8"

    col1_title = "#475569" if is_light else "#94a3b8"
    base_line = "#059669" if is_light else "#00f0ff"
    base_box_bg = "#ecfdf5" if is_light else "#082f49"
    base_box_stroke = "#059669" if is_light else "#00f0ff"
    base_box_text = "#065f46" if is_light else "#00f0ff"

    mean_line = "#d97706" if is_light else "#f59e0b"
    mean_box_bg = "#fffbeb" if is_light else "#241407"
    mean_box_stroke = "#d97706" if is_light else "#f59e0b"
    mean_box_text = "#92400e" if is_light else "#fcd34d"

    tmax_box_bg = "#fef2f2" if is_light else "#3b0808"
    tmax_box_stroke = "#ef4444"
    tmax_box_text = "#991b1b" if is_light else "#fca5a5"
    tmin_text = "#0369a1" if is_light else "#7dd3fc"

    cdd_brack_bg = "#fff7ed" if is_light else "#2d120a"
    cdd_brack_stroke = "#ea580c" if is_light else "#f97316"
    cdd_brack_text = "#9a3412" if is_light else "#fed7aa"

    col2_title = "#0369a1" if is_light else "#38bdf8"
    step_label = "#1e293b" if is_light else "#cbd5e1"
    step_desc = "#64748b" if is_light else "#94a3b8"

    step1_box_bg = "#ffffff" if is_light else "#0c1118"
    step1_box_stroke = "#cbd5e1" if is_light else "#334155"
    step1_box_text = "#0f172a" if is_light else "#f8fafc"

    step2_cdd_bg = "#fff7ed" if is_light else "#2d120a"
    step2_cdd_stroke = "#ea580c" if is_light else "#f97316"
    step2_cdd_text = "#9a3412" if is_light else "#fdba74"

    step2_hdd_bg = "#f0f9ff" if is_light else "#081e36"
    step2_hdd_stroke = "#0284c7"
    step2_hdd_text = "#0369a1" if is_light else "#7dd3fc"

    exA_bg = "#fff7ed" if is_light else "#1c1213"
    exA_stroke = "#ea580c" if is_light else "#991b1b"
    exA_title = "#9a3412" if is_light else "#fca5a5"
    exA_text1 = "#431407" if is_light else "#e2e8f0"
    exA_text2 = "#7c2d12" if is_light else "#cbd5e1"
    exA_bar = "#c2410c" if is_light else "#7f1d1d"

    exB_bg = "#f0f9ff" if is_light else "#0c1928"
    exB_stroke = "#0284c7" if is_light else "#0369a1"
    exB_title = "#0369a1" if is_light else "#7dd3fc"
    exB_text1 = "#082f49" if is_light else "#e2e8f0"
    exB_text2 = "#075985" if is_light else "#cbd5e1"
    exB_bar = "#0284c7" if is_light else "#0369a1"

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="100%" '
        f'style="background:{bg}; font-family:\'Inter\', -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif;">',
        build_svg_defs(theme),
        f'''  <g transform="translate(0, 2)">
    <rect x="0" y="0" width="355" height="232" rx="6" fill="{canvas_bg}" stroke="none"/>
    <rect x="0" y="0" width="355" height="232" rx="6" fill="url(#canvasGrid)"/>
    <text x="16" y="22" fill="{col1_title}" font-size="10" font-weight="700" letter-spacing="0.4">24-HOUR DIURNAL TEMPERATURE PROFILE</text>

    <rect x="24" y="112" width="222" height="62" fill="url(#cddGrad)" opacity="0.45"/>
    <rect x="24" y="112" width="222" height="62" fill="url(#cddHatch)" opacity="0.5"/>

    <line x1="24" y1="174" x2="248" y2="174" stroke="{base_line}" stroke-width="1.8" stroke-dasharray="5,3"/>
    <rect x="252" y="164" width="90" height="19" rx="3" fill="{base_box_bg}" stroke="{base_box_stroke}" stroke-width="0.9"/>
    <text x="297" y="177" fill="{base_box_text}" font-size="8.5" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">Base = 65°F</text>

    <line x1="24" y1="112" x2="248" y2="112" stroke="{mean_line}" stroke-width="1.8" stroke-dasharray="4,3"/>
    <rect x="252" y="102" width="90" height="19" rx="3" fill="{mean_box_bg}" stroke="{mean_box_stroke}" stroke-width="0.9"/>
    <text x="297" y="115" fill="{mean_box_text}" font-size="8.5" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">Mean = 82°F</text>

    <path d="M 24 135 C 41 152, 54 162, 71 162 C 106 162, 136 62, 171 62 C 206 62, 228 120, 246 135"
          fill="none" stroke="{curve_stroke}" stroke-width="2.8" stroke-linecap="round"/>

    <circle cx="171" cy="62" r="4" fill="#ef4444" stroke="#ffffff" stroke-width="1.2"/>
    <rect x="126" y="34" width="90" height="20" rx="4" fill="{tmax_box_bg}" stroke="{tmax_box_stroke}" stroke-width="0.9"/>
    <text x="171" y="47" fill="{tmax_box_text}" font-size="9" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">Tmax = 96°F</text>

    <circle cx="71" cy="162" r="4" fill="#0284c7" stroke="#ffffff" stroke-width="1.2"/>
    <text x="71" y="191" fill="{tmin_text}" font-size="8.5" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">Tmin = 68°F</text>

    <line x1="171" y1="172" x2="171" y2="117" stroke="{mean_line}" stroke-width="1.8" marker-end="url(#arrowAmber)"/>
    <rect x="132" y="134" width="78" height="20" rx="4" fill="{cdd_brack_bg}" stroke="{cdd_brack_stroke}" stroke-width="1"/>
    <text x="171" y="147" fill="{cdd_brack_text}" font-size="9" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">+17.0 CDD</text>

    <line x1="24" y1="204" x2="248" y2="204" stroke="{axis_line}" stroke-width="1"/>
    <text x="71" y="219" fill="{axis_text}" font-size="8.5" text-anchor="middle">6 AM (Min)</text>
    <text x="171" y="219" fill="{axis_text}" font-size="8.5" text-anchor="middle">3 PM (Peak)</text>
    <text x="240" y="219" fill="{axis_text}" font-size="8.5" text-anchor="middle">12 AM</text>
  </g>

  <g transform="translate(365, 2)">
    <rect x="0" y="0" width="335" height="232" rx="6" fill="{canvas_bg}" stroke="none"/>
    <text x="16" y="22" fill="{col2_title}" font-size="10" font-weight="800" letter-spacing="0.4">STANDARD DAILY FORMULATION</text>

    <text x="16" y="46" fill="{step_label}" font-size="9.5" font-weight="600">Step 1: Daily Midpoint Temperature</text>
    <text x="16" y="60" fill="{step_desc}" font-size="8.5">Average the daily maximum and minimum observations:</text>
    <rect x="16" y="68" width="303" height="32" rx="5" fill="{step1_box_bg}" stroke="{step1_box_stroke}" stroke-width="1"/>
    <text x="167" y="88" fill="{step1_box_text}" font-size="11.5" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">T_mean = (Tmax + Tmin) / 2</text>

    <text x="16" y="122" fill="{step_label}" font-size="9.5" font-weight="600">Step 2: Positive Departure From 65°F Base</text>
    <text x="16" y="136" fill="{step_desc}" font-size="8.5">Each degree above or below 65°F equals 1 degree-day (≥ 0):</text>

    <rect x="16" y="146" width="303" height="34" rx="5" fill="{step2_cdd_bg}" stroke="{step2_cdd_stroke}" stroke-width="1"/>
    <text x="167" y="168" fill="{step2_cdd_text}" font-size="12" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">CDD65 = T_mean - 65°F</text>

    <rect x="16" y="186" width="303" height="34" rx="5" fill="{step2_hdd_bg}" stroke="{step2_hdd_stroke}" stroke-width="1"/>
    <text x="167" y="208" fill="{step2_hdd_text}" font-size="12" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">HDD65 = 65°F - T_mean</text>
  </g>

  <g transform="translate(710, 2)">
    <rect x="0" y="0" width="370" height="232" rx="6" fill="{canvas_bg}" stroke="none"/>
    <rect x="8" y="4" width="354" height="106" rx="6" fill="{exA_bg}" stroke="{exA_stroke}" stroke-width="1"/>
    <text x="20" y="24" fill="{exA_title}" font-size="10" font-weight="800" letter-spacing="0.3">EXAMPLE A: HOT SUMMER DAY (COOLING)</text>
    <text x="20" y="43" fill="{exA_text1}" font-size="9.5" font-family="'JetBrains Mono', monospace">Observed: Tmax = 96°F,  Tmin = 68°F</text>
    <text x="20" y="59" fill="{exA_text2}" font-size="9.5" font-family="'JetBrains Mono', monospace">T_mean  = (96 + 68) / 2 = 82.0°F</text>
    <rect x="20" y="70" width="330" height="28" rx="4" fill="{exA_bar}"/>
    <text x="185" y="88" fill="#ffffff" font-size="10" font-family="'JetBrains Mono', monospace" font-weight="800" text-anchor="middle">CDD65 = 82.0 - 65.0 = +17.0 °F-days</text>

    <g transform="translate(8, 118)">
      <rect x="0" y="0" width="354" height="106" rx="6" fill="{exB_bg}" stroke="{exB_stroke}" stroke-width="1"/>
      <text x="12" y="20" fill="{exB_title}" font-size="10" font-weight="800" letter-spacing="0.3">EXAMPLE B: COOL WINTER DAY (HEATING)</text>
      <text x="12" y="39" fill="{exB_text1}" font-size="9.5" font-family="'JetBrains Mono', monospace">Observed: Tmax = 60°F,  Tmin = 44°F</text>
      <text x="12" y="55" fill="{exB_text2}" font-size="9.5" font-family="'JetBrains Mono', monospace">T_mean  = (60 + 44) / 2 = 52.0°F</text>
      <rect x="12" y="66" width="330" height="28" rx="4" fill="{exB_bar}"/>
      <text x="177" y="84" fill="#ffffff" font-size="10" font-family="'JetBrains Mono', monospace" font-weight="800" text-anchor="middle">HDD65 = 65.0 - 52.0 = +13.0 °F-days</text>
    </g>
  </g>
</svg>''',
    ]
    return "\n".join(svg)


def create_building_equilibrium_svg(theme: ThemeName = "light") -> str:
    """Build Figure 3 SVG: 65°F Building Balance Point, HVAC Physics & LADWP Rate Tiers."""
    width, height = 1080, 236
    is_light = theme == "light"

    bg = "#ffffff" if is_light else "#0f1319"
    col_bg = "#f8fafc" if is_light else "#111827"

    col1_title = "#065f46" if is_light else "#34d399"
    bldg_wall_fill = "#ffffff" if is_light else "#1e293b"
    bldg_wall_stroke = "#cbd5e1" if is_light else "#334155"

    indoor_box_bg = "#ecfdf5" if is_light else "#06261c"
    indoor_box_stroke = "#10b981"
    indoor_box_title = "#065f46" if is_light else "#34d399"
    indoor_box_val = "#047857" if is_light else "#a7f3d0"

    gain_box_bg = "#fef2f2" if is_light else "#3b0808"
    gain_box_stroke = "#f87171" if is_light else "#ef4444"
    gain_box_title = "#991b1b" if is_light else "#fca5a5"
    gain_box_val = "#7f1d1d" if is_light else "#fecaca"

    amb_text = "#075985" if is_light else "#7dd3fc"
    sub_note = "#64748b" if is_light else "#94a3b8"

    col2_title = "#0369a1" if is_light else "#38bdf8"
    step_label = "#1e293b" if is_light else "#cbd5e1"
    step_desc = "#64748b" if is_light else "#94a3b8"

    law_box_bg = "#ffffff" if is_light else "#0c1118"
    law_box_stroke = "#cbd5e1" if is_light else "#334155"
    law_box_text = "#0f172a" if is_light else "#f8fafc"

    hvac_box_bg = "#fff7ed" if is_light else "#2d120a"
    hvac_box_stroke = "#ea580c" if is_light else "#f97316"
    hvac_box_text = "#9a3412" if is_light else "#fdba74"

    col3_title = "#9a3412" if is_light else "#fb923c"
    col3_sub = "#64748b" if is_light else "#94a3b8"

    t1_bg = "#ffffff" if is_light else "#0c1824"
    t1_stroke = "#cbd5e1" if is_light else "#334155"
    t1_title = "#1e293b" if is_light else "#cbd5e1"
    t1_sub = "#64748b" if is_light else "#94a3b8"
    t1_price = "#0f172a" if is_light else "#ffffff"

    t2_bg = "#fffbeb" if is_light else "#241407"
    t2_stroke = "#f59e0b"
    t2_title = "#b45309" if is_light else "#fcd34d"
    t2_sub = "#78350f" if is_light else "#fde68a"
    t2_price = "#78350f" if is_light else "#ffffff"

    t3_bg = "#fef2f2" if is_light else "#3b0808"
    t3_stroke = "#ef4444"
    t3_title = "#b91c1c" if is_light else "#fca5a5"
    t3_sub = "#7f1d1d" if is_light else "#fecaca"
    t3_price = "#7f1d1d" if is_light else "#ffffff"

    tier_footer = "#ea580c" if is_light else "#fdba74"

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="100%" '
        f'style="background:{bg}; font-family:\'Inter\', -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif;">',
        build_svg_defs(theme),
        f'''  <g transform="translate(0, 2)">
    <rect x="0" y="0" width="355" height="232" rx="6" fill="{col_bg}" stroke="none"/>
    <text x="16" y="22" fill="{col1_title}" font-size="10" font-weight="800" letter-spacing="0.4">WHY 65°F? THE BUILDING BALANCE POINT</text>

    <g transform="translate(37, 36)">
      <polygon points="140,4 20,44 260,44" fill="{bldg_wall_fill}" stroke="{bldg_wall_stroke}" stroke-width="1.4"/>
      <rect x="30" y="44" width="220" height="116" rx="4" fill="{bldg_wall_fill}" stroke="{bldg_wall_stroke}" stroke-width="1.4"/>

      <rect x="48" y="56" width="184" height="40" rx="5" fill="{indoor_box_bg}" stroke="{indoor_box_stroke}" stroke-width="1.1"/>
      <text x="140" y="73" fill="{indoor_box_title}" font-size="10.5" font-weight="800" text-anchor="middle">Indoor Comfort Setpoint = 70°F</text>
      <text x="140" y="87" fill="{indoor_box_val}" font-size="8.5" text-anchor="middle">Target interior temperature (ASHRAE 55)</text>

      <rect x="48" y="104" width="184" height="44" rx="5" fill="{gain_box_bg}" stroke="{gain_box_stroke}" stroke-width="1"/>
      <text x="140" y="120" fill="{gain_box_title}" font-size="9.5" font-weight="700" text-anchor="middle">+5°F Internal Gains (q_int)</text>
      <text x="140" y="133" fill="{gain_box_val}" font-size="8.5" text-anchor="middle">Occupants + lighting + appliances + plugs</text>
    </g>

    <text x="177" y="196" fill="{amb_text}" font-size="10" font-weight="700" text-anchor="middle">Outdoor Ambient = 65°F (Balance Point)</text>
    <text x="177" y="210" fill="{sub_note}" font-size="8.5" text-anchor="middle">65°F Ambient + 5°F Internal Gains = 70°F Interior</text>
    <text x="177" y="222" fill="{indoor_box_title}" font-size="8.5" font-weight="700" text-anchor="middle">→ No mechanical cooling or heating required</text>
  </g>

  <g transform="translate(365, 2)">
    <rect x="0" y="0" width="335" height="232" rx="6" fill="{col_bg}" stroke="none"/>
    <text x="16" y="22" fill="{col2_title}" font-size="10" font-weight="800" letter-spacing="0.4">THERMODYNAMICS: CDD TO ELECTRICITY</text>

    <text x="16" y="46" fill="{step_label}" font-size="9.5" font-weight="600">1. Thermal Envelope Heat Transfer (Fourier's Law)</text>
    <text x="16" y="60" fill="{step_desc}" font-size="8.5">Heat enters building proportional to temperature difference:</text>
    <rect x="16" y="68" width="303" height="30" rx="5" fill="{law_box_bg}" stroke="{law_box_stroke}" stroke-width="1"/>
    <text x="167" y="88" fill="{law_box_text}" font-size="11" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">Q_gain = UA · (T_outdoor - T_indoor)</text>

    <text x="16" y="118" fill="{step_label}" font-size="9.5" font-weight="600">2. HVAC Electricity Workload (kWh)</text>
    <text x="16" y="132" fill="{step_desc}" font-size="8.5">Daily CDD accumulation directly drives compressor runtime:</text>
    <rect x="16" y="140" width="303" height="34" rx="5" fill="{hvac_box_bg}" stroke="{hvac_box_stroke}" stroke-width="1"/>
    <text x="167" y="161" fill="{hvac_box_text}" font-size="11" font-family="'JetBrains Mono', monospace" font-weight="700" text-anchor="middle">kWh_cool ∝ ∑ CDD65 · UA / COP</text>

    <g transform="translate(16, 184)">
      <text x="0" y="12" fill="{step_desc}" font-size="8.5"><tspan font-weight="700" fill="{step_label}">UA:</tspan> Building Envelope Conductance (Btu/hr-°F)</text>
      <text x="0" y="25" fill="{step_desc}" font-size="8.5"><tspan font-weight="700" fill="{step_label}">COP:</tspan> Heat Pump Coefficient of Performance (efficiency)</text>
      <text x="0" y="38" fill="{step_desc}" font-size="8.5"><tspan font-weight="700" fill="{step_label}">CDD65:</tspan> Driving climate thermal force (°F-days)</text>
    </g>
  </g>

  <g transform="translate(710, 2)">
    <rect x="0" y="0" width="370" height="232" rx="6" fill="{col_bg}" stroke="none"/>
    <text x="16" y="22" fill="{col3_title}" font-size="10" font-weight="800" letter-spacing="0.4">INVERTED RATE TIER MULTIPLIER</text>
    <text x="354" y="22" fill="{col3_sub}" font-size="8.5" text-anchor="end">LADWP Schedule R-1A</text>

    <g transform="translate(16, 36)">
      <rect x="0" y="0" width="338" height="46" rx="5" fill="{t1_bg}" stroke="{t1_stroke}" stroke-width="1"/>
      <text x="12" y="18" fill="{t1_title}" font-size="10" font-weight="700">Tier 1: Baseline Allowance</text>
      <text x="12" y="34" fill="{t1_sub}" font-size="8.5">Covers essential lighting &amp; base plug loads</text>
      <text x="326" y="29" fill="{t1_price}" font-size="13" font-family="'JetBrains Mono', monospace" font-weight="800" text-anchor="end">26.41 ¢/kWh</text>
    </g>

    <g transform="translate(16, 90)">
      <rect x="0" y="0" width="338" height="46" rx="5" fill="{t2_bg}" stroke="{t2_stroke}" stroke-width="1"/>
      <text x="12" y="18" fill="{t2_title}" font-size="10" font-weight="700">Tier 2: Intermediate (+22.2%)</text>
      <text x="12" y="34" fill="{t2_sub}" font-size="8.5">Initial space cooling electricity load</text>
      <text x="326" y="29" fill="{t2_price}" font-size="13" font-family="'JetBrains Mono', monospace" font-weight="800" text-anchor="end">32.27 ¢/kWh</text>
    </g>

    <g transform="translate(16, 144)">
      <rect x="0" y="0" width="338" height="46" rx="5" fill="{t3_bg}" stroke="{t3_stroke}" stroke-width="1.2"/>
      <text x="12" y="18" fill="{t3_title}" font-size="10" font-weight="700">Tier 3: High-Use (+55.1%)</text>
      <text x="12" y="34" fill="{t3_sub}" font-size="8.5">Prolonged multi-day heatwave penalty</text>
      <text x="326" y="29" fill="{t3_price}" font-size="13" font-family="'JetBrains Mono', monospace" font-weight="800" text-anchor="end">40.97 ¢/kWh</text>
    </g>

    <text x="185" y="214" fill="{tier_footer}" font-size="8.5" font-weight="600" text-anchor="middle">Extreme CDD anomalies push A/C usage into Tiers 2 &amp; 3</text>
  </g>
</svg>''',
    ]
    return "\n".join(svg)


def rasterize_svg_to_png(svg_path: Path, png_path: Path, svg_width: int, svg_height: int) -> Path | None:
    """Rasterize an SVG diagram to a cropped retina PNG when a renderer is available.

    Supports macOS QuickLook (``qlmanage``) and ``rsvg-convert``. If neither
    system binary is installed, logs a warning and returns ``None`` while leaving
    the vector SVG intact.

    Args:
        svg_path: Source SVG file path.
        png_path: Destination PNG file path.
        svg_width: Intrinsic SVG viewBox width in pixels.
        svg_height: Intrinsic SVG viewBox height in pixels.

    Returns:
        Path to the rendered PNG, or ``None`` if no SVG rasterizer is installed.
    """
    if shutil.which("rsvg-convert"):
        subprocess.run(
            ["rsvg-convert", "-w", "2320", "-o", str(png_path), str(svg_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        logger.info("Rendered PNG via rsvg-convert -> %s", png_path)
        return png_path

    if shutil.which("qlmanage"):
        with tempfile.TemporaryDirectory() as tmp_dir:
            subprocess.run(
                ["qlmanage", "-t", "-s", "2320", "-o", tmp_dir, str(svg_path)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            tmp_png = Path(tmp_dir) / f"{svg_path.name}.png"
            if not tmp_png.exists():
                raise FileNotFoundError(f"QuickLook did not produce expected file {tmp_png}")
            with Image.open(tmp_png) as img:
                w, h = img.size
                target_h = int(round(w * (svg_height / svg_width)))
                top = max(0, (h - target_h) // 2)
                cropped = img.crop((0, top, w, top + target_h))
                cropped.save(png_path)
                logger.info("Rendered cropped retina PNG (%dx%d) -> %s", cropped.size[0], cropped.size[1], png_path)
        return png_path

    logger.warning(
        "Neither 'rsvg-convert' nor macOS 'qlmanage' found on PATH; skipping PNG rasterization for %s (SVG saved).",
        svg_path.name,
    )
    return None


def generate_conceptual_diagrams(
    figures_dir: Path,
    theme: ThemeName = "light",
    render_png: bool = True,
) -> list[Path]:
    """Write all three conceptual degree-day & tariff diagrams (SVG + optional PNG).

    Args:
        figures_dir: Output directory for figures.
        theme: Color theme (``"light"`` or ``"dark"``). Defaults to ``"light"``.
        render_png: If ``True``, rasterize each SVG to a high-resolution PNG.

    Returns:
        List of all written SVG and PNG file paths.
    """
    figures_dir = Path(figures_dir)
    figures_dir.mkdir(parents=True, exist_ok=True)

    specs: dict[str, tuple[str, int, int]] = {
        "fig1_seasonal_temperature_trajectory": (create_seasonal_trajectory_svg(theme), 1080, 334),
        "fig2_daily_degree_day_calculation": (create_daily_calculation_svg(theme), 1080, 236),
        "fig3_building_equilibrium_and_rates": (create_building_equilibrium_svg(theme), 1080, 236),
    }

    written: list[Path] = []
    for name, (svg_content, width, height) in specs.items():
        svg_path = figures_dir / f"{name}.svg"
        svg_path.write_text(svg_content, encoding="utf-8")
        written.append(svg_path)
        logger.info("Saved %s SVG -> %s", theme, svg_path)

        if render_png:
            png_path = figures_dir / f"{name}.png"
            rendered = rasterize_svg_to_png(svg_path, png_path, width, height)
            if rendered is not None:
                written.append(rendered)

    return written
