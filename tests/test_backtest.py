"""Tests for the rolling-origin evaluation.

The design rule under test is that a forecast never sees the future.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fpci import backtest, constants as C
from fpci.data import read_history


def _history():
    rows = read_history()
    return [r.year for r in rows], [r.level for r in rows]


class TestDesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.years, cls.levels = _history()
        cls.origins = backtest.run(cls.years, cls.levels)

    def test_produces_observations(self):
        self.assertGreater(len(self.origins), 100)

    def test_no_look_ahead(self):
        # A row's origin year plus its horizon cannot be later than the target,
        # and the target is never later than the last observed year.
        for row in self.origins:
            self.assertEqual(row.year + row.horizon, row.target)
            self.assertLessEqual(row.target, self.years[-1])

    def test_first_origin_respected(self):
        self.assertGreaterEqual(min(r.year for r in self.origins), C.BACKTEST_FIRST_ORIGIN)

    def test_horizon_within_bounds(self):
        self.assertTrue(all(1 <= r.horizon <= C.BACKTEST_MAX_HORIZON for r in self.origins))

    def test_benchmarks_are_populated(self):
        for row in self.origins:
            self.assertGreater(row.model, 0)
            self.assertGreater(row.random_walk, 0)
            self.assertGreater(row.iid_growth, 0)
            self.assertGreater(row.trailing_growth, 0)


class TestSummary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        years, levels = _history()
        cls.origins = backtest.run(years, levels)
        cls.summary = backtest.summarise(cls.origins)
        cls.coverage = backtest.coverage_by_horizon(cls.origins)

    def test_one_row_per_horizon(self):
        self.assertEqual(len(self.summary), C.BACKTEST_MAX_HORIZON)
        self.assertEqual([r["horizon"] for r in self.summary], list(range(1, C.BACKTEST_MAX_HORIZON + 1)))

    def test_sample_shrinks_with_horizon(self):
        counts = [r["n"] for r in self.summary]
        self.assertTrue(all(b <= a for a, b in zip(counts, counts[1:])))

    def test_skill_definition(self):
        for row in self.summary:
            expected = 1 - row["mape_model"] / row["mape_random_walk"]
            self.assertAlmostEqual(row["skill_vs_random_walk"], expected, places=12)

    def test_coverage_sums_to_one(self):
        for row in self.coverage:
            self.assertAlmostEqual(row["inside"] + row["above"] + row["below"], 1.0, places=12)

    def test_best_benchmark_is_named(self):
        names = {"model", "random_walk", "iid_growth", "trailing_growth"}
        for row in self.summary:
            self.assertIn(row["best_benchmark"], names)


if __name__ == "__main__":
    unittest.main()
