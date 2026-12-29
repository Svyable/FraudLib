# Article records and a Figure 3C comparison

[Research record](../../docs/record.html) · [Publisher](https://insight.jci.org/articles/view/98921) · [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC6124398/) · [Crossref](https://api.crossref.org/works/10.1172/jci.insight.98921)

Observed 2026-12-29. The article reports preclinical experiments. Figure 3C illustrates GFP-LC3 puncta under different conditions. The panel comparison addresses the provenance of those examples only. It cannot establish clinical efficacy, misconduct or the source of other results.

## Reproduced comparison

The windows labeled Erlotinib 20 and Er+Ser 10 ranked first of 55 pairs in both versions. The row label alone does not specify every component concentration. No test of trial outcomes or independent replication was performed.

| Rendering | Green Pearson r | Equal RGB pixels | Best other r after translation search |
|---|---:|---:|---:|
| Publisher | 0.9946666 | 153 / 27,520 | 0.8974741 |
| PMC | 0.9944585 | 149 / 6,880 | 0.9011273 |

[Fixed comparisons](cells.tsv) use green intensity on equal-size windows with zero-based upper-left origins. The windows were selected after looking at the images and exploring translation of the reported pair. [Sensitivity check](aligned.tsv) trims a border of 6 publisher pixels or 3 PMC pixels and searches all integer shifts within that border in both axes on each second window. The reported pair remains first under that search. JPEG compression, intensity changes, resampling and figure preparation affect pixel comparisons. Both renderings derive from the same work. The selection procedure and scan universe are unknown. No false-positive probability or prevalence estimate is available.

[Receipt](receipt.json) includes the archive CDX rows and replay hashes. The October 2024 and April 2025 image replays match the PMC JPEG byte for byte. No matching original DOI in this Retraction Watch snapshot or correction on the checked publisher record. Coverage may change. A later correction should be recorded separately. Request original fluorescence frames, condition keys and figure assembly history to distinguish explanations.

[Publication relationships](links.json) use DOI-local author slots, with affiliation and contribution labels from the article. Project acknowledgment does not allocate dollars to a person or paper.

## Offline verification

Use Python 3.11+, Pillow 13.0.0 and NumPy 2.3.5. Save receipt image URLs as big.jpg and pmc.jpg under INPUT. Run from this directory.

```sh
OPENBLAS_NUM_THREADS=1 python cell.py receipt.json INPUT | diff cells.tsv -
OPENBLAS_NUM_THREADS=1 python robust.py receipt.json INPUT | diff aligned.tsv -
```

## International comparison

[Request manifest](sources.json) pins the source response hashes. Save each response under its key and run build.py there to regenerate monitor.json. Live results can drift, including API response metadata. Preserve new fetches as new snapshots. The HTML embeds the aggregate values to run offline.

The OpenAlex article cohort covers publication years 2010–2019. Compare is_retracted:true with the same filters without that restriction. Country and field groups require at least 10,000 articles. Institutions start from the 55 highest-volume groups for each focus country. Restrict to education entities with matching country metadata and at least 10,000 articles. Seven missing numerator groups were queried separately. Groups overlap and are not standardized for discipline or year. A flag today can reflect a notice years later.

The [Crossref Retraction Watch](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) snapshot covers all available years. Its 75,022 notice records are not the OpenAlex numerator. Count distinct Record IDs by notice type. For journal display retain exact stripped journal labels with at least 50 retraction records. The image subset requires the exact reason tag Duplication of/in Image. No assumption that a retraction is still effective or that the authors or institutions committed wrongdoing. Coverage differs across jurisdictions and journals.

All new checks are descriptive Python computations. They are outside the Lean proof core.
