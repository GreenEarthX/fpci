# Forward Plant Cost Index

**A reproducible stochastic forward curve for chemical-process and energy plant capital, on the CEPCI scale.**

![Version](https://img.shields.io/badge/version-1.2.0-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Licence](https://img.shields.io/badge/licence-Apache--2.0%20%2F%20CC%20BY%204.0-green)
![Zero dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![Tests](https://github.com/GreenEarthX/fpci/actions/workflows/tests.yml/badge.svg)

A published plant cost index usually ends at the publisher's last printed year. Yet a project capital estimate prepared today is carried to a commissioning year that can fall several years later. No published rule carries the index across that gap. FPCI closes it on the CEPCI scale: a central value for every year to 2040, a stated band, and a construction anyone can rerun from a pinned file.

The 1963 to 2024 segment carries the published CEPCI levels, cited level by level in [`sources/sources.md`](sources/sources.md). The 2025 to 2040 values are produced by this work.

Authors: Marwen Chaabouni, Jean Marie Lamay. Owner: GreenEarthX Limited. See [`NOTICE`](NOTICE).

This project is independent, and it is not affiliated with, endorsed by, or sponsored by Chemical Engineering or Access Intelligence LLC.

## Start here

| I want to | Open |
| --- | --- |
| Understand the method in full | [Technical paper](<paper/Forward Plant Cost Index - Technical Paper.md>) |
| Use the values right away | [`data/fpci_values.csv`](data/fpci_values.csv) |
| See the band as well as the central value | [`data/fpci_series.csv`](data/fpci_series.csv) |
| See every decision and why | [`ASSUMPTIONS.md`](ASSUMPTIONS.md) |
| See where each level comes from | [`sources/sources.md`](sources/sources.md) |
| Check the numbers myself | [Verification](#verification) and [`paper/metrics.json`](paper/metrics.json) |
| Know the licence | [Licensing and citation](#licensing-and-citation) and [`NOTICE`](NOTICE) |
| See what changed | [`CHANGELOG.md`](CHANGELOG.md) |

## What FPCI does

A cost index converts a cost observed in one year to the equivalent cost in another. Only the ratio between two years enters the calculation, so the index is dimensionless and a cost in any currency scales by the same factor. FPCI supplies that ratio for any pair of years from 1963 to 2040, on the CEPCI basis: United States Gulf Coast, capital cost, 1957-59 = 100.

The curve carries capital cost. Operating cost takes a separate index, and a location other than the Gulf Coast takes a location factor.

## Key features

- **Defined on the CEPCI scale.** The 1963 to 2024 segment reproduces the published levels, so the curve inherits the publisher's basis.
- **Weighted maximum likelihood.** A mean-reverting process on annual log growth, profiled on the persistence parameter, with a refusal rule for ineligible samples.
- **Deterministic and reproducible.** A grid plus golden-section search, no random restart, no third-party optimiser. Two runs on the same input agree on every printed digit.
- **A stated band.** A central path with an 80 per cent conditional percentile, and a measured coverage report against it.
- **Rolling-origin validation.** Refit at every origin year, with three benchmarks on the same origins, including the random walk.
- **Weighting sensitivity.** The 2040 value reported under seven schemes, so the reader sees how much the choice of history matters.
- **No runtime dependencies.** Standard library only, Python 3.10 or later.

## The result

Under uniform weighting, the 2024 anchor of 800.0 escalates to:

| Year | Central | Low (P10) | High (P90) |
| ---: | ---: | ---: | ---: |
| 2024 | 800.0 | 800.0 | 800.0 |
| 2025 | 820.8 | 774.4 | 868.2 |
| 2030 | 978.7 | 803.1 | 1,167.5 |
| 2035 | 1,172.3 | 884.0 | 1,491.2 |
| 2040 | 1,404.3 | 989.7 | 1,872.9 |

The 2024 to 2040 escalation factor is 1.7553. The band is the 80 per cent conditional percentile of the fitted process.

The 2024 anchor is estimated: the public source marks it as estimated from monthly data, so a revision to that one value moves every forward number in proportion.

## The data files

Two files, one source. Both are produced by `python -m fpci build` from the pinned history, and neither is edited by hand.

**`data/fpci_values.csv`** is the file to take if you already hold an index table. One row per year, three columns:

```
year,index_value,origin
2023,797.9,CEPCI
2024,800.0,CEPCI
2025,820.7722,FPCI
...
2040,1404.2528,FPCI
```

`index_value` is the level, on the CEPCI scale for every row. The column is not named after either index: the file carries two of them, and a header naming one would mislabel a third of the rows.

`origin` says which index the value belongs to: `CEPCI` for the published levels, 1963 to 2024, and `FPCI` for the forward values, 2025 to 2040. A projection can never be read as a published level. The table drops in for a tool that reads a `year`, value pair, for example `openpytea/data/cepci_values.csv`, and the central path is the only forward value it carries.

**`data/fpci_series.csv`** is the full record: the same years, the history and the forward curve side by side, the source and status of every historical level, and the P10 and P90 band.

Escalating a cost is one ratio between two rows of either file:

```python
from fpci import csvio

series = csvio.read_series()
cost_2040 = csvio.escalate(100_000, 2024, 2040, series)   # a 2024 US-basis cost, in 2040 terms
```

![The forward curve, 2025 to 2040](figures/fan.svg)

*The forward curve, 2025 to 2040. The dashed line marks the 2024 anchor; the shaded region is the 80 per cent conditional band.*

## How it works

The observable is annual log growth `g[t] = ln(I[t] / I[t-1])`, and it follows a mean-reverting process sampled once a year:

```
dg    = (H2 - alpha g) dt + H1 dW
phi   = exp(-alpha)          persistence
theta = H2 / alpha           long-run log growth
q     = H1^2 (1 - exp(-2 alpha)) / (2 alpha)
```

| Parameter | Value | Meaning |
| --- | ---: | --- |
| alpha | 1.203881 | speed of mean reversion in growth |
| phi | 0.300028 | one-year persistence of growth |
| theta | 0.034073 | long-run log growth (3.41 per cent per year) |
| H1 | 0.072580 | diffusion of growth |
| H2 | 0.041019 | drift |
| half-life | 0.58 years | time for a growth deviation to halve |

A growth half-life of 0.58 years leaves the process with little persistence: the forward value is governed by the sample mean growth and the variance, not by a slowly decaying trend. The full derivation, the validation and the sensitivity study are in the [technical paper](<paper/Forward Plant Cost Index - Technical Paper.md>).

## Architecture

```mermaid
flowchart LR
    A[data/cepci_history.csv] --> B[fpci/data: contract]
    B --> C[fpci/model: estimate]
    C --> D[fpci/model: forward curve]
    C --> E[fpci/backtest]
    C --> F[fpci/sensitivity]
    D --> G[data/fpci_series.csv]
    C --> H[paper/metrics.json]
    E --> H
    F --> H
    H --> I[paper and 8 figures]
```

Pinned history to a fitted growth process, to a conditional forward curve with a band, to the shipped series and the generated paper.

## Quick start

No dependency beyond the standard library.

```bash
pip install .                              # or: python -m fpci ...

python -m fpci check                       # run the numerical fixture, write nothing
python -m fpci build                       # rebuild the two data files, the tables and metrics.json
python paper/make_paper.py                 # regenerate the technical paper
python sources/make_sources.py             # regenerate the per-level citation table
python figures/make_figures.py             # regenerate every figure
python -m unittest discover -s tests -t .  # the full test suite, offline
python tools/style_check.py                # the writing rules
```

## Repository layout

```
fpci/                 The model: data, estimation, backtest, sensitivity, export, CLI
data/                 The pinned history, the drop-in table and the shipped series
paper/                The technical paper, its generator, metrics.json, 7 tables
figures/              8 deterministic SVG figures and their generator
sources/              Provenance and the citation for each level
tests/                Offline tests, standard library only
tools/                The writing and publication checks
ASSUMPTIONS.md        26 assumptions with a machine-checked core
NOTICE                Ownership, licences, independence and the AI use disclosure
```

## Figures

| Figure | Shows |
| --- | --- |
| [`figures/history.svg`](figures/history.svg) | The published index and the estimated year |
| [`figures/growth.svg`](figures/growth.svg) | Annual log growth, 1964 to 2024 |
| [`figures/fit.svg`](figures/fit.svg) | The fitted process against the published level |
| [`figures/fan.svg`](figures/fan.svg) | The forward curve, 2025 to 2040, with the band |
| [`figures/skill.svg`](figures/skill.svg) | Accuracy against three benchmarks |
| [`figures/coverage.svg`](figures/coverage.svg) | Does the 80 per cent band cover 80 per cent |
| [`figures/sensitivity.svg`](figures/sensitivity.svg) | The 2040 value under each weighting scheme |
| [`figures/comparison.svg`](figures/comparison.svg) | The superseded curve against FPCI |

Each figure names its axes with their unit and states its source inside the frame.

## Verification

| Check | Where |
| --- | --- |
| The full test suite, offline | `python -m unittest discover -s tests -t .` |
| The numerical fixture | `python -m fpci check` |
| The writing rules | `python tools/style_check.py` |
| Every computed statistic | [`paper/metrics.json`](paper/metrics.json) |
| Every table as CSV | [`paper/tables/`](paper/tables) |
| Continuous integration | [`.github/workflows/tests.yml`](.github/workflows/tests.yml) |

The fixture pins three scenarios to nine significant figures on the parameters and 0.005 index points on the 2040 forecast. A library or platform change that moves the arithmetic fails the suite rather than silently changing a published value.

## Limitations

- **No short-horizon skill.** Mean absolute percentage error is higher than a random walk at one and two years (paper, Figure 5).
- **The band excludes parameter uncertainty**, so it is narrower than a predictive interval.
- **Estimated anchor.** The 2024 level is marked "estimated based on monthly data" in the public source; a revision moves every forward number.
- **Single basis.** United States Gulf Coast, capital only, USD, 1957-59 = 100.
- **Structural breaks are not modelled.** A cost push such as 2021 is not anticipated by a growth-persistence model.

## Licensing and citation

| Layer | Licence |
| --- | --- |
| Code, tests and the generators | Apache 2.0 ([`LICENSE`](LICENSE)) |
| The technical paper, the model specification and the FPCI series | CC BY 4.0, <https://creativecommons.org/licenses/by/4.0/> |
| The CEPCI levels in `data/cepci_history.csv` | published facts, cited level by level in [`sources/sources.md`](sources/sources.md) |

Cite the published CEPCI series for the historical levels and this work for the forward values, and state that the forward values are produced by the Forward Plant Cost Index and not by CEPCI. Citation metadata is in [`CITATION.cff`](CITATION.cff).

"Chemical Engineering Plant Cost Index" and "CEPCI" are the trademarks of their owner and are used here to name the scale the curve is defined on. The forward values are FPCI.

## Contributing

[`CONTRIBUTING.md`](CONTRIBUTING.md) lists what a pull request carries, the four rules that cannot be broken, and the writing rules the prose follows. Report a code defect through a private security advisory on the repository.
