"""Tests for the exported series and the escalation arithmetic."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fpci import constants as C, csvio
from fpci.data import read_history
from fpci.model import curve, fit


def _shipped():
    return csvio.read_series()


class TestSeriesFile(unittest.TestCase):
    def setUp(self):
        self.series = _shipped()

    def test_covers_history_and_forward(self):
        self.assertIn(C.FIRST_YEAR, self.series)
        self.assertIn(C.LAST_YEAR, self.series)
        self.assertIn(C.LAST_YEAR + C.DEFAULT_HORIZON, self.series)

    def test_history_column_is_never_a_forward_value(self):
        # Every year with a cepci value is a published or estimated observation.
        for year, row in self.series.items():
            if row["cepci"]:
                self.assertLessEqual(year, C.LAST_YEAR)
                self.assertEqual(row["fpci"], "")

    def test_forward_column_is_never_history(self):
        for year, row in self.series.items():
            if row["fpci"]:
                self.assertGreater(year, C.LAST_YEAR)
                self.assertEqual(row["cepci"], "")

    def test_forward_rows_carry_a_band(self):
        row = self.series[C.LAST_YEAR + C.DEFAULT_HORIZON]
        self.assertLess(float(row["fpci_low"]), float(row["fpci"]))
        self.assertLess(float(row["fpci"]), float(row["fpci_high"]))


class TestEscalation(unittest.TestCase):
    def test_ratio_identity(self):
        series = _shipped()
        doubled = csvio.escalate(1000.0, 2024, 2040, series)
        self.assertAlmostEqual(
            doubled / 1000.0,
            float(series[2040]["fpci"]) / float(series[2024]["cepci"]),
            places=9,
        )

    def test_escalating_to_the_same_year_is_the_identity(self):
        series = _shipped()
        self.assertAlmostEqual(csvio.escalate(12345.0, 2013, 2013, series), 12345.0, places=6)

    def test_currency_scales_with_the_ratio(self):
        series = _shipped()
        one = csvio.escalate(1.0, 2013, 2040, series)
        two = csvio.escalate(2.0, 2013, 2040, series)
        self.assertAlmostEqual(two, 2 * one, places=9)

    def test_out_of_range_year_is_refused(self):
        series = _shipped()
        with self.assertRaises(KeyError):
            csvio.escalate(1000.0, 1900, 2040, series)

    def test_matrix_matches_the_series(self):
        matrix = csvio.escalation_matrix(_shipped())
        self.assertEqual(matrix["basis_year"], 2024)
        self.assertEqual(matrix["target_year"], 2040)


class TestRoundTrip(unittest.TestCase):
    def test_write_then_read(self):
        rows = csvio.series_rows(read_history(), fit(*_history_arrays()), C.DEFAULT_HORIZON)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "series.csv")
            csvio.write_series(path, rows)
            back = csvio.read_series(path)
        self.assertEqual(len(back), len(rows))
        self.assertEqual(back[2040]["status"], "projected")


def _history_arrays():
    rows = read_history()
    return [r.year for r in rows], [r.level for r in rows]


if __name__ == "__main__":
    unittest.main()
