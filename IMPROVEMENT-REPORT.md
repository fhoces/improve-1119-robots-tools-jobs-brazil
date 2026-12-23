# Improvement report: Robots, tools and jobs in Brazil

| | |
|---|---|
| Study | Robots, Tools, and Jobs: Evidence from Brazilian Labor Markets |
| Authors | Gustavo de Souza and Haishi Li, 2023 |
| Version used | Federal Reserve Bank of Chicago Working Paper 2023-42, revision of 23 May 2025, https://doi.org/10.21033/wp-2023-42 |
| Census score before | 3 of 7: the method is described in detail, no code or data published |
| Census score after | 4 of 7: code now exists for the whole chain, and the steps with a public source run; mark "our code" |
| Date | 23 December 2026 |
| Done by | Claude Opus 5.6, under the census project's improvement protocol |
| Cost | 8.64 dollars at API list prices: 5.09 for the searches, the code and its checks and 3.55 for the second check and this repository |

## 1. Summary
**The paper's main number is not computed here.** It needs the imports of each sector, which rest on confidential records. The paper publishes no code
and no data. This work adds code written from the paper for every step behind its main table, and runs the steps whose sources are public.
Two of those steps fall short of the paper: the sorting of machines, and the level of the tariffs.

## 2. What the authors published
The working paper only. Searched on 12 to 15 December and again on 23 December 2026: the publication page and the authors' pages at the bank (no code or
data file); the first author's research page (links to the paper and to a summary, no code or data); DataCite, which covers Harvard Dataverse, openICPSR, Zenodo and Dryad
(nothing); Zenodo by title (nothing); GitHub by title and by author (nothing). OSF was searched by title on 12 December (nothing).

## 3. What was improved
All code is in `improved/code/`.
- **Robots and tools.** Each machine is compared with the Wikipedia articles listed in the paper, by the paper's word weights.
- **Tariffs.** The tariffs of the UNCTAD TRAINS database by product and year, read through the World Bank and brought to one set of product codes.
- **Employment.** Workers by region, sector and year for the whole country, from the public establishment files of the employment registry, 1993 to 2014.
- **Task content.** U.S. occupation scores, carried to the Brazilian occupations of 1998 and averaged by region and sector. Read for the North region only.
- **Estimates.** The five-year windows, the instruments, and Tables 1, 2 and 4. The import file by sector is an input with a stated layout.

## 4. How it was checked
By the agent that wrote the code, then by a second agent that ran every step again from the saved files. All outputs were the same. All pairs of numbers are in
`out/checks.txt`.
- Fourteen checks on made-up files passed. A planted effect of robots and tools comes back through the whole second half of the chain.
  One check of the first version failed and was written again, with the code of the estimates unchanged. It expected plain regression to miss the
  robot effect by more than 0.1. The made-up shock biases that effect by 0.07 and the tool effect by 0.25, so the check now uses their sum. The
  estimates with instruments passed before and after.
- The second agent added three of the fourteen checks. The first version did not notice robot and tool tariffs swapped by mistake; this one does. It also found
  that a switch named in the text of `02_classify.py` did not exist, and added it. No output moved.
- The product descriptions are the ones the paper prints. The list has 555 machines (535 in the paper), and 12.4 percent are robots (10 in the text of the paper; its Table B.2 fits 7).
  Nine of the ten example machines of Table B.1 fall in the same class.
- The files give 558 microregions with workers, as in the paper; this is every microregion of the country. Two public sources of workers, and two of imports,
  agree exactly (`out/cross_checks.txt`).
- **Fell short.** Some words count differently in the classification: a machine whose description says "robot" is 0.21 more likely to be a robot, against 0.93
  in Table B.2. Three descriptions hold the word here, and two of them only say that industrial robots are excluded. The printed figures of Table B.2 fit a single
  machine with the word. The words for tools differ because our share of robots is larger.
