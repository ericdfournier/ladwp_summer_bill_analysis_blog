"""Configuration constants and path resolution for the LADWP Summer Bill Analysis pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# External API endpoints
ACIS_GRID_DATA_URL: str = "https://data.rcc-acis.org/GridData"
CENSUS_TIGERWEB_PLACE_URL: str = (
    "https://tigerweb.geo.census.gov/arcgis/rest/services/"
    "TIGERweb/Places_CouSub_ConCity_SubMCD/MapServer/4/query"
)
LA_GEOHUB_NEIGHBORHOODS_URL: str = (
    "https://services5.arcgis.com/7nsPwEMP38bSkCjy/arcgis/rest/services/"
    "LA_Times_City_Neighborhood_Boundaries/FeatureServer/0/query"
)

# Default climatological parameters
DEFAULT_START_YEAR: int = 1950
DEFAULT_END_YEAR: int = 2026
DEFAULT_TARGET_YEAR: int = 2026
DEFAULT_SEASON_MONTHS: tuple[int, ...] = (8, 9, 10)
DEFAULT_DEGREE_DAY_BASE_F: float = 65.0
WMO_BASELINE_YEARS: tuple[int, int] = (1981, 2010)
MODERN_BASELINE_YEARS: tuple[int, int] = (1991, 2020)

# Compound heatwave threshold grids (°F)
DEFAULT_DAY_THRESHOLDS_F: tuple[int, ...] = (85, 90, 95, 100, 105)
DEFAULT_NIGHT_THRESHOLDS_F: tuple[int, ...] = (65, 68, 70, 72, 75)

# Sub-region ordering used across tables and visualizations
SUBREGION_ORDER: tuple[str, ...] = (
    "San Fernando Valley",
    "Eastside / Northeast LA",
    "Central / Mid-City",
    "South Los Angeles",
    "Westside / Coastal",
    "Harbor",
)

# Canonical 14 neighborhood map labels (spatial CDD maps)
SPATIAL_MAP_ANCHORS: tuple[dict[str, object], ...] = (
    {"name": "Sylmar", "lat": 34.3066, "lon": -118.4445, "ha": "center", "va": "center", "size": 8.0},
    {"name": "Chatsworth", "lat": 34.2682, "lon": -118.5949, "ha": "center", "va": "center", "size": 8.0},
    {"name": "Van Nuys", "lat": 34.1975, "lon": -118.4618, "ha": "center", "va": "center", "size": 8.0},
    {"name": "North Hollywood", "lat": 34.1777, "lon": -118.3766, "ha": "center", "va": "center", "size": 8.0},
    {"name": "Pacific Palisades", "lat": 34.0791, "lon": -118.5575, "ha": "center", "va": "center", "size": 7.5},
    {"name": "Brentwood", "lat": 34.0857, "lon": -118.4968, "ha": "center", "va": "center", "size": 7.5},
    {"name": "Hollywood", "lat": 34.0976, "lon": -118.3354, "ha": "center", "va": "center", "size": 8.0},
    {"name": "Koreatown", "lat": 34.0651, "lon": -118.3006, "ha": "center", "va": "center", "size": 7.5},
    {"name": "Downtown", "lat": 34.0391, "lon": -118.2598, "ha": "right", "va": "center", "size": 8.0},
    {"name": "Boyle Heights", "lat": 34.0397, "lon": -118.1997, "ha": "left", "va": "center", "size": 8.0},
    {"name": "Venice", "lat": 33.9871, "lon": -118.4605, "ha": "center", "va": "center", "size": 8.0},
    {"name": "South Los Angeles", "lat": 33.9889, "lon": -118.2943, "ha": "center", "va": "center", "size": 8.0},
    {"name": "Wilmington", "lat": 33.7865, "lon": -118.2528, "ha": "center", "va": "center", "size": 7.5},
    {"name": "San Pedro", "lat": 33.7444, "lon": -118.2971, "ha": "center", "va": "center", "size": 8.0},
)

# Calibrated map labels avoiding collisions with exemplar grid cell markers
HEATWAVE_MAP_ANCHORS: tuple[dict[str, object], ...] = (
    {"name": "Sylmar", "lat": 34.312, "lon": -118.445, "ha": "center", "va": "bottom", "size": 7.5},
    {"name": "Chatsworth", "lat": 34.268, "lon": -118.605, "ha": "right", "va": "center", "size": 7.5},
    {"name": "Van Nuys", "lat": 34.208, "lon": -118.462, "ha": "center", "va": "bottom", "size": 7.5},
    {"name": "North Hollywood", "lat": 34.170, "lon": -118.375, "ha": "center", "va": "top", "size": 7.5},
    {"name": "Pacific Palisades", "lat": 34.050, "lon": -118.545, "ha": "center", "va": "top", "size": 7.0},
    {"name": "Brentwood", "lat": 34.095, "lon": -118.475, "ha": "center", "va": "bottom", "size": 7.0},
    {"name": "Hollywood", "lat": 34.108, "lon": -118.330, "ha": "center", "va": "bottom", "size": 7.5},
    {"name": "Koreatown", "lat": 34.065, "lon": -118.305, "ha": "right", "va": "center", "size": 7.0},
    {"name": "Downtown", "lat": 34.045, "lon": -118.232, "ha": "left", "va": "center", "size": 7.5},
    {"name": "Boyle Heights", "lat": 34.028, "lon": -118.195, "ha": "center", "va": "top", "size": 7.5},
    {"name": "Venice", "lat": 33.985, "lon": -118.465, "ha": "right", "va": "center", "size": 7.5},
    {"name": "South Los Angeles", "lat": 33.965, "lon": -118.295, "ha": "center", "va": "top", "size": 7.5},
    {"name": "Wilmington", "lat": 33.798, "lon": -118.255, "ha": "center", "va": "bottom", "size": 7.0},
    {"name": "San Pedro", "lat": 33.722, "lon": -118.297, "ha": "center", "va": "top", "size": 7.5},
)


def default_repo_root() -> Path:
    """Resolve the repository root directory from the installed package location.

    Returns:
        Path to the repository root (two levels above ``src/ladwp_summer_bill_analysis``).
    """
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class PipelinePaths:
    """Resolved filesystem paths for boundaries, caches, processed CSVs, and figures.

    Attributes:
        boundaries_dir: Directory containing ``la_city_boundary.geojson`` and
            ``la_neighborhoods.geojson``.
        output_dir: Root directory for generated pipeline outputs.
    """

    boundaries_dir: Path
    output_dir: Path

    @classmethod
    def from_root(
        cls,
        repo_root: Path | None = None,
        boundaries_dir: Path | None = None,
        output_dir: Path | None = None,
    ) -> PipelinePaths:
        """Construct ``PipelinePaths`` anchored at ``repo_root`` with optional overrides.

        Args:
            repo_root: Repository root directory. Defaults to auto-detected repo root.
            boundaries_dir: Optional override for the boundary GeoJSON directory.
            output_dir: Optional override for the generated outputs directory.

        Returns:
            Configured ``PipelinePaths`` instance.
        """
        root = Path(repo_root).resolve() if repo_root is not None else default_repo_root()
        o_dir = Path(output_dir).resolve() if output_dir is not None else root / "output"
        b_dir = Path(boundaries_dir).resolve() if boundaries_dir is not None else o_dir / "boundaries"
        return cls(boundaries_dir=b_dir, output_dir=o_dir)

    @property
    def city_boundary_geojson(self) -> Path:
        """Path to the City of Los Angeles municipal boundary GeoJSON."""
        return self.boundaries_dir / "la_city_boundary.geojson"

    @property
    def neighborhoods_geojson(self) -> Path:
        """Path to the City of Los Angeles neighborhoods GeoJSON."""
        return self.boundaries_dir / "la_neighborhoods.geojson"

    @property
    def cache_dir(self) -> Path:
        """Directory storing cached NetCDF climate datasets."""
        return self.output_dir / "cache"

    @property
    def data_dir(self) -> Path:
        """Directory storing processed tabular CSV outputs."""
        return self.output_dir / "data"

    @property
    def figures_dir(self) -> Path:
        """Directory storing rendered PNG and SVG visualizations."""
        return self.output_dir / "figures"

    def prism_cache_netcdf(self, start_year: int = DEFAULT_START_YEAR, end_year: int = DEFAULT_END_YEAR) -> Path:
        """Path to the cached daily Aug–Oct PRISM NetCDF file for ``start_year``–``end_year``."""
        return self.cache_dir / f"prism_daily_aug_oct_{start_year}_{end_year}.nc"

    def ensure_output_dirs(self) -> None:
        """Create ``boundaries``, ``cache``, ``data``, and ``figures`` output subdirectories if missing."""
        self.boundaries_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.figures_dir.mkdir(parents=True, exist_ok=True)
