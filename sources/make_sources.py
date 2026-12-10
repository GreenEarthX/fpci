"""Generate sources/sources.md from the pinned history.

One source of truth, generated artifacts: data/cepci_history.csv carries the levels
and their era, this script renders the citation for every level. Run from the
repository root:

    python sources/make_sources.py
"""

from __future__ import annotations

import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

HISTORY = os.path.join(ROOT, "data", "cepci_history.csv")
OUT = os.path.join(ROOT, "sources", "sources.md")

# One citation per era. Every era is a public source, reachable without a
# subscription, so that each level in the file can be checked by a reader.
ERAS = {
    "vatavuk_2002": {
        "years": "1963-2000",
        "citation": ("Vatavuk, W. M. (2002). Updating the CE Plant Cost Index. "
                     "*Chemical Engineering*, 109(1), 62-70, Table 2. "
                     "Public PDF: https://www.chemengonline.com/Assets/File/CEPCI_2002.pdf"),
        "short": "Vatavuk (2002), Table 2",
    },
    "gced_manchester": {
        "years": "2001-2024",
        "citation": ("The University of Manchester, Department of Chemical Engineering, "
                     "Graphical Chemical Engineering Design, CEPCI page: "
                     "https://www.training.itservices.manchester.ac.uk/public/gced/"
                     "CEPCI.html?reactors/CEPCI/index.html"),
        "short": "Manchester GCED, CEPCI page",
    },
}

PREAMBLE = """# Sources

Where every number in this repository comes from. The level table is generated from
`data/cepci_history.csv` by `sources/make_sources.py`, so a citation cannot drift
from the data it describes.

Every level in the history is public and can be checked by a reader without a
subscription. Two independent public sources carry the same series, and they agree
on every year from 1963 to 2000.

## The CEPCI history, 1963-2024

`data/cepci_history.csv` carries one row per year with four columns: `year`,
`level`, `source`, `status`. The `source` column names the era, and each era maps
to one public citation.

"""

CROSSCHECK = """
### Independent cross-check

The Vatavuk (2002) table and the Manchester GCED page were compared year by year.
They agree on all 38 years from 1963 to 2000. The Manchester page carries the series
to 2024, and its values are mirrored in the public OpenPyTEA repository
(`src/openpytea/data/cepci_values.csv`, MIT licence), which cites the same page.

Two values in the earlier private working file differed from every public source and
have been replaced by the public value:

| Year | Private working file | Public series | Effect |
| --- | ---: | ---: | --- |
| 2003 | 401.7 | 402.0 | The public value is used, so the level is checkable. |
| 2024 | 800.3 | 800.0 | The public value is used. |

A 2025 level was carried in the earlier working file. No public source states one:
the publisher's monthly updates resumed in 2025, the annual level is printed only in
the magazine, and no free public page carries a 2025 value. The history therefore
ends at 2024, the last publicly citable year, and the forward curve starts at 2025.
"""

FACTS = """
## Two values that need a note

**2024 is estimated.** The Manchester page marks it "estimated based on monthly
data", and it is carried with status `estimated`. A revision to that value moves
every forward number in proportion.

**The 2003 difference is immaterial.** The public value differs from the earlier
private working file by 0.3 index points, which is 0.07 per cent, and is immaterial
at any horizon FPCI is used over.

## The numerical fixture

The calibration fixture (`fpci/constants.py`, `FIXTURE`) records three scenarios
executed on 10 December 2026 on the public series:

| Scenario | alpha | H1 | H2 | NLL | 2040 expected |
| --- | ---: | ---: | ---: | ---: | ---: |
| uniform | 1.203881012 | 0.072579943 | 0.041019240 | -101.438483874 | 1404.25277 |
| 2015-2024 x3 | 1.369384485 | 0.088104329 | 0.046094228 | -123.797322285 | 1407.08440 |
| 2021-2023 x3 | 1.589034040 | 0.097366453 | 0.063232563 | -99.643583526 | 1551.24805 |

These are regression anchors. They pin the arithmetic, not a policy. The test suite
reproduces them to nine significant figures on the parameters and 0.005 index points
on the 2040 forecast.

## The forward values

The forward values from 2025 to 2040 are produced by the code in this repository
from the pinned history. They are FPCI, not CEPCI, and cite this project.

## References

1. Vatavuk, W. M. (2002). Updating the CE Plant Cost Index. *Chemical Engineering*, 109(1), 62-70. Public PDF: https://www.chemengonline.com/Assets/File/CEPCI_2002.pdf
2. University of Manchester, Department of Chemical Engineering. Graphical Chemical Engineering Design: CEPCI values. https://www.training.itservices.manchester.ac.uk/public/gced/CEPCI.html?reactors/CEPCI/index.html
3. OpenPyTEA. `src/openpytea/data/cepci_values.csv`, MIT licence. https://github.com/pbtamarona/OpenPyTEA
4. U.S. Bureau of Labor Statistics. Producer Price Index program. https://www.bls.gov/ppi/
5. Towler, G. & Sinnott, R. (2022). *Chemical Engineering Design* (3rd ed.). Butterworth-Heinemann. Plant cost index and location factors.
6. Uhlenbeck, G. E. & Ornstein, L. S. (1930). On the theory of the Brownian motion. *Physical Review*, 36(5), 823-841.
7. Hyndman, R. J. & Athanasopoulos, G. (2021). *Forecasting: Principles and Practice* (3rd ed.). OTexts. Rolling-origin evaluation and forecast benchmarks.
"""


def read_rows():
    with open(HISTORY, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def era_table():
    lines = ["| Source | Years | Citation |", "| --- | --- | --- |"]
    for key, era in ERAS.items():
        lines.append(f"| `{key}` | {era['years']} | {era['citation']} |")
    return "\n".join(lines)


def level_table(rows):
    lines = ["| Year | Level | Status | Source | Citation |",
             "| ---: | ---: | --- | --- | --- |"]
    for row in rows:
        era = ERAS[row["source"]]
        lines.append(f"| {row['year']} | {row['level']} | {row['status']} | "
                     f"`{row['source']}` | {era['short']} |")
    return "\n".join(lines)


def main():
    rows = read_rows()
    document = (PREAMBLE + era_table() + "\n\n### Every level, with its citation\n\n"
                + level_table(rows) + "\n" + CROSSCHECK + FACTS)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(document)
    print("wrote", os.path.relpath(OUT, ROOT), os.path.getsize(OUT), "bytes",
          f"({len(rows)} levels)")


if __name__ == "__main__":
    main()
