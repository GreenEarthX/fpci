# Contributing

FPCI is a small, sharp tool, and its value comes from reproducibility. The rules below keep it that way.

## What a pull request carries

1. **A reason.** What is wrong or missing today, with a reproducible example. A pull request that changes a published number must show the arithmetic that justifies the change.
2. **Tests.** Every behaviour change carries a test. The suite is offline and standard-library only; do not add a dependency to make a test pass.
3. **No silent recalibration.** Changing the model, the weights, the anchor or the horizon is a version change, not an edit. It updates `CHANGELOG.md`, `ASSUMPTIONS.md` and the numerical fixture together.
4. **Regenerated artifacts.** Run `python -m fpci build`, `python paper/make_paper.py`, `python sources/make_sources.py` and `python figures/make_figures.py`, then commit the result. CI checks that a rebuild leaves no diff.

## Rules that are not negotiable

- The published history is CEPCI and the forward values are FPCI. The two names are never merged, and a forward value is never labelled CEPCI.
- A number is either reproduced by the code or it is not in the repository. No hand-entered statistic.
- A fit that is refused stays refused. A refusal never becomes a reported value to make a demo work.
- The benchmark results are reported when the model loses. Removing an unfavourable result is not a contribution.

## Writing rules

The prose in this repository follows one set of rules, checked by `python tools/style_check.py` and enforced in CI:

- No em dash.
- No hedging. A statement carries the fact, the consequence, or the number.
- No filler sentence. A sentence that does not advance the argument is removed.
- No sentence built on a negation as its thesis. State what the thing does.
- No self-assessment. The text does not describe its own conduct; the reader judges from the evidence.

Run the check before opening a pull request:

```bash
python tools/style_check.py
```

## Report a defect

A code defect that could make the model write outside its directory, read an unintended file from a crafted input CSV, or ship an artifact that does not match what the code produces goes through a private security advisory on this repository, with the steps to reproduce and the version. Accuracy questions belong in an issue: the model's limits are reported openly, including where it loses to a benchmark.

## Sign-off

By contributing you agree that your contribution is licensed under Apache 2.0 (code, tests and the generators) or CC BY 4.0 (the paper, the model specification and the series) as applicable, and you confirm you have the right to submit it. This keeps the project able to maintain its licences.

## Running the checks

```bash
python -m fpci check
python -m unittest discover -s tests -t .
python tools/style_check.py
```
