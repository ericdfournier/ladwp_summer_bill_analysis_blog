"""Self-contained geospatial boundary and PRISM daily climate data acquisition.

Acquires daily 4 km gridded PRISM maximum and minimum air temperatures for the
City of Los Angeles directly from the NOAA Regional Climate Centers Applied
Climate Information System (ACIS) GridData API, clips the grid to municipal
incident cells, computes daily mean temperature and degree days (CDD65/HDD65),
and caches the resulting xarray Dataset locally as NetCDF.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
import ssl
import time
import urllib.parse
import urllib.request

try:
    import certifi
except ImportError:  # pragma: no cover
    certifi = None  # type: ignore[assignment]

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box
from shapely.prepared import prep
import xarray as xr

from ladwp_summer_bill_analysis.config import (
    ACIS_GRID_DATA_URL,
    CENSUS_TIGERWEB_PLACE_URL,
    DEFAULT_DEGREE_DAY_BASE_F,
    DEFAULT_END_YEAR,
    DEFAULT_SEASON_MONTHS,
    DEFAULT_START_YEAR,
    LA_GEOHUB_NEIGHBORHOODS_URL,
)

logger = logging.getLogger(__name__)


def _build_ssl_context() -> ssl.SSLContext:
    """Create a verified TLS context using ``certifi`` CA certificates when available."""
    if certifi is not None:
        return ssl.create_default_context(cafile=certifi.where())
    return ssl.create_default_context()


def parse_acis_value(value: object) -> float:
    """Convert a raw NOAA ACIS cell value to a floating-point number.

    Handles ACIS sentinel strings: ``"M"`` (missing), ``"S"`` (subsequent),
    empty strings, and ``None`` map to ``np.nan``; ``"T"`` (trace) maps to
    ``0.0``.

    Args:
        value: Raw element returned inside an ACIS GridData JSON payload.

    Returns:
        Parsed float value or ``np.nan`` when missing/unparseable.
    """
    if value is None or value in ("M", "S", ""):
        return float(np.nan)
    if value == "T":
        return 0.0
    try:
        return float(value)
    except (ValueError, TypeError):
        return float(np.nan)


def load_or_fetch_city_boundary(boundary_path: Path, force: bool = False) -> gpd.GeoDataFrame:
    """Load the City of Los Angeles boundary polygon, fetching from Census TIGERweb if absent.

    Args:
        boundary_path: Local path to ``la_city_boundary.geojson``.
        force: If ``True``, ignore any cached GeoJSON and re-download from Census TIGERweb.

    Returns:
        GeoDataFrame in EPSG:4326 containing the City of Los Angeles municipal boundary.

    Raises:
        RuntimeError: If the Census TIGERweb API returns no matching features.
    """
    boundary_path = Path(boundary_path)
    if boundary_path.exists() and not force:
        logger.info("Loading City of Los Angeles boundary from %s", boundary_path)
        gdf = gpd.read_file(boundary_path)
        return gdf.to_crs(epsg=4326) if gdf.crs is not None else gdf.set_crs(epsg=4326)

    logger.info("Downloading City of Los Angeles boundary from US Census TIGERweb API...")
    params = {
        "where": "BASENAME='Los Angeles' AND STATE='06'",
        "outFields": "NAME,BASENAME,GEOID,AREALAND,AREAWATER",
        "outSR": "4326",
        "f": "geojson",
    }
    url = f"{CENSUS_TIGERWEB_PLACE_URL}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (LADWPSummerBillAnalysis)"})
    with urllib.request.urlopen(req, timeout=60, context=_build_ssl_context()) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if not data.get("features"):
        raise RuntimeError("Failed to retrieve City of Los Angeles boundary from US Census TIGERweb API.")

    gdf = gpd.GeoDataFrame.from_features(data["features"], crs="EPSG:4326")
    boundary_path.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(boundary_path, driver="GeoJSON")
    logger.info("Saved City of Los Angeles boundary to %s", boundary_path)
    return gdf


def load_or_fetch_neighborhood_boundaries(
    neighborhoods_path: Path,
    force: bool = False,
) -> gpd.GeoDataFrame:
    """Load City of Los Angeles neighborhood boundaries, fetching from LA City GeoHub if absent.

    Queries the public LA City GeoHub ArcGIS REST endpoint
    (``LA_Times_City_Neighborhood_Boundaries``), filters to City of Los Angeles
    neighborhoods (``city == 'los-angeles'``), and caches the GeoJSON locally.

    Args:
        neighborhoods_path: Local path to ``la_neighborhoods.geojson``.
        force: If ``True``, ignore any cached GeoJSON and re-download from LA City GeoHub.

    Returns:
        GeoDataFrame in EPSG:4326 containing neighborhood polygons and ``name`` column.

    Raises:
        RuntimeError: If the LA City GeoHub API returns no features.
    """
    neighborhoods_path = Path(neighborhoods_path)
    if neighborhoods_path.exists() and not force:
        logger.info("Loading Los Angeles neighborhood boundaries from %s", neighborhoods_path)
        gdf = gpd.read_file(neighborhoods_path)
        return gdf.to_crs(epsg=4326) if gdf.crs is not None else gdf.set_crs(epsg=4326)

    logger.info("Downloading Los Angeles neighborhood boundaries from LA City GeoHub ArcGIS API...")
    params = {
        "where": "1=1",
        "outFields": "*",
        "outSR": "4326",
        "f": "geojson",
    }
    url = f"{LA_GEOHUB_NEIGHBORHOODS_URL}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (LADWPSummerBillAnalysis)"})
    with urllib.request.urlopen(req, timeout=60, context=_build_ssl_context()) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if not data.get("features"):
        raise RuntimeError("Failed to retrieve neighborhood boundaries from LA City GeoHub API.")

    gdf = gpd.GeoDataFrame.from_features(data["features"], crs="EPSG:4326")
    if "city" in gdf.columns:
        gdf = gdf[gdf["city"] == "los-angeles"].copy()

    neighborhoods_path.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(neighborhoods_path, driver="GeoJSON")
    logger.info("Saved %d City of Los Angeles neighborhood boundaries to %s", len(gdf), neighborhoods_path)
    return gdf


def build_municipal_incident_mask(
    lat_1d: np.ndarray,
    lon_1d: np.ndarray,
    gdf_boundary: gpd.GeoDataFrame,
) -> np.ndarray:
    """Build a 2D boolean mask of PRISM grid cells intersecting the municipal boundary.

    Each grid cell is represented as a rectangular polygon centered at
    ``(lon_1d[c], lat_1d[r])`` with width ``dlon`` and height ``dlat`` derived
    from the uniform grid spacing.

    Args:
        lat_1d: 1D array of grid cell center latitudes (degrees north).
        lon_1d: 1D array of grid cell center longitudes (degrees east).
        gdf_boundary: Municipal boundary GeoDataFrame in EPSG:4326.

    Returns:
        Boolean 2D numpy array of shape ``(len(lat_1d), len(lon_1d))`` where ``True``
        indicates that the grid cell intersects the City of Los Angeles boundary.
    """
    poly = gdf_boundary.to_crs(epsg=4326).geometry.iloc[0]
    prep_poly = prep(poly)
    dlat = abs(float(lat_1d[1] - lat_1d[0]))
    dlon = abs(float(lon_1d[1] - lon_1d[0]))

    incident_mask = np.zeros((len(lat_1d), len(lon_1d)), dtype=bool)
    for r, lat_val in enumerate(lat_1d):
        for c, lon_val in enumerate(lon_1d):
            cell = box(
                float(lon_val) - dlon / 2.0,
                float(lat_val) - dlat / 2.0,
                float(lon_val) + dlon / 2.0,
                float(lat_val) + dlat / 2.0,
            )
            if prep_poly.intersects(cell):
                incident_mask[r, c] = True
    return incident_mask


def fetch_prism_aug_oct_daily(
    gdf_boundary: gpd.GeoDataFrame,
    cache_path: Path,
    start_year: int = DEFAULT_START_YEAR,
    end_year: int = DEFAULT_END_YEAR,
    months: tuple[int, ...] = DEFAULT_SEASON_MONTHS,
    base_temp_f: float = DEFAULT_DEGREE_DAY_BASE_F,
    chunk_years: int = 10,
    timeout_seconds: int = 90,
    retries: int = 3,
    force: bool = False,
) -> xr.Dataset:
    """Acquire daily 4 km PRISM observations from NOAA ACIS for the target season and years.

    Queries ``https://data.rcc-acis.org/GridData`` (``grid=1``, 4 km PRISM) in
    multi-year chunks to respect API payload limits, filters strictly to the
    requested calendar months (default August–October), masks cells outside the
    City of Los Angeles municipal boundary to ``NaN``, derives daily mean
    temperature and Cooling/Heating Degree Days (base 65°F), and persists the
    dataset to ``cache_path``.

    Args:
        gdf_boundary: City of Los Angeles boundary GeoDataFrame (EPSG:4326).
        cache_path: Destination NetCDF path for caching the assembled dataset.
        start_year: First calendar year to retrieve (inclusive). Defaults to 1950.
        end_year: Final calendar year to retrieve (inclusive). Defaults to 2026.
        months: Calendar months to retain. Defaults to ``(8, 9, 10)`` (Aug–Oct).
        base_temp_f: Reference temperature in °F for CDD/HDD calculations. Defaults to 65.0.
        chunk_years: Number of years per NOAA ACIS API request. Defaults to 10.
        timeout_seconds: Per-request HTTP timeout in seconds. Defaults to 90.
        retries: Retry attempts per chunk on transient network errors. Defaults to 3.
        force: If ``True``, ignore any existing NetCDF cache and re-download from ACIS.

    Returns:
        An ``xarray.Dataset`` with dimensions ``(time, lat, lon)`` and variables
        ``tmax_f``, ``tmin_f``, ``tmean_f``, ``cdd65``, ``hdd65``, and ``incident_mask``.

    Raises:
        RuntimeError: If NOAA ACIS fails to return valid coordinate metadata or data.
    """
    cache_path = Path(cache_path)
    if cache_path.exists() and not force:
        logger.info("Loading cached daily PRISM dataset from %s", cache_path)
        return xr.open_dataset(cache_path)

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    gdf_4326 = gdf_boundary.to_crs(epsg=4326)
    minx, miny, maxx, maxy = gdf_4326.total_bounds

    first_month = min(months)
    last_month = max(months)
    last_day = pd.Period(f"{end_year}-{last_month:02d}", freq="M").days_in_month

    chunks: list[tuple[str, str]] = []
    yr = start_year
    while yr <= end_year:
        chunk_end = min(yr + chunk_years - 1, end_year)
        chunk_last_day = pd.Period(f"{chunk_end}-{last_month:02d}", freq="M").days_in_month
        chunks.append((f"{yr}-{first_month:02d}-01", f"{chunk_end}-{last_month:02d}-{chunk_last_day:02d}"))
        yr = chunk_end + 1

    logger.info(
        "Fetching daily 4 km PRISM data (%d–%d, months=%s) from NOAA ACIS in %d chunks...",
        start_year,
        end_year,
        months,
        len(chunks),
    )

    all_dates: list[str] = []
    all_maxt: list[list[list[float]]] = []
    all_mint: list[list[list[float]]] = []
    meta: dict[str, object] | None = None

    for sdate, edate in chunks:
        payload = {
            "bbox": [float(minx), float(miny), float(maxx), float(maxy)],
            "sdate": sdate,
            "edate": edate,
            "grid": 1,
            "elems": [{"name": "maxt"}, {"name": "mint"}],
            "meta": ["ll"],
        }
        res = None
        for attempt in range(1, retries + 1):
            t0 = time.time()
            try:
                req = urllib.request.Request(
                    ACIS_GRID_DATA_URL,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "User-Agent": "Mozilla/5.0 (LADWPSummerBillAnalysis)",
                    },
                )
                with urllib.request.urlopen(req, timeout=timeout_seconds, context=_build_ssl_context()) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                logger.info("  Retrieved chunk %s to %s in %.2fs", sdate, edate, time.time() - t0)
                break
            except Exception as exc:
                if attempt == retries:
                    raise RuntimeError(
                        f"Failed to retrieve NOAA ACIS chunk {sdate}..{edate} after {retries} attempts: {exc}"
                    ) from exc
                wait_s = 2.0 * attempt
                logger.warning("  Attempt %d failed for %s..%s (%s); retrying in %.1fs...", attempt, sdate, edate, exc, wait_s)
                time.sleep(wait_s)

        assert res is not None
        if meta is None and "meta" in res:
            meta = res["meta"]

        for row in res.get("data", []):
            dt_str = row[0]
            month_num = int(dt_str[5:7])
            if month_num in months:
                all_dates.append(dt_str)
                all_maxt.append([[parse_acis_value(x) for x in r] for r in row[1]])
                all_mint.append([[parse_acis_value(x) for x in r] for r in row[2]])

    if meta is None or "lat" not in meta or "lon" not in meta:
        raise RuntimeError("NOAA ACIS response did not contain grid latitude/longitude metadata.")
    if not all_dates:
        raise RuntimeError(f"No daily observations returned from NOAA ACIS for {start_year}–{end_year}.")

    lats_2d = np.array(meta["lat"], dtype=np.float64)
    lons_2d = np.array(meta["lon"], dtype=np.float64)
    lat_1d = lats_2d[:, 0]
    lon_1d = lons_2d[0, :]

    incident_mask = build_municipal_incident_mask(lat_1d, lon_1d, gdf_4326)
    incident_count = int(incident_mask.sum())
    logger.info("Masked PRISM 4 km grid to %d incident City of Los Angeles grid cells.", incident_count)

    arr_maxt_f = np.array(all_maxt, dtype=np.float32)
    arr_mint_f = np.array(all_mint, dtype=np.float32)
    arr_maxt_f[:, ~incident_mask] = np.nan
    arr_mint_f[:, ~incident_mask] = np.nan

    arr_tmean_f = (arr_maxt_f + arr_mint_f) / 2.0
    arr_cdd65 = np.maximum(0.0, arr_tmean_f - float(base_temp_f))
    arr_hdd65 = np.maximum(0.0, float(base_temp_f) - arr_tmean_f)
    arr_cdd65[:, ~incident_mask] = np.nan
    arr_hdd65[:, ~incident_mask] = np.nan

    times = pd.to_datetime(all_dates)

    ds = xr.Dataset(
        data_vars={
            "tmax_f": (("time", "lat", "lon"), arr_maxt_f, {"units": "degF", "long_name": "Daily Maximum 2m Air Temperature"}),
            "tmin_f": (("time", "lat", "lon"), arr_mint_f, {"units": "degF", "long_name": "Daily Minimum 2m Air Temperature"}),
            "tmean_f": (("time", "lat", "lon"), arr_tmean_f, {"units": "degF", "long_name": "Daily Mean 2m Air Temperature"}),
            "cdd65": (("time", "lat", "lon"), arr_cdd65, {"units": "degF day", "long_name": f"Cooling Degree Days (Base {base_temp_f}°F)"}),
            "hdd65": (("time", "lat", "lon"), arr_hdd65, {"units": "degF day", "long_name": f"Heating Degree Days (Base {base_temp_f}°F)"}),
            "incident_mask": (("lat", "lon"), incident_mask, {"long_name": "City of Los Angeles Municipal Incident Mask"}),
        },
        coords={
            "time": times,
            "lat": ("lat", lat_1d, {"units": "degrees_north", "standard_name": "latitude"}),
            "lon": ("lon", lon_1d, {"units": "degrees_east", "standard_name": "longitude"}),
        },
        attrs={
            "title": "PRISM Daily Aug-Oct Climate Observations for City of Los Angeles",
            "source": "PRISM Climate Group / Oregon State University via NOAA ACIS (grid=1, 4 km)",
            "temporal_coverage": f"{start_year}-{first_month:02d}-01 to {end_year}-{last_month:02d}-{last_day:02d}",
            "incident_cells_count": incident_count,
            "degree_day_base_f": float(base_temp_f),
            "creation_date": pd.Timestamp.now().isoformat(),
        },
    ).sortby("time")

    logger.info("Saving daily PRISM dataset cache to %s", cache_path)
    ds.to_netcdf(cache_path)
    logger.info(
        "Cached %d daily timesteps across %d years (%.2f MB).",
        len(ds.time),
        len(np.unique(pd.to_datetime(ds.time.values).year)),
        cache_path.stat().st_size / (1024 * 1024),
    )
    return ds
