# Which estimate traveled?

This is the **postoperative delirium** endpoint in [PMC11025279, version 1](https://doi.org/10.1186/s40001-024-01838-z), published 18 April 2024. The review also studied cognitive dysfunction. The two endpoints have different rows and different pooling methods.

## What the records support

The [forest plot](https://pmc.ncbi.nlm.nih.gov/articles/PMC11025279/figure/Fig3/) displays 20 rows. Arm totals sum to 4,670, also reproducible from the 20 delirium entries in Table 1. Table 2 reports 20 trials and 4,304 participants beside the 20-row estimate. The main delirium paragraph first describes 20 studies and 4,304 participants, then associates 19 trials with RR 0.54 (95% CI 0.46–0.64). The [preprint v1](https://doi.org/10.21203/rs.3.rs-2707738/v1) already contains the two trial counts in the delirium paragraph and includes the 183-per-arm row in Figure 3.

Evaluating every possible one-row omission, **only Figure 3 row 2, reference 29**, matches the prose's 19 trials, 4,304 participants and all three rounded effect numbers. The participant count alone identifies that row, as does the rounded RR and interval triple alone. The match is conditional on the transcribed counts, model and single-deletion search. It does not show anyone actually excluded reference 29. It does not give a reason to exclude it. The printed heterogeneity I² of 2% fits the full plot, whereas the 19-row reconstruction gives 6.82%. Mixed analysis versions or an editorial carryover could explain this pattern. The extraction sheet and dated analysis files could resolve it.

| Scenario | Rows | Study arm events / N | Control events / N | RR | 95% interval |
|---|---:|---:|---:|---:|---:|
| Figure 3 | 20 | 212 / 2,358 | 380 / 2,312 | 0.549013 | 0.470425–0.640729 |
| Reconstruct prose, omit 29 | 19 | 186 / 2,175 | 337 / 2,129 | 0.541993 | 0.459594–0.639165 |
| Omit 16 | 19 | 208 / 2,305 | 374 / 2,259 | 0.547144 | 0.468219–0.639374 |
| Omit 35 | 19 | 196 / 2,238 | 349 / 2,192 | 0.551902 | 0.469816–0.648329 |
| Omit both 16 and 35 | 18 | 192 / 2,185 | 343 / 2,139 | 0.549917 | 0.467441–0.646944 |
| Figure 8 subset | 18 | 195 / 2,215 | 349 / 2,170 | 0.548535 | 0.466768–0.644625 |

All confidence intervals in this table stay below one. Removing both reports with retraction notices leaves 4,324 participants by summing row denominators, **20 more** than in the narrative. Nor is this the 18-row subgroup comparison. The [anesthesia subgroup plot](https://pmc.ncbi.nlm.nih.gov/articles/PMC11025279/figure/Fig8/) omits rows 4 and 17. The 14 general and four non-general rows reproduce its arm totals, effects and heterogeneity. Mixed anesthesia or combined techniques could explain the exclusions. A sum of denominators cannot certify that all participants are distinct.

## Check the underlying outcomes

- **Reference 29.** The [original abstract, PMID 31714323](https://pubmed.ncbi.nlm.nih.gov/31714323/) describes 366 randomized knee arthroplasty patients and delirium as the primary endpoint. Review Table 1 assigns 183 to each arm. Figure 3 row 2 gives 26/183 and 43/183. The abstract does not give those event counts. The [American Psychiatric Association delirium guideline appendices, second edition](https://psychiatryonline.org/cms/asset/757db447-4059-43ad-b353-42bca1c63895/9780890428023_appendices.pdf#page=128), Figure C-8, also show those counts in the 2020 anesthetic comparison. That is secondary corroboration, not an independent check of the original records.
- **Reference 16.** [Table V of the trial](https://pmc.ncbi.nlm.nih.gov/articles/PMC7444346/) reports 4/53 versus 6/53 for delirium. The adjacent 7/53 versus 19/53 values refer to cognitive dysfunction. The [notice](https://doi.org/10.3892/etm.2024.12492) appeared on 19 March 2024, after the review's reported search cutoff of 10 February 2023 but before publication.
- **Reference 35.** [Table 2 of the trial](https://pmc.ncbi.nlm.nih.gov/articles/PMC7235357/) places controls first. In study-arm-first order its day-one counts are 16/120 versus 31/120, exactly the review's row 17. Its total over the three reported days is 20/120 versus 36/120. As a diagnostic, substituting these totals gives RR 0.552240 (0.473966–0.643441). The review's outcome definition refers to the seventh postoperative day. Neither day one nor the three-day total establishes a day-seven count. The [notice](https://doi.org/10.3389/fphar.2024.1483859) appeared on 26 August 2024, after publication.
- **Parallel evidence.** Figure C-7 of the same [APA appendices](https://psychiatryonline.org/cms/asset/757db447-4059-43ad-b353-42bca1c63895/9780890428023_appendices.pdf#page=127) lists two 2020 entries with matching labels and sample sizes. One uses 4/53 and 6/53. The other uses 20/120 and 36/120, agreeing with the *total* in the second source. Its footnote mentions two different studies from 2019. This is a manual comparison of printed rows. We did not reconstruct the APA synthesis, establish a citation path between syntheses, or assess the effect on any guideline recommendation.
- **Eligibility check.** The review specifies a non-neurosurgical population. Table 1 lists elective cranial surgery for the 80/80 row. The [original abstract](https://pubmed.ncbi.nlm.nih.gov/34101714/) confirms that setting. Ask how eligibility was applied. Omitting this row as well as 16 and 35 gives RR 0.552016 (0.467807–0.651384). Table 1 labels both the 80/80 and 23/22 rows with reference 20. The latter appears to map to [reference 21](https://pubmed.ncbi.nlm.nih.gov/34323443/) by its thoracic procedure and study label. The CSV preserves the printed number as `table_ref` and the working crosswalk as `ref`. Row numbers and counts drive the numerical reconstruction.

## Reproduction

[figure3.csv](figure3.csv) stores manual transcriptions in Figure 3 order, including the printed effect sizes, confidence limits and weights. The subgroup field records Figure 8 membership. No source image is redistributed. Run at repository root with Python 3.12.

```sh
python3 evidence/lineage/delirium.py
python3 evidence/lineage/delirium.py --json
python3 evidence/lineage/delirium.py --sources "$(mktemp -d)"
```

The optional last command fetches three XML files and two images from [PMC Open Data](https://pmc-oa-opendata.s3.amazonaws.com/PMC11025279.1/PMC11025279.1.xml). Relative keys and pinned SHA-256 values are in [delirium.py](delirium.py). It verifies Table 1 denominators against the plot transcription, conflicting narrative numbers, target event cells and image identity. The PDF, abstract and notice links above are manual cross-checks outside this automated replay.

We use the fixed Mantel–Haenszel risk ratio. For a/n and b/m, set N = n + m, R = Σ am/N and S = Σ bn/N. RR = R/S, with log variance Σ[((a+b)nm − abN)/N²] / (RS). On rows 4 and 18 one event cell is zero. We add 0.5 to all four cells in each affected two-by-two table, increasing each arm's computational denominator by one. Reported totals always use the raw counts. The pooled ratio and variance are computed as fractions. Intervals use log RR ± 1.95996398454 standard errors, then exponentiation. The two-sided effect p-value uses the normal distribution. Heterogeneity Q centers individual log ratios at log(R/S), weighted by 1/(1/a − 1/n + 1/b − 1/m). I² is expressed in percent. The program checks all 80 row-level printed numbers, both subgroup summaries, the pooled plot results and all 20 single-row omissions. These checks concern consistency and sensitivity. They do not determine clinical effectiveness, knowledge, intent or the correct analysis population.
