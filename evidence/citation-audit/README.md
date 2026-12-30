# From a citation to a change in an estimate

This work adapts five approaches in a [credited collection](../../docs/citation-audit/methods.json). Match an original article to a dated notice, look for the exact evidence in the citing paper, recompute the endpoint, then challenge that reconstruction. Each step has a different failure mode. No automatic naming, referrals or judgments about intent.

## One review, two models

In [PMC11025279 v1](https://pmc.ncbi.nlm.nih.gov/articles/PMC11025279/), the end point is postoperative cognitive dysfunction seven days after surgery. Table 1 identifies reference 16 by trial and arm sizes. The matching 2020 row in [Figure 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC11025279/figure/Fig4/) contributes 7/53 and 19/53. Both [PubMed](https://pubmed.ncbi.nlm.nih.gov/32855737/) and the [publisher](https://doi.org/10.3892/etm.2024.12492) connect that report to a retraction. The review was received 18 March 2023. The journal notice is dated 19 March 2024, before acceptance on 10 April and online publication on 18 April. Dates do not tell us who knew what, when the analysis was locked, or how quickly indexes updated.

| Assumption | All seven rows, RR (95% CI) | Omit reference 16 | Effect p before → after |
|---|---|---|---|
| Random effects, Figure 4 | 0.605 (0.382–0.958) | 0.662 (0.408–1.075) | .032 → .096 |
| Common effect, Figure 9 | 0.651 (0.502–0.844) | 0.714 (0.541–0.941) | .0012 → .0168 |

The first interval comes to include 1. Both point estimates remain below 1. The paper's own leave-one-out graphic, Figure 13, is labeled fixed effects. It answers a different question from re-estimating the random-effects model. This exercise cannot establish the clinical effect or the appropriate choice of model.

**A second ambiguity.** The [subgroup text](https://doi.org/10.1186/s40001-024-01838-z) prints p = .03 next to the regional subgroup estimate 0.84 (0.60–1.19). In [Figure 9](https://pmc.ncbi.nlm.nih.gov/articles/PMC11025279/figure/Fig9/) the effect test gives Z = 0.96, p = .34. The between-row heterogeneity test gives Q = 4.99 on one degree of freedom, p = .03. The two probabilities are reproducible (0.33834 and 0.02552). The prose may refer to heterogeneity. Clarifying the test would resolve the ambiguity. Neither probability is an interaction test.

**Dependence.** Table 1 and the review text identify two assessments from reference 17, both with arms of 25. Seven rows represent six references. Totals of 338 and 352 sum contributions, not verified distinct participants. With only the first assessment retained, the random-effects p moves from .021 to .068 after removing reference 16. With only the second it goes from .071 to .198. These alternatives expose dependence on endpoint choice. A defensible reanalysis needs the prespecified measure, any cohort overlap and within-study dependence. These exploratory variants are neither multiplicity-adjusted nor treatment recommendations. A retraction does not tell us which data, if any, are incorrect.

## Reconstruction

The [seven transcribed rows](figure4.csv) are in figure order. Compare [binary floating-point](pool.py) with the [separate decimal transcription and calculation](replica.py) at 60 digits, including a normal integral by power series. These share the source images and estimator. They are not independent participant data, external peer review, or an execution of the authors' software. The code follows the [Cochrane statistical algorithms](https://documentation.cochrane.org/revman-kb/files/210600101/210600103/1/1654774257333/Statistical_methods_in_revman.pdf) for Mantel–Haenszel (MH) risk ratios and a moment estimate for between-study variance.

For events a and b out of n and m, N = n + m, define R = Σ am/N and S = Σ bn/N. The fixed RR is R/S with log variance Σ[(a+b)nm−abN]/N² divided by RS. Use y = log(am/bn) and w = 1/(1/a−1/n+1/b−1/m). Center Q = Σ w(y−log(R/S))² at MH. For k rows, τ² = max(0,(Q−k+1)/(Σw−Σw²/Σw)). The random estimate averages y using u = 1/(1/w+τ²), with standard error 1/√Σu. Use two-sided normal tests and 95% log intervals. Recompute weights after every omission. Only positive interior counts are supported.

[Lean](Influence.lean) proves the sharp budget for a strict sign change in a sum of sorted integer contributions. With at most k deletions the largest removable sum is the sum of positive terms in the first k slots. An actual sublist attains it. Orient the original sum positively, then test whether the removable sum strictly exceeds it. Here multiplying ±(am−bn)/N by a common denominator preserves the MH sign test for nonempty subsets. With D = 246, four row deletions are necessary and sufficient, or three further deletions after omitting row 5. This counts rows, not distinct trials. It is a worst-case property of the **fixed** point estimate, unrelated to the number of omissions needed to cross a significance threshold. Python checks all 127 nonempty subsets and compares the exact vectors in the source. Lean verifies the integer implications only.

A [35-row historical benchmark](benchmark.md) tests the opposite movement across the interval threshold and handles a correction notice separately.
