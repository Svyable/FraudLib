# Public notice histories

[Open the interactive report](https://svyable.github.io/FraudLib/timelines/) · [Download the generated data](https://svyable.github.io/FraudLib/timelines/data.json) · [Original award investigation](../economics/)

## What the comparison measures

The 29 December 2026 snapshot covers the health sciences subset of Retraction Watch from the [observatory](../README.md). Credit to the Center for Scientific Integrity and Crossref, revision 8dba7893f97ff393b4920bb56395bc2cc54d3306. We preserve 22,651 retractions, 626 corrections, 1,495 expressions of concern and 118 reinstatements. Catalog events and articles are different units.

| Exactly two eligible catalog records | Groups | Median calendar days | At least 365 days |
|---|---:|---:|---:|
| Expression of concern followed by retraction | 456 | 413 | 253 |
| Correction followed by retraction | 219 | 714 | 156 |

This retrospective comparison selects on both endpoints. Indexing, incomplete histories, journal practices and time at risk differ. The difference cannot identify an intervention effect, probability of eventual retraction, editorial delay, or evidence of intent. Check live article versions and the source text before using a row. A reinstatement can concern a temporary removal.

## Reconciliation

Use the stored normalized original DOI. Allow a PMID-only row to join a DOI when the original identifiers map one to one within the eligible subset. Otherwise keep a PMID-only group if unlinked. Separate the known [role conflicts](../economics/references.json), identical original and notice PMIDs, unkeyed records, and ambiguous mappings. A matching DOI for the two roles can reflect an in-place update. A link is an index relationship, never a verified new finding. The excluded-ID register covers selected conflicts only.

The display has 23,884 groups including 1,459 separately held records. Of 811 multi-record groups, 782 support a date interval. Exclude the entire group from duration calculations when dates tie or any article or notice date has an uncertainty tag. Measure first to last recorded date. Dates with equal values sort by record ID for display only. OpenAlex work links require agreement on the catalog ID and original DOI. Country tags describe records and cannot assign responsibility.

## Financial interpretation

Require a direct original PMID in the frozen NIH wider index. The four application IDs deduplicate five links and reproduce the earlier USD 4,138,826 application sum. The expanded scope contains all 126 application IDs on those four project cores, including earlier years and renewals. One core alone contributes 107 records. Do not assign the history to individual publications, add the two views, or interpret award values as losses. The first and last linked retraction dates define mutually exclusive time bins within each core, with missing dates kept separate.

## Offline reproduction

From the root with Node 22 and Python 3.11+ run

    bash observatory/economics/verify.sh
    node observatory/timelines/build.mjs
    python3 -B observatory/timelines/audit.py
    python3 -m http.server 8000 -d docs

Open /timelines/ on the local server. Browser checks use Playwright and Chrome. The JSON includes both input hashes. The Python reconstruction checks every pair ID and duration against the Node implementation, plus complete record coverage and application amounts. Revisit snapshot expectations on refresh. Submit corrections through GitHub with a record ID and authoritative URL. Leave out personal allegations and confidential material.
