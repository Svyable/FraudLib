# Institution and portfolio review

[Institution profiles](https://svyable.github.io/FraudLib/institutions.html) cover the fixed medical cohort, direct NIH pointers and selected ORI follow-up offices. The [portfolio review](https://svyable.github.io/FraudLib/portfolio.html) adds the all-field editorial catalog, six additional award sources, wider NIH index and federal references. Profile links carry a public source ID only. A similarly spelled university, hospital, affiliate or campus needs its own check.

## How to use it

1. Find the source record. An OpenAlex ID identifies an affiliation, a funder key identifies an award organization and a journal label identifies the spelling in the catalog. Check campus and dates against the source. The EU organization is a coordinator. Some programs only supply organization labels.
2. For a group outside these panels, check a list of public DOIs or PMIDs, one per line, in [the browser](https://svyable.github.io/FraudLib/portfolio.html#list). Split longer lists at 5,000 distinct identifiers. Duplicate lines collapse after normalization. An unrecognized line stops the run and shows its line number.
3. Check original articles, journal updates and federal documents separately. An editor can correct a good-faith error. An authority can cite an article for background. Consult amendments, identify the actual scope and ask for a response. Use the checklist for your role. No report recommends exclusion or establishes intent.
4. Save the full JSON locally. Printing uses the selected filter across pages. The checklist applies to the selected review and resets on navigation. Keep exports private. To monitor a portfolio, open the same record or rerun your list and choose **Compare earlier file**. The previous file supplies comparison data only. Compare complete sources before interpreting changes. An absent item can reflect changes in the list or a rolling feed.

No data-entry form submission, analytics, external lookup, browser storage API or automated referral is used. The browser downloads the public files. A user following a source link leaves the page. Avoid confidential inputs and use a trusted browser. For a public indexing correction, provide the release, stable identifier, field and dated source in [an issue](https://github.com/Svyable/FraudLib/issues/new). Keep allegations, correspondence, investigative notes and personal details private.

## Match rules

| View | Selection and unit | What to verify |
|---|---|---|
| Medical affiliation | OpenAlex institution ID → flagged work ID → nonempty original DOI | Exact organization, publication dates and which document the flag concerns |
| NIH | IPF → application ID → PMID in the direct or wider register | Application period and project core. Count each application and PMID pair once. Other years of the same core do not inherit the link. |
| Other awards | Funder and organization ID or exact source label → award ID → reported output DOI | Selection varies by feed. Check the acknowledgement and recipient. |
| Journal | Exact source label → original DOI, otherwise PMID, otherwise catalog ID | Grouped records can share identifiers. No publication denominator is available. |
| Publication list | One distinct input key → direct original, separate notice-only lookup | No transitive DOI to PMID expansion. A DOI and a PMID for one work can appear twice. |
| Federal reference | Exact original PMID or DOI → selected PubMed reference → GovInfo source and linked amendment | Confirm the cited passage and parties before drawing conclusions. |

The editorial total counts distinct Retraction Watch record IDs on the original side. The federal total counts distinct referenced federal publication PMIDs. Both can span multiple rows. Never add these totals as cases. Quarantined article and notice direction conflicts are held separately. Shared article and notice identifiers are labeled. When the catalog marks either date unknown, both dates are withheld. A later event cannot by itself decide the current status of another version.

The 29 December 2026 [fixed release](README.md) covers 1,420 education IDs across 110 country codes and 4,268 affiliation links to 2,784 distinct OpenAlex works. Of those institutions 546 have zero flagged works in the sample. The direct and wider NIH pointers give 12,644 distinct application–PMID pairs across 12,136 PMIDs. The application histories include many records without pointers. The NIH sample is fixed even when grant values refresh in the network. This view does not aggregate dollar amounts.

The [seed catalog](ingest/README.md) contains 75,022 records in all fields. It covers more material than the health-science subset used by [award timing](economics/README.md). Crossref and the Center for Scientific Integrity supply the Retraction Watch data. Credit and access terms, sample rules and refresh behavior are listed in the linked methods. The rolling data can diverge from the fixed profile. Check feed timestamps and retained-source warnings in each review. The [reference register](economics/references.json) supplies 322 candidate publication records, source hashes, amendments and 34 role conflicts. For 29 previously reconciled ORI references, the builder verifies both PMID and DOI before showing source links, including the source spelling when repaired. Eight of those publications have a dedicated follow-up checklist. These are bibliographic checks. No individual or institution receives a misconduct classification or score.

## Reproduce

From the repository root, with Node 22, Python 3, Playwright and Chrome available, run

```sh
bash observatory/economics/verify.sh
python3 scripts/mobile_site_test.py docs
python3 -m http.server 8000 -d docs
```

For just the portfolio pages, run `node scripts/portfolio.cjs` before serving the site, followed by `node --test scripts/portfolio.test.cjs`. The generator checks the fixed catalog's direction, type, date and notice keys and builds the public reference projection. The Pages build runs these steps before refreshing the rolling catalog. A new seed needs a separate reconciliation with the fixed catalog. The browser tests cover search, drill-down, invalid lines, reinstatement, checklist export and comparison. Tests verify joins on the supplied records. They do not validate the underlying decisions.
