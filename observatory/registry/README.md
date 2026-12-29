# Can the reported arm means give the reported overall age?

[ClinicalTrials.gov](https://clinicaltrials.gov/) processed this snapshot on 29 December 2026 at 10:00:05 (API timestamp as supplied). The U.S. National Library of Medicine hosts the registry. Study organizations submit the data. This historical extract can differ from the current registry, which changes daily. [Terms of use](https://clinicaltrials.gov/terms-conditions) · [Baseline definitions](https://clinicaltrials.gov/prs-info/results-definitions) · [API](https://clinicaltrials.gov/data-api/api)

## Coverage

The API returned 14,319 unique completed interventional studies with results first posted from 1 January 2023 through 31 December 2025 inclusive. No location or disease filter was applied. Across all studies there were 140 distinct location country or territory labels. Of these, 110 occurred among the 4,257 studies that met the screen criteria. Multinational studies count once. These labels describe listed study locations. They cannot identify a funder, a researcher's nationality or the source of a discrepancy.

| Check | Tables |
| --- | ---: |
| Eligible for the arithmetic check | 4,257 |
| Intervals overlap or touch at displayed precision | 3,842 |
| Disjoint intervals at displayed precision | 415 |
| Of the 415, still disjoint allowing half a year on every mean | 89 |

The last row is a subset. Each eligible study contributes one table. This exploratory screen tests a reporting assumption. The 415 records merit clarification only if the age summaries use the stated participant counts and comparable, disjoint groups. Display formatting, weighting, missing data, overlapping populations, analysis exclusions and transcription errors may explain a mismatch. No result establishes intent, a clinical conclusion or a rate of misconduct. An overlap alone cannot verify the source data.

## Inclusion rules

The script joins measurements and denominators by baseline group ID, regardless of row order. It requires at least two groups and exactly one standard Total group, one continuous age measure labelled MEAN in years, one unlabeled class and category, and one positive fixed-point mean per group. Only positive integer participant denominators that sum to the total are accepted. Additional units, specified alternative denominators, population descriptions and measure descriptions trigger exclusion. These deliberately conservative choices discard some usable records. The first failed gate for each excluded study is in [summary.json](summary.json). The fields `sites` and `eligible_sites` count distinct country or territory labels.

## Exact test

Assume the arms partition the same people as the total, with one age per participant and ordinary arithmetic means. Let each reported mean have a rounding radius of half a unit of its last printed digit, including trailing zeros. The example value 42.0 has radius 0.05. For arm sizes $n_i$, total $N$, arm means $x_i$, total mean $t$, and associated radii $r_i,r_t$, calculate

```math
D = \left|\frac{\sum_i n_i x_i}{N} - t\right|,
\qquad R = \frac{\sum_i n_i r_i}{N} + r_t.
```

The arm-implied and overall intervals are disjoint exactly when `D > R`. Closed intervals give borderline ties the benefit of the doubt. The wider sensitivity check sets each radius to 0.5 years, so its threshold is `D > 1`. All computations use exact rational arithmetic.

## Reproduction and limits

From the repository root use Python 3.10+ with the standard library. Offline verification recounts the [distribution of absolute differences and radii](margins.tsv), reconciles the exclusion totals, checks the manifest structure and runs synthetic boundary tests. The public table groups identical pairs across all studies, without study IDs or geography. The public replay cannot independently validate which studies were included.

```sh
python3 -B observatory/registry/audit.py
python3 -B observatory/registry/test_audit.py
```

[Query receipts](queries.json) retain the starting query, capture time, rows, SHA-256 of each actual request URL, and SHA-256 of each decompressed JSON response. Pagination follows the previous response's nextPageToken. The collector checks the API version and processing timestamp before and after retrieval, checks completeness and rejects repeated IDs. The offline source replay validates the page chain and hashes before rerunning the full selection and arithmetic. Fresh API responses may have new cursors, times or underlying records. Keep each retrieval separate.

```sh
scratch=$(mktemp -d)
python3 -B observatory/registry/collect.py "$scratch/capture"
python3 -B observatory/registry/audit.py --capture "$scratch/capture" --output "$scratch/projection"
diff -u observatory/registry/summary.json "$scratch/projection/summary.json"
```

For exact replay of the frozen capture, use `audit.py --capture PATH` without an output argument. The capture and its local review queue stay outside the repository. The public projection drops trial identifiers, labels of individual groups, descriptions, all personal information, and all links between geography and flags. It contains only arithmetic frequencies, counts, the distinct geographic labels and provenance. Review records against the current registry before drawing any conclusion. No automatic updates, reports to third parties or personal profiles are generated.
