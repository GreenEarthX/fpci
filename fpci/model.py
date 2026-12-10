"""The model: mean-reverting annual log growth, calibrated by weighted likelihood.

Specification, on annual index levels I[t]:

    g[t]  = ln(I[t] / I[t-1])                     annual log escalation
    dg    = (H2 - alpha g) dt + H1 dW             Ornstein-Uhlenbeck on growth

    phi   = exp(-alpha)                           persistence
    theta = H2 / alpha                            long-run mean growth
    c     = (1 - phi) theta                       intercept of the AR(1)
    q     = H1^2 (1 - exp(-2 alpha)) / (2 alpha)  conditional variance

    r[t]  = g[t] - phi g[t-1] - c
    NLL   = 0.5 sum_t w[t] ( ln(2 pi q) + r[t]^2 / q )

The likelihood is profiled: for a given phi the maximum-likelihood intercept and
variance are the weighted least-squares ones, so only phi needs a search. The
search is a deterministic grid plus golden section, with no third-party
dependency and no random start, which is why two runs on the same file agree to
the last digit.

Weights belong to transition end years. The first two levels are lag-only. A
zero weight removes a residual from the objective; it does not remove the level
from the lag of the next transition.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import constants as C


class ModelError(ValueError):
    """Raised when a fit is refused rather than reported."""


@dataclass(frozen=True)
class Fit:
    phi: float
    c: float
    q: float
    alpha: float
    h1: float
    h2: float
    theta: float
    half_life_years: float
    nll: float
    observations: int
    transitions: int
    positive_transitions: int
    weight_sum: float
    effective_n: float
    first_year: int
    last_year: int
    last_level: float
    last_growth: float
    method: str = C.MODEL
    version: str = C.VERSION

    @property
    def long_run_simple_growth(self) -> float:
        return math.expm1(self.theta)

    def as_dict(self) -> dict:
        out = {k: getattr(self, k) for k in self.__dataclass_fields__}
        out["long_run_simple_growth"] = self.long_run_simple_growth
        return out


# --------------------------------------------------------------------------
# Weighted least squares, the profiled part of the likelihood
# --------------------------------------------------------------------------


def _conditional(phi: float, x: list[float], y: list[float], w: list[float]):
    """Intercept and innovation variance at a fixed persistence.

    For a given phi the likelihood is maximised by the weighted mean of the
    residual and the weighted mean square, so this is the profile at phi.
    """
    total = math.fsum(w)
    if total <= 0:
        raise ModelError("all weights are zero")
    c = math.fsum(wi * (yi - phi * xi) for wi, xi, yi in zip(w, x, y)) / total
    resid = [yi - phi * xi - c for xi, yi in zip(x, y)]
    q = math.fsum(wi * ri * ri for wi, ri in zip(w, resid)) / total
    return c, q, resid


def _ols(x: list[float], y: list[float], w: list[float]):
    """Free weighted least squares. An independent reading of the same optimum.

    Used only as a cross-check and to bracket the search; never to set the
    reported parameters, which come from the profile search.
    """
    total = math.fsum(w)
    if total <= 0:
        raise ModelError("all weights are zero")
    sx = math.fsum(wi * xi for wi, xi in zip(w, x))
    sy = math.fsum(wi * yi for wi, yi in zip(w, y))
    sxx = math.fsum(wi * xi * xi for wi, xi in zip(w, x))
    sxy = math.fsum(wi * xi * yi for wi, xi, yi in zip(w, x, y))
    denominator = total * sxx - sx * sx
    if denominator <= 1e-18:
        raise ModelError("lagged growth is rank deficient; calibration refused")
    phi = (total * sxy - sx * sy) / denominator
    c, q, resid = _conditional(phi, x, y, w)
    return phi, c, q, resid


def _nll(alpha: float, x, y, w) -> float:
    phi = math.exp(-alpha)
    _, q, resid = _conditional(phi, x, y, w)
    if q <= 0:
        return math.inf
    total = math.fsum(w)
    return 0.5 * total * (math.log(2 * math.pi * q)) + 0.5 * math.fsum(
        wi * ri * ri for wi, ri in zip(w, resid)
    ) / q


def _golden(f, lo: float, hi: float, tol: float = 1e-12, max_iter: int = 300) -> tuple[float, float]:
    """Golden-section minimisation on a bracket. Deterministic, no derivative."""
    invphi = (math.sqrt(5) - 1) / 2
    a, b = lo, hi
    c = b - invphi * (b - a)
    d = a + invphi * (b - a)
    fc, fd = f(c), f(d)
    for _ in range(max_iter):
        if abs(b - a) < tol:
            break
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - invphi * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + invphi * (b - a)
            fd = f(d)
    return (a + b) / 2


def _structural(phi: float, c: float, q: float) -> tuple[float, float, float, float]:
    """Map the regression parameters back to alpha, H1, H2 and theta."""
    if not 0 < phi < 1:
        raise ModelError("persistence outside (0, 1); boundary fit refused")
    alpha = -math.log(phi)
    theta = c / (1 - phi)
    h2 = alpha * theta
    h1 = math.sqrt(2 * alpha * q / (-math.expm1(-2 * alpha)))
    return alpha, h1, h2, theta


# --------------------------------------------------------------------------
# Calibration
# --------------------------------------------------------------------------


def effective_weights(
    years: list[int],
    weights: dict[int, float] | None = None,
    default_weight: float = 1.0,
) -> list[float]:
    """One weight per transition, aligned with years[2:]."""
    ends = years[2:]
    supplied = dict(weights or {})
    for year, value in supplied.items():
        if year not in ends:
            raise ModelError(f"weight year {year} is not a transition end year")
        if not math.isfinite(value) or value < 0:
            raise ModelError(f"weight for {year} must be finite and non-negative")
    if not math.isfinite(default_weight) or default_weight < 0:
        raise ModelError("default weight must be finite and non-negative")
    return [supplied.get(y, default_weight) for y in ends]


def fit(
    years: list[int],
    levels: list[float],
    weights: dict[int, float] | None = None,
    default_weight: float = 1.0,
) -> Fit:
    """Calibrate the model and return an immutable fit record."""
    if len(years) != len(levels):
        raise ModelError("years and levels must have the same length")
    if len(years) < C.MIN_LEVELS:
        raise ModelError(f"at least {C.MIN_LEVELS} annual levels are required")
    if any(b - a != 1 for a, b in zip(years, years[1:])):
        raise ModelError("years must be consecutive")
    if any(not math.isfinite(v) or v <= 0 for v in levels):
        raise ModelError("levels must be finite and positive")

    growth = [math.log(b / a) for a, b in zip(levels, levels[1:])]
    x, y = growth[:-1], growth[1:]
    w = effective_weights(years, weights, default_weight)

    positive = sum(1 for wi in w if wi > 0)
    if positive < C.MIN_POSITIVE_TRANSITIONS:
        raise ModelError(
            f"at least {C.MIN_POSITIVE_TRANSITIONS} positively weighted transitions are required, got {positive}"
        )

    # Reject a deterministic series: with zero residual variance the likelihood
    # has no finite optimum and any reported band would be a fiction.
    _, _, q_probe, _ = _ols(x, y, w)
    if q_probe <= 1e-18:
        raise ModelError("degenerate residual variance; the likelihood has no interior optimum")

    lo, hi = C.ALPHA_BOUNDS
    # Dense coarse grid on a log scale, then a golden section inside the
    # bracketing interval. The grid only brackets; the optimum comes from the
    # refinement, so the grid resolution cannot bias the answer.
    steps = 600
    grid = [lo * (hi / lo) ** (i / (steps - 1)) for i in range(steps)]
    values = [_nll(a, x, y, w) for a in grid]
    best = min(range(steps), key=values.__getitem__)
    alpha = grid[best]
    if 0 < best < steps - 1:
        alpha = _golden(lambda a: _nll(a, x, y, w), grid[best - 1], grid[best + 1])

    if min(abs(alpha - lo), abs(alpha - hi)) < C.BOUNDARY_TOLERANCE:
        raise ModelError("optimum sits on the boundary; inference and forecast withheld")

    phi = math.exp(-alpha)
    c, q, _ = _conditional(phi, x, y, w)
    alpha, h1, h2, theta = _structural(phi, c, q)
    nll = _nll(alpha, x, y, w)

    total = math.fsum(w)
    squares = math.fsum(wi * wi for wi in w)
    return Fit(
        phi=phi,
        c=c,
        q=q,
        alpha=alpha,
        h1=h1,
        h2=h2,
        theta=theta,
        half_life_years=math.log(2) / alpha,
        nll=nll,
        observations=len(years),
        transitions=len(w),
        positive_transitions=positive,
        weight_sum=total,
        effective_n=(total * total) / squares,
        first_year=years[0],
        last_year=years[-1],
        last_level=levels[-1],
        last_growth=growth[-1],
    )


# --------------------------------------------------------------------------
# Forecast
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class ForecastRow:
    year: int
    horizon: int
    growth: float
    cumulative_log_mean: float
    shock_weight: float
    cumulative_variance: float
    expected: float
    median: float
    p10: float
    p90: float
    p05: float = field(default=0.0)
    p95: float = field(default=0.0)

    def as_dict(self) -> dict:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def curve(fit: Fit, horizon: int = C.DEFAULT_HORIZON) -> list[ForecastRow]:
    """Conditional projections, anchored on the last observation.

    The first row is the anchor itself, at horizon zero. Percentiles are those
    of the fitted process conditioned on its parameters: they exclude parameter
    uncertainty, so they are narrower than a predictive interval.
    """
    if not isinstance(horizon, int) or isinstance(horizon, bool):
        raise ModelError("horizon must be an integer")
    if not 1 <= horizon <= C.MAX_HORIZON:
        raise ModelError(f"horizon must be between 1 and {C.MAX_HORIZON}")

    phi, theta, q = fit.phi, fit.theta, fit.q
    level = fit.last_level
    growth = fit.last_growth
    log_level = math.log(level)

    rows = [
        ForecastRow(
            year=fit.last_year, horizon=0, growth=growth, cumulative_log_mean=0.0,
            shock_weight=0.0, cumulative_variance=0.0, expected=level, median=level,
            p10=level, p90=level, p05=level, p95=level,
        )
    ]
    cumulative, weight, variance = 0.0, 0.0, 0.0
    for step in range(1, horizon + 1):
        growth = theta + phi * (growth - theta)
        cumulative += growth
        weight = 1 + phi * weight
        variance += q * weight * weight
        sd = math.sqrt(variance)
        base = log_level + cumulative
        rows.append(
            ForecastRow(
                year=fit.last_year + step,
                horizon=step,
                growth=growth,
                cumulative_log_mean=cumulative,
                shock_weight=weight,
                cumulative_variance=variance,
                expected=math.exp(base + variance / 2),
                median=math.exp(base),
                p10=math.exp(base - C.Z80 * sd),
                p90=math.exp(base + C.Z80 * sd),
                p05=math.exp(base - C.Z90 * sd),
                p95=math.exp(base + C.Z90 * sd),
            )
        )
    return rows
