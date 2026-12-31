# Screening pilot · within- and cross-paper image duplication

**Design only · Proposed · 2026-12-30. Not run. No records exist from it.**

Purpose: turn the single-case method in this directory into a bounded,
calibrated screen for duplicated blot/image panels, with a measured
false-positive rate before any scale-up. The unit of analysis is a
prespecified panel pair comparison, not a paper and not a person. A screen
hit is a request for human review, never a finding.

## Corpus and denominator

Pilot corpus: the 197 open-access papers from the laboratory named in the
intake report (as reported; the list itself must be frozen with DOIs and
PMCID/PMID identifiers before the pilot starts). The wider 4,500-study
university corpus is out of scope until the pilot's precision is known.
Every stage reports its denominator: papers ingested, papers with
extractable figures, panels segmented, pairs compared, pairs above each
threshold, pairs reviewed, pairs dispositioned.

## Pipeline

1. **Ingest.** PMC OA package or publisher PDF per paper, pinned by
   SHA-256 in a receipt (same convention as this directory). Record the
   rendering used; never mix renderings inside one comparison.
2. **Figure extraction.** Embedded images from the PDF where available
   (no resampling); PMC figure JPEGs otherwise. Keep the page/figure map.
3. **Panel segmentation.** Detect boxed sub-panels (border-line detection
   plus a layout pass). A human verifies the segmentation of every figure
   that produces a candidate pair; segmentation errors are the expected
   dominant failure mode and are logged as their own category.
4. **Pairwise comparison.** Within-paper pairs first (same figure, then
   across figures), then cross-paper pairs within the corpus. For each
   pair of equal-typed panels compute, on fixed interior windows:
   grayscale Pearson r; SSIM; equal-pixel fraction; translation-searched
   r (≤6 px, reported separately, never as the headline); and the
   fine-structure trio (high-pass r, gradient r, signal-mask r) that
   separated the index case from its same-figure baseline.
5. **Thresholds (starting values, to be calibrated, not conclusions).**
   Candidate for review: raw r ≥ 0.90 **and** high-pass r ≥ 0.20 on the
   publisher rendering. Single-band panels (one dominant band: loading
   controls, single-protein rows) are excluded from automated candidacy —
   the index case shows genuinely different single-band blots reach
   r = 0.94 raw / 0.93 high-pass — and are compared only inside a
   same-membrane context check (step 6).

## False-positive management

Every candidate pair receives exactly one disposition from a human
reviewer before any record is created:

| Disposition | Meaning |
|---|---|
| Same source image, labels assert different samples | The index-case pattern. Record as a reproduced discrepancy, with method and alternatives. |
| Legitimate shared control | Same loading-control or marker lane reused by design (e.g. one GAPDH for a stripped/reprobed membrane, disclosed in the legend). |
| Replicated membrane / same sample | Panels that plausibly derive from one experiment the text presents as one experiment. |
| Schematic or stock reuse | Diagrams, apparatus photos, publisher templates. |
| Segmentation or rendering artifact | The pair is an artifact of extraction (split panel, mirrored thumbnail, supplementary reuse of the main figure). |
| Coarse similarity only | High raw r but baseline-level fine structure (the Figure 2A ubiquitin pattern: raw 0.78, high-pass −0.01). Not a discrepancy. |
| Unresolved | Sources insufficient; record the missing source, score nothing. |

Reviewers see the pair, the figure legend, and the disposition table
without the similarity score first (score shown after a provisional
disposition) to keep the threshold from anchoring the judgment.

## Base rates and calibration (the 50/100 rule)

Published duplication screens in the biomedical literature report
inappropriate-duplication rates on the order of 0.5–4% of papers
(journal- and field-dependent), with roughly half of flagged cases
resolving to legitimate reuse or honest assembly error on author contact.
These are planning priors, not estimates for this corpus.

- **Pilot on 50 papers** (random sample of the frozen 197, seed recorded).
  Two reviewers disposition every candidate pair; disagreements are
  adjudicated and logged. Report precision at the starting thresholds
  with an exact binomial interval, the per-stage denominators, and the
  reviewer time per paper.
- **Scale to 100** only if pilot precision for the
  "labels assert different samples" disposition is at least 50% and the
  segmentation failure rate is below 10% of figures; otherwise adjust
  thresholds or segmentation and re-pilot on a fresh 50. Retire or
  re-scope the screen if two consecutive pilots miss the precision bar
  (the repository's retire-weak-claims rule).
- **No record before review.** Automated output lives in a scratch area;
  an `evidence/` record is created only for human-dispositioned
  "different samples" pairs, one PR per case, following this directory's
  format. No list of unreviewed hits is published, and no paper is
  described as fraudulent at any stage. Misconduct remains a label only
  an appropriate authority can apply.

## Cost and failure honesty

Expected bottlenecks: PDF figure extraction on publisher layouts,
segmentation of composite figures, and reviewer time (planning estimate
15–40 minutes per paper with candidates, 2 minutes without). The pilot
measures all three. If extraction coverage falls below 80% of the 50,
the pilot reports a coverage failure instead of a prevalence number.
