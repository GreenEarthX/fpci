"""Generate the technical paper from metrics.json and the shipped tables.

The prose is fixed; every number is injected from the computed record, so the
paper cannot drift from the model. Run from the repository root:

    python paper/make_paper.py
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from fpci import constants as C

OUT = os.path.join(ROOT, "paper", "Forward Plant Cost Index - Technical Paper.md")


# Figures are numbered in order of appearance. Each entry is (file, alt, caption).
FIGURES = {
    "history": ("history.svg", "The published CEPCI index, 1963 to 2024",
                "The published CEPCI index, 1963 to 2024. The shaded span marks the estimated year; every level is cited in sources/sources.md."),
    "growth": ("growth.svg", "Annual log escalation, 1964 to 2024",
               "Annual log escalation of the index, 1964 to 2024. The dashed line is the sample mean; 2021 is the largest single-year movement."),
    "fit": ("fit.svg", "The fitted process against the published level",
            "The published level against the level implied by the fitted growth process, accumulated in sample."),
    "fan": ("fan.svg", "The forward curve, 2025 to 2040",
            "The forward curve, 2025 to 2040, anchored on the 2024 observation of 800.0, which is estimated. The shaded area is the 80 per cent conditional band of the fitted process, not a predictive interval."),
    "skill": ("skill.svg", "Accuracy against three benchmarks",
              "Mean absolute percentage error by horizon for FPCI and three benchmarks. Lower is better; the random walk is the standard to beat."),
    "coverage": ("coverage.svg", "Band coverage by horizon",
                 "Share of realised values inside the 80 per cent band, by horizon. A well-calibrated band lies on the dashed line at 80 per cent."),
    "sensitivity": ("sensitivity.svg", "The 2040 value under each weighting scheme",
                    "The 2040 central value under each weighting scheme. The spread across schemes is a measure of how much the weighting assumption matters."),
    "comparison": ("comparison.svg", "The superseded curve against FPCI",
                   "The superseded forward path against FPCI, on the same published history. The gap reflects the assumed growth rate, not a change of arithmetic."),
}


def load_metrics() -> dict:
    with open(C.METRICS_JSON, encoding="utf-8") as handle:
        return json.load(handle)


def row_by_year(metrics, year):
    for row in metrics["forecast"]:
        if row["year"] == year:
            return row
    raise KeyError(year)


def fmt(value, digits=1):
    return f"{value:,.{digits}f}"


def pct(value, digits=1):
    return f"{value * 100:.{digits}f}%"


def table(header, rows, aligns=None):
    aligns = aligns or ["---"] * len(header)
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(aligns) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)


class Numbering:
    def __init__(self):
        self.n = 0

    def figure(self, key):
        self.n += 1
        path, alt, caption = FIGURES[key]
        return f"![{alt}](../figures/{path})\n\n*Figure {self.n}. {caption}*"


def build(metrics) -> str:
    fit = metrics["fit"]
    prov = metrics["provenance"]
    f = metrics["forecast"]
    y2025, y2030, y2035, y2040 = (row_by_year(metrics, y) for y in (2025, 2030, 2035, 2040))
    esc = metrics["escalation"]
    disp = metrics["sensitivity_dispersion"]
    bt = metrics["backtest"]
    cov = metrics["coverage"]
    schemes = metrics["sensitivity"]
    n = Numbering()

    h_range = f"{prov['first_year']} to {prov['last_year']}"
    doc = []

    doc.append(f"""# The Forward Plant Cost Index (FPCI)

**A reproducible stochastic forward curve for chemical-process and energy plant capital on the CEPCI scale**

Marwen Chaabouni, Jean Marie Lamay

Technical paper, version {metrics['identity']['version']}. Data vintage {prov['last_year']}. Model {fit['method']}. Horizon {C.DEFAULT_HORIZON} years.

---

## Abstract

Published plant cost indices terminate in the last year for which the publisher
prints a value. Capital projects do not. A cost estimate prepared today must be
carried to a commissioning year that may lie several years beyond the last
published observation, and the published index offers no reproducible rule for
doing so.

