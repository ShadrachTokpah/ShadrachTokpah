"""
Plot a sample health facility coverage map of Liberia's counties.

NOTE: the figures in sample_counties.csv are invented sample data for
demonstration only -- not real Ministry of Health or DHIS2 figures.

Usage:
    pip install matplotlib pandas
    python make_map.py
"""

import pandas as pd
import matplotlib.pyplot as plt

INPUT_FILE = "sample_counties.csv"
OUTPUT_FILE = "liberia_sample_coverage_map.png"


def main():
    df = pd.read_csv(INPUT_FILE)

    fig, ax = plt.subplots(figsize=(7, 8))

    scatter = ax.scatter(
        df["lon"],
        df["lat"],
        s=df["sample_facility_count"] * 4,  # bigger dot = more facilities
        c=df["sample_coverage_pct"],        # colour = coverage percentage
        cmap="RdYlGn",
        vmin=0,
        vmax=100,
        edgecolors="black",
        linewidths=0.5,
        alpha=0.85,
    )

    for _, row in df.iterrows():
        ax.annotate(
            row["county"],
            (row["lon"], row["lat"]),
            textcoords="offset points",
            xytext=(6, 4),
            fontsize=8,
        )

    cbar = plt.colorbar(scatter, ax=ax, shrink=0.7)
    cbar.set_label("Sample coverage (%)")

    ax.set_title(
        "Liberia: sample health facility coverage by county\n"
        "(sample data for demonstration only)",
        fontsize=11,
    )
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_aspect("equal")

    plt.tight_layout()
    plt.savefig(OUTPUT_FILE, dpi=150)
    print(f"Saved map to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
