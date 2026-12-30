# What changes when a review omits seven trials?

This historical example tests whether a review's **point estimate changes direction** and whether its **95% interval crosses the null**. In the mortality figure below the overall risk ratio stays above one after the seven omissions. Its interval moves from including one to excluding it.

## Source and version

1. [Zarychanski et al., JAMA 2013, 309(7), 678–688](https://jamanetwork.com/journals/jama/fullarticle/1653505), [doi 10.1001/jama.2013.430](https://doi.org/10.1001/jama.2013.430). Open *Results → Mortality → Figure 2 → View Large*. The publisher image inspected was `jce130004f2.png`, printed p. 685. The two blocks of 28 and seven rows are the source of [figure2.csv](figure2.csv), in display order. Each `ref` is a bibliography number in that review. Event counts refer to deaths in the hydroxyethyl starch (HES) and comparator arms. We use the denominators printed in that figure, with no substitution from individual trial reports.
2. [JAMA correction, March 27, 2013, 309(12), 1229](https://jamanetwork.com/journals/jama/fullarticle/1672217), [doi 10.1001/jama.2013.2529](https://doi.org/10.1001/jama.2013.2529). The notice identifies Figure 2, Table 4 and online material. The article records a March 29 correction. The notice gives no cell-by-cell history. We cannot establish which changes the retrieved image incorporates.
3. The methods describe sensitivity analysis by author team. At publication, the review described the seven earlier reports (references 7 and 29–34) as unretracted. Here `excluded` means omitted in that sensitivity analysis. Current editorial status, trial validity and reasons for any later notices require separate evidence.

**Version warning.** The rendering and the mortality text give different estimates. A cached rendering, different underlying data or analysis choices could account for a difference. This is a reproducibility exercise with a known correction history. No new error, misconduct finding, treatment recommendation or change to a guideline follows.

| Scope | Figure RR (95% CI) | Mortality text RR (95% CI) | Recalculated RR (95% CI) | Two-sided p |
| --- | --- | --- | --- | --- |
| All 35 | 1.06 (1.00–1.13) | 1.07 (1.00–1.14) | 1.06043 (0.99626–1.12873) | 0.06542 |
| Retained 28 | 1.09 (1.02–1.17) | 1.09 (1.02–1.17) | 1.08768 (1.01523–1.16529) | 0.01686 |
| Excluded seven alone | 0.94 (0.82–1.09) | 0.91 (0.74–1.12) | 0.94463 (0.81537–1.09439) | 0.44808 |

The rows sum to 1,238 events among 5,391 HES participants and 1,201 among 5,489 controls. These equal the two subgroup subtotals added together. The retrieved image's bottom event line repeats the seven-row subtotal (84 and 100). We recompute totals from arm counts.

## Analysis and limits

For each independent row with counts `a/n` and `b/m`, compute log risk ratio `y = log((a*m)/(b*n))`, variance `v = 1/a - 1/n + 1/b - 1/m` and weight `w = 1/v`. Pool using `mu = sum(w*y)/sum(w)` and `se = 1/sqrt(sum(w))`. Exponentiate the mean and endpoints `mu ± Φ⁻¹(0.975) × se`. Compute the two-sided normal p-value from `abs(mu)/se`. All arms here have positive events. The script rejects zero events and invalid variances.

The caption describes random effects and Mantel–Haenszel tests. The figure displays zero between-trial variance in each block and overall. We use an inverse-variance reconstruction with that variance fixed at zero across every omission. It reproduces displayed risk ratios and intervals at printed precision. The original software, heterogeneity tests and any re-estimation of variance after omission are outside this check.

Each one-row omission is compared with its own block at full precision. Removing reference 43, 31 or 7 individually from all 35 moves the interval above one. Removing reference 53 from the retained 28 brings one back into the interval. No individual omission reverses direction in any block. The rounded lower bound of 1.00 alone cannot resolve this distinction. These 70 overlapping scenarios describe influence. They cannot justify selecting which trials to exclude or treating the threshold crossings as independent discoveries.

## Reproduce offline

Run from the repository root with Python 3.8+ and the standard library.

```sh
python3 evidence/citation-audit/benchmark.py --check
python3 evidence/citation-audit/benchmark.py
```

The default output is JSON. `source.sha256` fingerprints the exact CSV bytes, including LF line endings. It does not authenticate a publisher file. The `printed_*` columns check the independently calculated values for all 35 rows at two decimals. The code uses arm counts alone for estimation. `rows` holds those calculated effects. `scenarios` and `leave_one_out` are keyed by `all`, `retained` and `excluded`. Each omission identifies the removed reference. `threshold_change` compares inclusion of one, while `direction_change` requires strictly opposite sides of one. Tests cover pooled values, event totals, all omissions, reversed arm labels and malformed inputs.
