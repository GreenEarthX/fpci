"""Tests for the drop-in index table.

`data/fpci_values.csv` is the file a consumer takes in place of their own index
table. It carries one row per year, the level in `index_value`, the origin of every value,
and it must agree
with the pinned history and with the shipped series, year for year.
"""

import csv
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fpci import constants as C
from fpci.data import read_history


def _rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class TestDropinTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = _rows(C.DROPIN_CSV)
        cls.series = {int(r["year"]): r for r in _rows(C.SERIES_CSV)}

    def test_columns(self):
        self.assertEqual(list(self.rows[0]), ["year", "index_value", "origin"])

    def test_covers_every_year_from_the_first_published_to_the_horizon(self):
        years = [int(r["year"]) for r in self.rows]
        self.assertEqual(years, list(range(C.FIRST_YEAR, C.LAST_YEAR + C.DEFAULT_HORIZON + 1)))

    def test_origin_names_the_right_index(self):
        for row in self.rows:
            year = int(row["year"])
            expected = "CEPCI" if year <= C.LAST_YEAR else "FPCI"
            self.assertEqual(row["origin"], expected, year)

    def test_published_levels_match_the_pinned_history(self):
        history = {r.year: r.level for r in read_history()}
        for year, level in history.items():
            row = next(r for r in self.rows if int(r["year"]) == year)
            self.assertAlmostEqual(float(row["index_value"]), level, places=9, msg=str(year))

    def test_forward_values_match_the_shipped_series(self):
        for row in self.rows:
            year = int(row["year"])
            if year <= C.LAST_YEAR:
                continue
            self.assertEqual(float(row["index_value"]), float(self.series[year]["fpci"]), year)

    def test_anchor_and_last_year(self):
        by_year = {int(r["year"]): float(r["index_value"]) for r in self.rows}
        self.assertAlmostEqual(by_year[C.LAST_YEAR], C.ANCHOR_LEVEL, places=9)
        self.assertAlmostEqual(by_year[2040], 1404.2528, places=4)

    def test_a_reader_can_escalate_from_the_table_alone(self):
        by_year = {int(r["year"]): float(r["index_value"]) for r in self.rows}
        self.assertAlmostEqual(by_year[2040] / by_year[2024], 1.755316, places=6)


if __name__ == "__main__":
    unittest.main()
