# Cityscapes benchmark trail

From the repository root run `python3 -B evidence/trails/vision/check.py`. No network or third-party packages are needed. The script checks the pinned transcription, exact arithmetic, row matches, synthetic boundary controls and the generated HTML against the template. The explicit `--write` flag regenerates the page. Retain the original inputs when adding a later version.

## Source map

- [Generalize then Adapt](https://arxiv.org/pdf/2108.11249#page=6), arXiv 2108.11249v1, [ICCV 2021](https://doi.org/10.1109/ICCV48922.2021.00696). Page 6 defines the metrics and footnote 2 defines groups. Page 7 has grouped Tables 1 and 3. Page 17 has Tables 11 and 12, numbered 5 and 6 in the [published supplement](https://openaccess.thecvf.com/content/ICCV2021/supplemental/Kundu_Generalize_Then_Adapt_ICCV_2021_supplemental.pdf#page=7). Table ordinals count data rows from one. Both main tables are transcribed for context. Group tests are restricted to Table 1 because SYNTHIA supports two class sets.
- [Uncertainty-Aware Source-Free Domain Adaptive Semantic Segmentation](https://doi.org/10.1109/TIP.2023.3295929), [peer-reviewed manuscript](https://www.pure.ed.ac.uk/ws/files/397665034/Uncertainty-Aware_LU_DOA11072023_AFV_CC_BY.pdf#page=8), PDF pages 8 and 10. We record the reported GTA [17] and Ours rows in Tables II and III. Dagger-marked reproduced rows concern separate evaluations.
- [Unpaired image to image translation for source free domain adaptation in semantic segmentation](https://doi.org/10.1038/s41598-025-05648-z), Scientific Reports 15, 23318 (2025). We record GtA, UA and Ours (UITI) from [Table 1](https://www.nature.com/articles/s41598-025-05648-z/tables/1) and [Table 2](https://www.nature.com/articles/s41598-025-05648-z/tables/2), plus relative gains from the two Cityscapes results subsections. The scope is these selected rows, not all methods.
- [Errata Hunt, item 3767](https://errata-hunt-site-a23432.gitlab.io/) previously noted 53.4 versus 53.89 for SFDASEG in [Stable Neighbor Denoising](https://arxiv.org/pdf/2406.06813). The repeated discrepancy counts once.

In `inputs.json`, later papers follow the same column order as the ICCV detailed tables. Roman II and Arabic 1 map to Table 11. Roman III and Arabic 2 map to Table 12. Labels are normalized and cross-reference numbers omitted where unambiguous. Null records a dash. The PDF hashes identify the copies checked with layout-preserving text extraction. The Nature table values were checked against publisher HTML. The replay checks the transcription, without fetching live sources or verifying predictions. For a source review compare each numerical sequence with the linked table in order, including missing cells.

## Conditions

Assume equal weight for each named class, the same evaluation for summaries and details, percentages on a 0–100 scale, and nearest rounding to one decimal. For a row of n values in integer tenths, sum S and reported mean M, the intervals are disjoint whenever |S − nM| > n. The script also checks bounded intervals at zero and 100. All ties are treated conservatively. Group checks and 13/16-class tests share inputs. The test count is a count of constraints, with no independence assumption.

The ranking contrast compares printed summaries with class-implied summaries. Variant sensitivity uses printed summaries throughout, including those that failed the arithmetic test. Neither analysis selects a corrected experimental score. Logs identifying the checkpoint, class set, run aggregation and evaluation version would help reconcile them.
