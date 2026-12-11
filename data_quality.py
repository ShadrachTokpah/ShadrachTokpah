"""
Data quality checks for organisation unit data pulled from DHIS2.

These are the same kinds of checks behind the 100+ validation rules I built
in DHIS2 itself at EpiC Liberia -- here applied to data after it leaves the
platform, for custom analysis DHIS2's own apps don't cover.
"""

import pandas as pd


def find_duplicate_ids(df: pd.DataFrame) -> pd.DataFrame:
    """Rows sharing an id should never happen; flag them if they do."""
    dupes = df[df.duplicated(subset="id", keep=False)]
    return dupes.sort_values("id")


def find_orphan_units(df: pd.DataFrame) -> pd.DataFrame:
    """Units whose stated parent doesn't exist anywhere else in the pull."""
    known_names = set(df["name"])
    orphans = df[
        (df["parent_name"] != "None") & (~df["parent_name"].isin(known_names))
    ]
    return orphans


def find_blank_or_short_names(df: pd.DataFrame, min_len: int = 2) -> pd.DataFrame:
    """Catch placeholder or truncated names, e.g. 'x' or single characters."""
    return df[df["name"].str.strip().str.len() < min_len]


def completeness_score(df: pd.DataFrame, required_cols=("name", "level", "parent_name")) -> float:
    """% of cells populated across the required columns -- a simple DQ metric."""
    total_cells = len(df) * len(required_cols)
    if total_cells == 0:
        return 0.0
    filled = sum(df[col].notna().sum() for col in required_cols)
    return round(100 * filled / total_cells, 1)


def run_all_checks(df: pd.DataFrame) -> dict:
    """Run every check and return a summary dict, ready to print or log."""
    return {
        "total_rows": len(df),
        "duplicate_ids": len(find_duplicate_ids(df)),
        "orphan_units": len(find_orphan_units(df)),
        "short_or_blank_names": len(find_blank_or_short_names(df)),
        "completeness_pct": completeness_score(df),
    }
