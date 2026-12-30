# Image search calibration (synthetic methods controls)

This standalone, held methods candidate is a companion to the exact
[FraudLib #65 merge 2de16e75](https://github.com/Svyable/FraudLib/tree/2de16e75a528d55bdc82ce30dd8cea961a626a42/evidence/blood).
It does not fetch, identify, reclassify or make allegations about any publication,
individual or institution. All images are independently generated numerical
arrays, and all metrics below are illustrative controlled stress tests—not
empirical false-positive rates, publication p-values, a calibrated detector
or evidence of misconduct.

## Reproduce

Run `node evidence/image-calibration/synthetic.mjs` with a modern JavaScript
runtime. No dependencies, downloads, browser or real figure assets.
`synthetic-receipt.json` is the recorded output from the exact script executed
in the V8 runtime. Floating values may vary slightly across implementations.
The finite rank-threshold checks are exact integer operations; image scores
are deterministic floating-point illustrations. The script uses an explicit
LCG seed 82, Gaussian template, independent uniform perturbations, 81 offsets,
unrounded Pearson correlation, explicit invalid-score handling, and fixed
tie-breaking. It does not claim numerical equivalence to OpenCV.

## What the actual source does

- [focus.py](https://github.com/Svyable/FraudLib/blob/2de16e75a528d55bdc82ce30dd8cea961a626a42/evidence/blood/focus.py)
  compares all 15 pairs of six strips at 81 x/y offsets. The selection is
  the maximum *raw* correlation; residual and high-pass values are evaluated
  at that selected location. Its Python tuple maximum uses five-decimal
  rounding and later fields for tie-breaking; this synthetic score version
  intentionally uses unrounded scores and first offset on ties.
- The multi-scale patch challenge fits a center and scores a held-out ring.
  However, the ring enters the final ranking across many transforms. It
  reduces some local fitting artifacts but is not an independent final
  confirmation because it is reused in selection.
- [review.py](https://github.com/Svyable/FraudLib/blob/2de16e75a528d55bdc82ce30dd8cea961a626a42/evidence/blood/review.py)
  concatenates original and flipped SIFT descriptors, then queries
  `d[:len(d)//2]`. If original and flipped descriptor counts differ, this
  half-slice need not equal the original boundary. For seven original and
  three flipped descriptors it queries only five originals, omitting two.
  Conversely, three originals and seven flipped descriptors sends two flipped
  queries that the subsequent `if f: continue` discards. Record the exact
  original-pass descriptor count, explicitly preserve query indices and
  test unequal cardinalities. This is a possible search-coverage omission,
  not evidence that any reported match is false or that omissions occurred
  in the published case.
- Pearson correlations of constant or degenerate crops may be undefined.
  Count, record and skip/make indeterminate; never interpret a missing
  score as a compatible or incompatible image.

## Controlled results

| Synthetic control | Result |
|---|---:|
| Six independent 19×382 strips sharing only row/column template, largest raw r | 0.965124 |
| Gaussian high-pass correlation at that selected position | 0.765554 |
| Double-centered residual correlation there | 0.029685 |
| 20 independently generated matched template groups, weak-rank demonstration | 3/21 |
| True-copy control, translated (+2, −3), gain 0.9, additive offset and noise, recovered offset | (+2, −3) |
| True-copy raw / double-centered / high-pass correlations | 0.990507 / 0.990489 / 0.990462 |

The shared structural template alone creates large raw and high-pass scores
even when the residual textures are independent. Double-centering removes
this particular separable template but cannot be relied upon for arbitrary
nonseparable repeated axes, labels, grid intersections, masks or layouts.
The true-copy test is a sensitivity control, not a detector precision estimate.

The following 150 independently generated *synthetic noise-only* groups
each contain six strips of dimensions 11×48, with four-pixel margins.
The candidate budgets isolate max selection rather than any actual assay.

| Search statistic | Count exceeding r=0.10 | Empirical 95th percentile |
|---|---:|---:|
| One predeclared pair at one predeclared offset | 1/150 | 0.075314 |
| Maximum over 81 offsets for one pair | 89/150 | 0.146381 |
| Maximum over all 15 pairs × 81 offsets | 150/150 | 0.167107 |

The .10 cutoff is arbitrary; this demonstration is not an estimate of a real
image-screening false-positive rate or a threshold recommendation.
The simulated maximum's distribution changes when the search budget changes.

## Finite selection-adjusted calibration certificate

Let scores S_0,…,S_m be exchangeable under a precisely specified null,
where each score is the output of the **same** complete, frozen search
mechanism on a matched paper/figure cluster. The statistic includes candidate
discovery, all permitted crops/transforms, alignment, masks, view choices,
all tested pairs, score selection and any human-selection rule used.

Define R_i = #{j: S_j ≥ S_i}. For each integer k between 0 and m+1,
at most k indices have R_i ≤ k: in decreasing order, any score tied at
the boundary includes all of the tied positions in its weak rank.
Exchangeability therefore implies

    Pr(R_0/(m+1) ≤ k/(m+1)) ≤ k/(m+1).

Thus p = (1 + #{j=1…m: S_j ≥ S_0})/(m+1) is a finite conservative
rank calibration, including ties, with no independent-pixel assumption.
The exact integer control enumerates 325 score multisets of lengths 2…7
over {0,1,2,3} and 2,169 rank thresholds; all satisfy the deterministic
rank inequality. This is a written elementary proof, not a Lean theorem.

This mathematical guarantee does not establish exchangeability in the
scientific literature. Repeated templates, authors, labs, datasets,
modalities, resolutions, document versions, search workloads, and
case-selection rules are potential confounders. The selected maximum among
many papers cannot be treated as a preregistered target; calibrate the full
family maximum under a matched protocol or apply a preregistered valid
family-level multiplicity procedure. If the selection mechanism cannot be
replicated, report a descriptive exploratory lead with no p-value.

## Suggested scale-up benchmark protocol

1. Freeze score definitions, search limits, order and tie-handling,
   exclusions, preprocessing, and actual candidate counts. Preserve original
   source bytes and source manifest, versioned score and transform receipts.
2. Partition evaluation by *paper* or larger shared dataset/template cluster
   before any fitting/tuning. Hold groups out so crops from the same source
   do not cross calibration/test partitions. Match negatives by modality
   (blot, microscopy, plot, etc.), dimensions, resolution/compression,
   prevalence of ordinary layout/axes, transforms, masks and search budget.
   Cases with ambiguous labels or unavailable originals are indeterminate.
3. Construct positive controls using authorized synthetic known duplicates
   with different translation, scale, orientation, gain/offset, compression,
   crop and perturbation levels; include hard-negative shared layouts and
   deliberately different samples. Report detection/omission and false
   match rates separately with denominators, confidence uncertainty and
   stratification. Do not equate detector scores with likelihood of fraud.
4. Use the frozen entire cluster maximum on each held-out negative and
   target. Report matched-stratum sample count, minimum attainable rank
   (1/(m+1)), invalid/missing control rate, assumptions and sensitivity to
   matching choices. If exchangeability is implausible, suppress inference.
5. Separate discovery screens, independently reproduced measurements,
   explained/expected common source, unresolved discrepancies, corrections,
   and actual official findings. Independent software replay of pixels from
   one published file is useful reproducibility, not independent underlying
   experimental acquisition. Preserve exonerating evidence. Never label
   fraud solely from a high similarity or small conditional rank.

No existing screening scripts, evidence records, workflows or public pages
are changed by this candidate.
