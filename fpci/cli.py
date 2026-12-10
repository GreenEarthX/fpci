"""Command line entry point.

    python -m fpci check     run the controls and print them, write nothing
    python -m fpci build     rebuild the series, the tables and metrics.json
"""

from __future__ import annotations

import argparse
import math
import sys

from . import backtest, constants as C, csvio, sensitivity
from . import model as M
from .data import provenance, read_history


def _fit_all(observations):
    years = [o.year for o in observations]
    levels = [o.level for o in observations]
    fitted = M.fit(years, levels)
    return years, levels, fitted


def fixture_report() -> list[dict]:
    """Check the recorded numerical fixture. Returns one row per scenario."""
    observations = read_history()
    years = [o.year for o in observations]
    levels = [o.level for o in observations]
    out = []
    for name, expected in C.FIXTURE.items():
        spec = C.WEIGHT_SCHEMES[name]
        if spec["kind"] == "manual":
            start, end = spec["years"]
            weights = {y: spec["weight"] for y in range(start, end + 1)}
        else:
            weights = {}
        fitted = M.fit(years, levels, weights=weights)
        row = M.curve(fitted, C.DEFAULT_HORIZON)[-1]
        checks = {
            "alpha": abs(fitted.alpha - expected["alpha"]) < C.TOL_PARAMETER,
            "h1": abs(fitted.h1 - expected["h1"]) < C.TOL_PARAMETER,
            "h2": abs(fitted.h2 - expected["h2"]) < C.TOL_PARAMETER,
            "nll": abs(fitted.nll - expected["nll"]) < C.TOL_OBJECTIVE,
            "expected_2040": abs(row.expected - expected["y2040"]["expected"]) < C.TOL_INDEX,
            "p10_2040": abs(row.p10 - expected["y2040"]["p10"]) < C.TOL_INDEX,
            "p90_2040": abs(row.p90 - expected["y2040"]["p90"]) < C.TOL_INDEX,
        }
        out.append({"scenario": name, "passed": all(checks.values()), "checks": checks})
    return out


def run_check() -> int:
    observations = read_history()
    years, levels, fitted = _fit_all(observations)
    print(f"{C.NAME} ({C.ABBREVIATION}) v{C.VERSION}")
    print(f"history {years[0]}-{years[-1]}, {len(years)} levels, anchor {levels[-1]}")
    print(f"fit: alpha={fitted.alpha:.6f} phi={fitted.phi:.6f} theta={fitted.theta:.6f} "
          f"half-life={fitted.half_life_years:.3f}y N_eff={fitted.effective_n:.2f}")
    print()
    ok = True
    for row in fixture_report():
        ok = ok and row["passed"]
        status = "PASS" if row["passed"] else "FAIL"
        print(f"  fixture {row['scenario']:<18} {status}")
        if not row["passed"]:
            for key, value in row["checks"].items():
                if not value:
                    print(f"      failed: {key}")
    print()
    print("controls:", "OK" if ok else "FAILED")
    return 0 if ok else 1


def _contemporaneous(years, levels, fitted) -> list[dict]:
    """Fit on a window ending at each year and compare in-sample growth."""
    out = []
    for end in years:
        index = years.index(end)
        if index + 1 < C.BACKTEST_MIN_TRAIN_LEVELS:
            continue
        wy, wl = years[: index + 1], levels[: index + 1]
        try:
            local = M.fit(wy, wl)
        except M.ModelError:
            continue
        growth = math.log(wl[-1] / wl[-2])
        out.append({"year": end, "model_growth": local.theta, "observed_growth": growth})
    return out


