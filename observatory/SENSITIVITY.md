# Retraction sensitivity across 220 affiliation codes

[Open the example](https://svyable.github.io/FraudLib/sensitivity.html?code=NG&axis=field) · [Source and collection protocol](global/README.md) · [Analysis](sensitivity.py) · [Tests](test_sensitivity.py)

## A reproducible reversal

The OpenAlex Medicine snapshot of 29 December 2026 includes 5,716,263 articles published in 2015–20, with 4,987 indexed retraction flags. We screened all 220 affiliation codes for strict sign reversals under two separate adjustments. Only the Nigerian affiliation cohort reversed under subfield matching. None reversed under year matching. This example was selected after inspection.

| Comparison for 21 flags among 28,022 articles | Gap per 10,000 | Minimum changes to reach or cross zero |
|---|---:|---:|
| Unadjusted versus 4,966 flags among 5,688,241 other articles | −1.236 | 4 |
| Reference weighted to the same subfields | +0.116 | 1 |
| Reference weighted to the same publication years | −1.493 | 5 |

The subfield benchmark implies about 20.68 flags. The observed 21 is within a single record of this benchmark. The change in sign is an example of sensitivity to composition. It gives no basis for assigning blame, ranking integrity or estimating losses.

## Estimand

Take the worldwide set minus every article carrying the selected affiliation code as the reference. This keeps multinational papers on one side of each comparison, conditional on consistent source grouping. Missing affiliations can remain in the reference. Country totals overlap and cannot be pooled. For each subfield or year i, let kᵢ of nᵢ selected articles and hᵢ of mᵢ reference articles carry flags. Capitals denote sums, including reference-only strata. Require M,N positive and mᵢ positive wherever nᵢ is positive.

* Raw difference in flag units D = K − NH/M.
* Matched difference R = K − Σ nᵢhᵢ/mᵢ.
* Composition contribution D − R. Multiply each quantity by 10,000/N to display a rate difference.

The same formula with one stratum gives the unadjusted threshold. The browser shows populated selected strata only. Its JSON export includes full reference totals, exact rational flag differences, the compressed source SHA-256 and one minimizing scenario. A local change can use any eligible selected article. A reference change must use its specified stratum. Status changes are hypothetical perturbations of the fixed data.

## Why the minimum is sharp

For positive R remove selected flags or add reference flags. For negative R reverse both operations. Each selected flip moves R toward the threshold by one unit. Each reference flip contributes nᵢ/mᵢ. Capacities equal available flags for removals and remaining articles for additions. Opposite-direction moves can be discarded from any crossing scenario. For any budget b the sum of the b largest eligible weights is attainable and dominates every other b-element sum by exchange. Thus the first prefix reaching |R| is optimal, even if it overshoots. If R is zero the minimum is zero. Changing selected statuses alone always suffices because the matched count lies in [0,N].

All selected cells in this release have nᵢ ≤ mᵢ, giving the independent check ceil(|R|). The tests also enumerate small populations where reference changes can be more effective. This calculation does not bound the work needed to locate a real indexing error. No link to a funding record or amount is inferred.

## Replication and limits

From the repository root with Python 3.11+ run

    python3 observatory/validate.py
    python3 -B observatory/sensitivity.py --write
    python3 -B observatory/sensitivity.py
    python3 -B observatory/test_sensitivity.py
    python3 -m http.server 8000 -d docs

Open [the local desk](http://localhost:8000/sensitivity.html). Review any source changes before regenerating. The default check requires byte-for-byte reconstruction. The analysis uses exact fractions. JavaScript rounds only for display.

These are marginal comparisons. The release cannot identify the joint year-by-subfield adjustment. No model of sampling uncertainty, indexing delay, reporting practices or detection intensity is assumed. An affiliation need not indicate where work occurred. Retractions include honest errors. For corrections include the release hash, code, axis, cell and authoritative source in a repository issue. Omit personal allegations.
