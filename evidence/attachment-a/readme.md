# Eight Dana-Farber papers in Attachment A

[Open the board](https://svyable.github.io/FraudLib/attachment-a.html) · [Ledger](../../docs/attachment-a.json) · [Federal agreement](https://www.justice.gov/d9/2025-12/usa_v._dana-farber_cancer_institute_-_settlement_agreement.pdf)

Run from the repository root in an empty working directory checkout using Python 3.12 and Node 22 or later.

```sh
python -m pip install numpy==2.2.6 opencv-python-headless==4.12.0.88 requests==2.32.5
node evidence/attachment-a/check.cjs
for step in sources alternate replay notices between compare
do
  python "evidence/attachment-a/$step.py" || exit 1
done
```

The first check is offline. The online replay verifies every image digest before measuring any selected crop. Live metadata can change. Inspect retrieval errors and compare out/ with the snapshot before updating. The [initial search](https://github.com/Svyable/FraudLib/actions/runs/52675138523) includes both SIFT passes. Search ranks are exploratory. For each paper, compare.py groups local feature matches by approximate translation under four orientations, refines alignment within four pixels, and checks both grayscale and high-pass correlations. between.py searches unreflected translations across papers. Indices in the search logs are zero-based in the printed ORDER list. The independent search in replay.py uses nearest neighbors of downsampled high-pass patches, checks local correlation and scores spatial agreement across nine tiles. It only considers textured windows. Scales, compression, crops, low resolution and missing supplements can all cause misses. Repeating the same screen cannot establish priority over earlier reports.

The fixed checks use Python statistics.correlation on decoded grayscale intensities. Coordinates are in public JPEG pixels at native resolution. The viewer uses browser rendering of linked originals, which can differ from the grayscale decoder. Original publications retain their respective rights. No underlying experimental files were available in the figure set.

The NIH project query uses six Group 1 cores. Restrict to unique non-subproject application IDs for FY2014–24, then restrict again to cores with publication links to the eight PMIDs. The separate publication query includes other cores for context. One FY2026 supplement is retained to explain the publication mapping. Look up each PMID in MEDLINE independently and compare exact space-stripped identifiers. No grant dollar is assigned to a particular image or author.
