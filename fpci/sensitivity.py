"""How much the answer depends on the weighting choice.

The paper reports every scheme rather than picking one and defending it. If the
forward value barely moves across schemes, the reader learns that the weighting
argument is second order. If it moves a lot, the reader learns that the choice
must be justified. Both outcomes are informative.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import constants as C
from . import model as M


@dataclass(frozen=True)
class SchemeResult:
    scheme: str
    description: str
    alpha: float
    h1: float
    h2: float
    theta: float
    half_life_years: float
    effective_n: float
    training_start: int
    y2030: float
    y2035: float
    y2040: float
    p10_2040: float
    p90_2040: float
    nll: float

    def as_dict(self) -> dict:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def describe(spec: dict, years: list[int]) -> str:
    """A description derived from the spec, so it cannot drift from the scheme."""
    kind = spec["kind"]
    if kind == "uniform":
        return "every transition counts once"
    if kind == "manual":
        start, end = spec["years"]
        end = min(end, years[-1])
        return f"{start}-{end} weighted {spec['weight']:g}, rest 1"
    if kind == "decay":
        return f"half-life {spec['half_life']:g} years"
    if kind == "rolling":
        return f"{spec['start_year']}-{years[-1]} only, uniform"
    raise M.ModelError(f"unknown scheme kind {kind!r}")


def _weights(years: list[int], spec: dict) -> tuple[dict[int, float], float]:
    kind = spec["kind"]
    if kind == "uniform":
        return {}, 1.0
    if kind == "manual":
        start, end = spec["years"]
        return {y: spec["weight"] for y in range(start, end + 1) if y in years[2:]}, 1.0
    if kind == "decay":
        half = spec["half_life"]
        latest = years[-1]
        # 2 ** x, not math.exp2: exp2 is Python 3.11+ and the package targets 3.10.
        return {y: 2.0 ** (-(latest - y) / half) for y in years[2:]}, 1.0
    raise M.ModelError(f"unknown scheme kind {kind!r}")


def run(
    years: list[int],
    levels: list[float],
    schemes: dict | None = None,
    horizon: int = C.DEFAULT_HORIZON,
) -> list[SchemeResult]:
    schemes = schemes or C.WEIGHT_SCHEMES
    out: list[SchemeResult] = []
    for name, spec in schemes.items():
        if spec["kind"] == "rolling":
            start = spec["start_year"]
            keep = [i for i, y in enumerate(years) if y >= start]
            subset_years = [years[i] for i in keep]
            subset_levels = [levels[i] for i in keep]
            weights, default = {}, 1.0
        else:
            subset_years, subset_levels = years, levels
            weights, default = _weights(years, spec)

        fitted = M.fit(subset_years, subset_levels, weights=weights, default_weight=default)
        path = {row.year: row for row in M.curve(fitted, horizon)}
        out.append(
            SchemeResult(
                scheme=name,
                description=describe(spec, subset_years),
                alpha=fitted.alpha,
                h1=fitted.h1,
                h2=fitted.h2,
                theta=fitted.theta,
                half_life_years=fitted.half_life_years,
                effective_n=fitted.effective_n,
                training_start=subset_years[0],
                y2030=path[2030].expected,
                y2035=path[2035].expected,
                y2040=path[2040].expected,
                p10_2040=path[2040].p10,
                p90_2040=path[2040].p90,
                nll=fitted.nll,
            )
        )
    return out


def dispersion(results: list[SchemeResult], field: str = "y2040") -> dict:
    values = [getattr(r, field) for r in results]
    low, high = min(values), max(values)
    return {
        "field": field,
        "min": low,
        "max": high,
        "spread_absolute": high - low,
        "spread_relative": (high - low) / low,
        "mean": math.fsum(values) / len(values),
    }
