# Source-bound replay of two reported contrast tests

Independent follow-up to #51–#53 (same statistical article, different examples).

**Finding kind:** source-documented statistical implementation error; separate attachment mismatch (missing context). **Intent:** undetermined. No finding of misconduct, clinical efficacy, trial conduct, or grant loss.

## Sources

Demidenko and Miller (2019), [Statistical determination of synergy based on Bliss definition of drugs independence](https://doi.org/10.1371/journal.pone.0224137), pp. 6 (Eq. 7) and 8 (Eq. 10). [S1 R code](https://doi.org/10.1371/journal.pone.0224137.s001), pp. 2–4; [S2 Daphnia data](https://doi.org/10.1371/journal.pone.0224137.s002); [S3 cell culture data](https://doi.org/10.1371/journal.pone.0224137.s003); [S4 attachment](https://doi.org/10.1371/journal.pone.0224137.s004). The five exact PDF/CSV hashes are in the replay. The paper's printed equations were visually inspected at the pinned PDF.

## Mathematical discrepancy

Under the paper's independent equal-variance normal log-response model, let $L=\sum_g c_g\bar y_g$ be the contrast numerator, $M=\sum_g\sum_j(y_{gj}-\bar y_g)^2/(\sum_g n_g-G)$ the pooled residual mean square, and $D=\sum_g c_g^2/n_g$ (the coefficients in both cases are ±1). The statistic in Eqs. 7 and 10 is $L/\sqrt{MD}$. The supplementary R computes $L/(\sqrt M D)$, i.e. the former divided by $\sqrt D$, which is not generally 1.

The independent standard-library Python implementation starts from the published CSV values, logs the observations, obtains the pooled variance and contrast, and evaluates the exact Student-t with eight degrees of freedom via the elementary integral of ((1-u^2)^3) for (u=|t|/\sqrt{8+t^2}). Independent SciPy 1.17.0 results agreed to floating-point precision. The original source reproduces both reported rounded p-values.

| Example | Sample sizes | Published-code T | Published-code two-sided p | Printed-equation T | Printed-equation two-sided p |
|---|---|---:|---:|---:|---:|
| Daphnia | 3, 4, 4 | 1.499358 | 0.172166095015 | 1.368720 | 0.208283501451 |
| Cell culture | 3, 3, 3, 3 | 1.690542 | 0.129390870123 | 1.952070 | 0.086714344170 |

Neither printed-equation two-sided p-value is below 0.05. A *prespecified* positive one-sided alternative in the cell-culture example would give 0.043357 rather than 0.064695 under the source code; do not select an alternative retrospectively or interpret this as evidence of clinical efficacy. These computations concern the published statistical model, not verification of its scientific assumptions. A parentheses/square-root implementation error is a plausible ordinary explanation.

## Separate reproducibility finding

The article labels S4 as raw mouse tumor-growth data. The downloaded S4 CSV instead contains 21 rows and the six columns Group, BKM120 (uM), Fulv (uM), and three replicates. The S1 mixed-model code reads MCF-7_April_2016.csv and assigns four variables (week, id, tv, tr). S4 therefore is not the input described by that program. The data might exist elsewhere; request the actual file before trying to reproduce the mixed-model result. No claim of missing data beyond the checked attachment or fabrication.

## Reproduction

Run `python evidence/synergy-contrast/replay.py` with Python 3 and Poppler pdftotext. It retrieves public sources, rejects hash changes, checks the precise published code and attachment schema, and reproduces all numeric comparisons. Use `--local-dir` with the five named exact files for offline replay. No source PDFs or data copied into this repository. The audit is AI-assisted and correction-friendly; all findings can be revisited on publication of revised sources.
