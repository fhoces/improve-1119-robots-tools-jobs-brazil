# Robots, tools and jobs in Brazil: code from the paper, on public data

Code written from the working paper of Gustavo de Souza and Haishi Li, "Robots, Tools, and Jobs: Evidence from Brazilian Labor Markets" (Federal
Reserve Bank of Chicago Working Paper 2023-42, revision of 23 May 2025, https://doi.org/10.21033/wp-2023-42). The authors published no code and no
data. This code is not theirs. See [IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md) for what was checked.

**The main number is not computed here.** It needs the imports of each sector, which rest on a match with confidential records.

## Steps
| Script | What it does | Paper |
|---|---|---|
| code/01_fetch.py | Downloads every public file (1.9 GB) | Section 3 |
| code/02_classify.py | Sorts machines into robots and tools by text similarity | Section 4, Appendix B.1 |
| code/03_tariffs.py | Tariffs by product and year | Section 3 |
| code/05_employment.py | Workers by microregion, sector and year, whole country. Run it before 04, which uses its table of sector codes | Section 3 |
| code/04_tasks.py | Routine and manual task content of each region and sector in 1998 | Section 5.2 |
| code/cross_checks.py | Two public sources of workers, and two of imports, against each other | |
| code/articles_by_date.py | The classes with the Wikipedia articles of November 2023, a check (`--fetch` asks for them first) | |
| code/count_cells.py | Number of observations for each choice of years, before any estimate | Table 2 |
| code/06_estimate.py | Five-year windows, instruments, Tables 1, 2 and 4, and the design of Table B.10 | Sections 5 and 6 |
| test/run_test.py | Made-up files with a planted effect; writes only passed or failed | |

```
python3 test/run_test.py                                  # no download needed
python3 code/01_fetch.py
python3 code/02_classify.py && python3 code/03_tariffs.py && python3 code/05_employment.py && python3 code/04_tasks.py && python3 code/count_cells.py && python3 code/cross_checks.py
python3 code/02_classify.py --sector-imports inputs/imports_by_sector.csv      # with the private file: only machines bought by production sectors
python3 code/06_estimate.py --imports inputs/imports_by_sector.csv            # with the private file
```

Python 3.11 with pandas, numpy, nltk (its wordnet and stopwords data), pyarrow, certifi, and the programs curl, bsdtar and openssl. About five minutes after the downloads.

## The private file
`inputs/imports_by_sector.csv`, one line per year, municipality, sector and product, all products, 1997 to 2014: `year`, `municipality` (first six
digits of the statistics office's code), `sector` (four-digit CNAE 2.0), `sh6` (six-digit product, code of that year), `usd`. The paper made it from the
import records of the trade ministry and confidential records on the sector of each importer. The paper names no way to ask for it.

## The whole country
Task content is read from the worker files of 1998. By default only the seven states of the North region are fetched. For Table 2 on the whole country:
`python3 code/01_fetch.py --only rais1998 --states ALL` (524 MB), then steps 04 and 06.

## The stand-in, for execution only
`--imports standin` spreads the public imports of each municipality over its sectors by their workers in 1998. Every sector of a place then has the same
growth of imports, so the difference between sectors that the paper uses is gone. Its results say nothing about the paper.
`--need-tasks no` gives the design of Table B.10 (tariffs alone), which runs on the whole country.

## Switches
`02_classify.py --sector-imports file`; `04_tasks.py --manual four|strict`; `06_estimate.py --years 2002-2014 --pre 1993|1994 --need-tasks yes|no --label name`. Every choice the paper leaves
open is in out/choices.tsv. Addresses, sizes, dates and checksums of the inputs are in inputs/SOURCES.tsv. No data file is distributed with the code. Before running
01_fetch.py, put your own contact in the name it gives to Wikipedia (`-A`).