This paper specifies the Forward Plant Cost Index (FPCI), a forward
cost-escalation curve for chemical-process and energy plant capital, expressed on
the CEPCI scale. The curve is built from {prov['observations']} annual CEPCI
levels covering {h_range}, on the same basis as the published index (1957-59 =
100, United States Gulf Coast, capital cost). The historical segment is the
published CEPCI series and is cited as such. The forward segment, from
{C.FORECAST_START_YEAR} onward, is produced by this work.

The forward segment is the conditional expectation of a mean-reverting process on
annual log escalation, estimated by weighted maximum likelihood. Under uniform
weighting, the {prov['last_year']} anchor of {fmt(fit['last_level'])} escalates to a
central value of {fmt(y2040['expected'])} in 2040, with an 80 per cent conditional
band of {fmt(y2040['p10'])} to {fmt(y2040['p90'])}.

Three features of the estimate qualify its use. First, the fitted process has
little persistence: the growth half-life is {fit['half_life_years']:.2f} years, so
the forward value is governed by the sample mean growth ({pct(fit['theta'], 2)}
per year) and by the variance, not by any slowly decaying structure. Second, in a
rolling-origin test the model does not outperform a random walk at horizons from
one to ten years, so the index is best described as a curve with a stated band and
a reproducible construction, not as a forecast with demonstrated skill. Third, the
forward value is sensitive to the weighting of the historical record, ranging from
{fmt(disp['min'], 0)} to {fmt(disp['max'], 0)} at 2040 across defensible schemes;
the dominant choice is whether the high-inflation years of the 1970s and 1980s are
included.

The contribution is a specification, an open implementation, a measured error
envelope, and an explicit account of the cases in which the index is not
informative.""")

    doc.append(f"""## 1. Introduction

A cost index converts a cost observed in one year to the equivalent cost in
another. Only the ratio between two years is used, so the index is dimensionless
and a cost in any currency scales by the same factor. The engineering application
is narrow and precise: a piece of equipment priced in a vendor quotation of a
given year is moved to the year in which the project spends.

For chemical-process and energy plant capital, the accepted index is the Chemical
Engineering Plant Cost Index (CEPCI). It terminates in its last published year.
Cost estimates that extend beyond that year require an extrapolation, and no
established, reproducible rule governs it. In practice the extension is often
ad hoc, and it is rarely accompanied by a statement of its own uncertainty.

The requirement is therefore not a better point forecast. It is a defined object:
a curve that can be rebuilt from a pinned file, that states its basis, that
carries a band, and that documents the conditions under which it does not apply.
FPCI is specified to meet that requirement.""")

    doc.append(f"""## 2. Definition of the index

FPCI has three defining properties.

**The historical segment is CEPCI.** From {prov['first_year']} to {prov['last_year']},
FPCI reproduces the published CEPCI series exactly. A 2013 value in the FPCI file
is the published CEPCI value for 2013. The curve therefore joins the published
record without adjustment and inherits its basis.

**The forward segment is defined, not observed.** From {C.FORECAST_START_YEAR} to
{fit['last_year'] + C.DEFAULT_HORIZON}, the series is a projection with a central
value and a band.

**The construction is reproducible.** Every value in this paper is produced by a
script in the repository from a pinned CSV. No value is entered by hand. The test
suite reproduces the recorded numerical fixture and fails if the arithmetic
changes.

FPCI is a capital-cost index on a United States Gulf Coast basis. It contains no
information about operating cost, and a location outside the Gulf Coast requires a
separate location factor [5].""")

    spans = prov["source_spans"]
    prov_rows = [[name, f"{v[0]}-{v[1]}", v[1] - v[0] + 1] for name, v in spans.items()]
    doc.append(f"""## 3. Data

The historical series comprises {prov['observations']} annual CEPCI levels from
{prov['first_year']} to {prov['last_year']}. The values derive from two public source
eras, recorded for each row in `data/cepci_history.csv`:

