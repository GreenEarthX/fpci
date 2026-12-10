# Assumptions

Every choice behind the Forward Plant Cost Index is recorded here, whether it is a data source, a calibration decision, a scope limit or a modelling assumption. The purpose is plain: a reader who wants to challenge FPCI should be able to find the exact assumption that drives the answer, and change it in the code if they disagree.

The block at the end is machine-checked by `tests/test_assumptions.py`, so the log cannot silently drift from the code.

## Data

| ID | Assumption | Consequence if wrong |
| --- | --- | --- |
| A-01 | The history is 62 annual CEPCI levels, 1963 to 2024, on the CEPCI basis (1957-59 = 100, US Gulf Coast, capital cost). | A different basis changes every ratio. |
| A-02 | The history is the **published** CEPCI series, cited as such, not a reconstruction from inputs. | A reconstruction would carry its own error on top of the projection. |
| A-03 | Each observation carries its public source: `vatavuk_2002` (1963-2000, the public PDF of the 2002 review) and `gced_manchester` (2001-2024, the University of Manchester GCED page). Both are reachable without a subscription. | A mislabelled era hides which values are firm, and a private source would make a level uncheckable. |
| A-04 | 2024 is **estimated**: the public page marks it "estimated based on monthly data", so it carries the status `estimated`. | A revision to this value moves every forward number in proportion. |
| A-05 | Missing years are never interpolated; the sample must be consecutive. | An interpolated year would invent an observation. |
| A-06 | The series stops at 2024, the last year with a public value. A 2025 level exists in no public source, so it is not carried. | Carrying it would publish a value a reader cannot check, and would anchor the curve on it. |

## Model

| ID | Assumption | Consequence if wrong |
| --- | --- | --- |
| A-07 | The observable is annual log escalation, `g[t] = ln(I[t]/I[t-1])`, not the index level. | Level-based models impose a different stationarity. |
| A-08 | Growth follows a mean-reverting OU process, sampled annually, exactly discretised. | A different process class changes the band, not just the mean. |
| A-09 | The likelihood is profiled on `phi`: intercept and variance are the weighted moments. | A joint search would return the same optimum for a convex problem. |
| A-10 | The search is a deterministic grid plus golden section; no random start, no third-party optimiser. | Non-determinism would break reproducibility. |
| A-11 | The fit is **refused** for fewer than 6 levels, fewer than 4 positive transitions, non-consecutive years, zero residual variance, or a boundary optimum. | Reporting a boundary fit would publish meaningless standard errors. |
| A-12 | Weights attach to transition **end years**; the first two levels are lag-only. | A different convention shifts one observation. |
| A-13 | A zero weight removes one residual from the objective; it does not remove the level from the next lag. | Misreading this inflates the apparent effect of a weight. |

## Calibration and reporting

| ID | Assumption | Consequence if wrong |
| --- | --- | --- |
| A-14 | Uniform weighting is the default and the headline. | Any re-weighting is a policy choice and must be stated as one. |
| A-15 | Alternative weightings (manual, decay, rolling) are reported, not hidden. | Hiding them would overstate the certainty of one number. |
| A-16 | The reported band is the **80 per cent conditional percentile** of the fitted process. It excludes parameter uncertainty. | A true predictive interval would be wider. |
| A-17 | The forecast is anchored on the last observation and the last observed growth, which is 2024. | A different anchor changes the first forecast year. |
| A-18 | The rolling-origin test refits on data available at each origin, and reports every benchmark. | Look-ahead would invalidate the skill result. |
| A-19 | The model does **not** beat a random walk at one to ten years; this is reported. | Suppressing it would misrepresent the instrument. |

## Scope

| ID | Assumption | Consequence if wrong |
| --- | --- | --- |
| A-20 | FPCI is capital only. Operating cost needs a separate index. | Applying it to OPEX is a category error. |
| A-21 | FPCI is on a US Gulf Coast basis. Other locations need a location factor. | Treating it as location-specific overstates precision. |
| A-22 | Escalation is a dimensionless ratio. It does not perform currency conversion or hedge FX. | Combining them hides two assumptions in one number. |
| A-23 | The index is not applied to a fixed-price commitment unless the contract provides for escalation. | Escalating a fixed price is a contractual error. |

## Naming and licensing

| ID | Assumption | Consequence if wrong |
| --- | --- | --- |
| A-24 | The published history is CEPCI; the forward values are FPCI. The two names are never merged. | Merging them borrows the publisher's authority for our projection. |
| A-25 | Code, tests and the generators are Apache 2.0; the paper, the model specification and the derived series are CC BY 4.0; the CEPCI levels are published facts, cited level by level in `sources/sources.md`, and are not relicensed here. | A blanket licence over the levels would claim rights the project does not hold. |
| A-26 | The name FPCI and the GreenEarthX name are not granted by any licence, and the project is not affiliated with, endorsed by, or sponsored by Chemical Engineering or Access Intelligence LLC. | A fork must rename a modified series, and no reader may read the forward values as the publisher's. |

## Machine-checked core

The following values are asserted by the test suite against the code and the data file. If any changes, the suite fails until this file is updated to match.

```
abbreviation      = FPCI
first_year        = 1963
last_year         = 2024
observations      = 62
anchor_level      = 800.0
estimated_years   = [2024]
sources           = [vatavuk_2002, gced_manchester]
model             = OU-GROWTH
default_weight    = uniform (1.0 on every transition)
band              = 80 per cent conditional percentile
min_levels        = 6
min_positive_transitions = 4
max_horizon       = 40
```
