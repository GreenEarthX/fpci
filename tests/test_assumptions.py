"""Check that the assumption log still agrees with the code and the data."""

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fpci import constants as C
from fpci.data import provenance, read_history


class TestAssumptionLog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "ASSUMPTIONS.md"), encoding="utf-8") as handle:
            cls.text = handle.read()

    def _value(self, key):
        match = re.search(rf"^{re.escape(key)}\s*=\s*(.+)$", self.text, re.MULTILINE)
        self.assertIsNotNone(match, f"{key} not found in ASSUMPTIONS.md")
        return match.group(1).strip()

    def test_identity_matches(self):
        self.assertEqual(self._value("abbreviation"), C.ABBREVIATION)
        self.assertEqual(self._value("model"), C.MODEL)

    def test_years_match(self):
        self.assertEqual(self._value("first_year"), str(C.FIRST_YEAR))
        self.assertEqual(self._value("last_year"), str(C.LAST_YEAR))
        self.assertEqual(self._value("observations"), str(C.OBSERVATIONS))

    def test_anchor_matches(self):
        self.assertEqual(self._value("anchor_level"), str(C.ANCHOR_LEVEL))

    def test_limits_match(self):
        self.assertEqual(self._value("min_levels"), str(C.MIN_LEVELS))
        self.assertEqual(self._value("min_positive_transitions"), str(C.MIN_POSITIVE_TRANSITIONS))
        self.assertEqual(self._value("max_horizon"), str(C.MAX_HORIZON))

    def test_estimated_years_match_data(self):
        declared = self._value("estimated_years")
        actual = provenance(read_history())["estimated_years"]
        self.assertEqual(declared, str(actual))

    def test_sources_match_data(self):
        declared = self._value("sources")
        self.assertEqual(declared, "[" + ", ".join(C.SOURCES) + "]")

    def test_numbered_assumptions_are_unique(self):
        ids = re.findall(r"\|\s*A-(\d+)\s*\|", self.text)
        self.assertEqual(len(ids), len(set(ids)), "duplicate assumption id")


if __name__ == "__main__":
    unittest.main()
