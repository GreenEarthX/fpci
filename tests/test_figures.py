"""Tests for the axis contract of the figures and the generated sources file.

A figure is a published object. These tests pin the properties a reader relies on:
a year label that reads as a year, an axis title that names its unit, a source line
inside the frame, and a citation for every level in the generated sources file.
"""

import csv
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "figures"))

import importlib.util

spec = importlib.util.spec_from_file_location(
    "make_figures", os.path.join(ROOT, "figures", "make_figures.py"))
make_figures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make_figures)

FIGURES_DIR = os.path.join(ROOT, "figures")
HISTORY = os.path.join(ROOT, "data", "cepci_history.csv")
SOURCES = os.path.join(ROOT, "sources", "sources.md")

TICK = re.compile(r'font-size="12" fill="#6b7280"[^>]*>([^<]+)<')
MIDDLE = re.compile(r'text-anchor="middle" font-size="12" fill="#6b7280"[^>]*>([^<]+)<')
AXIS_TITLE = re.compile(r'font-size="13" fill="#1a1a2e"[^>]*>([^<]+)<')

# Every figure names its unit: a dimension, a base, or a percentage.
UNIT = re.compile(r"\(-|\(%|\)|per year|%")

REQUIRED_LABELS = {
    "history.svg": ["Calendar year", "Cost index (-), base 1957-59 = 100"],
    "growth.svg": ["Calendar year", "Annual log growth (% per year)"],
    "fit.svg": ["Calendar year", "Cost index (-), base 1957-59 = 100"],
    "fan.svg": ["Calendar year", "Cost index (-), base 1957-59 = 100"],
    "skill.svg": ["Horizon (years ahead)", "Mean absolute percentage error (%)"],
    "coverage.svg": ["Horizon (years ahead)", "Share inside the band (%)"],
    "sensitivity.svg": ["Cost index (-), base 1957-59 = 100"],
    "comparison.svg": ["Calendar year", "Cost index (-), base 1957-59 = 100"],
}


def read(name):
    with open(os.path.join(FIGURES_DIR, name), encoding="utf-8") as handle:
        return handle.read()


class TestAxisHelpers(unittest.TestCase):
    def test_years_are_decade_aligned(self):
        self.assertEqual(make_figures.year_ticks(1963, 2025, 10),
                         [1963, 1970, 1980, 1990, 2000, 2010, 2020, 2025])
        self.assertEqual(make_figures.year_ticks(1963, 2040, 10),
                         [1963, 1970, 1980, 1990, 2000, 2010, 2020, 2030, 2040])

    def test_years_are_never_duplicated(self):
        for lo, hi in ((1963, 2025), (1964, 2025), (1970, 2040), (2020, 2040)):
            ticks = make_figures.year_ticks(lo, hi, 10)
            self.assertEqual(len(ticks), len(set(ticks)), ticks)
            self.assertLessEqual(ticks[0], lo)
            self.assertGreaterEqual(ticks[-1], hi)

    def test_value_ladder_stays_inside_the_span(self):
        ticks = make_figures.value_ticks(94, 1895, 8)
        self.assertEqual(ticks, [200.0, 400.0, 600.0, 800.0, 1000.0,
                                 1200.0, 1400.0, 1600.0, 1800.0])
        self.assertLessEqual(len(ticks), 10)


class TestShippedFigures(unittest.TestCase):
    def test_every_figure_exists(self):
        for name in REQUIRED_LABELS:
            self.assertTrue(os.path.exists(os.path.join(FIGURES_DIR, name)), name)

    def test_axis_titles_name_their_unit(self):
        for name, labels in REQUIRED_LABELS.items():
            text = read(name)
            titles = AXIS_TITLE.findall(text)
            for label in labels:
                self.assertIn(label, titles, f"{name}: missing axis title {label!r}")
            self.assertTrue(any(UNIT.search(title) for title in titles),
                            f"{name}: no axis title carries a unit")

    def test_year_ticks_are_integers(self):
        for name, labels in REQUIRED_LABELS.items():
            if "Calendar year" not in labels:
                continue
            for label in MIDDLE.findall(read(name)):
                self.assertRegex(label, r"^\d{4}$",
                                 f"{name}: year tick {label!r} is not a plain year")

    def test_no_duplicate_tick_label(self):
        for name in REQUIRED_LABELS:
            labels = TICK.findall(read(name))
            self.assertEqual(len(labels), len(set(labels)),
                             f"{name}: duplicate tick label in {labels}")

    def test_every_figure_states_its_source(self):
        for name in REQUIRED_LABELS:
            self.assertIn("Source:", read(name), name)

    def test_every_figure_has_a_title_and_a_role(self):
        for name in REQUIRED_LABELS:
            text = read(name)
            self.assertIn("<title>", text, name)
            self.assertIn('role="img"', text, name)


class TestSourcesFile(unittest.TestCase):
    def setUp(self):
        with open(HISTORY, encoding="utf-8", newline="") as handle:
            self.rows = list(csv.DictReader(handle))
        with open(SOURCES, encoding="utf-8") as handle:
            self.text = handle.read()

    def test_every_level_is_cited(self):
        for row in self.rows:
            self.assertRegex(self.text, rf"\|\s*{row['year']}\s*\|\s*{re.escape(row['level'])}\s*\|",
                             f"{row['year']} is missing from sources/sources.md")

    def test_every_era_has_one_citation(self):
        for era in {row["source"] for row in self.rows}:
            self.assertIn(f"`{era}`", self.text, era)

    def test_independence_is_stated(self):
        for path in ("NOTICE", "README.md"):
            with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
                body = handle.read()
            self.assertIn("not affiliated with", body, path)


if __name__ == "__main__":
    unittest.main()
