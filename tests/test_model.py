"""Tests for the model: arithmetic, refusals, determinism and the fixture."""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fpci import constants as C
from fpci.data import read_history
from fpci.model import ModelError, curve, effective_weights, fit


def _history():
    rows = read_history()
    return [r.year for r in rows], [r.level for r in rows]


class TestEffectiveWeights(unittest.TestCase):
    def setUp(self):
        self.years = list(range(1963, 2026))

    def test_length_matches_transitions(self):
        self.assertEqual(len(effective_weights(self.years)), len(self.years) - 2)

    def test_default_is_one(self):
        self.assertTrue(all(w == 1.0 for w in effective_weights(self.years)))

    def test_override_applies_to_one_end_year(self):
        weights = effective_weights(self.years, {2022: 3.0})
        index = self.years[2:].index(2022)
        self.assertEqual(weights[index], 3.0)
        self.assertEqual(sum(1 for w in weights if w == 3.0), 1)

    def test_zero_weight_is_allowed(self):
        weights = effective_weights(self.years, {2022: 0.0})
        self.assertEqual(weights.count(0.0), 1)

    def test_rejects_non_transition_year(self):
        with self.assertRaises(ModelError):
            effective_weights(self.years, {1963: 3.0})

    def test_rejects_negative_weight(self):
        with self.assertRaises(ModelError):
            effective_weights(self.years, {2022: -1.0})


class TestFit(unittest.TestCase):
    def setUp(self):
        years, levels = _history()
        self.years, self.levels = years, levels
        self.fit = fit(years, levels)

    def test_recovers_the_fixture(self):
        expected = C.FIXTURE["uniform"]
        self.assertAlmostEqual(self.fit.alpha, expected["alpha"], delta=C.TOL_PARAMETER)
        self.assertAlmostEqual(self.fit.h1, expected["h1"], delta=C.TOL_PARAMETER)
        self.assertAlmostEqual(self.fit.h2, expected["h2"], delta=C.TOL_PARAMETER)
        self.assertAlmostEqual(self.fit.nll, expected["nll"], delta=C.TOL_OBJECTIVE)

    def test_structural_identities(self):
        self.assertAlmostEqual(self.fit.phi, math.exp(-self.fit.alpha), places=12)
        self.assertAlmostEqual(self.fit.theta, self.fit.h2 / self.fit.alpha, places=12)
        self.assertAlmostEqual(self.fit.half_life_years, math.log(2) / self.fit.alpha, places=12)

    def test_persistence_is_interior(self):
        self.assertTrue(0 < self.fit.phi < 1)

    def test_effective_n_between_one_and_transitions(self):
        self.assertTrue(1 <= self.fit.effective_n <= self.fit.transitions)

    def test_uniform_nll_is_a_likelihood(self):
        # All weights one, so the reported objective is the negative log likelihood.
        self.assertLess(self.fit.nll, 0)

    def test_determinism(self):
        again = fit(self.years, self.levels)
        self.assertEqual(self.fit.as_dict(), again.as_dict())

    def test_rejects_too_few_levels(self):
        with self.assertRaises(ModelError):
            fit(self.years[:5], self.levels[:5])

    def test_rejects_non_consecutive_years(self):
        years = self.years[:5] + self.years[6:8]
        levels = self.levels[:5] + self.levels[6:8]
        with self.assertRaises(ModelError):
            fit(years, levels)

    def test_rejects_too_few_positive_transitions(self):
        weights = {y: 0.0 for y in self.years[2:-3]}
        with self.assertRaises(ModelError):
            fit(self.years, self.levels, weights=weights)

    def test_rejects_degenerate_series(self):
        years = list(range(2000, 2020))
        levels = [100.0 * (1.02 ** (y - 2000)) for y in years]
        with self.assertRaises(ModelError):
            fit(years, levels)

    def test_scaling_all_weights_leaves_the_optimum_alone(self):
        agree = fit(self.years, self.levels, default_weight=7.0)
        self.assertAlmostEqual(agree.alpha, self.fit.alpha, delta=1e-6)


class TestCurve(unittest.TestCase):
    def setUp(self):
        years, levels = _history()
        self.fit = fit(years, levels)
        self.rows = curve(self.fit, C.DEFAULT_HORIZON)

    def test_shape(self):
        self.assertEqual(len(self.rows), C.DEFAULT_HORIZON + 1)
        self.assertEqual(self.rows[0].horizon, 0)
        self.assertEqual(self.rows[-1].year, 2040)

    def test_anchor_row_is_the_last_observation(self):
        anchor = self.rows[0]
        self.assertEqual(anchor.expected, self.fit.last_level)
        self.assertEqual(anchor.p10, self.fit.last_level)
        self.assertEqual(anchor.p90, self.fit.last_level)

    def test_band_ordering_holds_everywhere(self):
        for row in self.rows[1:]:
            self.assertLess(row.p05, row.p10)
            self.assertLess(row.p10, row.median)
            self.assertLess(row.median, row.p90)
            self.assertLess(row.p90, row.p95)
            self.assertLess(row.p10, row.expected)
            self.assertLess(row.expected, row.p90)

    def test_band_widens_with_horizon(self):
        widths = [r.p90 - r.p10 for r in self.rows]
        self.assertTrue(all(a <= b for a, b in zip(widths, widths[1:])))

    def test_fixture_2040(self):
        expected = C.FIXTURE["uniform"]["y2040"]
        last = self.rows[-1]
        self.assertAlmostEqual(last.expected, expected["expected"], delta=C.TOL_INDEX)
        self.assertAlmostEqual(last.p10, expected["p10"], delta=C.TOL_INDEX)
        self.assertAlmostEqual(last.median, expected["p50"], delta=C.TOL_INDEX)
        self.assertAlmostEqual(last.p90, expected["p90"], delta=C.TOL_INDEX)

    def test_horizon_bounds(self):
        with self.assertRaises(ModelError):
            curve(self.fit, 0)
        with self.assertRaises(ModelError):
            curve(self.fit, C.MAX_HORIZON + 1)

    def test_rejects_non_integer_horizon(self):
        with self.assertRaises(ModelError):
            curve(self.fit, 5.5)


if __name__ == "__main__":
    unittest.main()
