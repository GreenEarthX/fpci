# The Forward Plant Cost Index (FPCI)

**A reproducible stochastic forward curve for chemical-process and energy plant capital on the CEPCI scale**

Marwen Chaabouni, Jean Marie Lamay

Technical paper, version 1.2.0. Data vintage 2024. Model OU-GROWTH. Horizon 16 years.

---

## Abstract

Published plant cost indices terminate in the last year for which the publisher
prints a value. Capital projects do not. A cost estimate prepared today must be
carried to a commissioning year that may lie several years beyond the last
published observation, and the published index offers no reproducible rule for
doing so.

This paper specifies the Forward Plant Cost Index (FPCI), a forward
cost-escalation curve for chemical-process and energy plant capital, expressed on
the CEPCI scale. The curve is built from 62 annual CEPCI
levels covering 1963 to 2024, on the same basis as the published index (1957-59 =
100, United States Gulf Coast, capital cost). The historical segment is the
published CEPCI series and is cited as such. The forward segment, from
2025 onward, is produced by this work.

The forward segment is the conditional expectation of a mean-reverting process on
annual log escalation, estimated by weighted maximum likelihood. Under uniform
weighting, the 2024 anchor of 800.0 escalates to a
central value of 1,404.3 in 2040, with an 80 per cent conditional
band of 989.7 to 1,872.9.

Three features of the estimate qualify its use. First, the fitted process has
little persistence: the growth half-life is 0.58 years, so
the forward value is governed by the sample mean growth (3.41%
per year) and by the variance, not by any slowly decaying structure. Second, in a
rolling-origin test the model does not outperform a random walk at horizons from
one to ten years, so the index is best described as a curve with a stated band and
a reproducible construction, not as a forecast with demonstrated skill. Third, the
forward value is sensitive to the weighting of the historical record, ranging from
1,203 to 1,551 at 2040 across defensible schemes;
the dominant choice is whether the high-inflation years of the 1970s and 1980s are
included.

The contribution is a specification, an open implementation, a measured error
envelope, and an explicit account of the cases in which the index is not
informative.

## 1. Introduction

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
FPCI is specified to meet that requirement.

## 2. Definition of the index

FPCI has three defining properties.

**The historical segment is CEPCI.** From 1963 to 2024,
FPCI reproduces the published CEPCI series exactly. A 2013 value in the FPCI file
is the published CEPCI value for 2013. The curve therefore joins the published
record without adjustment and inherits its basis.

**The forward segment is defined, not observed.** From 2025 to
2040, the series is a projection with a central
value and a band.

**The construction is reproducible.** Every value in this paper is produced by a
script in the repository from a pinned CSV. No value is entered by hand. The test
suite reproduces the recorded numerical fixture and fails if the arithmetic
changes.

FPCI is a capital-cost index on a United States Gulf Coast basis. It contains no
information about operating cost, and a location outside the Gulf Coast requires a
separate location factor [5].

## 3. Data

The historical series comprises 62 annual CEPCI levels from
1963 to 2024. The values derive from two public source
eras, recorded for each row in `data/cepci_history.csv`:

| Provenance | Years | Levels |
| --- | --- | ---: |
| gced_manchester | 2001-2024 | 24 |
| vatavuk_2002 | 1963-2000 | 38 |

The 1963 to 2000 segment is taken from the annual table in Vatavuk
[1], which is public. The 2001 to 2024 segment is taken from the
Chemical Engineering Plant Cost Index page of the University of Manchester Graphical
Chemical Engineering Design resource [2], which is public, and whose values are
mirrored in the public OpenPyTEA data file [3]. The two sources agree on all 38
years from 1963 to 2000, so the 1963 to 2000 segment is cross-checked
rather than single-sourced.

As of 2002 the index was a weighted average of 41 producer price indices and 12
labour cost indices, all reported by the U.S. Bureau of Labor Statistics [4]; the
composition is recorded in Vatavuk [1].

The 2024 level is 800.0. The value for
2024 is labelled estimated:
the public source marks it as estimated from monthly data, and it is carried with
that status rather than promoted to published. The estimated share of the sample
is 1.6%. This limitation is stated wherever the series is
used rather than in a single footnote.

