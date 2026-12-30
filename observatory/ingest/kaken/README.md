# Japan · KAKENHI

Processed by FraudLib from [KAKEN, National Institute of Informatics](https://kaken.nii.ac.jp/en/), and [PubMed, U.S. National Library of Medicine](https://pubmed.ncbi.nlm.nih.gov/). Consult [NII terms and attribution](https://support.nii.ac.jp/index.php/en/kaken/about/terms). Project metadata, a few financial fields and bibliographic references are used. No reports, abstracts or full-text articles are reproduced.

## Daily collection

Use Python 3.11+ and curl. No API key is required.

```sh
python3 -B refresh.py --public --out /tmp/kaken.json
python3 -B -m unittest discover -s . -v
```

The collector requests 200 results for the PubMed query `KAKENHI[gr] AND cancer` in the returned order. It requires a single valid DOI, an agency containing KAKENHI and a complete GrantID after stripping an optional JP prefix. The bounded sample takes the first 44 distinct references with H or K and a 2018–23 prefix. Compound references, arbitrary substrings, ambiguous identifiers and names do not form links.

For each reference the collector requests only its public project page. The project number must agree exactly. It skips unavailable projects, records with alternate project numbers, and sources showing zero or multiple institutions. It requires a positive full budget, matching direct and indirect components and a matching sum of the visible annual breakdowns by category. Incomplete annual coverage is excluded. A time limit or source-format error fails the collection, and fewer than 22 usable projects fails the size check. The collector uses at most two concurrent project requests and a one-second pause per worker.

The publication layer also includes DOI-bearing journal outputs listed directly on those KAKEN project pages. Its source field distinguishes PubMed acknowledgments, project outputs and links supported by both. In project outputs, grantTag identifies the listing project. That tag alone does not establish an acknowledgment in the article. The screen can include non-cancer studies, preprints and additional work reported under a matching project. Journal and year are displayed as supplied. Capitalization, abbreviations, online and print years can differ. The daily window is a sample, not a historical census.

Count each project once in whole yen, including its indirect cost. The decimal strings end in .00 for interchange with other currencies. These are budget records and cannot establish amounts spent on any article, person or department. Country identifies the Japanese funding scheme. The recorded institution uses an exact source label. A unit, when available, is the sole principal investigator's listed unit in its original language. The grant can list co-investigators at other institutions. Individuals are never linked to bylines by name. Public role slots group equal NII researcher identifiers only within this snapshot. The source URL can identify investigators.

## December 29, 2026 checks

The acquisition screened 200 records from 2,546 PubMed hits. Of the 44 project lookups, five returned HTTP 404, two had alternate numbers, three lacked a single institution, and two had incomplete annual reconciliation. The 32 accepted projects total JPY 204,620,000, including JPY 157,400,000 direct and JPY 47,220,000 indirect. They link 24 institution labels, 26 institution–unit pairs and 68 investigator roles associated with 63 NII IDs. Their 137 unique project–DOI pairs comprise 35 PubMed acknowledgments and 102 KAKEN-listed outputs across 125 distinct DOIs.

For example, [project 21K10128](https://kaken.nii.ac.jp/en/grant/KAKENHI-PROJECT-21K10128/) at Plasma ChemiBio Laboratory has a JPY 4,290,000 budget and five linked DOIs, including [PMID 43023203](https://pubmed.ncbi.nlm.nih.gov/43023203/). Its full value enters the aggregate once.

The optional private companion uses `python3 -B refresh.py --out graph.json` and `python3 -B verify_publications.py` from this directory. Keep graph.json, crosscheck.json and named source captures outside the public repository. Europe PMC returned the same DOI for 122 of 125 DOIs, including 34 of 35 links carrying a matching PMID. Three DOIs were absent from that independent query. Its metadata cannot certify award amounts. One output listed under the journal category was a bioRxiv preprint, DOI 10.1101/2022.05.12.491746. Preserve the venue label and avoid interpreting every output as peer reviewed. Each response has a retrieval time and SHA-256 digest. Live HTML contains changing page tokens, so compare parsed references and amounts across captures separately from raw hashes.

The two annual-coverage exclusions illustrate why the check is conservative. The recorded total for [22H04923](https://kaken.nii.ac.jp/en/grant/KAKENHI-PROJECT-22H04923/) is six times JPY 385,840,000, and for [22H04926](https://kaken.nii.ac.jp/en/grant/KAKENHI-PROJECT-22H04926/) it is six times JPY 414,440,000. Each project page showed only five annual lines, FY 2022–26. The missing future year could explain the entire difference. Neither amount enters the published aggregate. There is no basis here for a misconduct finding.
