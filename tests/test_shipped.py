"""Tests that the shipped artifacts are the ones the code produces."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fpci import constants as C, csvio
from fpci.data import read_history
from fpci.model import curve, fit


class TestShippedSeries(unittest.TestCase):
    def test_rebuild_matches_the_file(self):
        rows = read_history()
        years, levels = [r.year for r in rows], [r.level for r in rows]
        expected = csvio.series_rows(rows, fit(years, levels), C.DEFAULT_HORIZON)
        self.assertEqual(csvio.read_series(), {r["year"]: {k: str(v) for k, v in r.items()} for r in expected})


class TestMetrics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(C.METRICS_JSON, encoding="utf-8") as handle:
            cls.metrics = json.load(handle)

    def test_identity(self):
        self.assertEqual(self.metrics["identity"]["abbreviation"], C.ABBREVIATION)
        self.assertEqual(self.metrics["identity"]["version"], C.VERSION)

    def test_fixture_all_passed(self):
        self.assertTrue(all(row["passed"] for row in self.metrics["fixture"]))

    def test_forecast_anchor_matches_history(self):
        anchor = self.metrics["forecast"][0]
        self.assertEqual(anchor["year"], C.LAST_YEAR)
        self.assertAlmostEqual(anchor["expected"], C.ANCHOR_LEVEL, places=9)

    def test_forecast_is_reproducible(self):
        rows = read_history()
        years, levels = [r.year for r in rows], [r.level for r in rows]
        recomputed = [r.as_dict() for r in curve(fit(years, levels), C.DEFAULT_HORIZON)]
        self.assertEqual(self.metrics["forecast"], csvio.rounded(recomputed))


class TestTablesExist(unittest.TestCase):
    def test_every_table_has_markdown_and_csv(self):
        for name in ("provenance", "fit", "forecast", "backtest", "coverage", "sensitivity", "escalation"):
            for ext in ("md", "csv"):
                path = os.path.join(C.TABLES_DIR, f"{name}.{ext}")
                self.assertTrue(os.path.exists(path), path)


if __name__ == "__main__":
    unittest.main()
