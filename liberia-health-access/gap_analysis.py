"""
Core analysis: for any point in Liberia, how far is the nearest health
facility, and where are the biggest gaps in coverage?

This is deliberately *not* a toy locator app. It's a geographic access
analysis of the kind MOH/NGO health planners actually use to prioritize
where to build new clinics: lay a grid over the country, compute the
distance from each grid point to its nearest real facility, and flag the
cells that are furthest from care.

Method and honest limitations are documented in README.md.
"""
from __future__ import annotations
import numpy as np
from scipy.spatial import cKDTree, ConvexHull
from matplotlib.path import Path as MplPath
from dataclasses import dataclass

EARTH_RADIUS_KM = 6371.0088

# Distance bands used to classify access, in km (straight-line).
# These roughly follow bands used in WHO/MOH geographic access analyses:
# ~5km is a common "reasonable walking access" threshold in rural contexts.
WELL_SERVED_KM = 5.0
MODERATE_KM = 15.0


def haversine_km(lat1, lon1, lat2, lon2):
    """
    Great-circle distance in km between points given in degrees.
    Works on scalars or numpy arrays (vectorized).
    """
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    c = 2 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
    return EARTH_RADIUS_KM * c


def classify(distance_km: float) -> str:
    if distance_km <= WELL_SERVED_KM:
        return "well_served"
    if distance_km <= MODERATE_KM:
        return "moderate"
    return "underserved"


@dataclass
class NearestFacilityIndex:
    """
    Fast nearest-facility lookup using a KD-tree in a local, approximately
    equirectangular projection (good enough for a country-sized area near
    the equator; see README for why this is an acceptable approximation
    here and where it would break down).
    """
    facility_lons: np.ndarray
    facility_lats: np.ndarray
    facility_names: list
    facility_types: list
    _tree: cKDTree
    _ref_lat: float

    @classmethod
    def build(cls, facilities):
        lons = np.array([f.longitude for f in facilities])
        lats = np.array([f.latitude for f in facilities])
        ref_lat = float(np.mean(lats))
        xy = cls._project(lons, lats, ref_lat)
        tree = cKDTree(xy)
        names = [f.attrs.get("name", "") for f in facilities]
        types = [f.attrs.get("hc_type", "") for f in facilities]
        return cls(lons, lats, names, types, tree, ref_lat)

    @staticmethod
    def _project(lons, lats, ref_lat):
        """Equirectangular projection centered on ref_lat, in km."""
        x = np.radians(lons) * EARTH_RADIUS_KM * np.cos(np.radians(ref_lat))
        y = np.radians(lats) * EARTH_RADIUS_KM
        return np.column_stack([x, y])

    def nearest(self, lons, lats):
        """
        For arrays of query lon/lat, return (distance_km, facility_index).
        Uses haversine on the KD-tree's candidate to get an exact distance
        (the projection is only used to pick the candidate quickly).
        """
        xy = self._project(np.asarray(lons), np.asarray(lats), self._ref_lat)
        _, idx = self._tree.query(xy)
        dist = haversine_km(lats, lons, self.facility_lats[idx], self.facility_lons[idx])
        return dist, idx


def build_service_area_mask(facilities, buffer_km=25.0):
    """
    Approximate "is this point plausibly inside Liberia's populated land
    area, not open ocean or well outside the border" using a buffered
    convex hull of the facility locations.

    Why: the dataset gives us facility points but no country-boundary
    polygon, and this sandbox has no network access to fetch one. Scanning
    a plain lon/lat bounding box over Liberia's irregular, coastal shape
    would count a lot of open Atlantic Ocean south-west of the coastline
    as "underserved land", which would be misleading. A buffered convex
    hull of the facilities (which are spread across the inhabited country,
    border counties included) is a rough but honest stand-in — not a
    survey-grade coastline. See README.md "Limitations" for how to replace
    this with a real admin-boundary polygon.

    Returns a callable mask(lons, lats) -> boolean numpy array.
    """
    lons = np.array([f.longitude for f in facilities])
    lats = np.array([f.latitude for f in facilities])
    ref_lat = float(np.mean(lats))
    xy = NearestFacilityIndex._project(lons, lats, ref_lat)

    try:
        hull = ConvexHull(xy)
        hull_pts = xy[hull.vertices]
    except Exception:
        # Too few / collinear facilities to form a hull (only happens on
        # tiny synthetic inputs, e.g. in tests) - don't restrict anything.
        def mask_all(query_lons, query_lats):
            return np.ones(len(np.atleast_1d(query_lons)), dtype=bool)
        return mask_all
    centroid = hull_pts.mean(axis=0)

    # Radially push each hull vertex outward from the centroid by
    # buffer_km. This is an approximation of a true polygon offset, good
    # enough for the roughly convex, non-self-intersecting shape a
    # country's facility footprint produces.
    direction = hull_pts - centroid
    norm = np.linalg.norm(direction, axis=1, keepdims=True)
    norm[norm == 0] = 1.0
    buffered_pts = hull_pts + (direction / norm) * buffer_km

    path = MplPath(buffered_pts)

    def mask(query_lons, query_lats):
        query_xy = NearestFacilityIndex._project(
            np.asarray(query_lons), np.asarray(query_lats), ref_lat
        )
        return path.contains_points(query_xy)

    return mask


