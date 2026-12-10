# Sources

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

| Source | Years | Citation |
| --- | --- | --- |
| `vatavuk_2002` | 1963-2000 | Vatavuk, W. M. (2002). Updating the CE Plant Cost Index. *Chemical Engineering*, 109(1), 62-70, Table 2. Public PDF: https://www.chemengonline.com/Assets/File/CEPCI_2002.pdf |
| `gced_manchester` | 2001-2024 | The University of Manchester, Department of Chemical Engineering, Graphical Chemical Engineering Design, CEPCI page: https://www.training.itservices.manchester.ac.uk/public/gced/CEPCI.html?reactors/CEPCI/index.html |

### Every level, with its citation

| Year | Level | Status | Source | Citation |
| ---: | ---: | --- | --- | --- |
| 1963 | 102.4 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1964 | 103.3 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1965 | 104.2 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1966 | 107.2 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1967 | 109.7 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1968 | 113.7 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1969 | 119.0 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1970 | 125.7 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1971 | 132.3 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1972 | 137.2 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1973 | 144.1 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1974 | 165.4 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1975 | 182.4 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1976 | 192.1 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1977 | 204.1 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1978 | 218.8 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1979 | 238.7 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1980 | 261.2 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1981 | 297.0 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1982 | 314.0 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1983 | 317.0 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1984 | 322.7 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1985 | 325.3 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1986 | 318.4 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1987 | 323.8 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1988 | 342.5 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1989 | 355.4 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1990 | 357.6 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1991 | 361.3 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1992 | 358.2 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1993 | 359.2 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1994 | 368.1 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1995 | 381.1 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1996 | 381.7 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1997 | 386.5 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1998 | 389.5 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 1999 | 390.6 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 2000 | 394.1 | published | `vatavuk_2002` | Vatavuk (2002), Table 2 |
| 2001 | 394.3 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2002 | 395.6 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2003 | 402.0 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2004 | 444.2 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2005 | 468.2 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2006 | 499.6 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2007 | 525.4 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2008 | 575.4 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2009 | 521.9 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2010 | 550.8 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2011 | 585.7 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2012 | 584.6 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2013 | 567.3 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2014 | 576.1 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2015 | 556.8 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2016 | 541.7 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2017 | 567.5 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2018 | 603.1 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2019 | 607.5 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2020 | 596.2 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2021 | 708.8 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2022 | 816.0 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2023 | 797.9 | published | `gced_manchester` | Manchester GCED, CEPCI page |
| 2024 | 800.0 | estimated | `gced_manchester` | Manchester GCED, CEPCI page |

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
