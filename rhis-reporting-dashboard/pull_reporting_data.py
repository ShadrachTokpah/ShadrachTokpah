"""
Pull real reporting-rate and indicator data from a DHIS2 instance via its
Analytics API, and reshape it into the CSV format build_dashboard.py and
build_pdf_summary.py expect: one row per facility per period with
facility, period, expected_reports, reports_submitted, reports_on_time,
indicator_value.

This is the piece that was missing before: dhis2_client.py could already
talk to DHIS2, and build_dashboard.py could already render a report, but
nothing actually connected the two for reporting-rate data. This module
closes that gap.

DHIS2 Analytics API background (this is the stable, documented contract -
see https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-master/analytics.html):
  - A request like
      /api/analytics.json?dimension=dx:<dataSetUid>.REPORTING_RATE&dimension=ou:<uid>&dimension=pe:LAST_6_MONTHS
    (or .ACTUAL_REPORTS / .EXPECTED_REPORTS / .ACTUAL_REPORTS_ON_TIME instead
    of .REPORTING_RATE) returns reporting-rate figures per org unit per period.
  - A request with dimension=dx:<dataElementUid> returns that data element's
    values per org unit per period.
  - Both return the same response shape: {"headers": [...], "rows": [...],
    "metaData": {"items": {uid: {"name": ...}}}} - a generic analytics
    "table" that this module parses once and reuses for both calls.

IMPORTANT / honest limitation: this has been written against DHIS2's
published API documentation and tested against hand-built fixture
responses that match that documented shape (see
tests/test_pull_reporting_data.py) - it has NOT been exercised against a
live DHIS2 server, because this sandbox has no general internet access.
Before relying on this for a real client, run it once against their
instance (or the public https://play.dhis2.org demo) and compare a few
rows by hand.
"""
from __future__ import annotations
import argparse
import os
import pandas as pd

from dhis2_client import DHIS2Client

REQUIRED_SUFFIXES = {
    "actual": "ACTUAL_REPORTS",
    "expected": "EXPECTED_REPORTS",
    "on_time": "ACTUAL_REPORTS_ON_TIME",
}


def parse_analytics_table(raw: dict) -> pd.DataFrame:
    """
    Convert a DHIS2 analytics-table response into a tidy DataFrame with
    columns: dx, ou, pe, value, dx_name, ou_name - resolving UIDs to human
    names via metaData.items when available.
    """
    headers = [h["name"] for h in raw.get("headers", [])]
    rows = raw.get("rows", [])
    df = pd.DataFrame(rows, columns=headers)

    if "value" in df.columns:
        df["value"] = pd.to_numeric(df["value"], errors="coerce")

    items = raw.get("metaData", {}).get("items", {})
    if "dx" in df.columns:
        df["dx_name"] = df["dx"].map(lambda uid: items.get(uid, {}).get("name", uid))
    if "ou" in df.columns:
        df["ou_name"] = df["ou"].map(lambda uid: items.get(uid, {}).get("name", uid))
    return df


def reporting_rates_from_tables(reporting_tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    reporting_tables maps "actual" / "expected" / "on_time" to a parsed
    analytics table (each pulled with a different .ACTUAL_REPORTS /
    .EXPECTED_REPORTS / .ACTUAL_REPORTS_ON_TIME dx suffix). Merge them into
    one row per (facility, period).
    """
    merged = None
    for key, df in reporting_tables.items():
        slim = df[["ou_name", "pe", "value"]].rename(
            columns={"ou_name": "facility", "pe": "period", "value": key}
        )
        merged = slim if merged is None else merged.merge(slim, on=["facility", "period"], how="outer")

    merged = merged.rename(columns={
        "expected": "expected_reports",
        "actual": "reports_submitted",
        "on_time": "reports_on_time",
    })
    for col in ["expected_reports", "reports_submitted", "reports_on_time"]:
        merged[col] = merged[col].fillna(0).astype(int)
    return merged


def attach_indicator_values(reporting_df: pd.DataFrame, indicator_table: pd.DataFrame) -> pd.DataFrame:
    """Join a parsed data-element analytics table onto the reporting-rate rows."""
    slim = indicator_table[["ou_name", "pe", "value"]].rename(
        columns={"ou_name": "facility", "pe": "period", "value": "indicator_value"}
    )
    merged = reporting_df.merge(slim, on=["facility", "period"], how="left")
    merged["indicator_value"] = merged["indicator_value"].fillna(0)
    return merged[["facility", "period", "expected_reports", "reports_submitted",
                    "reports_on_time", "indicator_value"]]


def pull_reporting_dataframe(client: DHIS2Client, dataset_uid: str, data_element_uid: str,
                              org_unit_dimension: str, period_dimension: str = "LAST_6_MONTHS") -> pd.DataFrame:
    """
    Full pull: reporting rates for `dataset_uid` plus values for
    `data_element_uid`, over `org_unit_dimension` (e.g. an org unit group
    UID like "OU_GROUP-xxxx" or a specific org unit UID) and
    `period_dimension` (e.g. "LAST_6_MONTHS", or "2026Q1;2026Q2").
    """
    reporting_tables = {}
    for key, suffix in REQUIRED_SUFFIXES.items():
        raw = client._get("analytics.json", params={
            "dimension": [f"dx:{dataset_uid}.{suffix}", f"ou:{org_unit_dimension}", f"pe:{period_dimension}"],
        })
        reporting_tables[key] = parse_analytics_table(raw)

    reporting_df = reporting_rates_from_tables(reporting_tables)

    raw_indicator = client._get("analytics.json", params={
        "dimension": [f"dx:{data_element_uid}", f"ou:{org_unit_dimension}", f"pe:{period_dimension}"],
    })
    indicator_table = parse_analytics_table(raw_indicator)

    return attach_indicator_values(reporting_df, indicator_table)


def main():
    parser = argparse.ArgumentParser(
        description="Pull reporting-rate + indicator data from a live DHIS2 instance "
                    "into the CSV format build_dashboard.py / build_pdf_summary.py expect."
    )
    parser.add_argument("--dataset-uid", required=True, help="DHIS2 dataSet UID to compute reporting rates for")
    parser.add_argument("--data-element-uid", required=True, help="DHIS2 data element UID to use as indicator_value")
    parser.add_argument("--org-unit", required=True, help="Org unit or org unit group dimension, e.g. an OU UID")
    parser.add_argument("--periods", default="LAST_6_MONTHS", help="DHIS2 period dimension, e.g. LAST_6_MONTHS")
    parser.add_argument("--output", default="reporting_data.csv")
    args = parser.parse_args()

    client = DHIS2Client()
    df = pull_reporting_dataframe(
        client, args.dataset_uid, args.data_element_uid, args.org_unit, args.periods
    )
    df.to_csv(args.output, index=False)
    print(f"Wrote {len(df)} rows to {args.output}")
    print("Note: this pulls live data - review a few rows before using the output "
          "in a real dashboard or donor report.")


if __name__ == "__main__":
    main()