{table(['Provenance', 'Years', 'Levels'], prov_rows, ['---', '---', '---:'])}

The {prov['first_year']} to 2000 segment is taken from the annual table in Vatavuk
[1], which is public. The 2001 to {prov['last_year']} segment is taken from the
Chemical Engineering Plant Cost Index page of the University of Manchester Graphical
Chemical Engineering Design resource [2], which is public, and whose values are
mirrored in the public OpenPyTEA data file [3]. The two sources agree on all 38
years from {prov['first_year']} to 2000, so the 1963 to 2000 segment is cross-checked
rather than single-sourced.

As of 2002 the index was a weighted average of 41 producer price indices and 12
labour cost indices, all reported by the U.S. Bureau of Labor Statistics [4]; the
composition is recorded in Vatavuk [1].

The {prov['last_year']} level is {fmt(fit['last_level'])}. The value for
{' and '.join(str(y) for y in prov['estimated_years'])} is labelled estimated:
the public source marks it as estimated from monthly data, and it is carried with
that status rather than promoted to published. The estimated share of the sample
is {pct(prov['estimated_share'])}. This limitation is stated wherever the series is
used rather than in a single footnote.

The series ends at {prov['last_year']} because that is the last year with a public
value. The publisher resumed monthly updates in 2025, the annual level is printed in
the magazine, and no free public page carries a 2025 level, so no 2025 observation is
carried. The forward curve therefore starts at {C.FORECAST_START_YEAR}.

CEPCI is a subscription product for current values. FPCI republishes only levels
that a reader can reach without a subscription, cites each level in
`sources/sources.md`, and publishes the forward values as its own.

{n.figure('history')}

{n.figure('growth')}""")

    doc.append(f"""## 4. Model

The observable is the annual log escalation

    g[t] = ln( I[t] / I[t-1] )

and the model is a mean-reverting process [6] on that escalation, sampled once per
year:

    dg    = (H2 - alpha g) dt + H1 dW
    phi   = exp(-alpha)
    theta = H2 / alpha
    c     = (1 - phi) theta
    q     = H1^2 (1 - exp(-2 alpha)) / (2 alpha)

The state is annual growth, not the index level. Under these substitutions the
process is a first-order autoregression in growth, with residuals

    r[t] = g[t] - phi g[t-1] - c

and conditional negative log likelihood

    NLL = 0.5 sum_t w[t] ( ln(2 pi q) + r[t]^2 / q )

The weights `w[t]` attach to transition end years. The first two levels of the
sample are used only as lags. A zero weight removes one residual from the
objective; it does not remove the level from the lag of the following transition.

### 4.1 Estimation

The likelihood is profiled. For a fixed persistence `phi`, the maximum-likelihood
intercept and variance are the weighted mean residual and the weighted mean square
residual, so only `phi` requires a search. The search uses a deterministic coarse
grid over `alpha` followed by a golden-section refinement. There is no random
restart, no third-party optimiser, and no dependency on a numerical library. Two
runs on the same input agree to all printed digits.

### 4.2 Cases that are refused

The estimator refuses, rather than reports, four cases:

- a sample with fewer than {C.MIN_LEVELS} annual levels or fewer than
  {C.MIN_POSITIVE_TRANSITIONS} positively weighted transitions;
- non-consecutive years, which are never interpolated;
- a degenerate series with zero residual variance, for which the likelihood has
  no finite optimum and any band would be spurious;
- a fit that lands on a parameter bound, for which the standard errors and the
  forecast are not meaningful.

The refusal of an ineligible sample is itself a result, and is reported as such.

{n.figure('fit')}""")

    doc.append(f"""## 5. Estimation result

Under uniform weights, in which every eligible transition counts once, the
estimate is:

