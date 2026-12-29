# Can an arm contain more variation than the entire cohort?

This extends the [baseline age check](README.md) on the same [ClinicalTrials.gov](https://clinicaltrials.gov/) data processed 29 December 2026 at 10:00:05. The registry changes daily. [Query provenance](queries.json) · [Use terms](https://clinicaltrials.gov/terms-conditions) · [Summary](variance.json)

Of 4,257 tables eligible for the mean check, 3,906 also supplied strictly positive, fixed-point standard deviations for every arm and the total. The other 351 were excluded from this extension only, including any reported zeros. This is an exploratory check of baseline reporting. Its assumptions may fail for weighted analyses, different participant sets, alternative dispersion measures or a change in how age was measured.

| Necessary condition violated | Tables | Also flagged by means |
| --- | ---: | ---: |
| One arm alone exceeds the total variation | 54 | 18 |
| Disjoint arms together exceed the total variation | 161 | 65 |

The 54 are included in the 161. The second screen contributes 96 additional tables, so the two methods together select **511 distinct tables** for review (415 + 161 − 65). The 351 untested for dispersion remain unclassified on that check. These are conditional arithmetic conflicts. Registry entry mistakes and misunderstood reporting conventions are possible. No rate of misconduct follows.

## Why this bound works

For any subset of observations, the sum of squared differences from its own mean is no larger than the sum measured around the overall mean. The omitted observations contribute nonnegative squares. This proves the one-arm bound for an actual subset. If groups are disjoint subsets, their lower bounds can also be added. The means themselves are never used in this inequality.

For each reported standard deviation take a closed interval extending half the last printed unit in each direction. For size $n_i$ and lower endpoint $l_i$, use the smallest possible within-group sum of squares $(n_i-1)l_i^2$. For total size $N$ and upper endpoint $u$, use the largest possible overall sum $Nu^2$. This covers both common SD divisors, even if groups and total use different conventions.

```math
A = \max_i (n_i-1)l_i^2, \quad
B = \sum_i (n_i-1)l_i^2, \quad C = Nu^2 .
```

Flag a single-arm conflict only for `A > C`, and a disjoint-arms conflict only for `B > C`. Equalities pass. The test is necessary only. Passing cannot confirm the dispersion figures.

## Replay

[Variance frequencies](variance.tsv) preserve the three bounds as a ratio. Multiply all by the least common multiple of their denominators, then divide by the group of three integers' greatest common divisor. Each row also includes the corresponding mean check bit and a frequency. This derived distribution omits trial IDs and does not link geographic labels to results. Offline replay checks the ratios, recounts both inequalities, and computes their overlap with the mean screen. Source extraction and cohort linkage require the original capture.

```sh
python3 -B observatory/registry/variance.py
python3 -B observatory/registry/test_variance.py
```

For full source replay, append `--capture PATH` to the first command. To extend a fresh [primary projection](README.md), use its same capture and output paths.

```sh
python3 -B observatory/registry/variance.py --capture "$scratch/capture" --output "$scratch/projection"
```

This writes only the two aggregate files to the projection. The local review file stays in the private capture directory. Recheck the current registry, denominators and group definitions before interpreting any individual table.
