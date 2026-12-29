# CIHR project references

Source data © Government of Canada. Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Source agencies are the Canadian Institutes of Health Research and the US National Library of Medicine. Association with a grant or paper establishes neither individual compensation nor fault. These data do not measure misconduct.

## Refresh

Run from this directory with Python 3.10 or newer and curl. All queries are read-only. The public build needs only refresh.py. The collector validates before replacing its output file. Keep the previous release on error.

    python3 refresh.py --public --out public.json
    python3 -m unittest test_cihr

Omit --public only in a private workspace to generate graph.json with the reported nominated principal investigators, research departments, paper and project titles. The public build uses grant-local role slots, generic title labels, and a fixed list of reviewed departments. Never merge investigator slots across grants as identities. The public and private projections have identical amounts, project keys, PMID and DOI references.

The script resolves the most recent **complete** annual CIHR workbook from the [official catalogue](https://open.canada.ca/data/en/dataset/49edb1d7-5cb4-4fa7-897c-515d1aad5da3). Interim files can contain expected payments and are ignored. Each run screens the first 1,000 results from the PubMed Grants and Funding query for Canadian Institutes of Health Research, in the order returned by ESearch. Two fixed PubMed controls, [39846741](https://pubmed.ncbi.nlm.nih.gov/39846741/) and [40232800](https://pubmed.ncbi.nlm.nih.gov/40232800/), are added unless already included. The optional --limit sets the rolling sample size in steps of 100 up to 1,000. This bounded daily screen may drop earlier items as the source changes. Preserve dated snapshots to retain history. Different daily releases overlap and must never be summed.

The grant workbook uses the G&A_S&B tab. Each funding reference number, or FRN, comprises a numeric stem and an underscore suffix. Only single-row stems ending in _1 are eligible. Multiple recipients, alternate suffixes, ambiguous rows, missing nominated investigators and distinct research and paid institutions are excluded. Project Grant program code PJT is required. A PubMed GrantList entry must explicitly mention the Canadian Institutes of Health Research, supply the same six-digit PJT reference, and have a single usable publication DOI. Separators and spaces in the project number are normalized. Several explicit PJT terms in one field are allowed. Bare numbers, mixed lists and fuzzy text matches are excluded. A reference match is a reproducible association, subject to source errors. It does not certify a causal relationship.

Under the [CIHR data dictionary](https://open.canada.ca/data/en/dataset/49edb1d7-5cb4-4fa7-897c-515d1aad5da3/resource/09eeb53b-5455-40af-865c-2f3154f23422), TotalAmountAwarded is the anticipated full award value recorded for that FRN and paid institution, including CIHR-administered partner funding. It may be revised. Figures are nominal CAD decimal strings. Do not treat them as annual expenditures, paper costs, personal payments or losses. Aggregate once per distinct FRN within a single fiscal release. A department is a reported research unit and may be broader than a lab.

## Frozen check on 29 December 2026

The [2025–26 workbook](https://open.canada.ca/data/en/dataset/49edb1d7-5cb4-4fa7-897c-515d1aad5da3/resource/c7b21862-428e-4107-aa32-0b4a41d368cf) yielded 2,780 eligible grant rows before matching. Of 1,002 screened PubMed records, 134 distinct papers were linked to 126 FRNs at 29 recipient institution codes by 149 distinct pairs. The full values on those records summed to CAD 117,154,939.00. The data include 126 nominated investigator roles. Role counts are not counts of distinct people.

[PMID 42418366](https://pubmed.ncbi.nlm.nih.gov/42418366/) supplies the project reference PJT-178168. Workbook row 871 identifies FRN 178168_1, the Human Performance Laboratory at the University of Calgary and a CAD 999,090 full award. The article separately lists that lab in its affiliations. The same FRN appears on three publications in the snapshot and its value counts once.

Both outputs retain timestamped API and workbook hashes. The source publication link is in papers[].url and the funding workbook link is in grants[].url. The private release includes optional independent checks. With openpyxl, audit_cihr.py checks the official grant sheet against the research team sheet, including the nominated investigator and award totals. The separate author_review.py uses exact case-insensitive full names and an organization substring in the same byline position. These are candidate crosswalks, never agency-certified researcher identities. It verifies the original PubMed XML hashes before rechecking. If live metadata has changed, retain the previous result and review a new capture independently.

    python3 audit_cihr.py graph.json downloaded-annual-workbook.xlsx
    python3 author_review.py graph.json