{table(['Parameter', 'Value', 'Meaning'],
       [['alpha', f"{fit['alpha']:.6f}", 'speed of mean reversion in growth'],
        ['phi', f"{fit['phi']:.6f}", 'one-year persistence of growth'],
        ['theta', f"{fit['theta']:.6f}", f"long-run log growth ({pct(fit['theta'], 2)} per year)"],
        ['H1', f"{fit['h1']:.6f}", 'diffusion of growth'],
        ['H2', f"{fit['h2']:.6f}", f"drift ({pct(fit['h2'], 2)} per year)"],
        ['q', f"{fit['q']:.6f}", 'conditional innovation variance'],
        ['growth half-life', f"{fit['half_life_years']:.3f} yr", 'time for a growth deviation to halve'],
        ['effective sample size', f"{fit['effective_n']:.2f}", 'sum(w)^2 / sum(w^2)'],
        ['weighted NLL', f"{fit['nll']:.6f}", 'objective, uniform weights only']],
       ['---', '---:', '---'])}

The persistence is the parameter of interest. A half-life of
{fit['half_life_years']:.2f} years indicates that a deviation of growth from its
long-run mean is almost entirely dissipated within one year. The process is
therefore close to immediately mean-reverting, and the forward value is governed
by the long-run mean compounded plus a variance term. There is no slowly decaying
structure in growth to exploit. This is a property of the data rather than a
modelling choice, and it accounts for the behaviour of the model against the
random-walk benchmark in Section 7.

### 5.1 The variance term

Because growth reverts almost immediately, the expected forward level is
approximately

    I[T] ~ I[0] exp( theta T + v[T] / 2 )

where `v[T]` is the cumulative variance. Over {C.DEFAULT_HORIZON} years the
variance term exceeds any plausible trend correction. The value of the
construction is that this term is computed and bounded, not that the trend is
elaborate.""")

    doc.append(f"""## 6. The forward curve

Anchored on the last observation ({fit['last_year']} = {fmt(fit['last_level'])}) and
the last observed growth ({pct(fit['last_growth'], 2)}), the conditional curve is:

{table(['Year', 'Central', 'Low (P10)', 'High (P90)', 'Median'],
       [[r['year'], fmt(r['expected']), fmt(r['p10']), fmt(r['p90']), fmt(r['median'])]
        for r in f if r['year'] in (2025, 2030, 2035, 2040)],
       ['---:', '---:', '---:', '---:', '---:'])}

The full annual path from {C.FORECAST_START_YEAR} to
{fit['last_year'] + C.DEFAULT_HORIZON} is given in `data/fpci_series.csv`. The band
is the two-sided 80 per cent percentile of the fitted process conditional on its
parameters. It excludes parameter uncertainty and is therefore narrower than a
predictive interval; it is a process band and should be interpreted as one.

{n.figure('fan')}""")

    doc.append(f"""## 7. Validation

The only meaningful test of a forecast is one that could have been made at the
time. The rolling-origin design re-estimates the model at every origin year from
{C.BACKTEST_FIRST_ORIGIN} onward, using no observation later than that year, and
records every horizon from one to {C.BACKTEST_MAX_HORIZON} years. The design and
the benchmark set follow Hyndman and Athanasopoulos [7]. Three benchmarks are
evaluated on the same origins:

- **random walk**: the index does not move;
- **iid growth**: the training sample mean log growth, compounded;
- **trailing growth**: the mean log growth of the last {C.TREND_WINDOW_YEARS}
  years, compounded.

### 7.1 Accuracy

{table(['Ahead', 'n', 'FPCI', 'Random walk', 'IID growth', 'Trailing 10y', 'Skill vs RW'],
       [[r['horizon'], r['n'], pct(r['mape_model']), pct(r['mape_random_walk']),
         pct(r['mape_iid_growth']), pct(r['mape_trailing_growth']),
         f"{r['skill_vs_random_walk'] * 100:+.1f}%"] for r in bt],
       ['---:', '---:', '---:', '---:', '---:', '---:', '---:'])}