The series ends at 2024 because that is the last year with a public
value. The publisher resumed monthly updates in 2025, the annual level is printed in
the magazine, and no free public page carries a 2025 level, so no 2025 observation is
carried. The forward curve therefore starts at 2025.

CEPCI is a subscription product for current values. FPCI republishes only levels
that a reader can reach without a subscription, cites each level in
`sources/sources.md`, and publishes the forward values as its own.

![The published CEPCI index, 1963 to 2024](../figures/history.svg)

*Figure 1. The published CEPCI index, 1963 to 2024. The shaded span marks the estimated year; every level is cited in sources/sources.md.*

![Annual log escalation, 1964 to 2024](../figures/growth.svg)

*Figure 2. Annual log escalation of the index, 1964 to 2024. The dashed line is the sample mean; 2021 is the largest single-year movement.*

## 4. Model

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

- a sample with fewer than 6 annual levels or fewer than
  4 positively weighted transitions;
- non-consecutive years, which are never interpolated;
- a degenerate series with zero residual variance, for which the likelihood has
  no finite optimum and any band would be spurious;
- a fit that lands on a parameter bound, for which the standard errors and the
  forecast are not meaningful.

The refusal of an ineligible sample is itself a result, and is reported as such.

![The fitted process against the published level](../figures/fit.svg)

*Figure 3. The published level against the level implied by the fitted growth process, accumulated in sample.*

## 5. Estimation result

Under uniform weights, in which every eligible transition counts once, the
estimate is:

| Parameter | Value | Meaning |
| --- | ---: | --- |
| alpha | 1.203881 | speed of mean reversion in growth |
| phi | 0.300028 | one-year persistence of growth |
| theta | 0.034073 | long-run log growth (3.41% per year) |
| H1 | 0.072580 | diffusion of growth |
| H2 | 0.041019 | drift (4.10% per year) |
| q | 0.001991 | conditional innovation variance |
| growth half-life | 0.576 yr | time for a growth deviation to halve |
| effective sample size | 60.00 | sum(w)^2 / sum(w^2) |
| weighted NLL | -101.438484 | objective, uniform weights only |

The persistence is the parameter of interest. A half-life of
0.58 years indicates that a deviation of growth from its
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

where `v[T]` is the cumulative variance. Over 16 years the
variance term exceeds any plausible trend correction. The value of the
construction is that this term is computed and bounded, not that the trend is
elaborate.

## 6. The forward curve

Anchored on the last observation (2024 = 800.0) and
the last observed growth (0.26%), the conditional curve is:

| Year | Central | Low (P10) | High (P90) | Median |
| ---: | ---: | ---: | ---: | ---: |
| 2025 | 820.8 | 774.4 | 868.2 | 820.0 |
| 2030 | 978.7 | 803.1 | 1,167.5 | 968.3 |
| 2035 | 1,172.3 | 884.0 | 1,491.2 | 1,148.2 |
| 2040 | 1,404.3 | 989.7 | 1,872.9 | 1,361.4 |

The full annual path from 2025 to
2040 is given in `data/fpci_series.csv`. The band
is the two-sided 80 per cent percentile of the fitted process conditional on its
parameters. It excludes parameter uncertainty and is therefore narrower than a
predictive interval; it is a process band and should be interpreted as one.

![The forward curve, 2025 to 2040](../figures/fan.svg)

*Figure 4. The forward curve, 2025 to 2040, anchored on the 2024 observation of 800.0, which is estimated. The shaded area is the 80 per cent conditional band of the fitted process, not a predictive interval.*

## 7. Validation

The only meaningful test of a forecast is one that could have been made at the
time. The rolling-origin design re-estimates the model at every origin year from
1990 onward, using no observation later than that year, and
records every horizon from one to 10 years. The design and
the benchmark set follow Hyndman and Athanasopoulos [7]. Three benchmarks are
evaluated on the same origins:

- **random walk**: the index does not move;
- **iid growth**: the training sample mean log growth, compounded;
- **trailing growth**: the mean log growth of the last 10
  years, compounded.

### 7.1 Accuracy

