# Histology panel comparisons · Figures 1, 3, 4 and Supplementary Figure 3

**Current status: source attribution corrected; pipeline disagreement unresolved · 2026-12-31**

> Dated correction and scope note. The originating lead is an [external community report by @intrinsicvalyou](https://x.com/intrinsicvalyou/status/2138281867195404599), not an original observatory-owner scan. A prior source check located that public report. The historical record below contains both reproduced and nonreproduced comparisons. A separate descriptive analysis reached a different result for the reported rotation comparison using a different rendering/alignment procedure. Without a common pinned source crop, transform, exact statistic and independent fine-detail controls, neither pipeline resolves that comparison; do not label it conclusively cleared or confirmed. Preserve the historical receipts; do not promote a positive finding or referral while interpretation, scope and fair response remain unresolved.
>
> [Corrections and replies](https://svyable.github.io/FraudLib/corrections.html) · [Machine-readable release hold](../review-status-20261231.json). No author response is represented as admission or clearance. This note supersedes the earlier interpretation; the earlier record and numerical data are preserved below for audit.

Historical evidence label (as published before this note): **Reproduced computation · source context incomplete · 2026-12-30**
[Article](https://doi.org/10.1038/s41467-021-24506-w) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/34282152/) · [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC8289871/) · [Crossref](https://api.crossref.org/works/10.1038/s41467-021-24506-w)

Observed 2026-12-30. The article reports mouse experiments in two
pancreatitis models (caerulein, and palmitoleic acid/ethanol) across three
mouse strains (wild type / Ins2^Akita, IR^lox/lox, PACIRKO), with
representative H&E and CD45 histology panels in Figures 1, 3 and 4 and
Supplementary Figures 1 and 3. An external scan reported three duplicated
photo pairs in this article, presented as different conditions. This record
independently recomputes the panel comparisons from the published
renderings. Two of the three reported pairs are reproduced; the third is
not reproduced (see below). Four further shared-source pairs found by the
same screen are also recorded. This record addresses the provenance of the
named panels only. It cannot establish how the figures were assembled,
whether the underlying experiments were performed, clinical efficacy, or
misconduct. No inference about intent is made.

## Intake

Discrepancy report received 2026-12-30 from the observatory owner's scan.
For this article the scan reported, with a single similarity score per pair
(1.0 = perfect match; its control for two genuinely different panels was
0.11): (a) a pair turned 90°, labeled as two different strains, score 0.97;
(b) a pair labeled as two different drugs, score 0.99; (c) a pair zoomed
1.26×, labeled as two different strains, score 0.98. The scan did not name
the figure panels. The scan reported checking the journal's final published
version, corrections, PubPeer and X. Each checkable element was re-verified
against primary sources below; elements that could not be re-verified are
labeled as reported.

## Panel universe and method

All photo panels in the article and its Supplementary Information were
extracted: 33 panels (Figure 1: 8, Figure 3: 8, Figure 4: 8,
Supplementary Figure 1: 5, Supplementary Figure 3: 4). Figures 2, 5–10 and
Supplementary Figures 2, 4–10 contain no photo panels (blots, traces and
charts only). Panel bounding boxes and printed labels are pinned in
[receipt.json](receipt.json). Pairs were screened by (i) template matching
over all rotations, flips and scales 0.60–1.70 (528 pairs; median best
NCC 0.379, 90th percentile 0.607, maximum 0.845 — raw template correlation
does **not** discriminate for H&E histology, whose healthy panels are
highly self-similar), and (ii) SIFT feature matching (rotation- and
scale-invariant), whose consistent-transform candidates were verified by
an aligned-overlap metric battery: Pearson r, SSIM, high-pass r
(image minus Gaussian blur, σ = 2), gradient-magnitude r and equal-pixel
fraction on the shared window, after a Pearson-maximizing grid refinement
of the warp. Confirmed pairs below were also inspected as aligned
difference composites; confirmed pairs show near-black difference images
over the shared window, controls do not. The fixed comparisons in
[comparisons.json](comparisons.json) are recomputed from the pinned warps
by [check.py](check.py) (NumPy/Pillow only).

## Verdicts on the three reported pairs

| Reported pair | Verdict | This record's measurement |
|---|---|---|
| (b) two different drugs, 0.99 | **Reproduced** | Figure 3 panel i (IR^lox/lox, **caerulein**, CD45) and Figure 4 panel i (IR^lox/lox, **POA**, CD45) are the same image: 1,469 SIFT inliers, warp scale 1.0002, angle 0.0°; window Pearson r = 0.906814, SSIM = 0.916426, high-pass r = 0.803602, gradient r = 0.707254 |
| (c) zoomed 1.26×, two strains, 0.98 | **Reproduced** | Figure 1 panel k (Ins2^Akita, PBS, CD45) and Figure 4 panel l (PACIRKO, PBS, CD45) share one source image at relative scale 1.2615 (the reported 1.26×): 410 SIFT inliers; window r = 0.958108, SSIM = 0.875021, high-pass r = 0.870679, gradient r = 0.878530 |
| (a) turned 90°, two strains, 0.97 | **Not reproduced** | The only two ≈90° candidates the screens produced — Figure 3 panel h vs Figure 3 panel l (warp angle −88.35°) and Figure 3 panel l vs Figure 4 panel h (+90.18°) — fail pixel verification: r = 0.472111 / high-pass r = 0.088115 and r = 0.618462 / high-pass r = 0.127770, against confirmed-pair high-pass values of 0.80–0.94 and a control ceiling of 0.30. No other pair among the 33 panels confirms under a ≈90° rotation |

The scan's absolute scores (0.99, 0.98) are higher than this record's
whole-window Pearson values (0.907, 0.958); the scan's metric, window
choice and alignment procedure are not published, so the difference is a
difference of measurement basis, not of conclusion, for pairs (b) and (c):
the transforms it reported (identity for the drug pair, 1.26× zoom for
the strain pair) are exactly the transforms recovered here.

## Further pairs found by the same screen

Labels differ:

| Pair | Measurement |
|---|---|
| Supplementary Figure 3 panel a (C57 BL/6, **+tamoxifen**) vs panel c (C57 BL/6, **−tamoxifen**) | Same source image: warp scale 1.0000 (a pure 3 px crop offset), SIFT inlier residual median 0.01 px; window r = 0.908516, high-pass r = 0.833134, gradient r = 0.898045. Not bit-identical: intensities differ (SSIM = 0.310304, equal pixels 14.71%, post-alignment intensity residual SD ≈ 28 gray levels), so the two panels are the same image under different intensity rendering |
| Figure 3 panel i (IR^lox/lox Caer CD45) vs Figure 3 panel m (PACIRKO Caer CD45) | Panel m is a different crop of the panel-i source image: shared window (10,634 px) r = 0.976428, SSIM = 0.961083, high-pass r = 0.941827 |
| Figure 3 panel m (PACIRKO Caer CD45) vs Figure 4 panel i (IR^lox/lox POA CD45) | Same source as above, second shared window (14,175 px): r = 0.975219, SSIM = 0.946027, high-pass r = 0.932832 |

Labels agree (the same control image used in both model figures; no
disclosure of shared controls appears in the figure legends):

| Pair | Measurement |
|---|---|
| Figure 3 panel h vs Figure 4 panel h (both IR^lox/lox PBS CD45) | Same field at relative scale 1.4426 (different crop/zoom): window r = 0.877910, SSIM = 0.750510, high-pass r = 0.554709 |
| Figure 3 panel j vs Figure 4 panel j (both PACIRKO PBS H&E) | r = 0.714780, high-pass r = 0.540448, gradient r = 0.660427 |
| Figure 3 panel f vs Figure 4 panel f (both IR^lox/lox PBS H&E) | r = 0.781430, high-pass r = 0.424773, gradient r = 0.573159 |

Controls (panels that are certainly different photographs, searched with
the identical procedure): Figure 1e vs Figure 3k r = 0.556810 /
high-pass r = 0.269038; Figure 1h vs Figure 4m r = 0.241020 /
high-pass r = 0.296227; Figure 3g vs Figure 4k r = 0.214109 /
high-pass r = 0.022315. Cross-paper control (Figure 1e vs a Bao et al.,
Cancer Discovery 2025, Figure 2 panel, fixed identity alignment at
300×300): r = −0.119158, high-pass r = −0.018271. Raw Pearson r alone is
elevated for same-stain histology (first control: 0.557); the
discriminating statistics are the fine-structure correlations
(high-pass / gradient), which read 0.80–0.94 for the confirmed
different-label pairs and ≤ 0.30 for every control.

Two further analysis-pipeline observations are **not** carried into the
verified comparison set: Figure 1k vs Figure 3h shares fine structure on
a partial window (high-pass r = 0.651, r = 0.666, SSIM = 0.274), consistent
with the two confirmed fields (Figure 1k/4l and Figure 3h/4h) partially
overlapping, but not itself confirmed; and Figure 3j vs Figure 4l shows
fine-structure correlation across different stains (high-pass r = 0.532,
r = 0.464), which this record does not interpret. The Supplementary
Figure 1 dose-series panels (a–e) do not match each other or any other
panel under any tested transform. An ECC (enhanced correlation
coefficient) alignment pass was discarded after it repeatedly diverged on
this repetitive texture; all reported warps are SIFT estimates with grid
refinement, verified by the battery above and by visual difference
composites.

## Reading

The reported similarity for pairs (b) and (c) is reproduced, with the
qualifications above; the reported 90°-rotated pair (a) is not reproduced
anywhere in the published panel set. Beyond the reported pairs, one
source image serves as the CD45 panel for caerulein-treated IR^lox/lox
(Figure 3i), for POA-treated IR^lox/lox (Figure 4i), and, in a different
crop, for caerulein-treated PACIRKO (Figure 3m); the PBS CD45 field of
Figures 3h/4h and the PBS H&E control panels of Figures 3/4 are likewise
shared between the two model figures (labels agreeing in those cases);
and Supplementary Figure 3 panels a and c are one image under different
intensity rendering, labeled +tamoxifen and −tamoxifen. Assembly error,
panel mislabeling, a shared control group and other explanations remain
open; distinguishing them requires the uncropped originals and the figure
assembly history, which were not available. No contact with the authors,
institution or journal was made.

## Bibliographic checks (2026-12-30)

| Claim | Source checked | Result |
|---|---|---|
| DOI / PMID / PMCID | Crossref, PubMed, PMC, Europe PMC | Verified: 10.1038/s41467-021-24506-w; PMID 34282152; PMC8289871. Bruce JIE, Sánchez-Alvarez R, Sans MD, Sugden SA, Qi N, James AD, Williams JA. "Insulin protects acinar cells during pancreatitis by preserving glycolytic ATP supply to calcium pumps." Nature Communications 12, 4386 (2021), published 19 July 2021. Affiliations: University of Manchester (Bruce, Sánchez-Alvarez, Sugden, James) and University of Michigan (Sans, Qi, Williams). Open access, CC BY 4.0 |
| Correction or retraction | Crossref (`update-to` absent), Europe PMC (no CommentsCorrections), publisher article page (no correction notice) | None located in the checked records as of 2026-12-30. Coverage may change; a later notice should be recorded separately |
| PubPeer thread | PubPeer search page is not machine-readable from this environment | Not independently verified. As reported by the intake scan: none |
| Citations | Crossref 63; Europe PMC 47 (both 2026-12-30) | Recorded with sources; totals are source-dependent |
| Funding | Crossref funding record; Europe PMC grants list | Crossref asserts NIH NIDDK award DK-059578. Europe PMC lists R01 DK059578, P30 DK020572, P30 DK089503, P60 DK020572, U2C DK110768 (NIDDK), Wellcome Trust and MRC MR/P00251X/1. Grant identifiers are funding-exposure context only — not a loss figure and not evidence about the figures. No amounts are recorded |

## Denominator

One flagged article. The screened universe is the article's own 33 photo
panels (528 pairs), enumerated above; this record makes no prevalence
estimate and no false-positive rate is available from a single case. The
intake scan's corpus context (open-access papers from one laboratory and
a wider university set) is as reported by the scan, not this
observatory's coverage.

## Offline verification

Use Python 3.11+, NumPy and Pillow. Save the receipt images under INPUT
with the receipt's file names: `Fig1.png`, `Fig3.png`, `Fig4.png` from the
publisher URLs in the receipt; `image1.TIF` and `image3.tif` extracted
from the Supplementary Information DOCX (MOESM1, URL in the receipt);
`bao-fig2.jpg` from the PMC URL in the receipt (cross-paper control).
Run from this directory.

```sh
OPENBLAS_NUM_THREADS=1 python check.py receipt.json INPUT | diff comparisons.json -
```

All checks in this record are descriptive Python computations. They are
outside the Lean proof core.
