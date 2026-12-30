# Oncology trial results audit

[Board](../../docs/trial-risk.html) · [NCT roster](../../docs/trial-risk.csv) · [OCR candidates](../../docs/trial-figures.json)

Run from repository root with Python 3.12, requests and Tesseract English installed.

```sh
python3 evidence/trial-risk/scan.py
python3 evidence/trial-risk/audit.py
python3 evidence/trial-risk/portfolio.py
python3 evidence/trial-risk/curves.py
python3 evidence/trial-risk/check.py
python3 evidence/trial-risk/links.py
python3 evidence/trial-risk/test_screen.py
```

Weekly or manual Actions runs generate new artifacts for review. No automatic promotion or notifications. Live sources change. Compare by ID and record version before interpreting differences. The roster freezes inclusion and table availability. It does not archive full registry histories. The original raw artifacts are subject to GitHub retention.

## Snapshot provenance

[Registry](https://github.com/Svyable/FraudLib/actions/runs/52651607364) on 2026-12-30 UTC, [subgroup and funding replay](https://github.com/Svyable/FraudLib/actions/runs/52652118533), [figure scan](https://github.com/Svyable/FraudLib/actions/runs/52651857440), [individual record reads](https://github.com/Svyable/FraudLib/actions/runs/52652245618). ClinicalTrials.gov v2 cancer condition expansion includes studies of survivors, symptoms and prevention. The NIH sponsor or collaborator filter captures involvement. The nih_id column indicates a secondary ID typed NIH. The partition and risk bits mean at least one testable row. The core_application field lists exact NIH project cores and one example application per core, separated by @. A pipe separates multiple matches. Representative IDs are example IDs from retrieved pages, with no timing or trial-specific cost implication. An empty field can indicate an unsupported format, unavailable record or incomplete lookup. In the snapshot two batches hit the 15,000-result offset limit and the later paper request timed out. All 1,100 parseable cores had an exact match before that limit. Application histories are incomplete. The refreshed script stops a batch once all cores match. [Portfolio run](https://github.com/Svyable/FraudLib/actions/runs/52652674425).

Use the nearest reported participant denominator (class, measure, baseline). Require one integer cell per category within group and at least two categories. Skip missing data. The numerator for safety is participants affected. Repeated event counts may exceed denominators. Rows overlap across terms, groups and endpoints. Never sum them into a patient total.

The screen retains numeric estimates with both bounds. It tags reversed limits and estimates outside their limits. Threshold triage requires a difference or non-log ratio, 95% interval, plain numeric p without comment, and no explicit noninferiority/equivalence flag. Screen if p < .04 with null strictly inside or p > .06 with null strictly outside. These buffers reduce rounding effects. Model, test, sidedness and multiplicity still need review. Candidates are selected descriptively. No prevalence inference or misconduct conclusion.

## Survival coverage

Registry RESULT or DERIVED references → Europe PMC open-access title/abstract search → up to 500 papers by citation count → PMC v1 XML with linked identifier → figure caption → Tesseract PSM 6. JSON rows contain PMCID, matched NCT IDs, image URL, SHA-256, risk token flag and sequences. ID mention can refer to another study. Runs of four or more nonincreasing integers with a net decline are candidates only. OCR can merge rows, omit leading values and miss increasing sequences. Confirm panel, time grid, risk definition, disjointness and complete coverage before reconciling curves. The age/sex checks are registry baseline partitions, not longitudinal curve reconciliations.

## Decision checks

- NCT00931528 updated 2018-02-14, PMID 24691606. Independent record GET and article text retrieval plus a pooled Pearson test and unpooled Wald interval under explicit rounding assumptions. The reported 80 and 61 are analyzed denominators in the registry. No claim about source patient records.
- NCT00566852 updated 2017-08-21, PMID 23956241. Compare [review table 7](https://pmc.ncbi.nlm.nih.gov/articles/PMC11701468/) with the secondary endpoint. The smaller normal tail uses SE = log(upper/lower)/3.92. It cannot identify the stratified test or establish why the fields differ.
- NCT00486525 updated 2014-05-05, PMID 24470004. Immediate log IL-6 only. Normal approximation checks internal consistency without refitting a mixed model.
- RePORTER publication matches may refer to later applications or infrastructure. Report selected exact application IDs once and keep dollar amounts separate from trial allocation, recovery and loss.
