# Cancer figures and funding · 29 December 2026

Two separate reviews. No finding of misconduct. No linked retraction found in Europe PMC or the Crossref records examined. Database coverage is incomplete. Preserve later versions separately.

## Pancreatic cancer · corrected in 2019

[Original](https://pmc.ncbi.nlm.nih.gov/articles/PMC4359229/) · [Correction](https://pmc.ncbi.nlm.nih.gov/articles/PMC6859923/) · [Europe PMC](https://europepmc.org/article/MED/25483102)

An exploratory patch search on the archived JPEGs independently located similar colony fields in Figure 5D (H675Q) and Figure 7D (upper left, vector without inhibitor). The notice explicitly replaces both images and two other images in 7B. The authors attribute the errors to processing and report unchanged conclusions. Credit for disclosure belongs to the prior correction.

We compared all three 5D fields against all four 7D fields in each PDF. Columns follow reading order, with the top row first. Values are maximum grayscale Pearson correlations across 625 translations per pair. Each 104 × 104 center from 5D slides over a 128 × 128 field in 7D. Coordinates were selected manually after screening.

| PDF | Selected pair | Highest of 11 others |
|---|---:|---:|
| Original, pp. 7 and 9 | .945729 | .464248 |
| Correction, pp. 2 and 3 | .335951 | .274454 |

The same positions still rank first but the strong match has disappeared. A fixed 70 × 70 window at (638,334) and (455,425) in the original JPEGs gives .788934 without rescaling. These are dependent renderings. Alignment, image contrast and compression affect the results. No calibrated significance, raw provenance, colony counts or quantitative conclusions follow.

## Lung cancer · open question about denominators

[Publisher](https://link.springer.com/article/10.1186/s12943-021-01418-3) · [PDF pp. 4–5](https://pmc-oa-opendata.s3.amazonaws.com/PMC8439062.1/PMC8439062.1.pdf#page=4) · [Europe PMC](https://europepmc.org/article/MED/34521423)

Results describe high Ki67 staining in 10/18 aged knockout mice. Figure 1A describes abnormal proliferation in 8/20 lung tissues. Both versions reproduce the wording. The observed fractions are 55.6% and 40%. If each tissue represents one distinct mouse and both use identical scoring on nested cohorts, dropping two leaves 6–8 positives. Ten is impossible under those assumptions. Different scoring thresholds, multiple specimens per animal, different cohorts or a caption error could explain the difference. The fractions cannot be pooled or substituted for each other.

For resolution request a deidentified mouse-to-specimen map, ages, inclusion log, both scoring rules and the counts underlying Figure 1A. PDF SHA-256 c9ae92812cd2186c8bf3ace934c37ede209c5eeeb8838b2953fabf02eee57e38.

## NIH RePORTER reconciliation

[Application rows and PMID links](awards.json) · [API](https://api.reporter.nih.gov/)

* Lung paper, Funding section. Ohio State University awards across 15 distinct applications in FY2016–21 total $6,558,175. R01AR070752 accounts for $1,747,183, R01AG056919 for $2,359,322 and R01DK106394 for $2,451,670. The PMID lookup also returns [R01HL116546](https://reporter.nih.gov/project-details/10793789), an FY2022 application after publication. Europe PMC likewise indexes this core, absent from the funding paragraph. Excluded from the total. A later record can reflect retrospective linkage.
* Pancreatic paper, Grant Sponsor section. [R01CA123544](https://reporter.nih.gov/project-details/8072530) and [T32DK060415](https://reporter.nih.gov/project-details/8451488) link to Rhode Island Hospital ($231,313 and $140,885). The latter uses the indexed mapping for the atypical printed IT32-DK60415. The two specified University of Rhode Island P20 applications [year 12](https://reporter.nih.gov/project-details/8261897) and [year 13](https://reporter.nih.gov/project-details/8465245) account for $3,374,711 and $3,226,535. These four rows total $6,973,444. The PMID lookup points to a much later FY2026 P20 application, excluded here.

These totals have different scopes. They measure whole awards, including institutional support. Neither paper-specific spending nor loss is known. No responsibility is inferred from a funding link.

## Replay

Run python audit.py for the local checks and python audit.py --live to verify the 21 selected rows, both publication mappings and the lung XML. Run python replay.py in an empty directory with Poppler pdfimages, Pillow 13, NumPy 2.3.5 and OpenCV 5.1.0. First output column is 0 for original or 7 for correction, followed by zero-based positions and r. Source hashes are enforced. Scripts check selected observations and do not implement an exhaustive discovery screen.

Selection was exploratory. Europe PMC searches for open NIH extramural papers with ≥50 citations using xenograft plus migration or Oncotarget plus invasion returned 129 unique PMC IDs. Large, small or unavailable assets and partial runs limit coverage. No prevalence estimate or claim of first discovery. No linked correction found for the lung paper on the observation date. PubPeer could not be checked directly.