- The date of the Wikipedia articles does not explain this: with the articles of November 2023 the figure is about 0.22 too, and all ten machines of
  Table B.1 fall in the paper's class. The date matters in another way: 50 of the 555 machines change class between the two dates
  (`out/articles_by_date.txt`).
- **Fell short.** Tariffs on capital goods fall from about 19 to 12 or 13 percent, against 14 to 8 in the paper.
- **Not settled.** The paper does not give the years of its regressions, and its number of observations does not single them out.

## 5. What it does not do
- It does not compute the paper's main numbers (-0.2258 for robots and 0.1942 for tools), and it does not show that they are right or wrong.
- The files `out/table_standin_*.csv` are not results. They come from a run with a stand-in: public imports by municipality, spread over sectors by their workers. This shows that the code runs on real files. It is no test of
  the paper, because the stand-in has no difference between sectors. The tariffs then explain almost none of the imports, and the estimates are empty.
- It does not cover wages, education groups, occupation groups, imports of other countries as instruments, or the model of Sections 7 to 9.

## 6. Choices the paper does not state
Twenty-eight choices are listed in `out/choices.tsv`. The ones that matter most:
- The years of the regression: 2002 to 2014.
- The questions on hand tools: four questions of the U.S. occupation survey.
- The path from U.S. to Brazilian occupations.
- The bridge between the old and new sector codes. The public 1993 file has only an older code, which reaches 108 sectors.
- The Wikipedia articles are those of 23 December 2026. One of the 98 tool articles was not found ("fuller"). `out/articles.tsv` gives the revision of each.
- A sector with no imports of robots or tools in 1998 has no tariff in the paper's formula, and is left out.

## 7. How to get the data
All sources but one are public and were read without an account. `inputs/SOURCES.tsv` gives addresses and checksums. The terms were read on 23 December 2026.

| Source | Obtained | Terms |
|---|---|---|
| Employment registry (RAIS), Ministry of Labor | establishment files 1993 to 2014; worker files of 1998 for the seven states of the North region (the whole country is 524 MB) | Offered to the public without names, for use in statistical programs. The page names no licence for the files; its footer puts the site under Creative Commons, attribution, no derivatives 3.0 |
| Imports and product tables (Comex Stat), trade ministry | 1997 to 2014 | Offered as open data. Same footer |
| Tariffs, UNCTAD TRAINS through the World Bank's service | 1997 to 2014 | Free for research, with the source named. No sale or commercial use. **The data, or parts of them, may not be passed on without written permission**, so no tariff file is here |
| Occupation scores, O*NET 20.1 | in full | Creative Commons, attribution 4.0 |
| Occupation code tables: Institute for Structural Research (IBS); M. Muendler | in full | Offered for download; no terms stated on the pages |
| Municipalities, statistics office (IBGE) | in full | The service answers a program; the pages with its terms refuse one, so the terms were not read |
| Articles, Wikipedia | 104 of 105 | Creative Commons, attribution, share alike. A program should name a contact and send one request at a time |
| Imports by sector of the importer | no | Private. The paper says that the data are not publicly available and names no way to ask |

No data file is distributed with the code. The files with one line per region and sector are left out too, because some lines stand for one worker or one firm.

## 8. How to run it
Python 3.11 with pandas, numpy, nltk, pyarrow and certifi, and the programs curl, bsdtar and openssl. From the folder `improved/`,
the commands are in its `README.md`. The test needs no download: `python3 test/run_test.py`.

## 9. Files
All in `improved/`:
- `code/`: the steps. `test/`: the test on made-up files and its result.
- `out/checks.txt`, `out/choices.tsv`, `out/machines.csv` (the class of each machine), `out/articles.tsv`, `out/bridge95_20.csv` (old to new sector codes),
  `out/count_cells.txt`, `out/cross_checks.txt`, `out/articles_by_date.txt`, and one file of checks per step.
- `out/table_standin_*.csv`: from the stand-in, for execution only. Each line says so.
- There is no folder of original files: the authors published none.
