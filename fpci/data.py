"""Reading and validating the pinned history.

The history file is the single source of truth. Nothing here fetches, infers
or repairs a value: an observation is either in the file, with its provenance,
or it is missing and the code refuses to run.
"""

from __future__ import annotations

import csv
import math
from collections import Counter
from dataclasses import dataclass

from . import constants as C


class DataError(ValueError):
    """Raised when the history file does not satisfy the data contract."""


@dataclass(frozen=True)
class Observation:
    year: int
    level: float
    source: str
    status: str

    @property
    def estimated(self) -> bool:
        return self.status == "estimated"


def read_history(path: str | None = None) -> list[Observation]:
    """Read the pinned history, in file order."""
    path = path or C.HISTORY_CSV
    rows: list[Observation] = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"year", "level", "source", "status"}
        if not required.issubset(reader.fieldnames or []):
            raise DataError(f"history must carry columns {sorted(required)}")
        for raw in reader:
            rows.append(
                Observation(
                    year=int(raw["year"]),
                    level=float(raw["level"]),
                    source=raw["source"].strip(),
                    status=raw["status"].strip(),
                )
            )
    validate(rows)
    return rows


def validate(rows: list[Observation]) -> None:
    """Enforce the contract. Any violation is fatal, never repaired."""
    if len(rows) < C.MIN_LEVELS:
        raise DataError(f"at least {C.MIN_LEVELS} annual levels are required")
    years = [r.year for r in rows]
    if len(set(years)) != len(years):
        raise DataError("duplicate year in history")
    if any(b - a != 1 for a, b in zip(years, years[1:])):
        raise DataError("years must be consecutive and increasing; gaps are not interpolated")
    for r in rows:
        if not math.isfinite(r.level) or r.level <= 0:
            raise DataError(f"year {r.year}: level must be finite and positive")
        if r.source not in C.SOURCES:
            raise DataError(f"year {r.year}: unknown source {r.source!r}")
        if r.status not in C.STATUSES:
            raise DataError(f"year {r.year}: unknown status {r.status!r}")


def years(rows: list[Observation]) -> list[int]:
    return [r.year for r in rows]


def levels(rows: list[Observation]) -> list[float]:
    return [r.level for r in rows]


def log_growth(series: list[float]) -> list[float]:
    """Annual log growth, one value per transition. Length is len(series) - 1."""
    return [math.log(b / a) for a, b in zip(series, series[1:])]


def provenance(rows: list[Observation]) -> dict:
    """A compact description of where the history comes from."""
    by_source = Counter(r.source for r in rows)
    estimated = [r.year for r in rows if r.estimated]
    spans: dict[str, list[int]] = {}
    for r in rows:
        span = spans.setdefault(r.source, [r.year, r.year])
        span[0] = min(span[0], r.year)
        span[1] = max(span[1], r.year)
    return {
        "observations": len(rows),
        "first_year": rows[0].year,
        "last_year": rows[-1].year,
        "by_source": dict(sorted(by_source.items())),
        "source_spans": {k: v for k, v in sorted(spans.items())},
        "estimated_years": estimated,
        "estimated_share": len(estimated) / len(rows),
    }
