# Funding network and daily health notices

[Open the funding graph](https://svyable.github.io/FraudLib/network.html) · [Read the Lean proof](../../bridge/network/README.md) · [Run history](https://github.com/Svyable/FraudLib/actions/workflows/pages.yml)

The Pages build checks out the triggering SHA and verifies the repository snapshot offline. On the default branch a daily schedule at 11:17 UTC or a manual dispatch also refreshes all five feeds. GitHub may delay scheduled workflows. A normal deployment restores a newer validated Pages snapshot if available. The tracked seed is a recovery point. A scheduled run retains its public result as an Actions artifact for up to 90 days. Fetch an artifact to compare a previous day. The deployed graph is a current rolling sample. It can lose records and should never be interpreted as a cumulative census.

## Reproduce

From the repository root, using Python 3.11+ and curl, run the offline checks before testing a live refresh in a scratch directory.

```sh
python3 -B observatory/ingest/test_daily.py
for f in cihr ukri nhmrc; do python3 -B -m unittest discover -s "observatory/ingest/$f"; done
cp docs/network.gz /tmp/network.gz
python3 -B observatory/ingest/daily.py --out /tmp/network.gz --refresh
```

The collector runs all sources independently with a timeout, checks identities, monetary precision, duplicate awards and links, and large count changes, then atomically replaces the candidate. A failed source keeps its prior checked time and carries an error class and timestamp into the Sources tab. When every source fails the refresh fails before deployment. If the last deployed snapshot is unavailable, restore starts from the tracked baseline and warns in the job log. Public artifacts contain selected fields and source receipts. Never commit raw capture directories or named graphs. Keep private joins out of the deployment.

## Sources and scope

- [UKRI](ukri/README.md) covers selected MRC themes through Gateway to Research. Contains UKRI Gateway to Research metadata under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- [CIHR](cihr/README.md) covers matched Canadian funding references using the latest complete workbook, a PubMed screen and two fixed controls. Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada).
- [NHMRC](nhmrc/README.md) uses the Australian BioCommons extract of 2013–25 funding rounds. Its publication window moves daily. Changing the award pin requires review. Its reported amounts can differ from subsequent registry values.
- [NIH RePORTER](https://api.reporter.nih.gov/) refreshes amounts for 157 application IDs in the established US discovery cohort. Project and affiliation pointers stay fixed. The separate [CMS disclosures](https://svyable.github.io/FraudLib/observatory.html#funding) are outside this award ledger.
- The [Retraction Watch Database via Crossref](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) is a separate global notice feed. Each HSC-tagged record retains its original and notice identifiers, notice type and date, country, health subjects and reasons. Countries and tags overlap. A notice count is neither a prevalence rate nor an adjudication of intent. Corrections and expressions of concern have different coverage from retractions.

The schema is gzip-compressed UTF-8 JSON. Each grant represents one hyperedge from a funder-scoped reference to one recipient, optional unit, investigator roles and DOI set. Grant roles do not imply authorship. Identifiers can be local to a grant or snapshot and must never be joined on display names. Recipient IDs are source-local with an exact name fallback. Conflicting IDs remain separate. A shared DOI is a bibliographic connection only. Publication links, investigator roles and recipient relationships never carry amounts. The full award enters a query exactly once. Totals are nominal and stay in separate currencies. The graph simulates one-award bounds under explicit assumptions. The theorem also handles arbitrary lists of reconciled awards. It does not verify source accuracy or individual conduct.
