import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pull_reporting_data import (
    parse_analytics_table, reporting_rates_from_tables, attach_indicator_values,
)

# Hand-built fixtures matching DHIS2's documented analytics-table response
# shape: {"headers": [...], "rows": [[...]], "metaData": {"items": {...}}}.
# UIDs are fictitious 11-character DHIS2-style ids.

ORG_UNIT_ITEMS = {
    "ouClinicA01": {"name": "Clinic A"},
    "ouClinicB02": {"name": "Clinic B"},
}

HEADERS = [{"name": "dx"}, {"name": "ou"}, {"name": "pe"}, {"name": "value"}]


def make_table(dx_uid, rows):
    """rows: list of (ou_uid, period, value)"""
    return {
        "headers": HEADERS,
        "rows": [[dx_uid, ou, pe, str(v)] for ou, pe, v in rows],
        "metaData": {"items": {**ORG_UNIT_ITEMS, dx_uid: {"name": "Fake indicator"}}},
    }


class TestParseAnalyticsTable(unittest.TestCase):
    def test_resolves_names_and_numeric_values(self):
        raw = make_table("dsActualRpt1", [
            ("ouClinicA01", "202601", 1),
            ("ouClinicB02", "202601", 0),
        ])
        df = parse_analytics_table(raw)
        self.assertEqual(len(df), 2)
        self.assertEqual(set(df["ou_name"]), {"Clinic A", "Clinic B"})
        self.assertTrue(pd_is_numeric(df["value"]))

    def test_unknown_uid_falls_back_to_uid_itself(self):
        raw = make_table("dsActualRpt1", [("ouUnknown999", "202601", 1)])
        df = parse_analytics_table(raw)
        self.assertEqual(df.iloc[0]["ou_name"], "ouUnknown999")


class TestReportingRatesFromTables(unittest.TestCase):
    def test_merges_actual_expected_on_time(self):
        tables = {
            "expected": parse_analytics_table(make_table("ds1.EXPECTED_REPORTS", [
                ("ouClinicA01", "202601", 1), ("ouClinicB02", "202601", 1),
            ])),
            "actual": parse_analytics_table(make_table("ds1.ACTUAL_REPORTS", [
                ("ouClinicA01", "202601", 1), ("ouClinicB02", "202601", 0),
            ])),
            "on_time": parse_analytics_table(make_table("ds1.ACTUAL_REPORTS_ON_TIME", [
                ("ouClinicA01", "202601", 1), ("ouClinicB02", "202601", 0),
            ])),
        }
        merged = reporting_rates_from_tables(tables)
        row_a = merged[merged["facility"] == "Clinic A"].iloc[0]
        self.assertEqual(row_a["expected_reports"], 1)
        self.assertEqual(row_a["reports_submitted"], 1)
        self.assertEqual(row_a["reports_on_time"], 1)

        row_b = merged[merged["facility"] == "Clinic B"].iloc[0]
        self.assertEqual(row_b["reports_submitted"], 0)

    def test_missing_period_for_one_facility_fills_zero_not_nan(self):
        tables = {
            "expected": parse_analytics_table(make_table("ds1.EXPECTED_REPORTS", [
                ("ouClinicA01", "202601", 1), ("ouClinicA01", "202602", 1),
            ])),
            "actual": parse_analytics_table(make_table("ds1.ACTUAL_REPORTS", [
                ("ouClinicA01", "202601", 1),  # no row at all for 202602 - facility didn't report
            ])),
            "on_time": parse_analytics_table(make_table("ds1.ACTUAL_REPORTS_ON_TIME", [
                ("ouClinicA01", "202601", 1),
            ])),
        }
        merged = reporting_rates_from_tables(tables)
        row = merged[merged["period"] == "202602"].iloc[0]
        self.assertEqual(row["reports_submitted"], 0)
        self.assertEqual(row["reports_on_time"], 0)


class TestAttachIndicatorValues(unittest.TestCase):
    def test_joins_indicator_onto_reporting_rows(self):
        reporting_df = pd_dataframe_from_rows([
            ["Clinic A", "202601", 1, 1, 1],
            ["Clinic B", "202601", 1, 0, 0],
        ], columns=["facility", "period", "expected_reports", "reports_submitted", "reports_on_time"])
        indicator_table = parse_analytics_table(make_table("deMalariaCases", [
            ("ouClinicA01", "202601", 42),
        ]))
        result = attach_indicator_values(reporting_df, indicator_table)
        row_a = result[result["facility"] == "Clinic A"].iloc[0]
        self.assertEqual(row_a["indicator_value"], 42)
        row_b = result[result["facility"] == "Clinic B"].iloc[0]
        self.assertEqual(row_b["indicator_value"], 0)  # no indicator data -> defaults to 0, not NaN

    def test_output_matches_dashboard_required_columns(self):
        reporting_df = pd_dataframe_from_rows([
            ["Clinic A", "202601", 1, 1, 1],
        ], columns=["facility", "period", "expected_reports", "reports_submitted", "reports_on_time"])
        indicator_table = parse_analytics_table(make_table("deMalariaCases", [("ouClinicA01", "202601", 5)]))
        result = attach_indicator_values(reporting_df, indicator_table)
        self.assertEqual(
            list(result.columns),
            ["facility", "period", "expected_reports", "reports_submitted", "reports_on_time", "indicator_value"],
        )


# small helpers so this file doesn't need a top-level pandas import name clash
def pd_is_numeric(series):
    import pandas as pd
    return pd.api.types.is_numeric_dtype(series)


def pd_dataframe_from_rows(rows, columns):
    import pandas as pd
    return pd.DataFrame(rows, columns=columns)


if __name__ == "__main__":
    unittest.main()
