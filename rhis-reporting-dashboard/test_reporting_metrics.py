import os
import sys
import unittest
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from reporting_metrics import (
    completeness_rate, timeliness_rate, facility_summary, period_summary,
    detect_outliers, build_report, validate_columns, LOW_COMPLETENESS_THRESHOLD,
)


def make_df(rows):
    return pd.DataFrame(rows, columns=[
        "facility", "period", "expected_reports", "reports_submitted",
        "reports_on_time", "indicator_value",
    ])


class TestRateFormulas(unittest.TestCase):
    def test_completeness_rate_basic(self):
        self.assertEqual(completeness_rate(8, 10), 80.0)

    def test_completeness_rate_zero_expected_is_nan(self):
        self.assertTrue(pd.isna(completeness_rate(0, 0)))

    def test_timeliness_rate_basic(self):
        self.assertEqual(timeliness_rate(6, 8), 75.0)

    def test_timeliness_rate_zero_submitted_is_nan(self):
        self.assertTrue(pd.isna(timeliness_rate(0, 0)))


class TestValidation(unittest.TestCase):
    def test_missing_column_raises(self):
        df = pd.DataFrame({"facility": ["A"]})
        with self.assertRaises(ValueError):
            validate_columns(df)


class TestFacilitySummary(unittest.TestCase):
    def test_perfect_facility_not_flagged(self):
        df = make_df([
            ["Clinic A", "2026-01", 1, 1, 1, 10],
            ["Clinic A", "2026-02", 1, 1, 1, 12],
        ])
        summary = facility_summary(df)
        row = summary[summary["facility"] == "Clinic A"].iloc[0]
        self.assertEqual(row["completeness_pct"], 100.0)
        self.assertFalse(row["flagged_low_completeness"])

    def test_poor_reporting_facility_is_flagged(self):
        df = make_df([
            ["Clinic B", "2026-01", 1, 0, 0, 0],
            ["Clinic B", "2026-02", 1, 1, 0, 5],
        ])
        summary = facility_summary(df)
        row = summary[summary["facility"] == "Clinic B"].iloc[0]
        self.assertEqual(row["completeness_pct"], 50.0)
        self.assertTrue(row["flagged_low_completeness"])
        self.assertLess(row["completeness_pct"], LOW_COMPLETENESS_THRESHOLD)

    def test_sorted_worst_first(self):
        df = make_df([
            ["Good Clinic", "2026-01", 1, 1, 1, 5],
            ["Bad Clinic", "2026-01", 1, 0, 0, 0],
        ])
        summary = facility_summary(df)
        self.assertEqual(summary.iloc[0]["facility"], "Bad Clinic")


class TestPeriodSummary(unittest.TestCase):
    def test_aggregates_across_facilities(self):
        df = make_df([
            ["A", "2026-01", 1, 1, 1, 5],
            ["B", "2026-01", 1, 0, 0, 0],
        ])
        summary = period_summary(df)
        row = summary[summary["period"] == "2026-01"].iloc[0]
        self.assertEqual(row["completeness_pct"], 50.0)


class TestOutliers(unittest.TestCase):
    def test_flags_a_clear_spike(self):
        rows = []
        for month in range(1, 7):
            rows.append(["Clinic C", f"2026-{month:02d}", 1, 1, 1, 40 + month])
        rows.append(["Clinic C", "2026-07", 1, 1, 1, 400])  # obvious data-entry error
        df = make_df(rows)
        outliers = detect_outliers(df)
        self.assertEqual(len(outliers), 1)
        self.assertEqual(outliers.iloc[0]["period"], "2026-07")

    def test_no_outliers_for_stable_facility(self):
        rows = [["Clinic D", f"2026-{m:02d}", 1, 1, 1, 50] for m in range(1, 7)]
        df = make_df(rows)
        outliers = detect_outliers(df)
        self.assertEqual(len(outliers), 0)

    def test_missing_reports_are_not_treated_as_zero_outliers(self):
        # A facility that reports consistently but misses a couple of
        # months should NOT have those missed months flagged as outlier
        # "0" readings - that's a completeness problem, not a data one.
        rows = []
        for month in range(1, 8):
            if month in (3, 6):
                rows.append(["Clinic G", f"2026-{month:02d}", 1, 0, 0, 0])
            else:
                rows.append(["Clinic G", f"2026-{month:02d}", 1, 1, 1, 50])
        df = make_df(rows)
        outliers = detect_outliers(df)
        self.assertEqual(len(outliers), 0)

    def test_short_history_is_skipped_not_flagged(self):
        df = make_df([
            ["New Clinic", "2026-01", 1, 1, 1, 5],
            ["New Clinic", "2026-02", 1, 1, 1, 500],
        ])
        outliers = detect_outliers(df)
        self.assertEqual(len(outliers), 0)  # fewer than 3 periods -> not enough history to judge


class TestBuildReport(unittest.TestCase):
    def test_full_report_shape(self):
        rows = []
        for month in range(1, 5):
            rows.append(["Clinic E", f"2026-{month:02d}", 1, 1, 1, 30])
            rows.append(["Clinic F", f"2026-{month:02d}", 1, 0, 0, 0])
        df = make_df(rows)
        report = build_report(df)
        self.assertEqual(report["facility_count"], 2)
        self.assertEqual(report["period_count"], 4)
        self.assertEqual(report["flagged_facility_count"], 1)
        self.assertEqual(report["overall_completeness_pct"], 50.0)


if __name__ == "__main__":
    unittest.main()
