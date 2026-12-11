"""
Pull, clean and quality-check organisation unit data from a DHIS2 instance.

Defaults to DHIS2's public Play demo server (play.dhis2.org/demo, login
admin/district) but reads DHIS2_BASE_URL / DHIS2_USERNAME / DHIS2_PASSWORD
from the environment, so real credentials are never hardcoded.

Usage:
    pip install -r requirements.txt
    python pull_org_units.py --output org_units_clean.csv
    python pull_org_units.py --level 4 --output facilities_only.csv
"""

import argparse
import logging
import pandas as pd

from dhis2_client import DHIS2Client
from data_quality import run_all_checks

LEVEL_LABELS = {1: "National", 2: "County", 3: "District", 4: "Facility"}


def clean(raw_units):
    df = pd.DataFrame(raw_units)
    df["parent_name"] = df["parent"].apply(
        lambda p: p.get("name") if isinstance(p, dict) else "None"
    )
    df = df.drop(columns=["parent"])

    before = len(df)
    df = df[df["name"].notna() & (df["name"].str.strip() != "")]
    if before - len(df):
        logging.info("Dropped %s rows with a missing name", before - len(df))

    df["name"] = df["name"].str.strip()
    return df.sort_values(["level", "name"]).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description="Pull and clean DHIS2 organisation units")
    parser.add_argument("--output", default="org_units_clean.csv", help="Output CSV path")
    parser.add_argument("--level", type=int, default=None, help="Keep only this org unit level")
    parser.add_argument("--verbose", action="store_true", help="Show detailed progress logs")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    client = DHIS2Client()
    logging.info("Connecting to %s", client.base_url)

    raw = client.fetch_all(
        "organisationUnits", fields="id,name,level,parent[name],shortName"
    )
    logging.info("Retrieved %s organisation units", len(raw))

    df = clean(raw)

    if args.level:
        df = df[df["level"] == args.level]
        logging.info("Filtered to level %s (%s): %s rows", args.level,
                      LEVEL_LABELS.get(args.level, "unknown"), len(df))

    quality = run_all_checks(df)
    print("\nData quality summary:")
    for key, value in quality.items():
        print(f"  {key}: {value}")

    counts = df["level"].value_counts().sort_index()
    print("\nOrganisation units by level:")
    for level, count in counts.items():
        print(f"  {LEVEL_LABELS.get(level, f'Level {level}')}: {count}")

    df.to_csv(args.output, index=False)
    print(f"\nSaved cleaned data to {args.output}")


if __name__ == "__main__":
    main()
