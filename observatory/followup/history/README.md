# Age tables across two snapshots

[ClinicalTrials.gov](https://clinicaltrials.gov/) processed the main snapshot on 29 December 2026 at 10:00:05, as reported by its API. The [November 16 AACT export](https://huggingface.co/datasets/Nason/clinicaltrials-database/tree/a13dd6121c91b549e207b106118d5ca4fe8cf5b0) is a prior snapshot of the same registry, compiled by the Clinical Trials Transformation Initiative and archived by Nason. [Terms of use](https://clinicaltrials.gov/terms-conditions) · [Definitions](https://clinicaltrials.gov/data-api/about-api/study-data-structure) · [Record history](https://clinicaltrials.gov/study-basics/how-to-read-study-record)

All 89 studies in the [wide rounding screen](../../registry/README.md) matched on participant counts, printed age means and dispersion type across these two snapshots. For the 78 tables labelled standard deviation, the displayed SD field also matched, including one table with an unavailable value. We compared study and baseline group identifiers, then required exact textual agreement of means and SD fields. For other dispersion types the range endpoints were outside this comparison.

## How much history is known?

| Timeline evidence | Studies |
| --- | ---: |
| First results posting and latest posting dates coincide, and their corresponding submission dates match | 74 |
| A later record update appears in both submission and posting dates | 15 |
| Of those 15, latest posting falls after the November snapshot | 2 |

The first submission date used here is the first results submission meeting quality control criteria. Four records also have an earlier certification or extension entry. These entries do not establish an earlier results table.

The original version history requests returned HTTP 403 and the interactive history page required verification. The two snapshots permit a comparison for every selected study. We could not independently read the first posted table for any of them. Identical dates do not prove identical versions, and a later record update can affect unrelated sections. Earlier changes or reversals may have occurred between captures.

## When to reconsider a common population

- The baseline total differed from actual enrollment in 33 records and from the sum starting period one in 24. All three counts were equal in 53.
- Fourteen studies had several periods. Across all 89, two reported a flow unit other than participants. Forty-two supplied at least one recruitment, pre-assignment or first-start note. A note's presence alone says nothing about its relevance.
- Fourteen had baseline arm titles naming caregivers, parents, clinicians, providers, support people, staff or family members, or containing both adult and younger age labels across the titles. These are English text cues for review. The code does not infer personal relationships.
- A narrower group of 27 had a parallel design, a single period, matching counts, no extra flow unit and none of those role or age cues. Even this subset needs verification of measurement, weighting and missingness.

The categories overlap. Selection was conditional on a previously observed arithmetic gap. None of these counts estimates the prevalence of errors or misconduct. Site data change daily. Check current registrations before interpreting any discrepancy.

## Replay

From the repository root, run the aggregate checks with Python 3.10 or newer.

```sh
python3 -B observatory/followup/history/history.py
python3 -B observatory/followup/history/test_history.py
```

[Anonymous frequencies and query fingerprints](histogram.json) retain date categories and context flags. [Totals](summary.json) are recomputed offline. The frequencies do not independently authenticate trial-level source data.

For a fresh study-level check, use an external private directory with a [registry capture](../../registry/README.md). This script selects the greater-than-one-year absolute gap directly from the original pages. A private replay file may be supplied with `--review PATH` to enforce the same IDs, query order, counts and means. A different ID order can change the request and response hashes.

```sh
python3 -B observatory/followup/history/history.py --capture "$scratch/capture" --private "$scratch/history" --download
```

The script requests status, design, flow and baseline fields for up to 100 identifiers. It reads just the leading compressed ranges of the archived ZIP and verifies both baseline tables against their ZIP CRCs and lengths. It checks the detailed baseline module against the primary capture and stops for adjudication on incompatible group layouts. For offline source replay reuse the same inputs without `--download`. Use a new private directory for a fresh retrieval. A later API capture can change the selected cohort and invalidate these comparisons.

Keep individual records, request URLs, compressed ranges and review notes private. The published projection removes identifiers, individual dates, titles, raw text and demographic values. The source snapshots come from a single underlying registry and provide no independent verification of participant observations.
