# Crosscheck · Four published number trails

Review snapshot, 30 December 2026. [Interactive desk](../../docs/crosscheck/) · [Inputs](inputs.json) · [Source fingerprints](hashes.json) · [Exact replay](replay.py) · [Evidence standard](../../EVIDENCE.md)

These investigations address printed aggregates. Each result assumes the specified denominator, metric and precision. Alternative inputs below are sensitivity tests. No author intent, revised patient record, clinical advice or change to a paper's main conclusion follows from these calculations.

## How much weight could the disputed task have?

In [Generate to Adapt, CVPR 2018, Table 2](https://openaccess.thecvf.com/content_cvpr_2018/papers/Sankaranarayanan_Generate_to_Adapt_CVPR_2018_paper.pdf#page=6) ([v4](https://arxiv.org/pdf/1704.01705v4#page=6)), the Office-31 DDC central accuracies are 75.6, 76.0, 98.2, 76.5, 62.2 and 61.5 percent. They total 450.0, giving an equal-weight mean of 75.0. The printed 78.3 misses by 3.3 percentage points. Allowing 0.05 point each way at every input and output still leaves a 3.20-point gap. The ± estimates measure run variation. The other eight central rows pass this same check.

[Joint Adaptation Networks, ICML 2017, Table 1](https://proceedings.mlr.press/v70/long17a/long17a.pdf#page=7) ([v2](https://arxiv.org/pdf/1605.06636v2#page=7)) has the same five other DDC centers, dispersions and average, with 96.0 for DSLR → Webcam. This changes the comparison with 97.9 from 21.9 to 1.9 points. It reconciles the mean and leaves the winner unchanged. Holding the other displays fixed, 95.2 through 96.4 could fit under inclusive ties. The calculation cannot identify the correct field or the direction of any reuse.

**Can nonuniform weights explain it?** Yes, but a common nonnegative set of weights across all nine rows must assign DSLR → Webcam at most **1,339,629 / 251,569,478**, about 0.532509% of the total. Equal task weights give 16.667%. This is a sharp bound under closed rounding intervals.

For each row let r be the printed average times the sum M of the six masses, minus the weighted sum of the centers, in tenths. Each side can shift by M/2, so overlap requires |r| ≤ M. Conversely, shift every center by r/(2M) and the average by its negative. The two sides agree.

The signed combination of residuals uses coefficients 28,897,258 for DDC, 673,782 for RTN, −2,944,092 for TCA, −15,522,557 for GFK and −13,170,025 for JAN. Subtracting M times the sum of their absolute values leaves exactly 22 times (251,569,478 × DSLR→Webcam mass − 1,339,629 × M), which is nonpositive. [Average.lean](Average.lean) proves the bound and an attaining integer witness. [replay.py](replay.py) independently checks every column of the certificate and verifies a strictly interior example. This bound need not apply to row-specific weights, different metrics or reporting across different runs.

## A symptom row across three documents

[ACCORD, NEJM 2010, Table 2](https://www.nejm.org/doi/pdf/10.1056/nejmoa1001286#page=7) prints 217/501 (44.3%) for dizziness on standing versus 188/467 (40.3%). The crude fractions are 43.3134% and 40.2570%. The gap is about 3.06 points, compared with 4.0 from the printed labels. The [2015 Australian guideline, Table 3, p. 22](https://extranet.who.int/ncdccs/Data/AUS_D1_National%20Evidence-based%20Guideline%20on%20Secondary%20Prevention%20of%20Cardiovascu....pdf#page=26) reprints the row. A [2019 systematic review, Table 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC6784853/) already lists 43.3%. No priority claim is made for this percentage.

| Intensive group | Nearest tenth | Two-sided Fisher p against 188/467 |
|---|---:|---:|
| Printed 217/501 | 43.3% | 0.36143547 |
| Keep 501 and require 44.3% | 222/501 → 44.3% | 0.21634896 |
| Keep 217 and require 44.3% | 217/490 → 44.3% | 0.21419845 |

[Proportion.lean](Proportion.lean) proves both one-field alternatives are unique for crude fractions and a fixed display precision. Python sums hypergeometric masses no larger than the observed mass using exact integers. The first test reproduces the printed p of 0.36. The paper lists multiple tests, so this is corroboration only. The clinical endpoint, records and recommendations were not reassessed.

## One score reported in six papers

[CTW1500, v1, Table 2](https://arxiv.org/pdf/1712.02170v1#page=8) reports whole-set SegLink recall 40.0, precision 42.3 and harmonic mean 40.8. The preprint describes a reimplementation. Its [contemporaneous evaluator](https://github.com/Yuliang-Liu/Curve-Text-Detector/blob/09016a5b6219d26c07c8733d955926406d5eb4b6/lib/datasets/text.py#L250-L258) and [cumulative counts](https://github.com/Yuliang-Liu/Curve-Text-Detector/blob/09016a5b6219d26c07c8733d955926406d5eb4b6/lib/datasets/voc_eval.py#L379-L389) support a pooled score of 2PR/(P+R). We did not recover this particular run.

The possible harmonic means are approximately 41.067822–41.167900%, while the printed band is 40.75–40.85%. [Harmonic.lean](Harmonic.lean) proves separation even with ±0.1 point allowed independently in all three fields. CTD + TLOC passes. Averaging per-image F scores is a different metric. The executable control shows why such cases must be withheld.

The same figures occur in [TextSnake v2, Table 2](https://arxiv.org/pdf/1807.01544v2#page=12), [PSENet v2, Table 2](https://arxiv.org/pdf/1903.12473v2#page=7), [DBNet v2, Table 4](https://arxiv.org/pdf/1911.08947v2#page=6), [CT, NeurIPS 2021, Table 3](https://papers.neurips.cc/paper_files/paper/2021/file/03227b950778ab86436ff79fe975b596-Paper.pdf#page=8) and [PLOS ONE 2024, Table 1](https://doi.org/10.1371/journal.pone.0302234.t001). Count one discrepancy. The PSENet asterisk explicitly points to the preprint. The PLOS + marker points to reference 42 on Dice loss, while reference 47 is the CTW preprint. This leaves its source route unresolved. The [2019 CTW journal version, Table 3](https://doi.org/10.1016/j.patcog.2019.02.002) omits this SegLink row. A recalculation from the displayed inputs does not change the winner.

## When an alternative rounding path works

[ASPREE, NEJM 2018, Tables 1–2](https://www.nejm.org/doi/10.1056/NEJMoa1803955) gives 44,007 and 44,382 person-years. With the same exposure for crude cancer mortality rates within each arm, direct nearest rounding fits 33/36 cells. A common exposure in the aspirin arm must be at least 295,000/6.75 ≈ 43,703.70 years to fit 295 at 6.7, yet at most 24,000/0.55 ≈ 43,636.36 to fit 24 at 0.6. [Exposure.lean](Exposure.lean) proves this incompatibility for every positive rational exposure.

Rounding half up at one extra decimal before the displayed precision fits all 36 cells. It takes aspirin lung 1.249801 through 1.25 to 1.3, placebo lung 1.149115 through 1.15 to 1.2, and aspirin hematologic 0.545368 through 0.55 to 0.6. These are rates per 1,000 person-years. The 17 components sum to each arm's cancer count. This reconstruction does not establish the original pipeline.

Table 1 separately pairs 227/9,589 with 2.3%. Direct and staged rounding give 2.4%. Two other calculations return 2.3%. [Supplement S5](https://www.nejm.org/doi/suppl/10.1056/NEJMoa1803955/suppl_file/nejmoa1803955_appendix.pdf#page=26) excludes five placebo registry-only deaths, and 222/9,589 rounds to 2.3%. Subtracting the remaining displayed causes from 5.2% also yields 2.3%. Neither alternative is established. No hazard ratios were recomputed.

## Finding a lead and deciding whether to withhold it

[cohort.tsv](cohort.tsv) freezes the first page of Europe PMC results for each of three ISSNs in order, 0028-4793, 0140-6736 and 0098-7484. The query template was `ISSN:0028-4793 AND PUB_TYPE:"Randomized Controlled Trial" AND IN_PMC:Y sort_cited:y`, pageSize 500, source MED with a PMCID and DOI. This returned 500, 443 and 500 records. The sample is selective. Of 1,443 distinct records, 1,087 version 1 XMLs were obtained from the PMC open data bucket. Dashes record 356 unsuccessful retrievals. A failure says nothing about the work.

The parser looks for literal count/denominator (number) cells with or without a percent sign. It accepts decimal points and middle dots, drops cells with superscripts or cross-references, rejects zero denominators and out-of-range inputs, and accepts both rounding ties. It cannot classify metrics from syntax. Of 12,402 matches across 550 tables in 363 reports, 310 cells in 70 reports fail a hypothetical crude percentage check. **These are raw arithmetic leads.** Eight received labels in [review.tsv](review.tsv) using the PMCID, one-based table/row/cell positions in the XML traversal and the entire numeric tuple. The other 302 are unclassified. No prevalence estimate, ranking or outreach is warranted.

- The largest numerical gap is a [person-time row](https://pmc.ncbi.nlm.nih.gov/articles/PMC3076221/). Four cells report a sample size in parentheses.
- The [AQUAMAT archive](https://pmc.ncbi.nlm.nih.gov/articles/PMC3033534/) contains 2316/2695. A [2011 correction](https://pmc.ncbi.nlm.nih.gov/articles/PMC3081095/) gives 316/2695, which fits 11.7%.
- The [AURA3 manuscript](https://pmc.ncbi.nlm.nih.gov/articles/PMC6762027/) gives 1/24 (2%). The [journal, Table 2](https://www.nejm.org/doi/pdf/10.1056/NEJMoa1612674?articleTools=true#page=9) gives 1/44 (2%), which fits.
- The PANORAMIC 5/28 control was [previously reported](https://academicaudit.site/audits/clin-pmc9779781/). ACCORD is the reviewed symptom row.

The four investigations were purposefully selected. Only ACCORD also appears as a reviewed match in the literal-fraction scan. Prior checks included searches for article IDs, table labels, numbers and corrections, [Academic Audit](https://academicaudit.site/audits/) and [AI Village Errata Hunt](https://errata-hunt-site-a23432.gitlab.io/). The last source already covers the XLM-R average swap and JAN/CDAN baseline averages, which were excluded. The scope is limited to accessible material. Earlier recognition elsewhere remains possible.

## Reproduction

Run from this folder with the repository Lean toolchain, Python 3.11+ with assertions enabled, and Chrome with Playwright for the browser checks. Only source recovery requires network access after dependencies are installed. Keep the cache outside the checkout.

```sh
python3 -B replay.py
bash verify.sh
python3 -B browser.py
python3 -B sources.py /tmp/crosscheck-cache --fetch
python3 -B screen.py /tmp/crosscheck-cache --fetch
```

The source check uses Poppler pdftotext with layout preservation. It checks hashes, selected XML aggregates and PDF rows against the inputs. The eight PDF hashes refer to the downloads at collection time. For arXiv, the version on the first page must match the pinned version. A changed file stops replay. Publisher links, corrections, the guideline, supplementary tables, review and code context were inspected manually. These are separate from byte checks. Repeating the last two commands without `--fetch` verifies a populated cache locally. Only `--local-triage` prints unreviewed matches. Use `python3 -B replay.py --build` to rebuild the browser snapshot after an evidence revision. Serve the repository's docs directory over HTTP to use the desk.

The proofs import Init. The verification script builds fresh objects with warnings fatal, audits every theorem for standard axioms and runs leanchecker on all four modules in one fresh environment. Extraction, source interpretation, Fisher probabilities and priority are outside the kernel claims.
