# Liberia health facility coverage map (demo)

A small Python mapping project showing how I'd visualise health facility coverage across Liberia's counties, as a stand-in for a full QGIS workflow while I'm learning QGIS properly.

## Important note on the data
**The facility counts and locations in this project are sample data I invented to demonstrate the technique.** They are not real DHIS2 or Ministry of Health figures. I'm labelling that clearly so nobody mistakes this for an official dataset. Once I'm trained on QGIS and have access to real, shareable facility location data, I'll rebuild this with it.

## What this demonstrates
- Plotting geographic point data (county centroids) with population-style sizing and colour to show a coverage metric
- The same thinking QGIS uses: location + attribute data = a map that tells a story at a glance
- A reproducible, scripted map (not a one-off picture), which is the same principle behind QGIS's "save your project" approach

## How to run it
```bash
pip install matplotlib pandas
python make_map.py
```

This produces `liberia_sample_coverage_map.png`.

## Next step: the real QGIS version
Once I have a computer and have gone through the QGIS basics, the plan is to:
1. Download Liberia's official county boundary shapefile (from OCHA's Humanitarian Data Exchange or LISGIS)
2. Join it to real facility coverage data exported from DHIS2
3. Produce a proper choropleth map in QGIS, styled and exported for a report

## Files
- `make_map.py` — generates the map from the sample data
- `sample_counties.csv` — the sample county-level data used
- `liberia_sample_coverage_map.png` — the output map
