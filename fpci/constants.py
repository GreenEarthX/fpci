"""Fixed values, thresholds and paths for the Forward Plant Cost Index.

Everything that a reader might want to challenge lives here rather than inside
the functions, so that changing a decision is a one-line edit and the
assumption log can be checked against the code.
"""

from __future__ import annotations

import os

# --------------------------------------------------------------------------
# Identity
# --------------------------------------------------------------------------

NAME = "Forward Plant Cost Index"
ABBREVIATION = "FPCI"
VERSION = "1.2.0"
MODEL = "OU-GROWTH"
MODEL_LONG_NAME = "mean-reverting annual log growth, annually sampled"

# The index is defined on the CEPCI scale. The history is CEPCI, not ours.
SCALE = "CEPCI"
SCALE_BASIS = "1957-1959 = 100"
SCALE_CURRENCY = "USD"
SCALE_LOCATION = "US Gulf Coast"

# --------------------------------------------------------------------------
# Paths, resolved from the package root so the CLI works from anywhere
# --------------------------------------------------------------------------

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY_CSV = os.path.join(ROOT, "data", "cepci_history.csv")
SERIES_CSV = os.path.join(ROOT, "data", "fpci_series.csv")
DROPIN_CSV = os.path.join(ROOT, "data", "fpci_values.csv")
METRICS_JSON = os.path.join(ROOT, "paper", "metrics.json")
TABLES_DIR = os.path.join(ROOT, "paper", "tables")

# --------------------------------------------------------------------------
# Data contract
# --------------------------------------------------------------------------

FIRST_YEAR = 1963
LAST_YEAR = 2024
ANCHOR_LEVEL = 800.0          # the last publicly citable level, 2024
OBSERVATIONS = 62
SOURCES = ("vatavuk_2002", "gced_manchester")
STATUSES = ("published", "estimated")

# A fit needs at least this many annual levels, and at least this many
# positively weighted transitions. Both are technical floors, not a claim
# that the sample is statistically sufficient.
MIN_LEVELS = 6
MIN_POSITIVE_TRANSITIONS = 4

# --------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------

# Search bounds for alpha. These are the admissible region, not a prior.
ALPHA_BOUNDS = (1e-4, 30.0)
# An optimum this close to a bound is a boundary fit and is refused rather
# than reported, because the standard errors and the forecast stop meaning
# anything there.
BOUNDARY_TOLERANCE = 1e-3

Z80 = 1.2815515655446004     # two-sided 80 per cent, the published band
Z90 = 1.6448536269514722     # two-sided 90 per cent, diagnostic only

DEFAULT_HORIZON = 16           # 2024 anchor -> 2040
MAX_HORIZON = 40               # a refused request above this
FORECAST_START_YEAR = 2025

# --------------------------------------------------------------------------
# Backtest design
# --------------------------------------------------------------------------

BACKTEST_FIRST_ORIGIN = 1990   # 28 levels of training data behind the origin
BACKTEST_MAX_HORIZON = 10
BACKTEST_MIN_TRAIN_LEVELS = 20
TREND_WINDOW_YEARS = 10        # for the trailing-growth benchmark

# --------------------------------------------------------------------------
# Weighting schemes reported in the paper
# --------------------------------------------------------------------------

WEIGHT_SCHEMES = {
    "uniform": dict(kind="uniform"),
    "w2015_2024_x3": dict(kind="manual", years=(2015, 2024), weight=3.0),
    "w2021_2023_x3": dict(kind="manual", years=(2021, 2023), weight=3.0),
    "decay_20": dict(kind="decay", half_life=20.0),
    "decay_10": dict(kind="decay", half_life=10.0),
    "decay_5": dict(kind="decay", half_life=5.0),
    "rolling_1990": dict(kind="rolling", start_year=1990),
}

# --------------------------------------------------------------------------
# Numerical fixtures, executed 10 December 2026 on the public series.
# These are regression anchors: they pin the arithmetic, not a policy.
# --------------------------------------------------------------------------

FIXTURE = {
    "uniform": dict(
        alpha=1.203881012, h1=0.072579943, h2=0.041019240, nll=-101.438483874,
        y2040=dict(expected=1404.25277, p10=989.66065, p50=1361.43421, p90=1872.86735),
    ),
    "w2015_2024_x3": dict(
        alpha=1.369384485, h1=0.088104329, h2=0.046094228, nll=-123.797322285,
        effective_n=45.7143,
        y2040=dict(expected=1407.08440, p10=958.63827, p50=1356.41418, p90=1919.24264),
    ),
    "w2021_2023_x3": dict(
        alpha=1.589034040, h1=0.097366453, h2=0.063232563, nll=-99.643583526,
        effective_n=51.8571,
        y2040=dict(expected=1551.24805, p10=1066.86601, p50=1497.82488, p90=2102.86890),
    ),
}

# Absolute tolerances for the fixture. Wider than the observed agreement on
# purpose, so a library change cannot silently pass.
TOL_PARAMETER = 1e-5
TOL_OBJECTIVE = 1e-6
TOL_INDEX = 5e-3
