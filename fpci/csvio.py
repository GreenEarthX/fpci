"""Export of the shipped series, and the escalation arithmetic.

The export keeps the publisher's history and our forward values in separate
columns, so that the file can never be read as claiming CEPCI published a value
it did not. Escalation is a pure ratio between two rows of that file.
"""

from __future__ import annotations

import csv
import json
import os

from . import constants as C
from . import model as M
from .data import Observation


def series_rows(observations: list[Observation], fit: M.Fit, horizon: int = C.DEFAULT_HORIZON) -> list[dict]:
    """One row per year, history and forward side by side."""
    forward = {row.year: row for row in M.curve(fit, horizon)}
    rows = []
    for obs in observations:
        projected = forward.get(obs.year)
        rows.append(
            {
                "year": obs.year,
                "cepci": obs.level,
                "source": obs.source,
                "status": obs.status,
                "fpci": "",
                "fpci_low": "",
                "fpci_high": "",
            }
        )
    for year in range(fit.last_year + 1, fit.last_year + horizon + 1):
        row = forward[year]
        rows.append(
            {
                "year": year,
                "cepci": "",
                "source": "",
                "status": "projected",
                "fpci": f"{row.expected:.4f}",
                "fpci_low": f"{row.p10:.4f}",
                "fpci_high": f"{row.p90:.4f}",
            }
        )
    return rows


def write_series(path: str, rows: list[dict]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def dropin_rows(observations: list[Observation], fit: M.Fit,
                horizon: int = C.DEFAULT_HORIZON) -> list[dict]:
    """The drop-in index table: one row per year, with the origin of the value.

    A tool that already holds a two-column index table can take this file in place
    of its own. `index_value` is the level, on the CEPCI scale for every row. The
    `origin` column says which rows are the published CEPCI levels and which are
    the FPCI forward values, so a projection is never read as a published level.

    The value column is not named after either index: the file carries two of them,
    and a header naming one would mislabel a third of the rows.
    """
    forward = {row.year: row for row in M.curve(fit, horizon)}
    rows = [
        {"year": obs.year, "index_value": f"{obs.level:.1f}", "origin": "CEPCI"}
        for obs in observations
    ]
    for year in range(fit.last_year + 1, fit.last_year + horizon + 1):
        rows.append({"year": year, "index_value": f"{forward[year].expected:.4f}", "origin": "FPCI"})
    return rows


def write_dropin(path: str, rows: list[dict]) -> None:
    """Write the drop-in table, with the same writer and line endings as the series."""
    write_series(path, rows)


def read_series(path: str | None = None) -> dict[int, dict]:
    """Read the shipped series back into a year-indexed mapping."""
    path = path or C.SERIES_CSV
    out: dict[int, dict] = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for raw in csv.DictReader(handle):
            out[int(raw["year"])] = raw
    return out


def _value(series: dict[int, dict], year: int) -> float:
    if year not in series:
        raise KeyError(f"{year} is outside the shipped series")
    row = series[year]
    value = row["fpci"] or row["cepci"]
    if not value:
        raise KeyError(f"{year} carries no value")
    return float(value)


def escalate(cost: float, from_year: int, to_year: int, series: dict[int, dict] | None = None) -> float:
    """Move a capital cost observed in one year to another.

    The ratio is all that matters: the index is dimensionless, so a cost in any
    currency scales by the same factor. This says nothing about what the project
    will actually cost, and it is not a price forecast.
    """
    series = series or read_series()
    return cost * _value(series, to_year) / _value(series, from_year)


def escalation_matrix(series: dict[int, dict] | None = None, basis: int | None = None, to_year: int = 2040) -> dict:
    series = series or read_series()
    basis = C.LAST_YEAR if basis is None else basis
    return {
        "basis_year": basis,
        "target_year": to_year,
        "factor": _value(series, to_year) / _value(series, basis),
        "central": _value(series, to_year),
        "low": float(series[to_year]["fpci_low"]),
        "high": float(series[to_year]["fpci_high"]),
    }


def rounded(value, digits: int = 6):
    """Recursively round floats so a file is identical across platforms.

    Floating-point libraries differ in the last unit in the last place, and the
    difference accumulates over a long sum. Rounding at six decimals removes that
    noise while keeping far more precision than any published value needs.
    """
    if isinstance(value, float):
        return round(value, digits)
    if isinstance(value, dict):
        return {k: rounded(v, digits) for k, v in value.items()}
    if isinstance(value, list):
        return [rounded(v, digits) for v in value]
    return value


def write_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(rounded(payload), indent=2, sort_keys=False, ensure_ascii=False))
        handle.write("\n")


def write_table(directory: str, name: str, header: list[str], rows: list[list], title: str = "") -> None:
    """Write one table as markdown and as CSV, byte-reproducibly."""
    os.makedirs(directory, exist_ok=True)
    with open(os.path.join(directory, f"{name}.csv"), "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows([[round(v, 6) if isinstance(v, float) else v for v in row] for row in rows])

    def render(value) -> str:
        if isinstance(value, float):
            return f"{value:,.4f}"
        return str(value)

    lines = []
    if title:
        lines.append(f"**{title}**")
        lines.append("")
    lines.append("| " + " | ".join(header) + " |")
    lines.append("| " + " | ".join("---" for _ in header) + " |")
    for row in rows:
        lines.append("| " + " | ".join(render(v) for v in row) + " |")
    with open(os.path.join(directory, f"{name}.md"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
