# Funding network and global notices and journal comparisons

[Open the funding graph](https://svyable.github.io/FraudLib/network.html) · [Read the Lean proof](../../bridge/network/README.md) · [Run history](https://github.com/Svyable/FraudLib/actions/workflows/pages.yml)

The Pages build checks out the triggering SHA and verifies the repository snapshot offline. On the default branch a daily schedule at 11:17 UTC or a manual dispatch also refreshes seven funding feeds and the global notice feed. GitHub may delay scheduled workflows. A normal deployment restores a newer validated Pages snapshot if available. The tracked seed is a recovery point. A scheduled run retains its public result as an Actions artifact for up to 90 days. Fetch an artifact to compare a previous day. The deployed graph is a current rolling sample. It can lose records and should never be interpreted as a cumulative census.

[Compare journal budgets](https://svyable.github.io/FraudLib/network.html#compare) · [Trace a linked notice](https://svyable.github.io/FraudLib/network.html#retractions) · [Explore publication year 2025](https://svyable.github.io/FraudLib/network.html#journals-2025)

## Reproduce

From the repository root, using Python 3.11+ and curl, run the offline checks before testing a live refresh in a scratch directory.

```sh
python3 -B observatory/ingest/test_daily.py
for f in cihr ukri nhmrc eu snsf kaken; do python3 -B -m unittest discover -s "observatory/ingest/$f"; done
node --test scripts/journals.test.cjs
cp docs/network.gz /tmp/network.gz
python3 -B observatory/ingest/daily.py --out /tmp/network.gz --refresh
```

The collector runs all sources independently with a timeout, checks identities, monetary precision, duplicate awards and links, and large count changes, then atomically replaces the candidate. A failed source keeps its prior checked time and carries an error class and timestamp into the Sources tab. When every source fails the refresh fails before deployment. If the last deployed snapshot is unavailable, restore starts from the tracked baseline and warns in the job log. Public artifacts contain selected fields and source receipts. Never commit raw capture directories or named graphs. Keep private joins out of the deployment.

Bulk downloads and requests to NCBI run in separate queues. Each queue handles one collector at a time. A release is assembled from staged projections. Review the individual checked times before comparing releases. Version 2 expands the set of required feeds, so an old version 1 deployment cannot override the checked-in version 2 baseline.

## Sources and scope

- [UKRI](ukri/README.md) covers selected MRC themes through Gateway to Research. Contains UKRI Gateway to Research metadata under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- [CIHR](cihr/README.md) covers matched Canadian funding references using the latest complete workbook, a PubMed screen and two fixed controls. Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada).
- [NHMRC](nhmrc/README.md) uses the Australian BioCommons extract of 2013–25 funding rounds. Its publication window moves daily. Changing the award pin requires review. Its reported amounts can differ from subsequent registry values.
- [NIH RePORTER](https://api.reporter.nih.gov/) refreshes amounts for 157 application IDs in the established US discovery cohort. Project and affiliation pointers stay fixed. The separate [CMS disclosures](https://svyable.github.io/FraudLib/observatory.html#funding) are outside this award ledger.
- [Horizon Europe](eu/README.md) uses European Commission CORDIS projects in medical and health sciences with eligible journal outputs. Country and organization refer to the coordinator. The net coordinator contribution is part of the project maximum.
- [Swiss National Science Foundation](snsf/README.md) covers Swiss-hosted health awards with recent peer-reviewed publications. Swiss data © SNSF, adapted by FraudLib under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). SNSF has not validated the results.
- [KAKENHI](kaken/README.md) links a rolling cancer sample from PubMed to Japanese grants and listed outputs from KAKEN, National Institute of Informatics. The total budget must reconcile with the direct and indirect components and annual amounts.
- The [Retraction Watch Database via Crossref](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) is a separate global notice feed. Every source row retains available article and notice identifiers, type, date, country tags, subjects, reasons, journal, paper year, publisher, discipline codes and health subjects. Health sciences is the default in the interface. Clear filters to see all disciplines. Year filters omit records flagged with uncertain dates. A notice links only on the normalized original-paper DOI. Countries and tags overlap. A notice count is neither a prevalence rate nor an adjudication of intent. Corrections and expressions of concern have different coverage from retractions.

The schema is gzip-compressed UTF-8 JSON. Each grant represents one hyperedge from a funder-scoped reference to one recipient, optional unit, investigator roles and DOI set. Grant roles do not imply authorship. Identifiers can be local to a grant or snapshot and must never be joined on display names. Recipient IDs are source-local with an exact name fallback. Conflicting IDs remain separate. A shared DOI is a bibliographic connection only. Publication links, investigator roles and recipient relationships never carry amounts. The full award enters a query exactly once. Totals are nominal and stay in separate currencies. The graph simulates one-award bounds under explicit assumptions. The theorem also handles arbitrary lists of reconciled awards. It does not verify source accuracy or individual conduct.


## Journal labels and budget overlap

Choose an exact label from the suggestions in the funding graph, or search by fragment. Journal, paper year and notice filters apply to the same publication within an award. NIH and UKRI labels use PubMed records with concordant PMID and DOI. Empty or ambiguous metadata may leave publications unlabelled. Journal names are source labels, so variants can split one title. The notice explorer counts records and shows the distinct original DOIs available. Selecting the paper year and selecting the notice year answer different questions.

The comparison tab uses all awards for one selected funding system. Each publication in an award has at most one journal label. For two distinct labels, subtract the shared award value once when combining the separate maxima. The slider shows the entire attainable interval for the second group conditional on an allocation to the first. Other uses include unlabelled outputs and publications in third journals. By default every award also allows unobserved uses. See the [proof and assumptions](../../bridge/network/Journals.lean). The JavaScript test independently enumerates all integer allocations in 4,096 small portfolios.

## Source reviews from 29 December 2026

- [UKRI and a PNAS correction](https://svyable.github.io/FraudLib/network.html#notice-8073). The investigation found accidental image selection. The indexed grant reference is absent from the printed acknowledgments.
- [NHMRC and an article reinstatement](https://svyable.github.io/FraudLib/network.html#notice-56862). The publisher restored the article after a temporary removal.
- [Horizon Europe and a retraction](https://svyable.github.io/FraudLib/network.html#notice-70927). The reanalysis and the authors’ disagreement are recorded separately from the project link.

Each dated review includes its sources in the inspector and is conditional on the award, record, event type and both DOI keys still matching. When a rolling sample loses a funding link the deep link falls back to the notice search. Read the current notice history before relying on a dated review.
