# Improvement of "Robots, Tools, and Jobs: Evidence from Brazilian Labor Markets" (de Souza and Li)

Federal Reserve Bank of Chicago Working Paper 2023-42, revision of 23 May 2025.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper by
the census project, for every step behind its main table. **The paper's main number is not computed here**, because the sector of each importer is
confidential. The steps with a public source run on public files, and two of them fall short of the paper: the sorting of machines into robots and
tools, and the level of the tariffs. Everything is in `improved/`. It holds none of the authors' materials and no input data.

The files `improved/out/table_standin_*.csv` are not results. They only show that the code runs from end to end.

## Where to get the original materials

- **The paper**: https://doi.org/10.21033/wp-2023-42. The authors published no code and no data for it. Section 2 of the report lists the places searched.
- **Employment registry, RAIS** (Ministry of Labor): ftp://ftp.mtps.gov.br/pdet/microdados/RAIS/.
- **Imports and product tables, Comex Stat** (trade ministry): https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta.
- **Tariffs, UNCTAD TRAINS** (through the World Bank): https://wits.worldbank.org/witsapiintro.aspx. Free for research, with the source named. The data
  may not be passed on without written permission: https://wits.worldbank.org/data/public/UNCTAD_TermsofUseandDisclaimer.pdf.
- **Occupation scores, O*NET 20.1** (CC BY 4.0): https://www.onetcenter.org/dl_files/database/db_20_1_text.zip.
- **Occupation code tables**: IBS, https://ibs.org.pl/en/resources/occupation-classifications-crosswalks-from-onet-soc-to-isco/, and M. Muendler,
  https://econweb.ucsd.edu/muendler/html/brazil.html.
- **Municipalities** (IBGE): https://servicodados.ibge.gov.br/api/v1/localidades/municipios.
- **Articles**: English Wikipedia (CC BY-SA). `improved/out/articles.tsv` gives the revision of each.
- **Imports by sector of the importer**: confidential. The paper names no way to ask for them.

Section 7 of the report gives the terms of each source. `improved/inputs/SOURCES.tsv` gives the address, size and checksum of each file used.

## Running

Python 3.11 with pandas, numpy, nltk, pyarrow and certifi, and the programs curl, bsdtar and openssl. The commands, in order, are in
[improved/README.md](improved/README.md). The test needs no download. From `improved/`:

    python3 test/run_test.py      # made-up files, under a minute

The downloads take 1.9 GB. The steps after them take a few minutes.
