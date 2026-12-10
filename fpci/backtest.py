"""Rolling-origin evaluation against benchmarks.

The only honest test of a forecast is one that could have been made at the time.
Every origin refits on the levels available up to that year and nothing after it.
Three benchmarks answer three different questions:

    random walk     does the model beat "no change at all"?
    iid growth      does it beat the sample average growth of its own training set?
    trailing 10y    does it beat the recent decade, extrapolated?

Nothing here selects a specification. A benchmark that wins is reported as
winning.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import constants as C
from . import model as M


@dataclass(frozen=True)
class Origin:
    year: int
    target: int
    horizon: int
    actual: float
    observed: float
    model: float
    low: float
    high: float
    random_walk: float
    iid_growth: float
    trailing_growth: float

    def as_dict(self) -> dict:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def _mean(values: list[float]) -> float:
    return math.fsum(values) / len(values)


def run(
    years: list[int],
    levels: list[float],
    first_origin: int = C.BACKTEST_FIRST_ORIGIN,
    max_horizon: int = C.BACKTEST_MAX_HORIZON,
    min_train: int = C.BACKTEST_MIN_TRAIN_LEVELS,
) -> list[Origin]:
    """Refit at every eligible origin and record every observable horizon."""
    rows: list[Origin] = []
    last = years[-1]
    for origin in range(first_origin, last):
        if origin not in years:
            continue
        index = years.index(origin)
        train_years, train_levels = years[: index + 1], levels[: index + 1]
        if len(train_years) < min_train:
            continue
        try:
            model = M.fit(train_years, train_levels)
        except M.ModelError:
            # A refused fit is a result: the origin is excluded, and reported.
            continue
        growths = [math.log(b / a) for a, b in zip(train_levels, train_levels[1:])]
        iid = _mean(growths)
        trailing = _mean(growths[-C.TREND_WINDOW_YEARS:])
        observed = train_levels[-1]
        path = M.curve(model, max_horizon)
        for step in range(1, max_horizon + 1):
            target = origin + step
            if target > last:
                break
            row = path[step]
            actual = levels[years.index(target)]
            rows.append(
                Origin(
                    year=origin,
                    target=target,
                    horizon=step,
                    actual=actual,
                    observed=observed,
                    model=row.expected,
                    low=row.p10,
                    high=row.p90,
                    random_walk=observed,
                    iid_growth=observed * math.exp(iid * step),
                    trailing_growth=observed * math.exp(trailing * step),
                )
            )
    return rows


def _mape(errors: list[float]) -> float:
    return math.fsum(abs(e) for e in errors) / len(errors)


def summarise(rows: list[Origin], max_horizon: int = C.BACKTEST_MAX_HORIZON) -> list[dict]:
    """Per-horizon accuracy, bias and band coverage."""
    out = []
    for step in range(1, max_horizon + 1):
        cell = [r for r in rows if r.horizon == step]
        if not cell:
            continue
        err = lambda name: [getattr(r, name) / r.actual - 1 for r in cell]
        model_err = err("model")
        rw_err = err("random_walk")
        iid_err = err("iid_growth")
        trail_err = err("trailing_growth")
        inside = sum(1 for r in cell if r.low <= r.actual <= r.high)
        out.append(
            {
                "horizon": step,
                "n": len(cell),
                "mape_model": _mape(model_err),
                "mape_random_walk": _mape(rw_err),
                "mape_iid_growth": _mape(iid_err),
                "mape_trailing_growth": _mape(trail_err),
                "bias_model": math.fsum(model_err) / len(cell),
                "skill_vs_random_walk": 1 - _mape(model_err) / _mape(rw_err) if _mape(rw_err) else None,
                "skill_vs_iid_growth": 1 - _mape(model_err) / _mape(iid_err) if _mape(iid_err) else None,
                "coverage_80": inside / len(cell),
                "best_benchmark": min(
                    (
                        ("model", _mape(model_err)),
                        ("random_walk", _mape(rw_err)),
                        ("iid_growth", _mape(iid_err)),
                        ("trailing_growth", _mape(trail_err)),
                    ),
                    key=lambda item: item[1],
                )[0],
            }
        )
    return out


def coverage_by_horizon(rows: list[Origin], max_horizon: int = C.BACKTEST_MAX_HORIZON) -> list[dict]:
    out = []
    for step in range(1, max_horizon + 1):
        cell = [r for r in rows if r.horizon == step]
        if not cell:
            continue
        inside = sum(1 for r in cell if r.low <= r.actual <= r.high)
        above = sum(1 for r in cell if r.actual > r.high)
        below = sum(1 for r in cell if r.actual < r.low)
        out.append(
            {
                "horizon": step,
                "n": len(cell),
                "inside": inside / len(cell),
                "above": above / len(cell),
                "below": below / len(cell),
            }
        )
    return out