def run_build() -> int:
    observations = read_history()
    years, levels, fitted = _fit_all(observations)
    prov = provenance(observations)

    forward = [row.as_dict() for row in M.curve(fitted, C.DEFAULT_HORIZON)]
    origins = backtest.run(years, levels)
    summary = backtest.summarise(origins)
    coverage = backtest.coverage_by_horizon(origins)
    schemes = sensitivity.run(years, levels)
    dispersion = sensitivity.dispersion(schemes, "y2040")

    rows = csvio.series_rows(observations, fitted, C.DEFAULT_HORIZON)
    csvio.write_series(C.SERIES_CSV, rows)

    dropin = csvio.dropin_rows(observations, fitted, C.DEFAULT_HORIZON)
    csvio.write_dropin(C.DROPIN_CSV, dropin)

    matrix = csvio.escalation_matrix(csvio.read_series())

    metrics = {
        "identity": {
            "name": C.NAME,
            "abbreviation": C.ABBREVIATION,
            "version": C.VERSION,
            "model": C.MODEL,
            "scale": C.SCALE,
            "scale_basis": C.SCALE_BASIS,
            "currency": C.SCALE_CURRENCY,
            "location": C.SCALE_LOCATION,
        },
        "provenance": prov,
        "fit": fitted.as_dict(),
        "forecast": forward,
        "backtest": summary,
        "coverage": coverage,
        "sensitivity": [r.as_dict() for r in schemes],
        "sensitivity_dispersion": dispersion,
        "escalation": matrix,
        "fixture": [{"scenario": r["scenario"], "passed": r["passed"]} for r in fixture_report()],
        "contemporaneous": _contemporaneous(years, levels, fitted),
    }
    csvio.write_json(C.METRICS_JSON, metrics)

    _write_tables(metrics, fitted, forward, summary, coverage, schemes, matrix)

    print(f"built {C.NAME} v{C.VERSION}")
    print(f"  series  : {C.SERIES_CSV}")
    print(f"  drop-in : {C.DROPIN_CSV}")
    print(f"  metrics : {C.METRICS_JSON}")
    print(f"  tables  : {C.TABLES_DIR}")
    print(f"  2040    : {matrix['central']:.2f} ({matrix['low']:.2f} to {matrix['high']:.2f})")
    return 0


def _write_tables(metrics, fitted, forward, summary, coverage, schemes, matrix) -> None:
    d = C.TABLES_DIR
    prov = metrics["provenance"]

    csvio.write_table(
        d, "provenance", ["source", "from", "to", "observations"],
        [[k, v[0], v[1], v[1] - v[0] + 1] for k, v in prov["source_spans"].items()],
        "History provenance by era",
    )
    csvio.write_table(
        d, "fit", ["parameter", "value"],
        [
            ["alpha", fitted.alpha],
            ["phi (persistence)", fitted.phi],
            ["theta (long-run log growth)", fitted.theta],
            ["H1 (diffusion)", fitted.h1],
            ["H2 (drift)", fitted.h2],
            ["q (innovation variance)", fitted.q],
            ["growth half-life (years)", fitted.half_life_years],
            ["transitions", fitted.transitions],
            ["effective sample size", fitted.effective_n],
            ["weighted NLL", fitted.nll],
        ],
        "Calibrated parameters, uniform weights",
    )
    csvio.write_table(
        d, "forecast", ["year", "horizon", "expected", "low (P10)", "high (P90)", "median"],
        [[r["year"], r["horizon"], r["expected"], r["p10"], r["p90"], r["median"]] for r in forward],
        f"Forward path, {C.FORECAST_START_YEAR} to {C.LAST_YEAR + C.DEFAULT_HORIZON}",
    )
    csvio.write_table(
        d, "backtest", ["horizon", "n", "MAPE model", "MAPE random walk", "MAPE iid growth",
                        "MAPE trailing 10y", "skill vs RW", "coverage 80%", "bias"],
        [[r["horizon"], r["n"], r["mape_model"], r["mape_random_walk"], r["mape_iid_growth"],
          r["mape_trailing_growth"], r["skill_vs_random_walk"], r["coverage_80"], r["bias_model"]]
         for r in summary],
        "Rolling-origin accuracy by horizon",
    )
    csvio.write_table(
        d, "coverage", ["horizon", "n", "inside band", "above band", "below band"],
        [[r["horizon"], r["n"], r["inside"], r["above"], r["below"]] for r in coverage],
        "Band coverage by horizon",
    )
    csvio.write_table(
        d, "sensitivity", ["scheme", "description", "alpha", "half-life (y)", "N_eff",
                           "2030", "2035", "2040", "P10 2040", "P90 2040"],
        [[r.scheme, r.description, r.alpha, r.half_life_years, r.effective_n,
          r.y2030, r.y2035, r.y2040, r.p10_2040, r.p90_2040] for r in schemes],
        "Forward value under each weighting scheme",
    )
    csvio.write_table(
        d, "escalation", ["basis year", "target year", "factor", "central", "low", "high"],
        [[matrix["basis_year"], matrix["target_year"], matrix["factor"],
          matrix["central"], matrix["low"], matrix["high"]]],
        "Escalation factor, 2024 to 2040",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fpci", description=__doc__)
    parser.add_argument("command", choices=["check", "build"])
    args = parser.parse_args(argv)
    if args.command == "check":
        return run_check()
    return run_build()


if __name__ == "__main__":
    sys.exit(main())
