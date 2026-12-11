"""
CLI: generate a one-page PDF donor summary from the same reporting data the
HTML dashboard uses — the kind of one-pager a Data Visibility Advisor
attaches to a monthly donor report.

Usage:
    python3 build_pdf_summary.py --input sample_data/sample_reporting_data.csv \\
        --output-dir output --title "Liberia RHIS Monthly Summary"
"""
from __future__ import annotations
import argparse
import os
from datetime import datetime

import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from reporting_metrics import build_report, LOW_COMPLETENESS_THRESHOLD


def build_pdf(report: dict, title: str, out_path: str):
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], fontSize=16)
    subtitle_style = ParagraphStyle("Subtitle", parent=styles["Normal"], textColor=colors.grey, fontSize=9)
    heading_style = ParagraphStyle("Heading", parent=styles["Heading2"], fontSize=12, spaceBefore=10)
    note_style = ParagraphStyle("Note", parent=styles["Normal"], fontSize=8, textColor=colors.grey)

    doc = SimpleDocTemplate(out_path, pagesize=letter,
                             topMargin=0.6 * inch, bottomMargin=0.6 * inch,
                             leftMargin=0.6 * inch, rightMargin=0.6 * inch)
    story = []

    generated = datetime.now().strftime("%Y-%m-%d")
    story.append(Paragraph(title, title_style))
    story.append(Paragraph(
        f"Generated {generated} &middot; {report['facility_count']} facilities &middot; "
        f"{report['period_count']} reporting periods", subtitle_style))
    story.append(Spacer(1, 12))

    summary_data = [
        ["Overall completeness", f"{report['overall_completeness_pct']}%"],
        ["Overall timeliness", f"{report['overall_timeliness_pct']}%"],
        ["Facilities below threshold", str(report["flagged_facility_count"])],
        ["Flagged data outliers", str(report["outlier_count"])],
    ]
    t = Table(summary_data, colWidths=[3 * inch, 2 * inch])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
    ]))
    story.append(t)

    story.append(Paragraph(f"Facilities below {LOW_COMPLETENESS_THRESHOLD:.0f}% completeness", heading_style))
    fac = report["facility_summary"]
    flagged = fac[fac["flagged_low_completeness"]]
    if flagged.empty:
        story.append(Paragraph("None — every facility meets the completeness threshold.", styles["Normal"]))
    else:
        rows = [["Facility", "Completeness", "Timeliness"]] + [
            [r.facility, f"{r.completeness_pct}%", f"{r.timeliness_pct}%"]
            for r in flagged.itertuples()
        ]
        t2 = Table(rows, colWidths=[3 * inch, 1.3 * inch, 1.3 * inch])
        t2.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0f0f0")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ]))
        story.append(t2)

    story.append(Paragraph("Flagged data outliers (review before submission)", heading_style))
    outliers = report["outliers"]
    if outliers.empty:
        story.append(Paragraph("None detected in this data.", styles["Normal"]))
    else:
        rows = [["Facility", "Period", "Reported", "Typical", "Z-score"]] + [
            [r.facility, r.period, str(r.indicator_value), str(r.facility_mean), str(r.z_score)]
            for r in outliers.itertuples()
        ]
        t3 = Table(rows, colWidths=[2.3 * inch, 1 * inch, 0.9 * inch, 0.9 * inch, 0.9 * inch])
        t3.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0f0f0")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ]))
        story.append(t3)

    story.append(Spacer(1, 14))
    story.append(Paragraph(
        "Outlier detection compares each facility's own reporting history (median/MAD robust "
        "z-score). A flag means the number is worth a human check before it is submitted — "
        "it is not automatically an error.", note_style))

    doc.build(story)


def main():
    parser = argparse.ArgumentParser(description="Build a one-page PDF RHIS donor summary")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output-dir", default="output")
    parser.add_argument("--title", default="RHIS Monthly Summary")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    df = pd.read_csv(args.input, dtype={"period": str})
    report = build_report(df)

    out_path = os.path.join(args.output_dir, "donor_summary.pdf")
    build_pdf(report, args.title, out_path)
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
