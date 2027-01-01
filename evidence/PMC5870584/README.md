# Figure 6c · MYCN-row panel comparison with the Figure 2a photo

**Current status: source attribution corrected; interpretation unresolved · 2026-12-31**

> Dated correction and scope note. The originating lead is an [external community report by @intrinsicvalyou](https://x.com/intrinsicvalyou/status/2138281867195404599), not an original observatory-owner scan. A prior source check located that public report. The independent comparison recorded below reproduces only three of the four claimed comparisons under its own selected windows; the fourth does not reproduce. This is a descriptive computation, not evidence of intent, originality, an authoritative finding, or validation of the study’s broader claims. Preserve the historic numerical receipt and distinguish the reporter from the reproducing analysis. Hold positive case promotion and any referral pending common source evidence, original records, qualified contextual review, and fair response opportunity.
>
> [Corrections and replies](https://svyable.github.io/FraudLib/corrections.html) · [Machine-readable release hold](../review-status-20261231.json). No author response is represented as admission or clearance. This note supersedes the earlier interpretation; the earlier record and numerical data are preserved below for audit.

Historical evidence label (as published before this note): **Reproduced computation (in part) · 2026-12-30**
[Article](https://doi.org/10.1038/s41419-017-0004-9) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/29238067/) · [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5870584/) · [Crossref](https://api.crossref.org/works/10.1038/s41419-017-0004-9)

Observed 2026-12-30. The article (Newman et al., Cell Death & Disease
2017;8(12):3208) reports a human neural crest stem cell model of
neuroblastoma. Figure 2a shows representative immunocytochemistry photos
of NCSC-MYCN cells without (MYCN−) and with (MYCN+) doxycycline induction.
Figure 6c shows immunofluorescence panels for four knockdown conditions
(siCtrl, siLig3, siLig1, siPARP1) in two rows: p75 (red) and MYCN (green).
An external scan reported that all four Figure 6c panels line up
cell-for-cell with pieces of the Figure 2a photo once rotated, with no
disclosure of reuse in the paper. This record independently recomputes
the comparison from the publisher's version of record. It addresses the
provenance of those panels only. It cannot establish how the figure was
assembled, whether the underlying experiments were performed, or
misconduct. No inference about intent is made.

## Intake

Discrepancy report received 2026-12-30 from the observatory owner's scan
of University of Michigan studies. The scan's stated method: pairwise
alignment of panels, rotating or resizing where needed, on a match scale
where 1.0 is a perfect match and two genuinely different photos from
these papers score close to 0. The scan reports checking the journal's
final published version, corrections, PubPeer and X. Each checkable
element was re-verified against primary sources below; elements that
could not be re-verified are labeled as reported.

## Reproduced comparison

Panel windows were located from the white gutters of the publisher PDF's
embedded page images by projection profiles and are recorded in
[receipt.json](receipt.json); the signal channel of each fluorescence
photo (green channel for MYCN photos, red channel for p75 photos) was
used throughout. Two independent pipelines were run: a discovery stage
(OpenCV SIFT feature matching plus an exhaustive template search over
rotations {0°, 90°, 180°, 270°} × scales 0.20–0.80), and the frozen
verification stage in [check.py](check.py) (NumPy/Pillow only), whose
output is [comparisons.json](comparisons.json).

### The MYCN row of Figure 6c against the Figure 2a MYCN+ photo

Discovery stage — SIFT matches and exhaustive template search agree on
the transform for three of the four panels:

| Panel (Fig. 6c, MYCN row) | SIFT good / inliers | SIFT scale, angle | Exhaustive best NCC | Global SSIM | Transform (CW rotation, scale, location) |
|---|---:|---:|---:|---:|---|
| siCtrl | 42 / 33 | 0.356, 0.2° | 0.890 | 0.890 | 0°, 0.350, (183, 5) |
| siLig3 | 66 / 64 | 0.391, −179.9° | 0.896 | 0.897 | 180°, 0.400, (31, 15) |
| siLig1 | 73 / 62 | 0.393, 90.0° | 0.872 | 0.873 | 90°, 0.400, (82, 124) |
| siPARP1 | 32 / 22 (degenerate, see Reading) | — | 0.336 | 0.332 | none found |

Verification stage ([check.py](check.py); scale and location refined
locally around the discovery transforms; SSIM is the 7×7 windowed form):

| Pair | Pearson r | SSIM | Equal pixels | High-pass r | Gradient r | Source-region std |
|---|---:|---:|---:|---:|---:|---:|
| 6c MYCN siCtrl vs 2a MYCN+ (0°, ×0.350, at (183, 5)) | 0.888839 | 0.762193 | 3.33% | 0.743169 | 0.513562 | 53.6 |
| 6c MYCN siLig3 vs 2a MYCN+ (180°, ×0.390, at (32, 16)) | 0.899958 | 0.734393 | 4.19% | 0.725172 | 0.637790 | 48.6 |
| 6c MYCN siLig1 vs 2a MYCN+ (90°, ×0.395, at (83, 125)) | 0.873266 | 0.733465 | 3.41% | 0.647260 | 0.493413 | 52.6 |
| 6c MYCN siPARP1 vs 2a MYCN+ (family best) | 0.258929 | 0.150080 | 1.91% | 0.108723 | 0.134735 | 50.0 |

### The p75 row of Figure 6c against the Figure 2c MYCN+ photo

The p75-row panels are dim red images. Their natural candidate source is
the bright red p75 photo in Figure 2c (MYCN+). Family-best alignments
(rotations × scales 0.27–0.60, verification pipeline):

| Pair | Pearson r | SSIM | High-pass r | Gradient r | Source-region std | Template std |
|---|---:|---:|---:|---:|---:|---:|
| 6c p75 siCtrl vs 2c MYCN+ (family best) | 0.357187 | 0.103131 | 0.085861 | 0.047495 | 70.3 | 70.0 |
| 6c p75 siLig3 vs 2c MYCN+ (family best) | 0.655328 | 0.362108 | 0.708945 | 0.751346 | 18.6 | 36.2 |
| 6c p75 siLig1 vs 2c MYCN+ (family best) | 0.666087 | 0.382165 | 0.767127 | 0.904699 | 19.9 | 35.5 |
| 6c p75 siPARP1 vs 2c MYCN+ (family best) | 0.772603 | 0.423567 | 0.798397 | 0.731980 | 17.8 | 33.6 |

### Controls

| Control | Best Pearson r |
|---|---:|
| 6c MYCN siCtrl vs Fig. 2a MYCN− photo (family best) | 0.240004 |
| 6c MYCN siCtrl vs Fig. 2c MYCN− photo (family best) | 0.266139 |
| 6c MYCN siCtrl vs Fig. 2c MYCN+ photo (family best) | 0.275659 |
| 6c MYCN siCtrl vs Figure 2 of PMC11803397, a different paper (family best) | 0.026893 |
| Confirmed panels vs whole Figure 3 and Figure 7 pages, same paper (discovery search) | ≤ 0.405 |
| Confirmed panels vs Figure 2 of PMC11803397 (discovery search) | ≤ 0.285 |

## Reading

The reported reuse is reproduced for three panels, and not reproduced
for the rest, with four qualifications.

1. Three of the four MYCN-row panels of Figure 6c — siCtrl, siLig3 and
   siLig1 — are rotated and rescaled pieces of the single Figure 2a
   MYCN+ photo. Each uses a different transform (0°, 180° and 90°
   clockwise; panel-to-source scales 0.350, 0.390, 0.395) and a
   different, mostly non-overlapping region of that photo. Two
   independent pipelines agree on every transform, and the matches
   separate jointly on Pearson r (0.87–0.90), SSIM (0.73–0.76) and
   high-pass r (0.65–0.74) from every control (r ≤ 0.45). The panels are
   not pixel-identical copies (equal-pixel fractions 3.3–4.2%): they
   are resampled renderings of shared source content.
2. The fourth MYCN-row panel, siPARP1, does not reproduce. No alignment
   in the searched family (rotations, scales 0.15–1.05, mirror flips,
   half- and quarter-panel sub-searches, and whole-page searches of
   Figures 2, 5 and 8) rises above the control range. Its one SIFT fit
   (22 inliers) is degenerate: the inliers occupy a thin strip of the
   panel (x 30–96 of 305, y 46–265) mapped onto a thin strip of the
   source, which is a local texture cluster, not a panel transform. The
   scan's "all four panels" is therefore not supported as stated for
   this row; it holds for three of the four.
3. No p75-row panel reproduces against any Figure 2 photo. Three of the
   four family-best rows in the p75 table carry high fine-structure
   coefficients, but their best alignments sit on near-empty source
   regions (region std 17.8–19.9 against template std 33.6–36.2, at the
   source's edge): correlation coefficients computed against
   near-constant background are not evidence of a match, and visual
   inspection of those alignments shows a blank source region. The
   fourth (siCtrl) aligns to a signal-rich region and reads r = 0.357.
   Contrast-enhanced (CLAHE) searches of the p75 row reach at most
   0.56. Because these panels are dim, sensitivity is limited; the
   correct statement is "not reproduced", not "shown to be different
   photographs".
4. The scan's calibration is consistent with the controls here in one
   direction: a genuinely different paper's figure scores r = 0.027.
   Same-texture fluorescence photos from the same paper, however,
   reach r = 0.24–0.45 under a free transform search, so a moderate
   raw correlation alone would not have been discriminating; the
   confirmed matches are identified by the joint statistics above.

JPEG compression, intensity changes, resampling and figure preparation
affect pixel comparisons. Both renderings derive from the same work.
Distinguishing an assembly error, panel mislabeling, a shared control
field carried across experiments, or another explanation requires the
uncropped original photographs and the figure assembly history. None
was available. No contact with the authors, institution or journal was
made.

## Bibliographic checks (2026-12-30)

| Claim | Source checked | Result |
|---|---|---|
| DOI / PMID / PMCID | Crossref, Europe PMC, PMC | Verified: 10.1038/s41419-017-0004-9; PMID 29238067; PMC5870584. Cell Death & Disease 2017;8(12):3208, published 2017-12-13. Authors: Erika A. Newman, Sahiti Chukkapalli, Daniela Bashllari, Tina T. Thomas, Raelene A. Van Noord, Elizabeth R. Lawlor, Mark J. Hoenerhoff, Anthony W. Opipari, Valerie P. Opipari. |
| Open access | Crossref license record; PMC | CC BY 4.0; open access in PMC. |
| Correction, erratum or retraction | Crossref (`update-to` absent), Europe PMC (no correction or comment-correction lists), PMC | None located in the checked records. Coverage may change; a later notice should be recorded separately. |
| PubPeer thread | PubPeer returns HTTP 403 to this environment; web search for the DOI surfaced no thread | Not independently verified. As reported by the intake scan: none. |
| Disclosure of shared image provenance | Full text and figure captions (PMC XML), searched for reuse/representative statements | No statement that Figure 6c images derive from, or repeat, the Figure 2a experiment was found. Figure 2a's images are described as representative immunocytochemistry at 24 h post MYCN induction; Figure 6c is described as immunofluorescence and Western blot analysis of MYCN and p75 in the knockdown cells. As reported by the intake scan: the paper never discloses reusing it — consistent with the text searched here. |
| Citations | Europe PMC (citedByCount, 2026-12-30) | 24. Context only; totals are source-dependent. |
| Funding / support | Article Acknowledgments (PMC full text); Crossref funding record (empty) | The article lists foundation and institutional support only: Robert Wood Johnson Foundation (Amos Medical Faculty Development Program), Alfred Taubman Medical Research Institute, Edith Briskin Emerging Scholar Program, and the Department of Surgery, University of Michigan. No grant numbers and no amounts are stated, so nothing is quantified here. Support is context only — not a loss figure and not evidence about the figures. |

## Denominator

One flagged article. The intake scan reports screening more than 4,500
University of Michigan studies (as reported; not this observatory's
coverage). No prevalence or false-positive rate is estimated from a
single flagged case.

## Offline verification

Use Python 3.11+, Pillow and NumPy. Save the receipt images under INPUT
with the receipt's file names (the two publisher images are the embedded
images of pages 5 and 10 of the publisher PDF; extract with
`pdfimages -f 5 -l 5 -all` and `pdfimages -f 10 -l 10 -all`, or extract
pages 4–12 and take the page-5 and page-10 images in order; the
cross-paper control image is the PMC file at the receipt's URL). Run
from this directory.

```sh
python check.py receipt.json INPUT | diff comparisons.json -
```

All checks in this record are descriptive Python computations. They are
outside the Lean proof core.
