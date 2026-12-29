# Trial follow-up

[Observatory](https://svyable.github.io/FraudLib/observatory.html#review) · [Original age checks](../registry/) · [Papers and corrections](papers/) · [History](history/) · [NIH](nih/) · [CMS](cms/)

On 29 December 2026 the [original screen](../registry/README.md) covered completed interventional trials with first results posted in 2023–2025. The 89 trials whose absolute mean gap exceeded one year are a subset of 511 flagged by either the original mean or the within-group variance check. We searched for publications and changes for all 89, and for funding for all 511. We retain the original denominators. The additional 88 variance candidates are a separate review set.

## Two-sided bound

Write each group as a list of rational observations with mean a, count n and SD v. At any candidate total mean b, its contribution to total squared deviations is exactly

    d v² + n (a − b)²,     d ∈ {n − 1, n}.

[Dispersion.lean](Dispersion.lean) proves the identity by centering and summing deviations. It permits the SD convention to vary by row. Given closed printed intervals, use the nearest and farthest distances between each arm mean interval and the total mean interval. Use n − 1 times the lower SD squared and n times the upper SD squared for the within-group component. Sum the resulting lower and upper bounds and compare to the total's own squared-deviation interval. SD lower limits are clipped at zero. Strict separation is impossible if the arms partition the same observations with equal weights. Overlap is inconclusive because the extremes may require different choices for b.

| Cohort | Total SD too small | Total SD too large | Either | Remain with ±0.5 years for every mean and SD |
| --- | ---: | ---: | ---: | ---: |
| All 3,906 eligible tables | 243 | 94 | 337 | 116 |
| Already in the 511 | 213 | 36 | 249 | 88 |
| Of those in the 89 | 44 | 8 | 52 | 31 |
| Additional tables | 30 | 58 | 88 | 28 |

The primary allowance is a half-unit in the last displayed decimal place. The union has 599 studies. A different denominator, unreported missing values, clusters, role-specific measurements, standard errors, transformations or transcription errors can explain an apparent contradiction. Two of the additional upper flags have corresponding published SDs consistent with missing decimal points. Another paper explicitly identifies its spreads as standard errors. The checks cannot determine responsibility, intent, safety or scientific priority.

## Proof and reproduction

- Six closed examples in [Dispersion.lean](Dispersion.lean) rule out any rational lists meeting the encoded rows. Four use the wider half-year stress test. Inputs use hundredths of years. Each statement quantifies over the observations, with no assumption that the source used this model.
- [Margins.lean](Margins.lean) verifies 89 absolute mean gaps above one year and 30 lower plus 58 upper separation ratios above one. These are comparisons of the supplied numerators and denominators. Python ties the certificate to [mean frequencies](../registry/margins.tsv) and [variance ratios](screen.json). The kernel does not validate extraction or authenticate a paper.
- From the repository root, run the commands below. The independent fresh replays cover both modules. The axiom check allowlist is propext, Classical.choice and Quot.sound. All public checks run without downloading identified data. For a private replay pass a directory containing Baseline.json and Review.json as the argument to screen.py. The former contains exact count and decimal strings from the original registry capture, the latter the original 511 study IDs and wide-screen flags. The supplemental clinical and article comparisons require source review.

```sh
bash observatory/followup/verify.sh
python3 -B observatory/followup/screen.py
python3 -B observatory/followup/test_screen.py
python3 -B observatory/followup/build.py
```

Keep identifiers and individual review notes private. Aggregate checks cannot establish whether an original observation was recorded correctly. See the [evidence standard](../../EVIDENCE.md).
