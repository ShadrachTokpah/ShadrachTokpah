# Liberia Health Facility Access — Coverage Gap Analysis

A geographic access analysis that finds where Liberia's health facility
coverage is weakest, using real, named facility location data. The output
is a map and a ranked, actionable list of candidate sites for new clinics
— the kind of analysis a Ministry of Health or NGO planning team would run
before deciding where to invest in new infrastructure.

This replaces an earlier version of this project that used invented
sample data to sketch the idea. Everything below runs on real data.

## What it does

1. **Loads 533 real health facilities** (name, type, coordinates) from a
   LISGIS (Liberia Institute of Statistics and Geo-Information Services)
   shapefile.
2. **Lays a fine grid** (2km spacing by default) across Liberia and
   computes, for every grid point, the straight-line distance to the
   nearest facility — using a KD-tree so this runs in under a second even
   at tens of thousands of points.
3. **Classifies each point** as well served (≤5km), moderately served
   (5–15km), or underserved (>15km).
4. **Produces three outputs** in `output/`:
   - `coverage_map.png` — a map of the country colored by access band
   - `priority_sites.csv` — the most underserved grid points, ranked,
     i.e. the best candidate locations for a new facility
   - `summary.json` — headline statistics

## Why this is a real analysis, not a demo

- **It uses the actual national facility layer**, not synthetic points —
  533 named clinics, health centers, and hospitals.
- **It excludes ocean and far-outside-border grid points** rather than
  scoring them as "underserved land." Liberia's facility data has no
  accompanying country-boundary polygon, so this project approximates the
  populated land area with a buffered convex hull of the facility
  locations (see `gap_analysis.build_service_area_mask`) instead of a
  plain rectangular bounding box, which would have wrongly flagged open
  Atlantic water as a coverage gap. On this dataset that excludes ~44% of
  the raw grid (mostly ocean/edge) and leaves 32,764 grid points to score.
- **It's tested.** 14 unit tests cover the haversine distance formula
  against a known value, the nearest-facility lookup against a
  brute-force check, classification boundaries, and the service-area
  mask — run with `python3 -m unittest discover tests -v`.

## Results on the real data (2km grid)

| Band | Share of analyzed area |
|---|---|
| Well served (≤5km) | 19.9% |
| Moderate (5–15km) | 49.1% |
| Underserved (>15km) | 30.9% |

Mean distance to the nearest facility: **12.7 km**. Worst point: **63.6 km**
(near the Guinea border north of Lofa/Gbarpolu). The coverage map shows
clear clustering around Monrovia and major towns, with wide gaps across
the rural interior and northern border counties — exactly the pattern
that drives real clinic-siting decisions in Liberia.

## Limitations (read before presenting this to anyone)

- **Straight-line distance, not travel distance.** 15km on a paved road
  is a different trip than 15km through forest with no bridge. A real
  siting decision needs a road/river-aware travel-time model, not just
  geometry. This is the single biggest gap between this analysis and a
  production planning tool.
- **No population weighting.** An underserved area with 50 people is not
  the same priority as one with 50,000. Pairing this with a population
  grid (e.g. WorldPop or LISGIS census tract data) would let the ranking
  reflect people affected, not just land area — this is the natural next
  step.
- **The "land area" mask is an approximation**, not Liberia's real
  administrative boundary (see above) — treat results very close to the
  coastline or border with caution.
- **Facility data vintage is 2016/2020** (per the source shapefile) and
  reflects only the facilities that were digitized in that LISGIS layer —
  it is not guaranteed to be complete or current, and some facilities may
  have opened, closed, or moved since.
- **Access bands (5km / 15km) are a standard rule-of-thumb**, not a
  clinical or policy standard set by Liberia's MOH specifically — treat
  them as configurable (`WELL_SERVED_KM`, `MODERATE_KM` in
  `gap_analysis.py`), not gospel.

## Data source

`data/base_health_facilities.*` — LISGIS base health facilities layer,
obtained via energydata.info (World Bank Energy Data hub), published
under CC BY 4.0.

## Why there's a hand-written shapefile parser here

This sandbox has no network access to `pip install` GIS libraries like
`geopandas`, `fiona`, or `pyshp`. `shp_reader.py` is a from-scratch,
dependency-free reader for Point shapefiles (geometry) and their `.dbf`
sidecar (attributes), built directly from the public ESRI Shapefile
Technical Description. It's deliberately narrow — it only handles the
Point shape type this dataset uses — but it's correct for that case and
has no third-party dependencies at all. If you have `geopandas` available,
swapping it in for `shp_reader.py` is a drop-in replacement for
`facility_data.load_facilities`.

## Running it

```bash
pip install -r requirements.txt   # numpy, scipy, matplotlib
python3 -m unittest discover tests -v   # 14 tests, all offline
python3 run_analysis.py --spacing-km 2.0 --top-n 30
```

## What a next version would add

1. A real Liberia administrative boundary polygon, to replace the
   convex-hull approximation.
2. Population-weighted prioritization (WorldPop/census grid).
3. Road-network travel time instead of straight-line distance
   (OpenRouteService or OSRM, run against OpenStreetMap's Liberia extract).
4. A small interactive map (Leaflet) instead of a static PNG, so a
   planner can click a candidate site and see which facilities it's
   furthest from.