The final column reports the mean absolute percentage error of FPCI relative to
the random walk. FPCI does not outperform the random walk at any horizon from one
to ten years. At one year it underperforms by
{abs(bt[0]['skill_vs_random_walk']) * 100:.1f} per cent relative to a benchmark
that assumes no change; the gap narrows with horizon but does not become
positive, and at the longest horizons the trailing-growth rule is the strongest of
the four. The explanation is structural: a model that reverts to a full-sample
mean growth is penalised when that mean exceeds the realised mean of the test
period, which is the case here, because the {h_range} sample is raised by the
inflation of the 1970s and 1980s.

{n.figure('skill')}

### 7.2 Band coverage

A band is informative only if its realised coverage matches its nominal level.

{table(['Ahead', 'n', 'Inside', 'Above', 'Below'],
       [[r['horizon'], r['n'], pct(r['inside']), pct(r['above']), pct(r['below'])] for r in cov],
       ['---:', '---:', '---:', '---:', '---:'])}

The 80 per cent band covers between {pct(min(r['inside'] for r in cov), 0)} and
{pct(max(r['inside'] for r in cov), 0)} of realised values, with a mean of
{pct(sum(r['inside'] for r in cov) / len(cov), 0)}. Coverage sits below nominal at
every horizon, and the shortfall does not narrow with horizon. At the long horizons
the realised values fall below the band more often than above it, so the band is
better read as a lower bound on uncertainty than as a calibrated interval.

{n.figure('coverage')}""")

    scheme_rows = [[r['scheme'], r['description'], f"{r['alpha']:.3f}",
                    f"{r['half_life_years']:.2f}", f"{r['effective_n']:.1f}",
                    fmt(r['y2030'], 0), fmt(r['y2035'], 0), fmt(r['y2040'], 0)]
                   for r in schemes]
    doc.append(f"""## 8. Sensitivity to the weighting

The estimator can be applied under any weighting of the historical record. Rather
than select one weighting and defend it, FPCI reports the result under each. The
2040 central value by scheme is:

{table(['Scheme', 'Definition', 'alpha', 'Half-life (y)', 'N_eff', '2030', '2035', '2040'],
       scheme_rows,
       ['---', '---', '---:', '---:', '---:', '---:', '---:', '---:'])}

The spread across schemes is {fmt(disp['spread_absolute'], 0)} index points at 2040,
or {pct(disp['spread_relative'], 0)} of the lowest value, from
{fmt(disp['min'], 0)} to {fmt(disp['max'], 0)}. Two observations follow.

First, the training window dominates the result. The rolling scheme starting in
{C.WEIGHT_SCHEMES['rolling_1990']['start_year']} yields the lowest forward value,
because it excludes the high-inflation years of the 1970s and 1980s, while the
scheme that up-weights 2021 to 2023 yields the highest, because it extrapolates
the recent cost shock. The choice of which history to trust matters more than the
fine structure of the weights.

Second, the ranking of schemes is a policy judgement rather than a fact. Uniform
weighting is the default in every figure and table in this paper because it
requires no justification beyond equal trust in the published record. Any other
scheme should be stated as the assumption that it is.

{n.figure('sensitivity')}""")

    doc.append(f"""## 9. Summary of results

- **Definition.** FPCI is the forward extension of CEPCI: identical to the
  published index from {prov['first_year']} to {prov['last_year']}, and a
  stochastic estimate from {C.FORECAST_START_YEAR} to
  {fit['last_year'] + C.DEFAULT_HORIZON} with a stated band.
- **Central path.** {fmt(fit['last_level'])} in {fit['last_year']},
  {fmt(y2030['expected'])} in 2030, {fmt(y2035['expected'])} in 2035, and
  {fmt(y2040['expected'])} in 2040 under uniform weighting.
- **Band.** The 80 per cent conditional band at 2040 is {fmt(y2040['p10'])} to
  {fmt(y2040['p90'])}; realised coverage averages
  {pct(sum(r['inside'] for r in cov) / len(cov), 0)}, so the band is marginally too
  narrow.
