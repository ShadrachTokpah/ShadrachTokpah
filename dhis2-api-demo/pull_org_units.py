"""
Pull and clean organisation unit data from a DHIS2 instance via its Web API.

Written against the public DHIS2 Play demo server (play.dhis2.org/demo),
which anyone can use for practice with the login admin / district.

Usage:
    pip install requests pandas
    python pull_org_units.py
"""

import requests
import pandas as pd

BASE_URL = "https://play.dhis2.org/demo/api"
AUTH = ("admin", "district")
PAGE_SIZE = 200  # DHIS2 caps how many records one request returns


def fetch_all_org_units():
    """Page through /organisationUnits until there are no pages left."""
    all_units = []
    page = 1

    while True:
        params = {
            "fields": "id,name,level,parent[name],shortName",
            "pageSize": PAGE_SIZE,
            "page": page,
        }
        resp = requests.get(
            f"{BASE_URL}/organisationUnits", params=params, auth=AUTH, timeout=30
        )
        resp.raise_for_status()
        data = resp.json()

        units = data.get("organisationUnits", [])
        all_units.extend(units)

        pager = data.get("pager", {})
        if page >= pager.get("pageCount", 1):
            break
        page += 1

    return all_units


def clean(raw_units):
    """Turn the raw API records into a tidy, analysis-ready table."""
    df = pd.DataFrame(raw_units)

    # Parent is a nested object ({"name": "..."}) or missing for the root unit
    df["parent_name"] = df["parent"].apply(
        lambda p: p.get("name") if isinstance(p, dict) else "None"
    )
    df = df.drop(columns=["parent"])

    # Drop rows with no name at all -- these are data quality problems
    before = len(df)
    df = df[df["name"].notna() & (df["name"].str.strip() != "")]
    dropped = before - len(df)
    if dropped:
        print(f"Dropped {dropped} rows with a missing name")

    df["name"] = df["name"].str.strip()
    return df.sort_values(["level", "name"]).reset_index(drop=True)


def summarise(df):
    """One-line-per-level summary, the kind a program manager wants to see."""
    LEVEL_LABELS = {
        1: "National",
        2: "County",
        3: "District",
        4: "Facility",
    }
    counts = df["level"].value_counts().sort_index()
    print("\nOrganisation units by level:")
    for level, count in counts.items():
        label = LEVEL_LABELS.get(level, f"Level {level}")
        print(f"  {label}: {count}")


def main():
    print("Pulling organisation units from DHIS2 demo server...")
    raw = fetch_all_org_units()
    print(f"Retrieved {len(raw)} organisation units")

    df = clean(raw)
    summarise(df)

    out_path = "org_units_clean.csv"
    df.to_csv(out_path, index=False)
    print(f"\nSaved cleaned data to {out_path}")


if __name__ == "__main__":
    main()
