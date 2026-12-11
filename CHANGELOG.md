# Changelog

All notable changes to this project are recorded here. The format follows Keep a
Changelog, and the version follows semantic versioning. A change to the model,
the weights, the anchor or the horizon is a version change, never a silent edit,
because a published value must stay reproducible at the version that produced it.

## 1.2.0 - 2026-12-11

Column rename in the drop-in table. No value changes: every level in
`data/fpci_values.csv` is identical to 1.1.0, year for year.

### Changed

- **`cepci` becomes `index_value`.** The drop-in table carries two indices, the
  published CEPCI levels and the FPCI forward values, and a value column named
  after one of them mislabels a third of the rows. The header now names neither.
  The scale is unchanged: all 78 values stay on the CEPCI basis, 1957-59 = 100.
  `origin` already names the index behind each row, and it is unchanged.
- **Breaking for a consumer that parses by column name.** A tool reading
  `cepci` from this file must read `index_value` instead. `data/fpci_series.csv`
  keeps its `cepci` column: it holds historical levels only, with the forward
  curve in `fpci`, `fpci_low` and `fpci_high` beside it.

## 1.1.0 - 2026-12-10

Data revision. Every level in the shipped history is now public and checkable
against a source a reader can reach without a subscription.

### Changed

- **History.** The series is 62 levels, 1963 to 2024. Two levels in the earlier
  private working file differed from every public source and are replaced by the
  public value: 2003 (401.7 to 402.0) and 2024 (800.3 to 800.0). The 2025 level is
  dropped: no public source states one, since the publisher's monthly updates
  resumed in 2025 and the annual level is printed only in the magazine.
- **Status vocabulary.** The 2024 level carries the status `estimated`, the word the
  public source uses ("estimated based on monthly data"), in place of `provisional`.
  The closed list is `published` and `estimated`.
- **Anchor.** The forecast anchors on 2024 = 800.0, the last publicly citable year,
  instead of 2025 = 813.1. The forward curve runs from 2025 to 2040, and the 2040
  central value under uniform weighting is 1,404.3 (P10 989.7, P90 1,872.9). The
  2024-to-2040 escalation factor is 1.7553.
- **Sources.** The history cites two public eras: `vatavuk_2002` (1963-2000, the
  public PDF of the 2002 review) and `gced_manchester` (2001-2024, the University of
  Manchester GCED page). The 1963 to 2000 segment is cross-checked against both, and
  the two agree on all 38 years.
- **Figures.** The renderer now enforces one axis contract on all eight figures:
  integer years on a decade grid with no duplicate label, an axis title carrying the
  unit for every axis, series separated by line style and a marker so the figures
  survive greyscale printing, an endpoint callout written as a coordinate pair, and
  a source line inside the frame.
- **README.** The landing page states what FPCI does in one scope paragraph; the
  boundary conditions live in Limitations next to their number.
- **Documents.** `LICENSING.md`, `LICENSE-DATA`, `LICENSE-MODEL`, `SECURITY.md` and
  `CODE_OF_CONDUCT.md` are replaced by one licensing table in the README, the terms
  and the independence statement in `NOTICE`, and the defect-reporting line in
  `CONTRIBUTING.md`.

### Added

- **Drop-in table.** `data/fpci_values.csv`, one row per year from 1963 to 2040, with
  `year`, `cepci` and `origin`. `origin` names the index each value belongs to,
  `CEPCI` for the published levels and `FPCI` for the forward values, so a projection
  cannot be read as a published level. The file takes the place of a two-column index
  table in a tool that already holds one, for example `openpytea/data/cepci_values.csv`.
- **Writing check.** `tools/style_check.py` enforces the prose rules (no em dash, no
  hedging, no filler opener, no self-assessment, no negation heading) and runs in CI.
- **Sources generator.** `sources/make_sources.py` renders `sources/sources.md` from
  the pinned history, so every level carries its citation and cannot drift.
- **Independence.** The README, `NOTICE`, `ASSUMPTIONS.md` and the paper state that
  the project is not affiliated with, endorsed by, or sponsored by Chemical
  Engineering or Access Intelligence LLC.

## 1.0.0 - 2026-12-08

First version of the Forward Plant Cost Index.

### Added

- **Model.** Mean-reverting annual log escalation, `dg = (H2 - alpha g) dt + H1 dW`,
  exactly discretised to an AR(1) in growth, calibrated by weighted maximum
  likelihood profiled on `phi`. Deterministic grid plus golden-section search,
  standard library only, no third-party optimiser.
- **Data.** The published CEPCI history, 63 annual levels from 1963 to 2025, with
  per-row provenance across four source eras and a `provisional` status on 2024
  and 2025. Extracted once from the source workbook and pinned to
  `data/cepci_history.csv`.
- **Forward curve.** A conditional path from 2026 to 2040 on the CEPCI scale, with
  an 80 per cent conditional band, anchored on the last observation and the last
  observed growth.
- **Validation.** Rolling-origin evaluation against three benchmarks (random walk,
  iid growth, trailing 10-year growth), with per-horizon accuracy, bias and band
  coverage. The paper states plainly that the model does not beat a random walk.
- **Sensitivity.** Forward value reported under six weighting schemes (uniform,
  two manual, three exponential half-lives) and one rolling window, with the
  dispersion stated.
- **Package.** `fpci/`: `constants`, `data`, `model`, `backtest`, `sensitivity`,
  `csvio`, `cli`. Standard library only.
- **Paper.** `paper/Forward Plant Cost Index - Technical Paper.md`, generated from
  `metrics.json`, with seven tables written to `paper/tables/` as markdown and CSV.
- **Figures.** Eight deterministic SVG figures generated by `figures/make_figures.py`.
- **Tests.** 61 offline tests across five files, covering the data contract, the
  model arithmetic and refusals, the backtest design, the exported series, and the
  reproduction of the shipped artifacts.
- **Assumptions.** `ASSUMPTIONS.md` with 26 numbered assumptions and a
  machine-checked core.
- **Licences.** Apache 2.0 for the code, tests and the generators; CC BY 4.0 for the
  paper, the model specification and the derived series; the CEPCI levels are
  published facts, cited level by level in `sources/sources.md`.

### Notes

- The forward values are labelled FPCI and are never labelled CEPCI. The published
  history is CEPCI and is cited as such. The two names are kept apart in every
  file.
- 2024 and 2025 are provisional ("await official value" in the source). A revision
  to those two values moves every forward number.
- The model does not beat a random walk at one to ten years on the pinned vintage.
  The paper reports this rather than only the fit.
- This is a successor to an earlier, superseded public index whose forward path
  was replaced; the revision is explained in the paper and in `figures/comparison.svg`.
