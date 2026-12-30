# Joint checks for survey measurement tables

[Interactive calculator](https://svyable.github.io/FraudLib/measurement/) · [Frozen inputs and results](../../docs/measurement/) · [Lean](Joint.lean) · [Version manifest](frame.tsv)

## What we borrowed and changed

Casey Handmer’s [error-detection directory](https://science.caseyhandmer.com/error-detection/), [audit guide](https://science.caseyhandmer.com/playbook/) §§5, 8, 10 and 12 and [figure-screen](https://github.com/CHandmer/figure-screen) motivated this pilot. The implementation is original. No external detector code, figure files, personal profiles or allegation lists are imported.

| Starting idea | FraudLib implementation | Safeguard |
| --- | --- | --- |
| Recompute measurement summaries | Item-level reconstruction plus a joint odds bound independent of the printed loadings | Preserve decimal places. Separate model assumptions from the arithmetic |
| Repeated numerical sequences | Match an ordered loading vector with its AVE and CR across distinct PMCIDs | Check versions, survey dates and shared samples first |
| Plant problems | Compare clean controls with equally sized upward and downward changes | Publish misses alongside detections |
| Evaluate consequences | Check whether uncertainty can cross a benchmark or change a decision | A benchmark is a convention, not a verdict on a study |
| Challenge the first explanation | Widen tolerances, relax residual mass, test missing items and separate estimators | Publish only selected contextual reconstructions. No named automated rankings or referrals |

## Scope of the mathematics

For k ≥ 2 aligned, standardized loadings x on a single reflective factor with unit variance, let Q = Σx² and S = Σx. With uncorrelated errors and unit weights the residual mass is E = k − Q. Average variance extracted is A = Q/(Q+E) and composite reliability is C = S²/(S²+E). See [Hair et al.](https://link.springer.com/chapter/10.1007/978-3-030-80519-7_4), [alternative reliability estimators](https://rdrr.io/cran/semTools/man/compRelSEM.html) and [AVE conventions](https://rdrr.io/cran/semTools/man/AVE.html). Require the same item set and scale. Do not substitute alpha, rho_A, critical ratios, observed-score variances, formative indicators or cross-loadings.

Both statistics increase weakly in each loading on [0,1]. For a printed decimal with d places use the closed interval ±0.5 × 10^(−d), clipped to [0,1]. Evaluate the two corners with exact fractions. The browser uses scaled integers and displays rounded endpoints. The full-unit option doubles all tolerances. Intersection is only a necessary condition. The parser rejects signed items. For example, loadings +0.8 and −0.8 can give A = 0.64 and C = 0 for an unrecoded sum. The shortcut C ≥ A then fails.

### A joint test even if the residual scale is unknown

For any common E > 0, Cauchy gives S² ≤ kQ. Therefore

    C(1 − A) ≤ kA(1 − C).

For upper AVE endpoint U and lower CR endpoint L, reject the pair if L(1−U) > kU(1−L). Equivalently the necessary item count is at least ceil[L(1−U)/(U(1−L))]. Equal loadings attain the ceiling for any A in (0,1) under the standardized model. The ceiling alone cannot certify compatibility with a given loading vector. Changing the estimator or allowing two different residual denominators can invalidate the test.

[Joint.lean](Joint.lean) proves the inequality for natural numbers representing nonnegative rational loadings after clearing denominators. E must use the same squared units as Q. It proves exclusions for three, four and five items, the six minimum-count inequalities below, and a separate conditional variance bound. The proof starts at the numerical hypotheses. The algebra above extends the inequality to real inputs. It does not prove which method a paper used.

## Worked source checks

Numerical rows are in [examples.json](../../docs/measurement/examples.json). The first two studies below came from the automatic screen. The next two were purposively selected separately. These checks compare public aggregate values. We have not obtained the authors’ model files or responses. Alternative definitions or updated tables can resolve a discrepancy. No novelty claim, accusation, clinical decision or judgment about individual competence follows.

### One pair that passes both separate checks

[Clinician survey, Appendix 1, Table 6](https://pmc.ncbi.nlm.nih.gov/articles/PMC11869421/) · [Publisher](https://doi.org/10.1186/s12913-025-12438-w)

ISQ1–4 have loadings 0.69, 0.73, 0.79 and 0.81. Reported AVE 0.57 and CR 0.85 overlap their respective marginal ranges [0.564775, 0.579875] and approximately [0.837919, 0.846138]. Yet 4 × 0.575 / (1 + 3 × 0.575) ≈ 0.844037 falls below 0.845. The gap is small. Widening the printed tolerances to a full unit removes this exclusion. Neither conventional threshold changes. The priority is to check rounding stages and the precise CR definition. The version-one [PMC PDF](https://pmc-oa-opendata.s3.amazonaws.com/PMC11869421.1/PMC11869421.1.pdf) matched the XML. PDF SHA-256 is b83325d9f009b962148e73213e6ed849533e168c09c6ec0c798e19a0cc49e14c.

### Three tables and three separate questions

[2025 adoption survey](https://doi.org/10.3389/fpubh.2025.1508716) · [Publisher PDF, pp. 4, 7–8](https://www.frontiersin.org/journals/public-health/articles/10.3389/fpubh.2025.1508716/pdf#page=7) · [Path inputs](../../docs/measurement/paths.json)

1. The instrument description specifies three items for each of seven scales. Table 4 reports pairs for PE, EE, SI, PR, BI and UB that each require **at least ten** under the common-residual formula. FC escapes this particular exclusion. Do not infer that ten items were used. The paper discusses exploratory loadings and a confirmatory analysis separately. The count test does not use the potentially mismatched loadings.
2. Table 5 gives SI and FC AVEs of 0.798 and 0.653, with square-root diagonals 0.812 and 0.893. Squared rounding intervals exclude both same-row entries. Table 4’s 0.660 and 0.798 both overlap the corresponding squared intervals. This is a direct column reconciliation question, independent of the choice of reliability coefficient. Ask which table reflects the final model.
3. Suppose Table 5 off-diagonals are the exact predictor correlations in the same standardized structural model as the four Table 6 paths into BI, with an orthogonal residual. Set the predictor diagonal to one. In PE, EE, SI, PR order, β = (0.603, 0.260, 0.373, −0.162). The fitted variance βᵀRβ is 1.099591928. Reverse PR and its three correlations together. Every product becomes positive. Subtracting 0.0005 from all ten magnitudes then gives a lower bound of 8768050528 / 2000³ = 1.096006316. This leaves no room for nonnegative residual variance. The original signed calculation is replayed independently of the sign-flipped polynomial. A separate correlation matrix from observed scores or another fitted model would break the premise. Request the standardized fitted covariance matrix and residual specification.

In Table 6, CR denotes a critical ratio. For H5, 3.070 gives a two-sided normal p of about 0.00214, consistent with two stars but above the prose’s 0.001. It remains below 0.00625, preserving the stated multiple-testing decision.

### Looking for understated results

[Environmental behavior survey, Table 2, p. 8](https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2022.979728/pdf#page=8) · [Methods](https://doi.org/10.3389/fenvs.2022.979728)

The five EW indicators imply A = 0.51586 at the printed centers. Every rounding-compatible value is above 0.50. The paper reports 0.43 and describes its values as above or near the threshold. The comparison changes a numerical benchmark, without reversing the authors’ favorable interpretation. The pair 0.43 and 0.80 needs at least six items under the joint model. Appending a hypothetical 0.10 loading produces both displayed statistics. The methods specify five, so this is a countermodel to illustrate why item membership matters. It is not a recovered response or a proposed edit.

### A useful alternative explanation

[Korean nursing self-efficacy scale, Tables 2 and 3](https://www.mdpi.com/1660-4601/18/3/1080) · [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC7908233/)

The confirmatory sample contains 218 participants. Use standardized FL and the second CR column. The exploratory group of 298 is separate. F1 and F3 report AVE of 0.51 and 0.62. The reconstructed upper endpoints are 0.384845 and 0.487785. Even the largest F1 squared loading is at most 0.497025. The upper F1 square root is below the F1–F3 correlation’s lower endpoint of 0.655. These are conditional changes to the paper’s own convergent and discriminant checks. Keeping the printed loadings but solving E = Q(1−A)/A separately per scale reproduces all three CR values to their displayed precision. That relaxation leaves the standardized model. Request the actual variance convention before interpreting the gap.

## Coverage and limitations

On 30 December 2026 we took the first page of 1,000 [Europe PMC](https://europepmc.org/RestfulWebService) results in default order for

    OPEN_ACCESS:Y AND HAS_FT:Y AND "average variance extracted" AND "composite reliability" AND FIRST_PDATE:[2021-01-01 TO 2025-12-31]

The search returned 8,737 hits, including preprints. PPR1072835 had no PMCID. The immutable input for replay is [frame.tsv](frame.tsv), 999 IDs plus SHA-256 digests for version-one PMC Open Data JATS. Different versions and future search order can differ. The sample is not random. Use of the source material is subject to each article’s license. No article bodies or participant data are redistributed.

The scanner expands spans, checks header aliases in the first three rows, rejects duplicate role columns, and requires matching AVE/CR row spans or an anchor with subsequent blank summaries. Each retained row must have one decimal loading. Ambiguous labels, separate fits, interrupted blocks, repeated subheaders and item deletions still require manual review. The 5,368 table elements include 12 grid skips. There were 231 matching headers and 831 extracted blocks in 140 records. The remaining 859 records have **unknown** status. No paper ranking or prevalence estimate is warranted.

Of 831 blocks, 254 failed at least one conditional check. The separate AVE and CR exclusions number 157 and 238. The joint check excludes 46 including one additional block. The 20 opposite-side AVE comparisons use strict interval separation at 0.50. They require review before interpretation. Only the selected examples above have case notes.

Exact ordered loading strings plus both summaries repeated across two pairs of records, four distinct blocks per pair. One links a [paper](https://doi.org/10.3389/fpubh.2025.1524985) to a [correction restoring rows](https://doi.org/10.3389/fpubh.2025.1671312). The [other](https://doi.org/10.2147/RMHP.S432153) [pair](https://doi.org/10.1080/21645515.2024.2361503) reports the same January 3–14, 2021 survey window and sample size of 505. Verify overlap before counting independent samples. Repetition is a linkage clue.

## Reproduce

From the repository root with Python 3.12 and the pinned Lean toolchain:

```sh
python3 -m pip install lxml playwright
python3 evidence/measurement/audit.py
bash evidence/measurement/verify.sh
python3 -m playwright install chromium
python3 evidence/measurement/browser.py
python3 -m http.server 8000 --directory docs
```

Open /measurement/ on localhost. For an optional exact-source replay, use a fresh local cache outside the checkout. The manual Actions workflow also supports this. Automated checks otherwise work on frozen inputs.

```sh
cache=$(mktemp -d)
python3 evidence/measurement/fetch.py "$cache" > "$cache/frame.tsv"
cmp evidence/measurement/frame.tsv "$cache/frame.tsv"
python3 evidence/measurement/audit.py --cache "$cache"
python3 evidence/measurement/screen.py "$cache"
```

Only if local review is needed, supply --local-review with a new private JSON path outside the repository. Verify the table, footnotes, formula and item count independently. Check the source version, corrections, contrary evidence and the authors’ response before escalation. Never assign intent from screen results. Propose linked corrections with a dated version, inputs and replay. No automatic contact is made.

### Calibration

Python enumerates all 1,452 boxes with two or three one-decimal loadings and checks 30,752 compatible twentieth-grid assignments. A second implementation independently checks the worked cases. The 800 deterministic synthetic hosts use 2–9 items printed to two decimals. Preserving the loadings and CR, we change the displayed AVE by ±0.01 or ±0.05. Flags are 343/800 at −0.01, 342/800 at +0.01, 800/800 in both ±0.05 groups and 0/800 for untouched examples. This does not estimate real-world specificity. It bypasses the parser. Parser controls separately exercise merged cells, ambiguous columns, missing items and signed inputs.
