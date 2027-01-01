# Figure 2F · ubiquitinated-protein panel comparison

**Current status: community report withdrawn; positive case promotion suspended · 2026-12-31**

> Dated correction and scope note. A prior source check on 31 December 2026 recorded an explicit withdrawal of the originating community report by @intrinsicvalyou in [the reporter’s 29 December follow-up](https://x.com/intrinsicvalyou/status/2137965956508815764). This is the withdrawal of a third-party report, **not a journal withdrawal, retraction or finding about the article**. The current source check could not independently retrieve that post again. The historical fixed-window metrics below are retained as descriptive computations only. They do not establish that the panels come from the same source: broad smear-shape correlation can be high even for separate images, and comparison pipelines give materially different fine-detail statistics. The initial positive identity interpretation is not supported by the source withdrawal and available controls. Do not use this record as a reproduced shared-source discrepancy, a misconduct claim, or funding-loss evidence. Original uncropped data, common-window comparison and qualified contextual review would be needed before revisiting it. No new author contact or editorial action is asserted.
>
> [Corrections and replies](https://svyable.github.io/FraudLib/corrections.html) · [Machine-readable release hold](../review-status-20261231.json). No author response is represented as admission or clearance. This note supersedes the earlier interpretation; the earlier record and numerical data are preserved below for audit.

Historical evidence label (as published before this note): **Reproduced computation · source context incomplete · 2026-12-30**
[Article](https://doi.org/10.1158/2159-8290.CD-24-0435) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/39540840/) · [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11803397/) · [Crossref](https://api.crossref.org/works/10.1158/2159-8290.CD-24-0435)

Observed 2026-12-30. The article reports preclinical experiments in two mouse
tumor models. Figure 2F shows, for each model, a three-lane
ubiquitinated-protein blot (Control, sgUba1 #1, sgUba1 #2) below UBA1 and
GAPDH rows. An external scan reported that the two ubiquitinated-protein
panels — labeled Myc-CaP (mouse prostate) and B16-BL6 (mouse melanoma) — are
the same image. This record independently recomputes the panel comparison
from the published renderings. It addresses the provenance of those two
panels only. It cannot establish how the figure was assembled, whether the
underlying experiments were performed, clinical efficacy, or misconduct.
No inference about intent is made.

## Intake

Discrepancy report received 2026-12-30 from the observatory owner's scan of
open-access papers from one University of Michigan laboratory, prompted by a
public comment pointing to the laboratory. The scan reported Pearson
r = 0.98 for the two panels, five acknowledged NIH grants, 21+ citations and
no PubPeer thread or correction. Each checkable element was re-verified
against primary sources below; elements that could not be re-verified are
labeled as reported.

## Reproduced comparison

[Fixed comparisons](comparisons.json) use grayscale intensity on equal-size
interior windows with zero-based origins, listed in [receipt.json](receipt.json).
Two renderings of the same figure were checked: the PMC figure JPEG and the
publisher PDF's embedded page-6 images (extracted without resampling).

Publisher embedded composite (320×684), ubiquitin windows 137×466:

| Pair | Pearson r | SSIM | Equal pixels | Best r, shift ≤6 px |
|---|---:|---:|---:|---:|
| 2F ubiquitin, Myc-CaP vs B16-BL6 | 0.964235 | 0.635134 | 6.81% | 0.974872 at (1, −1) |
| 2F ubiquitin lane 1 (Control) | 0.968000 | 0.633141 | 9.16% | 0.984452 |
| 2F ubiquitin lane 2 (sgUba1 #1) | 0.969033 | 0.641726 | 5.39% | 0.979082 |
| 2F ubiquitin lane 3 (sgUba1 #2) | 0.952814 | 0.632262 | 5.93% | 0.964944 |
| 2F UBA1 row (control) | 0.874223 | 0.612969 | 3.34% | 0.962407 |
| 2F GAPDH row (control) | 0.959520 | 0.826793 | 19.61% | 0.988187 |

PMC figure JPEG (768×1092), ubiquitin windows 68×203:

| Pair | Pearson r | SSIM | Equal pixels | Best r, shift ≤6 px |
|---|---:|---:|---:|---:|
| 2F ubiquitin, Myc-CaP vs B16-BL6 | 0.782849 | 0.689705 | 9.56% | 0.922922 at (1, −1) |
| 2F ubiquitin lane 1 (Control) | 0.966747 | 0.866429 | 9.45% | 0.990612 |
| 2F ubiquitin lane 2 (sgUba1 #1) | 0.939022 | 0.820684 | 8.70% | 0.982577 |
| 2F ubiquitin lane 3 (sgUba1 #2) | 0.387741 | 0.401602 | 10.52% | 0.713620 |

Fine-structure correlations (same windows; high-pass = image minus 9×9 box
blur; gradient = gradient-magnitude Pearson; signal mask = pixels dark in
either panel):

| Pair (publisher rendering) | Raw r | High-pass r | Gradient r | Signal-mask r |
|---|---:|---:|---:|---:|
| 2F ubiquitin, Myc-CaP vs B16-BL6 | 0.964235 | 0.338834 | 0.530538 | 0.945981 |
| 2A ubiquitin, Myc-CaP vs B16-BL6 | 0.781062 | −0.005432 | 0.047931 | 0.643166 |
| 2F ubiquitin Myc-CaP vs 2A ubiquitin Myc-CaP | 0.5784 | −0.0249 | 0.0907 | 0.3685 |

## Reading

The reported similarity is reproduced, with three qualifications.

1. The panels are not pixel-identical. Equal-pixel fractions are 6.8–9.6%
   and SSIM is 0.64–0.69, so "pixel-for-pixel identical" is not supported.
   The scan's r = 0.98 is closest to the publisher rendering's lane-level
   and shift-searched values; the fixed-window whole-panel value is 0.964
   (publisher) or 0.783 (PMC JPEG, whose lower resolution and different
   window placement depress the whole-panel value while its Control lane
   still reads 0.967).
2. Raw Pearson r alone does not separate this pair from controls in this
   figure. Single-band rows correlate strongly even when they come from
   different experiments: the Figure 2A GAPDH pair — different cell lines,
   not reported as duplicated — reads r = 0.936 with high-pass r = 0.929.
   The 2F UBA1 and GAPDH rows are therefore not discriminating controls,
   and this record draws no conclusion from their similarity either way.
3. The discriminating evidence is fine structure in the smear panels.
   Two ubiquitin smears from different experiments in the same figure
   (Figure 2A pair) share coarse shape (raw r = 0.781) but essentially no
   fine structure (high-pass r = −0.005, gradient r = 0.048), and a
   cross-panel pair reads the same (high-pass −0.025). The 2F pair shares
   fine structure at high-pass r = 0.339 and gradient r = 0.531 — the
   regime of a shared source image under slight misregistration and
   intensity differences, not of independent smears. A horizontally
   flipped 2F panel (r = 0.768) and a 20-pixel misalignment (r = 0.606)
   confirm the match is orientation- and alignment-specific.

JPEG compression, intensity changes, resampling and figure preparation
affect pixel comparisons. Both renderings derive from the same work.
Windows were located from the published figure after visual inspection;
the translation search is a sensitivity check, not the primary statistic.
No false-positive probability or prevalence estimate is available from one
case. Distinguishing assembly error, panel mislabeling, a shared sample or
other explanations requires the uncropped original scans, membrane and
exposure records, and the figure assembly history. None was available.
No contact with the authors, institution or journal was made.

## Bibliographic checks (2026-12-30)

| Claim | Source checked | Result |
|---|---|---|
| DOI / PMID / PMCID | Crossref, PubMed, PMC | Verified: 10.1158/2159-8290.CD-24-0435; 39540840; PMC11803397. Cancer Discovery 2025;15(2):363–381. |
| Correction or retraction | Crossref (`update-to` absent), PubMed (no CommentsCorrections), Europe PMC (no correction fields) | None located in the checked records. Coverage may change; a later notice should be recorded separately. |
| PubPeer thread | PubPeer search page is not machine-readable from this environment | Not independently verified. As reported by the intake scan: none. |
| Citations "21+" | Crossref 22; OpenAlex 27; Europe PMC 18 (all 2026-12-30) | Consistent with Crossref's count; totals are source-dependent. |
| Grants in the article's Acknowledgments | PMC full text; Crossref funding | Verified for three: R35 CA231996, P50 CA186786, U2C CA271854 (all to the senior author per the Acknowledgments). |
| Two further grants in the scan (R01 CA244827, R50 CA293826) | PMC full text; Crossref funding | Not in this article's Acknowledgments or Crossref funding record. As reported by the scan only; no link to this article is established here. |
| Grant amounts (scan: $6.39M, $25.30M, $4.44M, $3.18M, $0.479M; total $39,778,567) | NIH RePORTER API returned unfiltered results for every payload from this environment, including a nonsense project number, so amounts could not be re-queried directly | Amounts as reported by the scan. The aggregate total was independently reported from RePORTER data by secondary coverage (Ann Arbor Times, December 2026). Amounts are lifetime award totals for the grants, not spending on this article, and are funding-exposure context only — not a loss figure and not evidence about the figure. |

## Denominator

One flagged article. The intake scan reports a corpus of 197 open-access
papers from the laboratory and more than 4,500 University of Michigan
studies (as reported; not this observatory's coverage). No prevalence or
false-positive rate is estimated from a single flagged case. The screening
design that would produce a denominator is in
[SCREENING-PILOT.md](SCREENING-PILOT.md); it has not been run.

## Offline verification

Use Python 3.11+, Pillow and NumPy. Save the receipt images under INPUT
with the receipt's file names (the two publisher images are embedded
objects 13 and 14 on page 6 of the publisher PDF; extract with
`pdfimages -f 6 -l 6 -all`). Run from this directory.

```sh
OPENBLAS_NUM_THREADS=1 python check.py receipt.json INPUT | diff comparisons.json -
```

All checks in this record are descriptive Python computations. They are
outside the Lean proof core.
