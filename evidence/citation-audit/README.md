# From a citation to a change in an estimate

This work adapts five approaches in a [credited collection](../../docs/citation-audit/methods.json). Match an original article to a dated notice, look for the exact evidence in the citing paper, recompute the endpoint, then challenge that reconstruction. Each step has a different failure mode. No automatic naming, referrals or judgments about intent.

## One review, two models

In [PMC11025279 v1](https://pmc.ncbi.nlm.nih.gov/articles/PMC11025279/), the end point is postoperative cognitive dysfunction seven days after surgery. Table 1 identifies reference 16 by trial and arm sizes. The matching 2020 row in [Figure 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC11025279/figure/Fig4/) contributes 7/53 and 19/53. The [original report, Table V](https://pmc.ncbi.nlm.nih.gov/articles/PMC7444346/) matches those event counts. Its endpoint is assessed within seven days. The review labels its pooled outcome at seven days. Both [PubMed](https://pubmed.ncbi.nlm.nih.gov/32855737/) and the [publisher](https://doi.org/10.3892/etm.2024.12492) connect that report to a retraction. The review was received 18 March 2023. The journal notice is dated 19 March 2024, before acceptance on 10 April and online publication on 18 April. Dates do not tell us who knew what, when the analysis was locked, or how quickly indexes updated.

| Assumption | All seven rows, RR (95% CI) | Omit reference 16 | Effect p before → after |
|---|---|---|---|
| Random effects, Figure 4 | 0.605 (0.382–0.958) | 0.662 (0.408–1.075) | .032 → .096 |
| Common effect, Figure 9 | 0.651 (0.502–0.844) | 0.714 (0.541–0.941) | .0012 → .0168 |

The first interval comes to include 1. Both point estimates remain below 1. The paper's own leave-one-out graphic, Figure 13, is labeled fixed effects. It answers a different question from re-estimating the random-effects model. This exercise cannot establish the clinical effect or the appropriate choice of model.

**A second ambiguity.** The [subgroup text](https://doi.org/10.1186/s40001-024-01838-z) prints p = .03 next to the regional subgroup estimate 0.84 (0.60–1.19). In [Figure 9](https://pmc.ncbi.nlm.nih.gov/articles/PMC11025279/figure/Fig9/) the effect test gives Z = 0.96, p = .34. The between-row heterogeneity test gives Q = 4.99 on one degree of freedom, p = .03. The two probabilities are reproducible (0.33834 and 0.02552). The prose may refer to heterogeneity. Clarifying the test would resolve the ambiguity. Neither probability is an interaction test.

**Dependence.** Table 1 and the review text identify two assessments from reference 17, both with arms of 25. The [original trial, Methods and Table 3](https://www.sciencedirect.com/science/article/pii/S111018491400035X) confirms both tests were administered to the same 50 people. At one week Stroop gives 2/25 versus 10/25 and Montreal gives 6/25 versus 5/25. Seven rows represent six references. Totals of 338 and 352 sum contributions. The reported total of 690 includes 50 repeat contributions from these two rows alone. This does not prove all other people are distinct. With only the first assessment retained, the random-effects p moves from .021 to .068 after removing reference 16. With only the second it goes from .071 to .198. These alternatives expose dependence on endpoint choice. A defensible reanalysis needs the prespecified measure and within-study dependence. These exploratory variants are neither multiplicity-adjusted nor treatment recommendations. A retraction does not tell us which data, if any, are incorrect.

### Partial identification when the same people take two tests

[paired.py](paired.py) asks an explicitly hypothetical question. What if only one row is contributed by reference 17, with an event defined as meeting **either** criterion? We change only that trial and hold every other row fixed. This new composite is not a validated endpoint or a correction to the paper. A different clinical definition could change the answer.

In an arm of n people, let a and b pass the two event thresholds. The possible union counts u are exactly the integers from max(a,b) through min(n,a+b). The corresponding counts for both, first only, second only and neither are a+b−u, u−b, u−a and n−u. Lean proves both directions and specializes to the two arms in `pairedRange`. The unknown joint event counts allow all 3 × 6 combinations. Enumerating by intersections independently checks the bounds. For each combination two numerical implementations recalculate estimates under both models, before and after omission of reference 16.

| Model | Range of upper 95% endpoints with ref. 16 | Without ref. 16 | Intervals including 1 after omission |
| --- | --- | --- | ---: |
| Random effects | 0.89676–0.97266 | 1.00244–1.08045 | 18 of 18 |
| Fixed effect | 0.81803–0.88502 | 0.90795–0.99728 | 0 of 18 |

All point estimates stay below 1. These ranges are extrema of model-specific interval endpoints, not new confidence intervals. The nearest cases are close to 1. The 18 possibilities have no assigned probabilities. They share data and are not independent trials. Lean checks feasibility. The intervals use numerical arithmetic.

## Reconstruction

The [seven transcribed rows](figure4.csv) are in figure order. Compare [binary floating-point](pool.py) with the [separate decimal transcription and calculation](replica.py) at 60 digits, including a normal integral by power series. These share the source images and estimator. They are not independent participant data, external peer review, or an execution of the authors' software. The code follows the [Cochrane statistical algorithms](https://documentation.cochrane.org/revman-kb/files/210600101/210600103/1/1654774257333/Statistical_methods_in_revman.pdf) for Mantel–Haenszel (MH) risk ratios and a moment estimate for between-study variance.

For events a and b out of n and m, N = n + m, define R = Σ am/N and S = Σ bn/N. The fixed RR is R/S with log variance Σ[(a+b)nm−abN]/N² divided by RS. Use y = log(am/bn) and w = 1/(1/a−1/n+1/b−1/m). Center Q = Σ w(y−log(R/S))² at MH. For k rows, τ² = max(0,(Q−k+1)/(Σw−Σw²/Σw)). The random estimate averages y using u = 1/(1/w+τ²), with standard error 1/√Σu. Use two-sided normal tests and 95% log intervals. Recompute weights after every omission. Only positive interior counts are supported.

[Lean](Influence.lean) proves the sharp budget for a strict sign change in a sum of sorted integer contributions. With at most k deletions the largest removable sum is the sum of positive terms in the first k slots. An actual sublist attains it. Orient the original sum positively, then test whether the removable sum strictly exceeds it. Here multiplying ±(am−bn)/N by a common denominator preserves the MH sign test for nonempty subsets. With D = 246, four row deletions are necessary and sufficient, or three further deletions after omitting row 5. This counts rows, not distinct trials. It is a worst-case property of the **fixed** point estimate, unrelated to the number of omissions needed to cross a significance threshold. Python checks all 127 nonempty subsets and compares the exact vectors in the source. Lean verifies the integer implications only.

A [35-row historical benchmark](benchmark.md) tests the opposite movement across the interval threshold and handles a correction notice separately.

## How the screen works

[Open the interactive audit](https://svyable.github.io/FraudLib/citation-audit/) · [Coverage and fingerprints](../../docs/citation-audit/coverage.json) · [Input rows and reconstructions](../../docs/citation-audit/results.json)

We adapted the bibliography screen behind [Feet of Clay](https://dbrech.irit.fr/pls/apex/f?p=9999:31), notice identity principles from [NISO CREC](https://www.niso.org/publications/rp-45-2024-crec), [Schneider and colleagues’ study](https://doi.org/10.1007/s11192-020-03631-1) and [context annotations](https://doi.org/10.13012/B2IDB-3331845_V2) and the effect sensitivity question in [VITALITY](https://pubmed.ncbi.nlm.nih.gov/40268307/). FraudLib uses [Crossref and Retraction Watch](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/) metadata. The [15-project guide](../../docs/citation-audit/methods.json) separates five direct influences from ten avenues for further work. These are original implementations with limited scope, including first-generation citations only. No claims of full replication, formal standards compliance or endorsement.

On 30 December 2026 the [Europe PMC search](https://europepmc.org/RestfulWebService) below returned 3,051 MED records on four cursor pages, all with distinct PMCIDs. The manifests [1](frame1.tsv), [2](frame2.tsv), [3](frame3.tsv) preserve the order, grouped for replay. Two version-one XML requests returned 404. The frame has no overlap with the [existing 999-record measurement sample](../measurement/README.md). We processed 4,048 version-one JATS files. Re-querying a live service can yield a different frame. The sample is selective and English terms miss other spellings and languages.

```
OPEN_ACCESS:Y AND HAS_FT:Y AND PUB_TYPE:"Meta-Analysis" AND TITLE:"randomized" AND FIRST_PDATE:[2020-01-01 TO 2025-12-31]
```

| Population | Articles read | Back-matter references | Matched references | Citing articles | Explicit table links | Notices before / after online publication / uncertain |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Meta-analysis search | 3,049 | 157,774 | 186 | 158 | 46 | 95 / 85 / 6 |
| Measurement search | 999 | 62,112 | 21 | 19 | 1 | 12 / 9 / 0 |
| Combined | 4,048 | 219,886 | 207 | 177 | 47 | 107 / 94 / 6 |

1. Normalize structured DOI wrappers, case and nonzero PMIDs. Match against original identifiers in the [29 December database export](https://gitlab.com/crossref/retraction-watch-data/-/tree/c29e8d8790038536954bad885ab7a6227262c24c) (75,037 records, 69,536 retractions). A unique retraction with one agreeing identifier suffices if none conflict. Both identifiers agreed for 194 matches. No fuzzy title joins. The 29,879 references without usable identifiers are outside the reach of the screen.
2. Separate notice-only citations and other editorial actions. Hold multiple hits, mixed identifiers, competing records including reinstatements and conflicts for review. This conservative choice can miss retractions. Index omissions, metadata errors and version changes remain possible. Matching a record says nothing about why it was withdrawn.
3. Compare the recorded notice date with complete electronic publication dates. Partial, absent or conflicting publication dates, malformed notice dates and inconsistent chronology yield unknown. Missing history or ties can leave the earlier stage unresolved. No proxy from issue year or later indexing date.
4. Resolve explicit bibliography cross-references in the article body. Give precedence to table links. Text ranges, floating tables, supplements and malformed references can escape detection. Nearby English cues within a paragraph, row or caption can refer to other sources or to participant withdrawal. Counts describe reference entries. A body link, a cue and a numerical contribution are distinct observations.
5. Validate by reading the review and the publisher notice, then match the actual outcome, arm sizes and events. The review above was selected for readable tables, competing notice dates and extractable outcome counts. It is an exploratory example. We did not verify all 207 in context or evaluate clinical decisions. Do not extrapolate a sensitivity rate.

**Control for false inference.** In [PMC12602825](https://doi.org/10.1007/s10815-025-03633-z) inspect the paragraph introducing Figure 1. References 87 and 88 occur in the same discussion of exclusions. [87](https://pubmed.ncbi.nlm.nih.gov/39379573/) already had a notice. [88](https://pubmed.ncbi.nlm.nih.gov/41785717/) was excluded on other grounds before a later notice. Both trigger a local cue. Neither is pooled. Conversely, in PMC11025279 reference 35 [received a notice](https://pubmed.ncbi.nlm.nih.gov/39257388/) after publication and appears in the review's study table, yet contributes to a different endpoint. The seven-day calculation uses reference 16 only among the two matches.

## Replay

From the repository root with Python 3.12, Lean as pinned in the repository, lxml and Playwright installed, run the offline tests and a fresh kernel replay.

```sh
python3 evidence/citation-audit/benchmark.py --check
python3 evidence/citation-audit/paired.py
python3 evidence/citation-audit/audit.py
python3 evidence/citation-audit/test_screen.py
bash evidence/citation-audit/verify.sh
python3 -m playwright install chromium
python3 evidence/citation-audit/browser.py
```

The ordinary checks verify the arithmetic, independent transcription agreement, generated files, synthetic controls, aggregate totals, pinned manifests, browser and proofs. A separate full source replay fetches the frozen files outside the repository. This takes longer and depends on public source availability.

```sh
cache=$(mktemp -d)
python3 evidence/citation-audit/screen.py "$cache" --download
python3 evidence/citation-audit/sources.py "$cache"
```

The source check verifies four original-to-notice links, timing, context locators and three image digests. It does not read pixels automatically. To inspect candidate locations privately use `--local-queue` with screen.py in a cache outside the repository. To apply the screen to another v1 corpus use `--frame` with a UTF-8 TSV of PMCIDs and SHA-256 values, without headers. Output includes reference counts and a digest over sorted-key JSON-lines evidence records in source order. Keep article bodies and unreviewed queues local. Respect article licenses. When a source changes, attach a new version with the new provenance and preserve this snapshot.