def build_grid(min_lon, min_lat, max_lon, max_lat, spacing_km=2.0):
    """
    Build an evenly spaced lon/lat grid covering a bounding box.
    spacing_km is approximate (converted via a simple degrees-per-km at
    the box's mid-latitude); fine enough for a coverage scan.
    """
    mid_lat = (min_lat + max_lat) / 2.0
    km_per_deg_lat = 111.32
    km_per_deg_lon = 111.32 * np.cos(np.radians(mid_lat))

    lat_step = spacing_km / km_per_deg_lat
    lon_step = spacing_km / km_per_deg_lon

    lats = np.arange(min_lat, max_lat + lat_step, lat_step)
    lons = np.arange(min_lon, max_lon + lon_step, lon_step)
    lon_grid, lat_grid = np.meshgrid(lons, lats)
    return lon_grid.ravel(), lat_grid.ravel()


def run_gap_analysis(facilities, min_lon, min_lat, max_lon, max_lat, spacing_km=2.0,
                      restrict_to_service_area=True, area_buffer_km=25.0):
    """
    End-to-end analysis. Returns a dict with the grid, per-point distances,
    classifications, and summary statistics.

    When restrict_to_service_area is True (default), grid points that fall
    outside the buffered-convex-hull approximation of Liberia's land area
    (see build_service_area_mask) are dropped before classification, so
    ocean and far-outside-border points don't get counted as "underserved
    land". The number dropped is reported in the result for transparency.
    """
    index = NearestFacilityIndex.build(facilities)
    grid_lons, grid_lats = build_grid(min_lon, min_lat, max_lon, max_lat, spacing_km)

    excluded_count = 0
    if restrict_to_service_area:
        mask = build_service_area_mask(facilities, buffer_km=area_buffer_km)
        in_area = mask(grid_lons, grid_lats)
        excluded_count = int(np.sum(~in_area))
        grid_lons, grid_lats = grid_lons[in_area], grid_lats[in_area]

    distances, nearest_idx = index.nearest(grid_lons, grid_lats)
    labels = np.array([classify(d) for d in distances])

    total = len(distances)
    counts = {band: int(np.sum(labels == band)) for band in ("well_served", "moderate", "underserved")}
    pct = {band: round(100.0 * n / total, 1) for band, n in counts.items()} if total else {}

    return {
        "grid_lons": grid_lons,
        "grid_lats": grid_lats,
        "distances_km": distances,
        "labels": labels,
        "nearest_facility_idx": nearest_idx,
        "facility_index": index,
        "counts": counts,
        "pct": pct,
        "mean_distance_km": round(float(np.mean(distances)), 2) if total else None,
        "max_distance_km": round(float(np.max(distances)), 2) if total else None,
        "excluded_outside_area": excluded_count,
    }


def top_underserved_points(result, n=25):
    """
    Return the n grid points furthest from any facility, as a list of
    dicts — the actionable output a planner would use to prioritize new
    clinic sites.
    """
    distances = result["distances_km"]
    order = np.argsort(distances)[::-1][:n]
    rows = []
    for i in order:
        rows.append({
            "longitude": round(float(result["grid_lons"][i]), 5),
            "latitude": round(float(result["grid_lats"][i]), 5),
            "distance_to_nearest_facility_km": round(float(distances[i]), 2),
        })
    return rows
