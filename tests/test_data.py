"""Tests for the history file and the data contract."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fpci import constants as C
from fpci.data import DataError, Observation, log_growth, provenance, read_history, validate


class TestHistory(unittest.TestCase):
    def setUp(self):
        self.rows = read_history()

    def test_shape(self):
        self.assertEqual(len(self.rows), C.OBSERVATIONS)
        self.assertEqual(self.rows[0].year, C.FIRST_YEAR)
        self.assertEqual(self.rows[-1].year, C.LAST_YEAR)

    def test_years_are_consecutive(self):
        years = [r.year for r in self.rows]
        self.assertEqual(years, list(range(C.FIRST_YEAR, C.LAST_YEAR + 1)))

    def test_anchor_matches_published_control(self):
        self.assertAlmostEqual(self.rows[-1].level, C.ANCHOR_LEVEL, places=9)

    def test_every_row_carries_provenance(self):
        for row in self.rows:
            self.assertIn(row.source, C.SOURCES)
            self.assertIn(row.status, C.STATUSES)

    def test_one_estimated_year(self):
        estimated = [r.year for r in self.rows if r.estimated]
        self.assertEqual(estimated, [2024])


class TestValidation(unittest.TestCase):
    def test_rejects_gap(self):
        rows = read_history()
        broken = rows[:5] + rows[6:]
        with self.assertRaises(DataError):
            validate(broken)

    def test_rejects_duplicate_year(self):
        rows = read_history()
        broken = rows[:5] + [rows[4]] + rows[5:]
        with self.assertRaises(DataError):
            validate(broken)

    def test_rejects_negative_level(self):
        rows = list(read_history())
        rows[0] = Observation(rows[0].year, -1.0, rows[0].source, rows[0].status)
        with self.assertRaises(DataError):
            validate(rows)

    def test_rejects_unknown_source(self):
        rows = list(read_history())
        rows[0] = Observation(rows[0].year, rows[0].level, "made_up", rows[0].status)
        with self.assertRaises(DataError):
            validate(rows)


class TestDerived(unittest.TestCase):
    def test_log_growth_length(self):
        rows = read_history()
        levels = [r.level for r in rows]
        self.assertEqual(len(log_growth(levels)), len(levels) - 1)

    def test_provenance_spans(self):
        prov = provenance(read_history())
        self.assertEqual(prov["observations"], C.OBSERVATIONS)
        self.assertEqual(prov["source_spans"]["vatavuk_2002"], [1963, 2000])
        self.assertEqual(prov["source_spans"]["gced_manchester"], [2001, 2024])
        self.assertAlmostEqual(prov["estimated_share"], 1 / 62, places=12)


if __name__ == "__main__":
    unittest.main()
