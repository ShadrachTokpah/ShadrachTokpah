"""
Load and clean the real Liberia health facility dataset.

Data source: LISGIS (Liberia Institute of Statistics and Geo-Information
Services) base health facilities layer, obtained by the project owner from
energydata.info (World Bank Energy Data hub), originally published under
CC BY 4.0. Vintage: 2016/2020 shapefile — see README.md for the "data is
not live" caveat.
"""
from __future__ import annotations
import os
from shp_reader import read_point_shapefile, Facility

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
SHP_PATH = os.path.join(DATA_DIR, "base_health_facilities.shp")


def load_facilities(shp_path: str = SHP_PATH) -> list[Facility]:
    facilities = read_point_shapefile(shp_path)
    return clean(facilities)


def clean(facilities: list[Facility]) -> list[Facility]:
    """
    Drop records with missing/invalid coordinates or blank names, and
    de-duplicate exact (name, lon, lat) repeats. Liberia's bounding box is
    used as a sanity check so obviously bad coordinates (e.g. 0,0 nulls)
    are excluded rather than silently plotted.
    """
    LIBERIA_BOUNDS = (-11.6, 4.2, -7.3, 8.6)  # min_lon, min_lat, max_lon, max_lat
    min_lon, min_lat, max_lon, max_lat = LIBERIA_BOUNDS

    seen = set()
    cleaned = []
    for f in facilities:
        name = (f.attrs.get("name") or "").strip()
        if not name:
            continue
        if not (min_lon <= f.longitude <= max_lon and min_lat <= f.latitude <= max_lat):
            continue
        key = (name.lower(), round(f.longitude, 5), round(f.latitude, 5))
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(f)
    return cleaned


def summarize(facilities: list[Facility]) -> dict:
    from collections import Counter
    types = Counter(f.attrs.get("hc_type", "Unknown") for f in facilities)
    return {
        "total_facilities": len(facilities),
        "by_type": dict(types),
    }


if __name__ == "__main__":
    fac = load_facilities()
    print(summarize(fac))