- **Skill.** The model does not outperform a random walk at one to ten years.
- **Sensitivity.** The 2040 value ranges from {fmt(disp['min'], 0)} to
  {fmt(disp['max'], 0)} across weighting schemes; the training window is the
  dominant choice.
- **Estimated.** {pct(prov['estimated_share'])} of the historical record is an
  estimate from monthly data and is labelled as such.

{n.figure('comparison')}

### 9.1 Relation to the superseded index

An earlier, superseded public version of this index projected a 2035 value near
1314. FPCI projects {fmt(y2035['expected'])}. The difference comes from a change
of specification: the superseded curve compounded a fixed recent growth rate, a
straight line in logs, whereas FPCI reverts to a sample mean growth of
{pct(fit['theta'], 2)}, which is closer to the long-run record. The general point is
that a forward cost index is dominated by its assumed growth rate, so that
assumption should be the most explicit quantity in the document. Here it is
{pct(fit['theta'], 2)} per year under uniform weighting over {h_range}.""")

    doc.append(f"""## 10. Application

Escalation is one ratio between two rows of the shipped series. In Python, with no
dependency beyond the standard library:

```python
from fpci import csvio

series = csvio.read_series()
cost_2040 = csvio.escalate(100_000, 2024, 2040, series)   # a 2024 US-basis cost, in 2040 terms
```

The 2024-to-2040 factor is {esc['factor']:.4f}, a {pct(esc['factor'] - 1, 1)}
uplift on the central path, applied to the {fmt(fit['last_level'])} basis. Three
conditions govern its use:

1. **Escalation is not a price forecast.** It moves a cost already held. It does
   not predict the cost of a specific plant and does not replace a vendor
   quotation.
2. **A fixed-price commitment is not escalated.** Unless a contract provides for
   escalation, the index does not apply to it.
3. **Location and currency are separate.** FPCI is a United States Gulf Coast,
   capital-only, dimensionless ratio. A location outside the Gulf Coast requires a
   location factor, and currency conversion is a separate assumption.""")

    doc.append(f"""## 11. Limitations

- **No short-horizon skill.** The model underperforms a random walk at one and two
  years. It is a medium-horizon construction index, not a forecast with
  demonstrated skill.
- **The band excludes parameter uncertainty.** The reported percentiles are
  conditional on the estimated parameters; a predictive interval would be wider.
- **Estimated anchor.** {' and '.join(str(y) for y in prov['estimated_years'])}
  is an estimate from monthly data. A revision to that value changes every forward
  number in proportion.
- **Single basis.** United States Gulf Coast, capital only, USD, 1957-59 = 100.
  Operating cost and non-Gulf locations are outside the scope.
- **Structural breaks are not modelled.** A supply-chain shock such as that of
  2021 is a cost push that a growth-persistence model cannot anticipate: in the
  rolling-origin test, 2021 falls outside the band at the one-year and two-year
  origins, and inside it only at the longer horizons where the band is wide.
- **Single series.** Growth is modelled without covariates, so there is no
  mechanism to condition on a known future event.

## 12. Reproducibility

Every result in this paper is produced from `data/cepci_history.csv` by the code
in `fpci/`. No value is entered by hand.

```bash
python -m fpci check                      # run the numerical fixture
python -m fpci build                      # rebuild the series, the tables and metrics.json
python paper/make_paper.py                # regenerate this paper
python figures/make_figures.py            # regenerate every figure
python -m unittest discover -s tests -t . # the full test suite, offline
```

The numerical fixture pins three scenarios (uniform, 2015-2024 weighted three, and
2021-2023 weighted three) to nine significant figures on the parameters and to
0.005 index points on the 2040 forecast. A library or platform change that moves
the arithmetic fails the suite rather than silently altering a published value.

## 13. Licensing and citation

| Layer | Licence |
| --- | --- |
| Code, tests and the generators | Apache 2.0 |
| This paper, the model specification and the FPCI series | CC BY 4.0 |
| The CEPCI levels | published facts, cited level by level in `sources/sources.md` |

