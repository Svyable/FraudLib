# NIH-tagged PLOS figure review

[Scan code](../nih-screen/measure.py) · [Run and versions](https://github.com/Svyable/FraudLib/actions/runs/52607131350) · [Figure measurements](measurements.jsonl.gz) · [Visual review inputs](inputs.tsv)

This is a reproducibility dataset of local image similarities. Expected matches include lettering, repeated chart layouts, stains shown alongside their composite and shared controls. Rows do not classify a publication, imply that an author reused experimental material, or establish intent.

## Sample and coverage

The starting inventory consists of 18,378 figures in a selected PLOS cancer-topic search mentioning western blots. The frozen subset retains articles whose Europe PMC type list includes N.I.H. and excludes retracted publication types or an original-paper DOI event in the 29 Dec 2026 Crossref Retraction Watch snapshot (file SHA-256 af6c0d02c4ad8cc617ed6445fb385183505ffeba05ca131e8840cfa6aa3bf777). The type is a screening proxy. Confirm funding and current status from the source before discussing any example. This selected cohort supplies no population prevalence estimate.

The new pass requested 4,011 figures from 626 articles in the version 1 PMC Open Data archive. It decoded 3,984 from 623 articles. The 27 HTTP 404 results remain visible. Use the original cohort and version rather than filling gaps from later files without recording the substitution.

## How to read the data

Run `python3 evidence/figure-review/verify.py` to verify the compressed results, coverage and selected input hashes offline. The decompressed SHA-256 is d727c8441afe95e8eb06f0e320edbad1e035511a530f6e8ef2a010b2c17a787d. Each JSON line contains a PMCID, a PLOS DOI suffix, a mapping from figure number to file hash or failure, and a list of numeric comparisons. Use the prefix https://doi.org/10.1371/journal. with the suffix for attribution. Original figures are available from PMC Open Data as PMCID.1/suffix.gNNN.jpg.

The scan compares SIFT descriptors both within a figure and between figures of the same article. It omits self-neighbors within 36 pixels for the first comparison. It fits up to three similarity transforms using RANSAC. A region needs at least seven inliers, a source convex hull area of at least 280 square pixels and a transform determinant strictly between 0.45 and 2.25. At sampled inlier locations, compare 64-pixel square windows in grayscale and after Gaussian high-pass filtering. The score is the smaller correlation multiplied by min(1, t/0.72), where t is the fraction of target intensities strictly between 12 and 240. The highest scoring sampled window is retained per transform. This heuristic can suppress genuine charts and favor repeated graphics. It is not a calibrated probability.

Each comparison records score, suffix, two figure IDs, gray correlation, high-pass correlation, t, target x and y, number of geometric inliers and source-to-target affine matrix. There are 9,561 within-figure and 4,437 between-figure results, not independent observations. A separate ranking by cross-figure inlier count puts SIM2 Figures 5 and 6 first with 948. The saved correlations round to four decimal places. The source images differ at pixel level.

The 47 renderings were selected for visual review using scores, inlier counts and figure captions, including likely controls. The capture script checks hashes and queries NLM and NIH. An NIH publication pointer alone cannot allocate any money to an image. Script output and source tables must be interpreted with the original captions.

## Two matching dishes and a question about replicates

[Interactive comparison](https://svyable.github.io/FraudLib/colonies/) · [Original paper](https://doi.org/10.1371/journal.pone.0041171) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/22911754/) · [NIH application](https://reporter.nih.gov/project-details/8130662)

© 2012 Tekedereli et al., PLOS ONE 7(7) e41171, Creative Commons Attribution. The files in docs/colonies are unaltered PMC3401164.1 JPEGs. The comparison shows interior crops enlarged in the browser. PubMed returned no linked editorial events in our 29 December 2026 capture. This does not establish priority or exclude unindexed notices.

Run colonies.py with Python, NumPy and OpenCV. The geometric screen located a shared control. A separate exhaustive search also recovered the eEF-2K siRNA dish. For each of five source dishes (1D left to right then 1E left to right), resize a central 50 × 50 grayscale square to 55 through 85 pixels and search all integer translations within each of four interior rectangles in 7A (row order). The register is selected by normalized correlation, without SIFT coordinates. The script checks all twenty results and recalculates Pearson correlation with nearest-neighbor sampling at each fitted position. The selected images have the same labels across figures. Figure 7 adds a drug comparison. The illustrative images may legitimately come from the same experimental series. The other 18 pairs are descriptive comparisons, not a statistical null distribution.

Bar tops are the first rows with at least 17 of 20 interior pixels below intensity 120, above the hand-read baseline. Measure the untreated-drug arm only for the comparison, dividing the knockdown bar by the control siRNA bar in each figure to cancel common axis scaling. This yields 30/105 and 81/215. Allowing ±2 pixels per height gives disjoint intervals 28/107 to 32/103 and 79/217 to 83/213. This sensitivity check concerns drawing precision only. Means of ratios need not equal ratios of means. Replicates, image selection, normalization by plate and averaging can differ. Request the plate map, raw counts per replicate, image IDs and normalization order before attempting to reconcile the graphs. The image match does not imply the same underlying counts were used or that the plots are wrong.

## Funding receipt

[Capture run](https://github.com/Svyable/FraudLib/actions/runs/52609127179) · [Source rows](links.txt)

The receipt preserves the NLM and NIH lines emitted by capture.py, including response hashes. PAPER contains PMID, DOI, grant strings, linked comments and types. POINTER contains PMID, application ID and project core. APPLICATION contains ID, project, core, fiscal year, award dollars and organization. The audit joins on both ID and core. Across the selected 25 articles, 24 have 64 publication pointers to 62 distinct applications. Their full fiscal award amounts total $79,360,244 once per application. This is a selected publication portfolio including routine comparisons and shared infrastructure. It is not an estimate of funding for these experiments, questionable spending or losses. Fiscal years may postdate publication. Absence of a pointer does not exclude funding.

The breast cancer article acknowledges GM59802. PubMed indexes R01 GM059802 and RePORTER links PMID 22911754 to FY2011 application 8130662, University of Texas at Austin, $323,320. No portion can be allocated to an individual image from these records.

## Independent implementation check

With Python 3.12, install numpy 2.2.6, opencv-python-headless 4.12.0.88 and Pillow 11.3.0. Run both scripts from the repository root.

```sh
python evidence/figure-review/colonies.py
python evidence/figure-review/reverse.py
```

The second script uses Pillow and Python statistics. Holding crop locations fixed, it shrinks 7A to the 1D scale with Lanczos interpolation. Pearson correlations are 0.954 and 0.977. Counting dark pixels along separate single columns at cutoffs 80, 120 and 150 reproduces all four compared heights within one pixel. This checks the measurement implementation using the same published material. It cannot independently validate the underlying experiments.
