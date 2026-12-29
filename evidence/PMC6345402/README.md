# Figure 1B · version and image comparison

**Reproduced computation · source context incomplete · 2026-12-29**
[Article](https://doi.org/10.1016/j.celrep.2018.10.101) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/30485822/) · [PMC manuscript, p. 30](https://pmc-oa-opendata.s3.amazonaws.com/PMC6345402.1/PMC6345402.1.pdf#page=30) · [MIT record](https://hdl.handle.net/1721.1/125946)

The selected comparison concerns the 100 nM paclitaxel and 3 nM vinblastine EB1-eGFP kymographs. Of ten pairs among five conditions, these interiors have the highest Pearson grayscale correlation in both renderings.

| Source | Selected r | Next highest r | Equal gray pixels |
|---|---:|---:|---:|
| [Publisher](https://ars.els-cdn.com/content/image/1-s2.0-S2211124718317236-gr1_lrg.jpg) | 0.933129 | 0.452609 | 2522 / 49920 |
| [PMC](https://cdn.ncbi.nlm.nih.gov/pmc/blobs/5d93/6345402/f793d630e70e/nihms-1516185-f0002.jpg) | 0.959907 | 0.521889 | 171 / 3696 |

[All pairs](pairs.tsv) use manually located, equal-size interior windows per rendering to avoid labels and scale bars. Zero-based upper left is center minus half size, upper bounds excluded. No registration search in the reported calculation. Locations were chosen after visual inspection and exploratory alignment. Shared structure, resampling, compression or figure assembly could affect similarity. The two renderings derive from one publication. This descriptive comparison provides no calibrated probability or inference about intent.

The interiors differ. Establishing their origin requires original movies, kymograph exports, condition mapping and figure assembly history. Panel C separately reports quantitative measurements. This check does not evaluate those data, migration outcomes or treatment efficacy.

## Version history

[Receipt](receipt.json) preserves CDX rows including redirects and replay URLs. All three archived article responses referenced the DOI and the same image URL. Rewritten HTML hashes may vary by replay. The January 12 and February 6, 2025 image replays matched the December 29, 2026 NCBI JPEG byte for byte. The February 4 page linked to an image replay resolved to February 6. Page and asset clocks differ. A cookie challenge on the article landing page cannot establish withdrawal. No linked correction located in the checked PubMed and Crossref records on the review date. Coverage is incomplete.

[Hyperedges](links.json) group a work with its source-backed relationships. Scope local identifiers by DOI before joining. Preserve version hashes and add dated observations for any future change. Never infer shared responsibility from a grant, role or affiliation.

## Offline reproduction

Use Python 3.11+, Pillow 13.0.0 and NumPy 2.3.5. Save each images URL in receipt.json under its key in INPUT. Save each raw image replay under its 14-digit timestamp there. Run from repository root.

```sh
python scripts/test_provenance.py
python scripts/figure_check.py evidence/PMC6345402/receipt.json INPUT
python -c 'import json; print(json.dumps(json.load(open("evidence/PMC6345402/receipt.json"))["indexes"][2]["rows"]))' > images.cdx.json
python scripts/archive_check.py images.cdx.json INPUT
```

Use one CDX query per URL and separate directories for separate assets. Inspect status, final URL and content type on retrieval. Compare SHA-256 against the receipt in addition to CDX digest checks. Index-only observations do not verify content. A changed file needs a new receipt and layout review. These are Python checks without a Lean certification.
