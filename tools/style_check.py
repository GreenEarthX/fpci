"""Check the repository prose against the writing rules.

Run from the repository root:

    python tools/style_check.py

Exits 1 when a rule is broken, so CI fails on the prose the same way it fails on a
number. Rules are checked on prose only: fenced code blocks and table rows are
skipped, since a table cell is a value or a label, not a sentence.
"""

from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TEXT_FILES = [
    "README.md",
    "CONTRIBUTING.md",
    "NOTICE",
    "ASSUMPTIONS.md",
    "CHANGELOG.md",
    "sources/sources.md",
    "paper/Forward Plant Cost Index - Technical Paper.md",
    "data/README.md",
]

# Errors stop the build. Warnings are reported and do not.
EM_DASH = "\u2014"
EN_DASH = "\u2013"

HEDGES = [
    r"\bit seems\b", r"\bperhaps\b", r"\barguably\b", r"\bpresumably\b",
    r"\bwe believe\b", r"\bmight be\b", r"\bcould be\b", r"\bshould probably\b",
]

FILLER_OPENERS = [
    r"^\s*It is worth noting\b", r"^\s*It should be noted\b", r"^\s*Note that\b",
    r"^\s*In other words\b", r"^\s*As we (?:can )?see\b", r"^\s*Basically\b",
    r"^\s*Needless to say\b", r"^\s*It is important to\b",
]

SELF_PRAISE = [
    r"\bhonest(?:ly)?\b", r"\bthis (?:work|project|document|repository) is (?:honest|transparent|rigorous|careful)\b",
    r"\bstated rather than (?:buried|hidden)\b", r"\bto be (?:fully )?honest\b",
    r"\bwe are being (?:honest|transparent|careful)\b",
]

# Warned, not failed: a negation can be the right shape in a boundary sentence.
NEGATION_THESIS = [
    r"\bis not a\b[^.]{0,60}\bit is\b", r"\bnot only\b[^.]{0,40}\bbut\b",
    r"\bnot\b[^.]{0,40}\bbut rather\b",
]

NEGATION_HEADINGS = [r"^#+ .*\bWhat it is not\b", r"^#+ .*Not a\b", r"^#+ .*\bWhat this is not\b"]


def prose_lines(path):
    """Yield (line number, text) for prose lines, skipping code and tables."""
    in_fence = False
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            stripped = line.rstrip("\n")
            if stripped.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            if stripped.lstrip().startswith("|"):
                continue
            if stripped.lstrip().startswith("<"):
                continue
            yield number, stripped


def check(path, errors, warnings):
    for number, line in prose_lines(path):
        for label, pattern in (("em dash", EM_DASH), ("en dash", EN_DASH)):
            if pattern in line:
                errors.append(f"{path}:{number}: {label}")
        for pattern in HEDGES:
            if re.search(pattern, line, re.IGNORECASE):
                errors.append(f"{path}:{number}: hedge: {pattern}")
        for pattern in FILLER_OPENERS:
            if re.search(pattern, line):
                errors.append(f"{path}:{number}: filler opener: {pattern}")
        for pattern in SELF_PRAISE:
            if re.search(pattern, line, re.IGNORECASE):
                errors.append(f"{path}:{number}: self-assessment: {pattern}")
        for pattern in NEGATION_HEADINGS:
            if re.search(pattern, line, re.IGNORECASE):
                errors.append(f"{path}:{number}: negation heading: {line.strip()}")
        for pattern in NEGATION_THESIS:
            if re.search(pattern, line, re.IGNORECASE):
                warnings.append(f"{path}:{number}: negation thesis: {line.strip()[:90]}")


def main():
    errors, warnings = [], []
    checked = 0
    for relative in TEXT_FILES:
        path = os.path.join(ROOT, relative)
        if not os.path.exists(path):
            continue
        checked += 1
        check(relative.replace(os.sep, "/"), errors, warnings)

    for warning in warnings:
        print("warning:", warning)
    for error in errors:
        print("error:", error)
    print(f"style_check: {checked} files, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
