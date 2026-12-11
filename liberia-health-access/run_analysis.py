"""
CLI entry point: run the coverage-gap analysis on the real Liberia health
facility dataset and produce three outputs planners can actually use:

  1. output/coverage_map.png      - visual map of facilities + access gaps
  2. output/priority_sites.csv    - ranked list of the most underserved
                                     locations (candidate new-clinic sites)
  3. output/summary.json          - headline statistics

Usage:
    python3 run_analysis.py [--spacing-km 2.0] [--top-n 30]
"""
from __future__ import annotations
import argparse
import json
import os
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from facility_data import load_facilities, summarize
from gap_analysis import run_gap_analysis, top_underserved_points

LIBERIA_BOUNDS = (-11.6, 4.2, -7.3, 8.6)  # min_lon, min_lat, max_lon, max_lat
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")


def make_map(facilities, result, out_path):
    fig, ax = plt.subplots(figsize=(8, 9))

    label_colors = {"well_served": "#2ca25f", "moderate": "#fec44f", "underserved": "#de2d26"}
    for label, color in label_colors.items():
        mask = result["labels"] == label
        ax.scatter(
            result["grid_lons"][mask], result["grid_lats"][mask],
            c=color, s=4, alpha=0.55, linewidths=0,
            label=f"{label.replace('_', ' ')} ({result['pct'].get(label, 0)}%)",
        )

    fac_lons = [f.longitude for f in facilities]
    fac_lats = [f.latitude for f in facilities]
    ax.scatter(fac_lons, fac_lats, c="black", s=10, marker="+", linewidths=0.8,
               label=f"health facility (n={len(facilities)})")

    ax.set_title("Liberia: Distance to Nearest Health Facility\n"
                  "(straight-line access gap analysis, real LISGIS facility data)")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.legend(loc="lower left", fontsize=8, framealpha=0.9)
    ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Liberia health facility access-gap analysis")
    parser.add_argument("--spacing-km", type=float, default=2.0,
                         help="grid resolution in km (smaller = slower, more precise)")
    parser.add_argument("--top-n", type=int, default=30,
                         help="how many priority (most underserved) sites to list")
    args = parser.parse_args()

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    facilities = load_facilities()
    fac_summary = summarize(facilities)
    print(f"Loaded {fac_summary['total_facilities']} facilities: {fac_summary['by_type']}")

    min_lon, min_lat, max_lon, max_lat = LIBERIA_BOUNDS
    result = run_gap_analysis(facilities, min_lon, min_lat, max_lon, max_lat,
                               spacing_km=args.spacing_km)

    print(f"Grid points analyzed: {len(result['distances_km'])} "
          f"(excluded {result['excluded_outside_area']} points outside the approximate land area)")
    print(f"Coverage: {result['pct']}")
    print(f"Mean distance to nearest facility: {result['mean_distance_km']} km")
    print(f"Max distance to nearest facility: {result['max_distance_km']} km")

    map_path = os.path.join(OUTPUT_DIR, "coverage_map.png")
    make_map(facilities, result, map_path)
    print(f"Wrote {map_path}")

    priority = top_underserved_points(result, n=args.top_n)
    csv_path = os.path.join(OUTPUT_DIR, "priority_sites.csv")
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["longitude", "latitude", "distance_to_nearest_facility_km"])
        writer.writeheader()
        writer.writerows(priority)
    print(f"Wrote {csv_path} ({len(priority)} candidate sites)")

    summary = {
        "facility_count": fac_summary["total_facilities"],
        "facility_types": fac_summary["by_type"],
        "grid_spacing_km": args.spacing_km,
        "grid_points": len(result["distances_km"]),
        "coverage_pct": result["pct"],
        "mean_distance_km": result["mean_distance_km"],
        "max_distance_km": result["max_distance_km"],
        "excluded_outside_area": result["excluded_outside_area"],
        "top_underserved_count": len(priority),
    }
    json_path = os.path.join(OUTPUT_DIR, "summary.json")
    with open(json_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"Wrote {json_path}")


if __name__ == "__main__":
    main()
