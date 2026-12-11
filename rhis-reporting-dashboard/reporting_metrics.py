"""
Reporting completeness, timeliness, and outlier detection for routine
health information system (RHIS) data — the exact numbers a County Data
Visibility Advisor / M&E Officer needs for a monthly data review meeting
and a donor report: "what % of facilities reported, on time, and does
anything in the data look wrong?"

Works on any tabular data with these columns (one row per facility per
reporting period):
    facility, period, expected_reports, reports_submitted,
    reports_on_time, indicator_value

`expected_reports`/`reports_submitted`/`reports_on_time` are usually 0 or 1
for a single monthly report, but the functions below work for any counts
(e.g. multiple data elements expected per facility per period).
"""
from __future__ import annotations
import pandas as pd
import numpy as np

REQUIRED_COLUMNS = [
    "facility", "period", "expected_reports", "reports_submitted",
    "reports_on_time", "indicator_value",
]

LOW_COMPLETENESS_THRESHOLD = 80.0  # % - standard RHIS flag used in DHIS2 reporting-rate dashboards
OUTLIER_Z_THRESHOLD = 3.5  # standard modified-z-score cutoff (Iglewicz & Hoaglin, 1993)


def validate_columns(df: pd.DataFrame) -> None:
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Input data is missing required columns: {missing}")


def completeness_rate(reports_submitted, expected_reports) -> float:
    """% of expected reports that were actually submitted."""
    if expected_reports == 0:
        return float("nan")
    return round(100.0 * reports_submitted / expected_reports, 1)


def timeliness_rate(reports_on_time, reports_submitted) -> float:
    """% of submitted reports that arrived on time."""
    if reports_submitted == 0:
        return float("nan")
    return round(100.0 * reports_on_time / reports_submitted, 1)


def facility_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per facility: overall completeness % and timeliness % across all periods."""
    validate_columns(df)
    grouped = df.groupby("facility").agg(
        expected_reports=("expected_reports", "sum"),
        reports_submitted=("reports_submitted", "sum"),
        reports_on_time=("reports_on_time", "sum"),
        periods_covered=("period", "nunique"),
    ).reset_index()

    grouped["completeness_pct"] = grouped.apply(
        lambda r: completeness_rate(r["reports_submitted"], r["expected_reports"]), axis=1
    )
    grouped["timeliness_pct"] = grouped.apply(
        lambda r: timeliness_rate(r["reports_on_time"], r["reports_submitted"]), axis=1
    )
    grouped["flagged_low_completeness"] = grouped["completeness_pct"] < LOW_COMPLETENESS_THRESHOLD
    return grouped.sort_values("completeness_pct")


def period_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per reporting period: overall completeness % across all facilities, for a trend line."""
    validate_columns(df)
    grouped = df.groupby("period").agg(
        expected_reports=("expected_reports", "sum"),
        reports_submitted=("reports_submitted", "sum"),
        reports_on_time=("reports_on_time", "sum"),
    ).reset_index()
    grouped["completeness_pct"] = grouped.apply(
        lambda r: completeness_rate(r["reports_submitted"], r["expected_reports"]), axis=1
    )
    grouped["timeliness_pct"] = grouped.apply(
        lambda r: timeliness_rate(r["reports_on_time"], r["reports_submitted"]), axis=1
    )
    return grouped.sort_values("period")


def detect_outliers(df: pd.DataFrame, z_threshold: float = OUTLIER_Z_THRESHOLD) -> pd.DataFrame:
    """
    Flag indicator_value readings that are unusual relative to that same
    facility's own history (a classic RHIS data-quality check: a facility
    reporting 400 malaria cases when it normally reports ~40 is far more
    often a data-entry error — e.g. an extra zero — than a real outbreak,
    and either way it needs a human to check it before the number reaches
    a donor report).

    Uses the median and median absolute deviation (MAD) of each facility's
    own history, converted to a robust z-score (the standard
    Iglewicz & Hoaglin approach), rather than mean/std — a single large
    outlier inflates a plain standard deviation enough to hide itself, but
    barely moves the median, which is exactly the failure mode this check
    needs to avoid.

    Only periods with an actual submitted report are considered. A month
    with no report has indicator_value=0 because there's no data, not
    because the facility recorded zero cases — treating that as a reading
    of "0" would flag every missed report as a statistical outlier, which
    is a reporting-completeness problem, not a data-quality one (and is
    already caught separately by facility_summary's completeness check).
    """
    validate_columns(df)
    submitted_df = df[df["reports_submitted"] > 0]
    rows = []
    for facility, group in submitted_df.groupby("facility"):
        values = group["indicator_value"].astype(float)
        if len(values) < 3:
            continue  # not enough history to judge an outlier
        median = values.median()
        mad = (values - median).abs().median()
        if mad == 0:
            continue  # no variation to measure against
        robust_z = 0.6745 * (values - median) / mad
        flagged = group[np.abs(robust_z) >= z_threshold].copy()
        if not flagged.empty:
            flagged["z_score"] = robust_z[np.abs(robust_z) >= z_threshold].round(2)
            flagged["facility_mean"] = round(values.mean(), 1)
            rows.append(flagged)
    if not rows:
        return df.iloc[0:0].assign(z_score=[], facility_mean=[])
    return pd.concat(rows).sort_values("z_score", key=abs, ascending=False)


def build_report(df: pd.DataFrame) -> dict:
    """Run every check and return everything a dashboard/PDF needs."""
    validate_columns(df)
    fac = facility_summary(df)
    per = period_summary(df)
    outliers = detect_outliers(df)

    total_expected = int(df["expected_reports"].sum())
    total_submitted = int(df["reports_submitted"].sum())
    total_on_time = int(df["reports_on_time"].sum())

    return {
        "facility_summary": fac,
        "period_summary": per,
        "outliers": outliers,
        "overall_completeness_pct": completeness_rate(total_submitted, total_expected),
        "overall_timeliness_pct": timeliness_rate(total_on_time, total_submitted),
        "facility_count": df["facility"].nunique(),
        "period_count": df["period"].nunique(),
        "flagged_facility_count": int(fac["flagged_low_completeness"].sum()),
        "outlier_count": len(outliers),
    }
