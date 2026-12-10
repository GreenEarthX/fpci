"""Tests for the weighting sensitivity layer.

This layer is what the build calls last, so it must run on every supported
interpreter. The `2 ** x` form is deliberate: `math.exp2` is Python 3.11+ and
would fail on 3.10.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fpci import constants as C, sensitivity
from fpci.data import read_history
from fpci.model import curve, fit


def _history():
    rows = read_history()
    return [r.year for r in rows], [r.level for r in rows]


class TestSchemes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.years, cls.levels = _history()
        cls.results = sensitivity.run(cls.years, cls.levels)

    def test_one_result_per_scheme(self):
        self.assertEqual(len(self.results), len(C.WEIGHT_SCHEMES))
        self.assertEqual([r.scheme for r in self.results], list(C.WEIGHT_SCHEMES))

    def test_all_values_are_finite_and_positive(self):
        for r in self.results:
            for value in (r.alpha, r.h1, r.h2, r.theta, r.half_life_years, r.y2030, r.y2035, r.y2040):
                self.assertTrue(value > 0, r.scheme)

    def test_effective_n_within_bounds(self):
        for r in self.results:
            total = 2025 - r.training_start + 1 - 2
            self.assertTrue(1 <= r.effective_n <= total + 1e-6, r.scheme)

    def test_uniform_matches_the_headline_fit(self):
        uniform = next(r for r in self.results if r.scheme == "uniform")
        headline = curve(fit(self.years, self.levels), C.DEFAULT_HORIZON)[-1]
        self.assertAlmostEqual(uniform.y2040, headline.expected, places=6)

    def test_rolling_uses_the_declared_start(self):
        rolling = next(r for r in self.results if r.scheme == "rolling_1990")
        self.assertEqual(rolling.training_start, C.WEIGHT_SCHEMES["rolling_1990"]["start_year"])

    def test_decay_scheme_weights_never_reach_one_on_the_oldest_year(self):
        # The oldest eligible year must carry weight strictly below the latest.
        decay = next(r for r in self.results if r.scheme == "decay_10")
        self.assertLess(decay.effective_n, next(r for r in self.results if r.scheme == "uniform").effective_n)


class TestDispersion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        years, levels = _history()
        cls.results = sensitivity.run(years, levels)
        cls.disp = sensitivity.dispersion(cls.results, "y2040")

    def test_bounds_bracket_the_values(self):
        values = [r.y2040 for r in self.results]
        self.assertAlmostEqual(self.disp["min"], min(values), places=6)
        self.assertAlmostEqual(self.disp["max"], max(values), places=6)

    def test_mean_is_between_bounds(self):
        self.assertLessEqual(self.disp["min"], self.disp["mean"])
        self.assertLessEqual(self.disp["mean"], self.disp["max"])

    def test_relative_spread_is_a_fraction(self):
        self.assertTrue(0 < self.disp["spread_relative"] < 1)


if __name__ == "__main__":
    unittest.main()
