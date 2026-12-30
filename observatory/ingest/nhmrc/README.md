# Australia • NHMRC application rounds

Run from this directory with Python 3.10+ and curl. No API key required.

```sh
python3 refresh.py --public --out /tmp/nhmrc.json
python3 -m unittest discover -s . -v
```

Publish only the public projection. It omits investigator names, ORCIDs and free-text grant titles, and uses role IDs scoped to one award. It preserves official references, institution labels and publication DOIs for verification. The public source records themselves can identify participants. Keep named output and raw receipts in private storage. In the private projection, only checksum-valid ORCIDs connect investigators across awards. Lead roles come from funding data. An acknowledgment alone establishes neither article authorship nor lab membership. No lab is inferred.

## Scope and provenance

The [NHMRC annual outcomes](https://www.nhmrc.gov.au/funding/data-research/outcomes) appear through a [pinned Australian BioCommons extract](https://github.com/AustralianBioCommons/australian_lifescience_ai_grant_analysis/blob/624f13c29fade7d0fd91a9a569b9dca5e914e48a/inputs/NHMRC_Grants_2013_2025_merged.csv) covering 2013–2025. Official spreadsheets could not be downloaded here. Grant links are reconstructed from annual filenames. Each record preserves the source round, row and original decimal amount. Review annual coverage, row count, SHA-256, exclusions and schemas before updating the pin. A daily run refreshes publication links within this fixed set of awards.

Each sampled year contributes up to 1,000 most recently published Crossref journal articles through the UTC run date. The default spans this year and two prior years from 2024 onward. Use `--years 2020 2021 2022` for other batches. This rolling sample can lose older links. Each receipt lists the query, available and screened counts, retrieval time and SHA-256. Failed downloads, a changed grant extract, short result pages or zero matches abort before replacing the output. The collector budgets 240 seconds for downloads.

Match only [Crossref funding metadata](https://www.crossref.org/documentation/funder-registry/funder-data-via-the-api/) pairing funder DOI 10.13039/501100000925 with a complete six- or seven-digit reference, allowing whitespace and GNT, APP or ID prefixes. Use the extract's included rows, excluding ambiguous IDs, empty institutions and publications earlier than the grant start year. Deduplicate by grant and DOI. Unresolved and ambiguous counts describe award mentions. Count each grant once at its full application-round value in AUD, rounding half up to cents. Never allocate this total to people, individual papers or losses. These links carry no misconduct finding.

## Private reproduction

```sh
python3 refresh.py --freeze live --as-of 2026-12-29 --out graph.json
python3 refresh.py --replay live --as-of 2026-12-29 --public --out public.json
```

Preserve receipt modification times and use the same date and sample years on replay. Raw receipts, private graphs and snapshot checks are excluded from public source control. An earlier 2026-12-29 sample screened 3,000 article records and linked 1,979 DOIs to 1,827 grants through 3,025 distinct pairs. Their combined round value was AUD 2,871,560,126.29.

A subsequent 2026-12-29 baseline linked 1,978 DOIs to 1,825 grants through 3,023 distinct pairs, with AUD 2,881,782,381.68 in round values. These overlapping samples must never be added.

Two spot checks against Research Data Australia illustrate why the amount basis matters. [1196900](https://purl.org/au-research/grants/nhmrc/1196900) agreed at AUD 2,500,000. [1127060](https://researchdata.edu.au/aspree-completion-project/947914) listed AUD 4,877,579.35 compared with AUD 4,796,724.60 in the round extract. The difference remains unexplained. Only the round value enters totals. Registry values may reflect a different reporting period.
