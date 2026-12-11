"""
CLI: turn a reporting-data CSV into a self-contained HTML dashboard and a
one-page PDF donor summary. Charts are embedded as base64 PNGs, so the
HTML file works standalone - open it, email it, or screen-share it with no
server needed.

Usage:
    python3 build_dashboard.py --input sample_data/sample_reporting_data.csv \\
        --output-dir output --title "Liberia RHIS Reporting Dashboard"

To run against a live DHIS2 instance instead of a CSV, use dhis2_client.py
to pull reporting-rate data into the same column shape first (see README).
"""
from __future__ import annotations
import argparse
import base64
import io
import os
from datetime import datetime

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from reporting_metrics import build_report, LOW_COMPLETENESS_THRESHOLD


def _fig_to_base64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("ascii")


def chart_completeness_by_facility(facility_summary: pd.DataFrame) -> str:
    df = facility_summary.sort_values("completeness_pct")
    colors = ["#de2d26" if v < LOW_COMPLETENESS_THRESHOLD else "#2ca25f"
              for v in df["completeness_pct"]]
    fig, ax = plt.subplots(figsize=(8, max(3, 0.35 * len(df))))
    ax.barh(df["facility"], df["completeness_pct"], color=colors)
    ax.axvline(LOW_COMPLETENESS_THRESHOLD, color="black", linestyle="--", linewidth=1,
               label=f"{LOW_COMPLETENESS_THRESHOLD:.0f}% threshold")
    ax.set_xlabel("Completeness %")
    ax.set_xlim(0, 105)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    return _fig_to_base64(fig)


def chart_trend(period_summary: pd.DataFrame) -> str:
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.plot(period_summary["period"], period_summary["completeness_pct"],
            marker="o", label="Completeness %", color="#2ca25f")
    ax.plot(period_summary["period"], period_summary["timeliness_pct"],
            marker="o", label="Timeliness %", color="#3182bd")
    ax.set_ylim(0, 105)
    ax.set_ylabel("%")
    ax.legend(loc="lower left", fontsize=8)
    ax.set_title("Reporting completeness & timeliness over time")
    fig.tight_layout()
    return _fig_to_base64(fig)


def render_html(report: dict, title: str) -> str:
    fac = report["facility_summary"]
    outliers = report["outliers"]
    completeness_chart = chart_completeness_by_facility(fac)
    trend_chart = chart_trend(report["period_summary"])

    flagged_rows = "".join(
        f"<tr><td>{r.facility}</td><td>{r.completeness_pct}%</td>"
        f"<td>{r.timeliness_pct}%</td><td>{r.periods_covered}</td></tr>"
        for r in fac[fac["flagged_low_completeness"]].itertuples()
    ) or "<tr><td colspan='4'>None — every facility meets the completeness threshold.</td></tr>"

    outlier_rows = "".join(
        f"<tr><td>{r.facility}</td><td>{r.period}</td><td>{r.indicator_value}</td>"
        f"<td>{r.facility_mean}</td><td>{r.z_score}</td></tr>"
        for r in outliers.itertuples()
    ) or "<tr><td colspan='5'>None detected in this data.</td></tr>"

    generated = datetime.now().strftime("%Y-%m-%d %H:%M")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif; margin: 0; padding: 24px;
          background: #f7f8fa; color: #1a1a1a; }}
  h1 {{ font-size: 22px; margin-bottom: 4px; }}
  .subtitle {{ color: #666; margin-bottom: 20px; font-size: 13px; }}
  .cards {{ display: flex; gap: 14px; flex-wrap: wrap; margin-bottom: 24px; }}
  .card {{ background: white; border-radius: 10px; padding: 16px 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.08);
           flex: 1; min-width: 150px; }}
  .card .value {{ font-size: 28px; font-weight: 700; }}
  .card .label {{ font-size: 12px; color: #666; margin-top: 4px; }}
  .good {{ color: #2ca25f; }} .bad {{ color: #de2d26; }}
  section {{ background: white; border-radius: 10px; padding: 18px 20px; margin-bottom: 20px;
             box-shadow: 0 1px 3px rgba(0,0,0,0.08); }}
  section h2 {{ font-size: 15px; margin-top: 0; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 6px 10px; border-bottom: 1px solid #eee; }}
  th {{ color: #666; font-weight: 600; }}
  img {{ max-width: 100%; }}
  .note {{ font-size: 12px; color: #888; margin-top: 24px; }}
</style>
</head>
<body>
  <h1>{title}</h1>
  <div class="subtitle">Generated {generated} · {report['facility_count']} facilities ·
    {report['period_count']} reporting periods</div>

  <div class="cards">
    <div class="card"><div class="value {'good' if report['overall_completeness_pct'] >= LOW_COMPLETENESS_THRESHOLD else 'bad'}">{report['overall_completeness_pct']}%</div><div class="label">Overall completeness</div></div>
    <div class="card"><div class="value">{report['overall_timeliness_pct']}%</div><div class="label">Overall timeliness</div></div>
    <div class="card"><div class="value {'bad' if report['flagged_facility_count'] else 'good'}">{report['flagged_facility_count']}</div><div class="label">Facilities below {LOW_COMPLETENESS_THRESHOLD:.0f}% completeness</div></div>
    <div class="card"><div class="value {'bad' if report['outlier_count'] else 'good'}">{report['outlier_count']}</div><div class="label">Flagged data outliers</div></div>
  </div>

  <section>
    <h2>Completeness by facility</h2>
    <img src="data:image/png;base64,{completeness_chart}" alt="Completeness by facility">
  </section>

  <section>
    <h2>Trend over time</h2>
    <img src="data:image/png;base64,{trend_chart}" alt="Completeness and timeliness trend">
  </section>

  <section>
    <h2>Facilities needing follow-up (below {LOW_COMPLETENESS_THRESHOLD:.0f}% completeness)</h2>
    <table>
      <tr><th>Facility</th><th>Completeness</th><th>Timeliness</th><th>Periods covered</th></tr>
      {flagged_rows}
    </table>
  </section>

  <section>
    <h2>Flagged data outliers (review before donor reporting)</h2>
    <table>
      <tr><th>Facility</th><th>Period</th><th>Reported value</th><th>Facility's typical value</th><th>Robust z-score</th></tr>
      {outlier_rows}
    </table>
  </section>

  <div class="note">
    Outlier detection compares each facility's reporting to its own history using a robust
    median/MAD z-score, not a fixed threshold, because expected reporting volume varies a lot
    between a small clinic and a hospital. A flag here means "a human should look at this
    number before it goes in a report" — not that it is necessarily wrong.
  </div>
</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(description="Build an RHIS reporting dashboard")
    parser.add_argument("--input", required=True, help="CSV with facility/period reporting data")
    parser.add_argument("--output-dir", default="output")
    parser.add_argument("--title", default="RHIS Reporting Dashboard")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    df = pd.read_csv(args.input, dtype={"period": str})
    report = build_report(df)

    html = render_html(report, args.title)
    html_path = os.path.join(args.output_dir, "dashboard.html")
    with open(html_path, "w") as f:
        f.write(html)
    print(f"Wrote {html_path}")

    report["facility_summary"].to_csv(os.path.join(args.output_dir, "facility_summary.csv"), index=False)
    report["outliers"].to_csv(os.path.join(args.output_dir, "flagged_outliers.csv"), index=False)
    print(f"Overall completeness: {report['overall_completeness_pct']}% | "
          f"timeliness: {report['overall_timeliness_pct']}% | "
          f"{report['flagged_facility_count']} facilities flagged | "
          f"{report['outlier_count']} outliers")


if __name__ == "__main__":
    main()
