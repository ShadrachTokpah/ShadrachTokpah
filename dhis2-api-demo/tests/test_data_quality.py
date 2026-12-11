"""
Unit tests for the data quality checks. These run instantly, with no
network connection and no live DHIS2 server, by testing against small
hand-built sample tables -- the standard way to test code that normally
talks to an external API.

Usage:
    python -m unittest discover tests
"""

import unittest
import pandas as pd
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from data_quality import (
    find_duplicate_ids,
    find_orphan_units,
    find_blank_or_short_names,
    completeness_score,
    run_all_checks,
)


def make_df(rows):
    return pd.DataFrame(rows)


class TestDataQuality(unittest.TestCase):
    def test_finds_duplicate_ids(self):
        df = make_df([
            {"id": "A1", "name": "Bong", "level": 2, "parent_name": "Liberia"},
            {"id": "A1", "name": "Bong (dup)", "level": 2, "parent_name": "Liberia"},
            {"id": "B2", "name": "Nimba", "level": 2, "parent_name": "Liberia"},
        ])
        dupes = find_duplicate_ids(df)
        self.assertEqual(len(dupes), 2)

    def test_finds_orphan_units(self):
        df = make_df([
            {"id": "A1", "name": "Liberia", "level": 1, "parent_name": "None"},
            {"id": "B2", "name": "Bong", "level": 2, "parent_name": "Liberia"},
            {"id": "C3", "name": "Ghost District", "level": 3, "parent_name": "Nowhere"},
        ])
        orphans = find_orphan_units(df)
        self.assertEqual(len(orphans), 1)
        self.assertEqual(orphans.iloc[0]["name"], "Ghost District")

    def test_finds_short_names(self):
        df = make_df([
            {"id": "A1", "name": "x", "level": 4},
            {"id": "B2", "name": "Ngelehun CHC", "level": 4},
        ])
        short = find_blank_or_short_names(df)
        self.assertEqual(len(short), 1)

    def test_completeness_score_full(self):
        df = make_df([
            {"name": "Bong", "level": 2, "parent_name": "Liberia"},
            {"name": "Nimba", "level": 2, "parent_name": "Liberia"},
        ])
        self.assertEqual(completeness_score(df), 100.0)

    def test_completeness_score_with_gaps(self):
        df = make_df([
            {"name": "Bong", "level": 2, "parent_name": None},
            {"name": "Nimba", "level": 2, "parent_name": "Liberia"},
        ])
        # 5 of 6 required cells filled
        self.assertAlmostEqual(completeness_score(df), 83.3, places=1)

    def test_run_all_checks_returns_expected_keys(self):
        df = make_df([
            {"id": "A1", "name": "Liberia", "level": 1, "parent_name": "None"},
        ])
        result = run_all_checks(df)
        self.assertIn("completeness_pct", result)
        self.assertIn("duplicate_ids", result)
        self.assertEqual(result["total_rows"], 1)


if __name__ == "__main__":
    unittest.main()