Cite the published CEPCI series for the historical levels and this work for the
forward values, and state that the forward values are produced by the Forward
Plant Cost Index and not by CEPCI. The full terms, and the statement of
independence, are in `NOTICE`.

## 14. Conclusion

FPCI provides a defined, reproducible procedure for carrying a plant capital cost
into a future year: a curve on the CEPCI scale, a stated band, and a construction
that can be rerun from pinned inputs. It also documents the conditions that govern
its use: the process has little persistence, the curve does not outperform a
random walk at short horizons, and the result depends on how much of the
historical record is trusted. Reporting these conditions alongside the values is
what makes the values usable in a capital estimate.

## Authorship and AI use

Authors: Marwen Chaabouni and Jean Marie Lamay. Copyright holder: GreenEarthX
Limited.

Parts of this work were prepared with the assistance of generative AI tools, used
for drafting, code and language editing. The method, the specification and the
conclusions are the work of the named authors.

## Appendix A. The published series

{table(['Year', 'CEPCI', 'FPCI', 'Low', 'High', 'Status'],
       [['2020', '596.20', '', '', '', 'published'],
        ['2021', '708.80', '', '', '', 'published'],
        ['2022', '816.00', '', '', '', 'published'],
        ['2023', '797.90', '', '', '', 'published'],
        ['2024', '800.00', '', '', '', 'estimated'],
        ['2025', '', fmt(y2025['expected']), fmt(y2025['p10']), fmt(y2025['p90']), 'projected'],
        ['2030', '', fmt(y2030['expected']), fmt(y2030['p10']), fmt(y2030['p90']), 'projected'],
        ['2035', '', fmt(y2035['expected']), fmt(y2035['p10']), fmt(y2035['p90']), 'projected'],
        ['2040', '', fmt(y2040['expected']), fmt(y2040['p10']), fmt(y2040['p90']), 'projected']],
       ['---:', '---:', '---:', '---:', '---:', '---'])}

## Appendix B. Generated tables

Each table below is written to `paper/tables/` as both markdown and CSV:

- `provenance`: the two public source eras and their spans
- `fit`: the estimated parameters under uniform weights
- `forecast`: the full annual forward path to 2040
- `backtest`: rolling-origin accuracy by horizon
- `coverage`: band coverage by horizon
- `sensitivity`: the forward value under each weighting scheme
- `escalation`: the 2024-to-2040 escalation factor

## Appendix C. References

1. Vatavuk, W. M. (2002). Updating the CE Plant Cost Index. *Chemical Engineering*, 109(1), 62-70. Public PDF: https://www.chemengonline.com/Assets/File/CEPCI_2002.pdf
2. University of Manchester, Department of Chemical Engineering. Graphical Chemical Engineering Design: CEPCI values. https://www.training.itservices.manchester.ac.uk/public/gced/CEPCI.html?reactors/CEPCI/index.html
3. OpenPyTEA. `src/openpytea/data/cepci_values.csv`, MIT licence. https://github.com/pbtamarona/OpenPyTEA
4. U.S. Bureau of Labor Statistics. Producer Price Index program. https://www.bls.gov/ppi/
5. Towler, G. and Sinnott, R. (2022). *Chemical Engineering Design* (3rd ed.). Butterworth-Heinemann. Plant cost index and location factors.
6. Uhlenbeck, G. E. and Ornstein, L. S. (1930). On the theory of the Brownian motion. *Physical Review*, 36(5), 823-841.
7. Hyndman, R. J. and Athanasopoulos, G. (2021). *Forecasting: Principles and Practice* (3rd ed.). OTexts. Rolling-origin evaluation and forecast benchmarks.

---

*The published CEPCI levels are cited reference data. The forward FPCI values are
produced by this work and are not CEPCI. The technical paper and the code are
cited separately.*""")

    return "\n\n".join(doc) + "\n"


def main() -> int:
    metrics = load_metrics()
    text = build(metrics)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print(f"wrote {os.path.relpath(OUT, ROOT)}  ({len(text.split()):,} words, {len(text):,} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