| Ahead | n | FPCI | Random walk | IID growth | Trailing 10y | Skill vs RW |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 34 | 3.8% | 3.7% | 4.3% | 3.9% | -4.5% |
| 2 | 33 | 6.8% | 5.8% | 7.3% | 6.4% | -16.9% |
| 3 | 32 | 8.8% | 7.7% | 9.0% | 8.2% | -14.1% |
| 4 | 31 | 10.3% | 9.9% | 11.2% | 9.8% | -3.9% |
| 5 | 30 | 13.4% | 11.5% | 13.2% | 11.8% | -15.9% |
| 6 | 29 | 15.3% | 12.7% | 15.0% | 14.0% | -20.2% |
| 7 | 28 | 17.4% | 14.4% | 16.6% | 15.2% | -20.6% |
| 8 | 27 | 19.4% | 16.3% | 17.8% | 15.8% | -18.5% |
| 9 | 26 | 20.7% | 17.7% | 18.8% | 15.6% | -17.3% |
| 10 | 25 | 21.0% | 19.5% | 18.8% | 15.3% | -8.1% |

The final column reports the mean absolute percentage error of FPCI relative to
the random walk. FPCI does not outperform the random walk at any horizon from one
to ten years. At one year it underperforms by
4.5 per cent relative to a benchmark
that assumes no change; the gap narrows with horizon but does not become
positive, and at the longest horizons the trailing-growth rule is the strongest of
the four. The explanation is structural: a model that reverts to a full-sample
mean growth is penalised when that mean exceeds the realised mean of the test
period, which is the case here, because the 1963 to 2024 sample is raised by the
inflation of the 1970s and 1980s.

![Accuracy against three benchmarks](../figures/skill.svg)

*Figure 5. Mean absolute percentage error by horizon for FPCI and three benchmarks. Lower is better; the random walk is the standard to beat.*

### 7.2 Band coverage

A band is informative only if its realised coverage matches its nominal level.

| Ahead | n | Inside | Above | Below |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 34 | 70.6% | 14.7% | 14.7% |
| 2 | 33 | 66.7% | 15.2% | 18.2% |
| 3 | 32 | 68.8% | 15.6% | 15.6% |
| 4 | 31 | 71.0% | 16.1% | 12.9% |
| 5 | 30 | 73.3% | 10.0% | 16.7% |
| 6 | 29 | 79.3% | 6.9% | 13.8% |
| 7 | 28 | 71.4% | 7.1% | 21.4% |
| 8 | 27 | 66.7% | 0.0% | 33.3% |
| 9 | 26 | 69.2% | 0.0% | 30.8% |
| 10 | 25 | 76.0% | 0.0% | 24.0% |

The 80 per cent band covers between 67% and
79% of realised values, with a mean of
71%. Coverage sits below nominal at
every horizon, and the shortfall does not narrow with horizon. At the long horizons
the realised values fall below the band more often than above it, so the band is
better read as a lower bound on uncertainty than as a calibrated interval.

![Band coverage by horizon](../figures/coverage.svg)

*Figure 6. Share of realised values inside the 80 per cent band, by horizon. A well-calibrated band lies on the dashed line at 80 per cent.*

## 8. Sensitivity to the weighting

The estimator can be applied under any weighting of the historical record. Rather
than select one weighting and defend it, FPCI reports the result under each. The
2040 central value by scheme is:

| Scheme | Definition | alpha | Half-life (y) | N_eff | 2030 | 2035 | 2040 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| uniform | every transition counts once | 1.204 | 0.58 | 60.0 | 979 | 1,172 | 1,404 |
| w2015_2024_x3 | 2015-2024 weighted 3, rest 1 | 1.369 | 0.51 | 45.7 | 981 | 1,175 | 1,407 |
| w2021_2023_x3 | 2021-2023 weighted 3, rest 1 | 1.589 | 0.44 | 51.9 | 1,019 | 1,257 | 1,551 |
| decay_20 | half-life 20 years | 1.722 | 0.40 | 44.9 | 965 | 1,135 | 1,335 |
| decay_10 | half-life 10 years | 2.004 | 0.35 | 28.0 | 967 | 1,137 | 1,337 |
| decay_5 | half-life 5 years | 2.066 | 0.34 | 14.4 | 987 | 1,181 | 1,414 |
| rolling_1990 | 1990-2024 only, uniform | 2.299 | 0.30 | 33.0 | 931 | 1,058 | 1,203 |

The spread across schemes is 348 index points at 2040,
or 29% of the lowest value, from
1,203 to 1,551. Two observations follow.

