# Figures 6B / 9B · collagen I panel comparison

**Current status: reported overlap not reproduced by this method; comparison unresolved · 2026-12-31**

> Dated correction and scope note. The originating lead is an [external community report by @intrinsicvalyou](https://x.com/intrinsicvalyou/status/2138281867195404599), not an original observatory-owner scan. A prior source check located that public report. The frozen exhaustive search recorded below did not reproduce the reported overlap under its stated crops and statistic. Another descriptive alignment analysis has not been reconciled with this method. The appropriate scope is **nonreproduction under the recorded method**, not a confirmed discrepancy, a comprehensive clearance, or a finding about conduct. Keep the original negative controls and comparison receipt. Hold positive case promotion and referrals pending common exact source, crop, transform, independent controls and contextual review.
>
> [Corrections and replies](https://svyable.github.io/FraudLib/corrections.html) · [Machine-readable release hold](../review-status-20261231.json). No author response is represented as admission or clearance. This note supersedes the earlier interpretation; the earlier record and numerical data are preserved below for audit.

Historical evidence label (as published before this note): **Proposed · reported partial overlap not reproduced · 2026-12-30**
[Article](https://doi.org/10.1016/j.redox.2022.102474) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/36183542/) · [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC9530618/) · [Crossref](https://api.crossref.org/works/10.1016/j.redox.2022.102474)

Observed 2026-12-30. The article reports a mouse model of diastolic
dysfunction (wild-type versus mitochondria-targeted NOX4 transgenic,
*Nox4*TG618) alongside left-ventricular samples from patients with
diastolic dysfunction (DD) and healthy controls. Figure 6B shows collagen I
immunofluorescence in mouse LV sections; Figure 9B shows the same stain in
human LV sections. An external scan reported that about half of each of two
photos — presented as the healthy (wild-type) mouse panel of Fig. 6B and the
healthy (Control) human panel of Fig. 9B — overlaps, with a match of 0.94 in
the overlapping region, and graded the report itself as weak: a partial
overlap "could be a mix-up," although the paper presents the panels as two
different species. This record independently recomputes the panel
comparisons from the published rendering. The reported comparison does not
reproduce under an exhaustive alignment search (below). This record
addresses the provenance of those panels only. It cannot establish how the
figure was assembled, whether the underlying experiments were performed,
clinical efficacy, or misconduct. No inference about intent is made, and
the scan's own alternative explanation — an assembly mix-up — is recorded
as a live possibility for the allegation as reported.

## Intake

Discrepancy report received 2026-12-30 from the observatory owner's scan.
The scan reported: pairwise alignment of the two panels (1.0 = perfect
match; genuinely different photos score close to 0); about half of each
photo overlapping with a match of 0.94 in the overlap region; the
non-overlapping parts looking nothing alike; and checks of the journal's
final published version, corrections, PubPeer and X. The scan's public
presentation names Fig. 6B (mouse LV) and Fig. 9B (human patient LV). The
scan did not publish its exact crops or the precise statistic behind the
0.94 value. Each checkable element was re-verified against primary sources
below; elements that could not be re-verified are labeled as reported.

## Reproduction attempt

[Fixed comparisons](comparisons.json) are verified by direct computation in
[check.py](check.py) from the panel boxes and placements in
[receipt.json](receipt.json). Placements were produced by [search.py](search.py),
an exhaustive per-shift Pearson scan of the two published panels at native
scale: every placement of panel B over panel A is scored exactly (FFT
cross-correlation for the cross term, integral images for local sums).
"Band best" is the best placement whose overlap covers 30–70% of the
smaller panel (the reported geometry); "full-overlap best" is the best
placement overall. Grayscale is the channel mean; high-pass is the image
minus a 9×9 box blur.

Named pair — Fig. 6B wild-type (mouse) vs Fig. 9B Control (human):

| Placement | Pearson r | High-pass r | Gradient r | SSIM | Equal pixels | Signal-mask r | Overlap |
|---|---:|---:|---:|---:|---:|---:|---|
| Band best (shift 119, 3) | 0.6161 | 0.3638 | 0.2996 | 0.3679 | 4.16% | 0.0668 | 140×155 (68% of B) |
| Full-overlap best (shift 1, 3) | 0.8550 | 0.5243 | 0.4677 | 0.3906 | 5.60% | 0.2751 | 206×155 (100% of B) |
| B rescaled ×1.26, best | 0.8605 | 0.5914 | 0.6295 | 0.4480 | 5.14% | 0.4310 | 259×193 |
| B rotated 90°, band best | 0.7460 | 0.3875 | 0.2666 | 0.3672 | 3.34% | 0.2064 | 155×144 |
| B rotated 180°, best | 0.4044 | 0.2836 | 0.1287 | 0.4092 | 2.19% | 0.0740 | 84×155 |
| B rotated 270°, band best | 0.6650 | 0.1971 | 0.1424 | 0.3667 | 3.10% | 0.2235 | 103×193 |

Remaining Fig. 6B × Fig. 9B combinations and the other stain-matched
healthy pairs (band best / full-overlap best r):

| Pair | Band r | Full r |
|---|---:|---:|
| 6B TG (mouse) vs 9B Control (human) | 0.7411 | 0.7958 |
| 6B TG (mouse) vs 9B DD (human) | 0.7127 | 0.7744 |
| 6B WT (mouse) vs 9B DD (human) | 0.6978 | 0.7420 |
| 6A WT vs 9A Control (picrosirius) | — | 0.3887 |
| 6C WT vs 9C Control (periostin) | 0.5625 | 0.7313 |
| 6D WT vs 9D Control (ACTA2) | 0.5955 | 0.8224 |

Controls — genuinely different panels from the same figure:

| Pair | Band r | Full r | Full high-pass r | Full gradient r |
|---|---:|---:|---:|---:|
| 6B WT vs 6B TG (different animals) | 0.7284 | 0.7978 | 0.5055 | 0.5327 |
| 9B Control vs 9B DD (different subjects) | 0.6201 | 0.6976 | 0.6213 | 0.7065 |

## Reading

The reported comparison is not reproduced, for three reasons.

1. No placement of the named pair reaches the reported value. The best
   partial-overlap placement of Fig. 6B wild-type against Fig. 9B Control
   scores r = 0.6161, not 0.94; no placement of any Fig. 6B × Fig. 9B
   combination, at native scale, at the panel-size ratio (×1.26), or under
   90°/180°/270° rotation of panel B, reaches 0.94 in any overlap band.
2. Raw Pearson r does not separate the named pair from genuinely different
   panels in this article. These are dark fluorescence panels with similar
   intensity structure, and known-different pairs score as high as the
   cross-species pairs on every statistic computed here: the same-figure
   control 6B WT vs 6B TG reaches band r = 0.7284 and full-overlap
   r = 0.7978 — above the named pair's band value — and the 9B control pair
   reaches high-pass r = 0.6213 and gradient r = 0.7065 at its best
   full-overlap placement, above the named pair's. The fine-structure
   measures that separate shared source images in other records (SSIM,
   equal-pixel fraction, signal-mask correlation) are uniformly low for the
   named pair (SSIM ≤ 0.39, equal pixels ≤ 5.6%, signal-mask r ≤ 0.28).
3. The best full-overlap alignment was inspected visually: the DAPI nuclei
   and collagen fiber patterns of the two panels do not coincide, and a
   50/50 blend shows doubled, non-matching structures — at that alignment
   the panels show different fields.

Qualifications. The scan's exact crops and statistic were not published
with the report, so a differently defined comparison cannot be excluded;
this record establishes that the reported comparison does not reproduce
from the published rendering under the exhaustive search above, not that
the two panels are certainly independent. This record used the PMC figure
JPEG (the article's open-access version of record); the publisher PDF's
embedded images were not separately extracted. The supplementary files
listed by PMC (mmc1.docx, mmc2.pdf, mmc3.pdf, mmc4.pdf; Figs. S1–S3 and
one further component) could not be retrieved from this environment and
were not image-checked; the article text describes S1–S3 as mouse-side
material and the allegation names main-text figures. Distinguishing any
explanation — including the assembly mix-up the scan itself raised —
requires the uncropped original scans and the figure assembly history.
None was available. No contact with the authors, institution or journal
was made.

## Bibliographic checks (2026-12-30)

| Claim | Source checked | Result |
|---|---|---|
| DOI / PMID / PMCID | Crossref, PubMed, Europe PMC | Verified: 10.1016/j.redox.2022.102474; PMID 36183542; PMC9530618. Redox Biology 2022;57:102474. Authors: Lozhkin A, Vendrov AE, Ramos-Mondragón R, Canugovi C, Stevenson MD, Herron TJ, Hummel SL, Figueroa CA, Bowles DE, Isom LL, Runge MS, Madamanchi NR. |
| Open access | Crossref license record; PMC | CC BY-NC-ND 4.0 version of record; full text and figure JPEGs openly available in PMC. Reproduction used the PMC rendering. |
| Correction or retraction | Crossref (`update-to` absent), PubMed (no CommentsCorrections), Europe PMC (no correction fields) | None located in the checked records. Coverage may change; a later notice should be recorded separately. |
| PubPeer thread | PubPeer pages are not machine-readable from this environment (a fetch returned no readable content) | Not independently verified. As reported by the intake scan: none. |
| Citations | Crossref 110; Europe PMC 90 (both 2026-12-30) | Source-dependent totals. The intake scan reported no citation count for this case. |
| Funding | Crossref funding record (absent); article full text (no grant award numbers found) | No funding link is recorded for this article. |
| Supplementary files | PMC article page listing | mmc1.docx (Fig. S1), mmc2.pdf (Fig. S2), mmc3.pdf (Fig. S3), mmc4.pdf listed; not retrieved or image-checked from this environment (file endpoints returned viewer pages to this client). |

## Denominator

One flagged article. No corpus denominator was reported with this case,
and no prevalence or false-positive rate is estimated from a single
flagged case.

## Offline verification

Use Python 3.11+, Pillow, NumPy and SciPy. Save the receipt images under
INPUT with the receipt's file names, downloaded from the receipt's URLs.
Run from this directory.

```sh
OPENBLAS_NUM_THREADS=1 python check.py receipt.json INPUT | diff comparisons.json -
```

The exhaustive search that produced the fixed placements is in
[search.py](search.py) (about a minute per pair at native scale). All
checks in this record are descriptive Python computations. They are
outside the Lean proof core.
