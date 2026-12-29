# F011 · Repeated panels across labels

Reviewed 2026-12-29. Reproduced Python measurements on published figures. Source data and figure preparation history remain unverified. These checks cannot establish intent.

## [PMC5372545](https://doi.org/10.3390/ijms18030529) · Figure 7A and C

The labels are DU145 and PC3. Eight conditions and four time points yield 32 positions in each grid. For every position in either grid the highest correlation was with the corresponding position in the other, including R462Q and E265X. Each rendering used a single vertical offset for the whole grid.

| Rendering | Corresponding r, min / median / max | Lowest corresponding r after row centering | Highest noncorresponding r after row centering |
|---|---|---:|---:|
| Publisher PNG | .767 / .902 / .978 | .683 | .576 |
| PMC JPEG | .799 / .937 / .976 | .650 | .521 |

Subtracting the mean of each horizontal pixel row within each crop reduces the shared horizontal gap pattern. All 32 reciprocal matches survived in both renderings. The published interiors differ at pixel level. The unusually consistent correspondence raises a question about whether the panels independently illustrate the two lines. It does not determine the origin of the numerical series in B and D or the separate assays in E and F. Request the original time series with line and well IDs, measurements and assembly record.

## [PMC5450112](https://doi.org/10.1186/s13058-017-0853-2) · Figure 3c

In the PMC image, compare the last three Vector positions (5–7 from left) to the first three shRNA1 positions (1–3). Numbers denote positions on the page. They do not identify animals. Of 31 cross-group comparisons of contiguous triplets at Week 0, this pair had r = .988458. Next highest was .635368. At Week 6 the same positions gave .462231 and the maximum across all pairs was .621954. No compared windows were pixel-identical.

The Week 0 image needs source clarification. Figure 3d reports days 7–43 pooled from two experiments. The image comparison cannot validate or invalidate those values. Request animal-to-image mapping, original imaging exports, exclusions and the normalization calculation for both experiments.

## Scope and replay

[Coordinates and source hashes](receipt.json) · [Archive index and replay receipts](archive.json) · [DOI-scoped relationships](links.json)

Coordinates are zero-based upper-left corners, sizes are width then height. Pearson r uses Pillow grayscale intensities. Windows were selected after inspection and exploratory alignment, including a one-pixel vertical adjustment for shRNA1. Overlapping windows, repeated renderings and grid cells are dependent. Ranks are descriptive, without a calibrated false-positive rate. Compression, resampling or assembly errors can affect the comparison.

Save each receipt URL under its image key in INPUT. Run from repository root with Python 3.11+, NumPy 2.3.5 and Pillow 13.0.0.

```sh
python scripts/test_paired_panels.py
OPENBLAS_NUM_THREADS=1 python scripts/paired_panels.py evidence/paired-panels/receipt.json INPUT > all.tsv
```

Expected 2,110 comparisons. Both PMC JPEGs match the corresponding archived asset bytes in the receipt. Earliest verified JPEG captures are 2025-02-08 for Figure 7 and 2024-04-23 for Figure 3. Earlier article captures establish page context only. Rewritten HTML may change on replay. Both PMC PDFs and XML records were accessible. No linked correction located in the Crossref or Europe PMC records reviewed on the observation date. Coverage is incomplete.

The NIH RePORTER project rows sum to $1,611,492 across four Toledo projects and $776,475 for R21CA186853 at Fox Chase. Count each application ID once. These are project awards. Center support, other funding and paper-specific expenditure are outside these totals. Preserve new corrections separately with dated source links.