First, the training window dominates the result. The rolling scheme starting in
1990 yields the lowest forward value,
because it excludes the high-inflation years of the 1970s and 1980s, while the
scheme that up-weights 2021 to 2023 yields the highest, because it extrapolates
the recent cost shock. The choice of which history to trust matters more than the
fine structure of the weights.

Second, the ranking of schemes is a policy judgement rather than a fact. Uniform
weighting is the default in every figure and table in this paper because it
requires no justification beyond equal trust in the published record. Any other
scheme should be stated as the assumption that it is.

![The 2040 value under each weighting scheme](../figures/sensitivity.svg)

*Figure 7. The 2040 central value under each weighting scheme. The spread across schemes is a measure of how much the weighting assumption matters.*

## 9. Summary of results

- **Definition.** FPCI is the forward extension of CEPCI: identical to the
  published index from 1963 to 2024, and a
  stochastic estimate from 2025 to
  2040 with a stated band.
- **Central path.** 800.0 in 2024,
  978.7 in 2030, 1,172.3 in 2035, and
  1,404.3 in 2040 under uniform weighting.
- **Band.** The 80 per cent conditional band at 2040 is 989.7 to
  1,872.9; realised coverage averages
  71%, so the band is marginally too
  narrow.
- **Skill.** The model does not outperform a random walk at one to ten years.
- **Sensitivity.** The 2040 value ranges from 1,203 to
  1,551 across weighting schemes; the training window is the
  dominant choice.
- **Estimated.** 1.6% of the historical record is an
  estimate from monthly data and is labelled as such.

![The superseded curve against FPCI](../figures/comparison.svg)

*Figure 8. The superseded forward path against FPCI, on the same published history. The gap reflects the assumed growth rate, not a change of arithmetic.*

### 9.1 Relation to the superseded index

An earlier, superseded public version of this index projected a 2035 value near
1314. FPCI projects 1,172.3. The difference comes from a change
of specification: the superseded curve compounded a fixed recent growth rate, a
straight line in logs, whereas FPCI reverts to a sample mean growth of
3.41%, which is closer to the long-run record. The general point is
that a forward cost index is dominated by its assumed growth rate, so that
assumption should be the most explicit quantity in the document. Here it is
3.41% per year under uniform weighting over 1963 to 2024.

## 10. Application

Escalation is one ratio between two rows of the shipped series. In Python, with no
dependency beyond the standard library:

```python
from fpci import csvio

series = csvio.read_series()
cost_2040 = csvio.escalate(100_000, 2024, 2040, series)   # a 2024 US-basis cost, in 2040 terms
```

The 2024-to-2040 factor is 1.7553, a 75.5%
uplift on the central path, applied to the 800.0 basis. Three
conditions govern its use:

1. **Escalation is not a price forecast.** It moves a cost already held. It does
   not predict the cost of a specific plant and does not replace a vendor
   quotation.
2. **A fixed-price commitment is not escalated.** Unless a contract provides for
   escalation, the index does not apply to it.
3. **Location and currency are separate.** FPCI is a United States Gulf Coast,
   capital-only, dimensionless ratio. A location outside the Gulf Coast requires a
   location factor, and currency conversion is a separate assumption.

## 11. Limitations

- **No short-horizon skill.** The model underperforms a random walk at one and two
  years. It is a medium-horizon construction index, not a forecast with
  demonstrated skill.
- **The band excludes parameter uncertainty.** The reported percentiles are
  conditional on the estimated parameters; a predictive interval would be wider.
- **Estimated anchor.** 2024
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

| Year | CEPCI | FPCI | Low | High | Status |
| ---: | ---: | ---: | ---: | ---: | --- |
| 2020 | 596.20 |  |  |  | published |
| 2021 | 708.80 |  |  |  | published |
| 2022 | 816.00 |  |  |  | published |
| 2023 | 797.90 |  |  |  | published |
| 2024 | 800.00 |  |  |  | estimated |
| 2025 |  | 820.8 | 774.4 | 868.2 | projected |
| 2030 |  | 978.7 | 803.1 | 1,167.5 | projected |
| 2035 |  | 1,172.3 | 884.0 | 1,491.2 | projected |
| 2040 |  | 1,404.3 | 989.7 | 1,872.9 | projected |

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
cited separately.*
