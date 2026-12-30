# Recovering missing results from published summaries

[Interactive reconstruction](https://svyable.github.io/FraudLib/reconstruction.html) · Evidence review on 2026-12-30

These are mathematical and reporting checks. They give no finding about intent, fraud, clinical action or the integrity of individual researchers. The cases were selected for impact and testable redundancy. They are not a random sample or a prevalence estimate. A model conflict can come from layout, errors elsewhere, missing data, different estimators or other unreported choices.

## What is new here?

The main contribution is a way to adjudicate conflicting signs without trusting the disputed t statistics. A second method hides an entire coefficient and its interval. Additional investigations reconstruct a clinical percentage and bound the size of a benchmark gain. We do not claim priority for the discrepancies. The ten opposite-sign pairs in the follow-up paper are an explicit replication of [PubBug's earlier discussion](https://pubbug.org/cases/wang-2020-mask-coefficients), including the possible p-value mix-up in the hours-at-home rows. We do not know how the table was produced.

### Reproduce

From this directory use Python 3.10 or later with assertions enabled. No network or third-party Python packages are needed for the numerical checks.

```sh
for script in wang.py same_outcome.py integer_scores.py guan.py replay_bdl.py replay_llama.py
do
  python3 -B "$script" || exit 1
done
```

Repeat with `--fetch` for each script except `integer_scores.py` (which consumes the same inputs as `same_outcome.py`) to verify the source digests and extract again. This requires Poppler's pdftotext and access to the archives. A changed source or layout should stop the replay for inspection. CI runs the frozen evidence, without live downloads. For the exact proof build, use the repository's pinned Lean and run `bash observatory/followup/verify.sh` from the root with its usual prerequisites. It includes the axiom audit and fresh kernel replay. The Pages workflow separately exercises the browser controls.

Lean verifies integer and scaled rational implications. The files contain no participant data. The mappings from papers to equations, the OLS identities, the extraction code, the numerical t quantile bracket and the synthetic examples are outside the Lean kernel. The bounds use closed intervals, allowing either choice at a rounding tie. Nothing is inferred from a compatible rounding interval alone.

## 1. Same outcome, different partitions

[Wang et al., Brain, Behavior, and Immunity, DOI 10.1016/j.bbi.2020.04.028](https://doi.org/10.1016/j.bbi.2020.04.028) · [Table 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC7153528/) · [Supplement A.3](https://pmc-oa-opendata.s3.amazonaws.com/PMC7153528.1/mmc1.docx) · [Proof](SameOutcome.lean) · [Replay](same_outcome.py)

The Methods describe separate univariate linear regressions by survey. We require the *same* 861 unweighted depression scores in both second-survey fits, five exhaustive groups, Never as baseline, an intercept, ordinary homoskedastic SEs within each fit and nearest rounding. If these conditions fail, withhold the sign determination. The two residual mean squares need not coincide.

The DOCX has counts, chi-square statistics and p-values. It does not contain the underlying regression output. In order Always, Most, Sometime, Occasionally, Never, the cell inputs are

| Survey 2 partition | A.3 counts | Table 4 depression B | t used to force signs |
|---|---|---|---|
| Mask | 630, 161, 45, 16, 9 | ±1.05, ±0.85, ±0.91, −0.93, 0 | Occasionally −2.31 |
| Washing after touching contaminated objects | 636, 177, 28, 11, 9 | −1.17, −0.99, −0.95, −0.67, 0 | Sometime −2.58 |

The first three mask signs are unknown in the test. Let S be the between-group sum of squares, E the residual mean square and T the centered sum of squares of the outcome. Compute

- S = Σ over i < j of nᵢ nⱼ (bᵢ − bⱼ)² / N.
- E = (bᵢ/tᵢ)² / (1/nᵢ + 1/n₀) from one non-reference row per partition.
- T = S + (N − 5) E, invariant to the grouping.

Give each printed number a radius of 0.005 except the exact reference zero. In the mask fit E ≥ (185/463)² × 144/25. In the wash fit E ≤ (191/515)² × 252/37 and S < 20. Together these force S for masks below 36. A positive Always alone contradicts this via its distance to Occasionally. With Always negative, either other positive sign contradicts it via its distance to Always. `recoverThree` proves this directly.

The tighter interval calculation in Python yields T ≤ 821.457 for washing and T > 858.546 for every mask choice containing a positive sign. The all-negative choice admits T = 812.55 in both sets of summary equations. After solving for E, all eight coefficients and all eight t values round as expected if the three signs are reversed. This last check uses the three previously hidden t values. Stars are excluded. The example does not jointly reconstruct subject assignments, score grids or raw outcomes. Request the original analysis output and case inclusion rules before proposing a specific correction.

[wang.json](wang.json) stores both source digests and the follow-up scan as table, zero-based XML tr index including headers, and eight B/t tokens per row in survey order (impact, stress, anxiety, depression). A dot denotes an unavailable pair. [wang.py](wang.py) checks all 155 + 148 + 208 + 240 numeric pairs and matches each flagged line to the PDF. Two opposite signs occur in Table 1, eight in Table 4. The sign rule assumes a zero-null t test with positive SE. Four hours-at-home cells could be p-values in a t column, though neither the stars nor cross-paper category endpoints justify treating this as settled. Prior reports on these pairs receive full credit.

### Are the three sign changes sufficient?

[Integer proof](IntegerOutcome.lean) · [Independent enumeration and boundary example](integer_scores.py)

**Only if the score model allows it.** A common total sum of squares in real-valued summary equations does not settle whether both sets of summaries arise from the same integer scores. The two papers discuss DASS subscales and severity categories. We do not know the exact modeled score or transformation. This is a separate, conditional sensitivity result, not an assertion that integer coding was used.

For an integer score vector subtract a common whole number so the nine mask-reference observations sum to r in 0 through 8. This preserves the contrasts, t statistics and residuals. Within each partition let g be a group sum, n its size and Q the shifted sum of squares. With that partition's reference sum r, the coefficient is g/n − r/9. If RSS = Q − Σ g²/n over all five groups, then

t² = 856 (9g − nr)² / [9n(n+9) RSS].

The proof clears these denominators. Parity follows term by term on the whole score list. With negative signs, the four mask coefficients and just the first three mask t values force the shifted sum −379 and Q = 981. Using the same shift for washing, the four coefficients and first two t values already contradict these moments. No bounded support or exact patient scores are assumed.

The independent Python search instead normalizes the reference separately per block. It exhausts 12 mask and 14 washing group-sum choices. It then tests all eight t values and parity. To compare across different shifts it uses (S mod 861, 861Q − S²). Expressed after shifting to 0 ≤ S < 861, the surviving necessary pairs are

| Partition | (sum, sum of squares) |
|---|---|
| Mask | (482, 1084) |
| Washing | (482, 1086), (483, 1085), (483, 1087), (484, 1086) |

A single last-place edit illustrates fragility. Change the washing Always t from −3.61 to −3.62 in addition to the three sign reversals. The script checks two constructed five-by-five histograms with identical score margins on 0 through 4, the exact reported group sizes, coefficients and t rounding. Identical margins permit matching within each score, so these two blocks then admit a common integer sample. The constructed t lies between −3.61529 and −3.61528, just beyond the rounding boundary. The example only tests those two blocks. It does not identify an actual correction, reconstruct patient records or address the reported stars.

## 2. Withholding an entire cell

[Wang et al., IJERPH, DOI 10.3390/ijerph17051729](https://www.mdpi.com/1660-4601/17/5/1729) · Table 5, PDF pages 16–17 · [Proof](BlindSign.lean)

The earlier paper reports the first survey of 1,210. The later supplement independently documents the two group-size vectors in the same survey. It is not a new sample. Under the assumptions above with N = 1,210 and a conventional 95% t interval, leave out the occasional group's entire depression cell for washing after touching contaminated objects.

- R² ≤ 0.0125 implies 79 S ≤ 1205 E. Always has half-width ≤ 0.435. A critical value ≥ 1.95 gives E ≤ (0.435/1.95)² / (1/806 + 1/18). Hence S ≤ 13.365.
- If occasional B ≥ 0, just five nonnegative pair contributions give S ≥ (806×283×0.11² + 806×55×0.525² + 283×55×0.405²)/1210 > 14.488. No constraint on the 66-person group's coefficient is needed.

The printed +0.24 conflicts with the forced negative sign. Its interval centers on −0.24. The follow-up reports +0.24* with t = −0.92. A synthetic summary with −0.24 instead matches the other three coefficients, eight endpoints, R², adjusted R² and all four later t statistics. A conventional two-sided significance star for this cell is still incompatible.

Separately, washing immediately after coughing, rubbing the nose or sneezing has anxiety R² 0.22 and adjusted R² 0.019. Using 1205(1−adjusted) = 1209(1−R²), the latter implies R² between 0.0217473 and 0.0227441. A synthetic fit with R² displayed as 0.022 works. These checks assume a t critical value in [1.9619346, 1.9619347] only for the two synthetic examples (0.975 quantile, 1205 df). See [Reconstruct.lean](Reconstruct.lean) for the adjusted R² exclusion, the sign identity and the next two cases.

## 3. Clinical percentage and diabetes count

[Guan et al., ERJ, DOI 10.1183/13993003.00547-2020](https://publications.ersnet.org/content/erj/55/5/2000547) · [Source receipt](guan.json) · [Replay](guan.py)

Table 1 shows invasive ventilation in 31/399 (1.6%) with at least one comorbidity. Subtraction from the full cohort gives (50−19)/(1590−1191). Table 2 sums to (17+14)/(269+130). Both equal 31/399, rounding to 7.8%. No integer count over 399 rounds to 1.6%. The group without comorbidities has 19/1191, consistent with 1.6%. These two routes are checks within one report. They do not independently validate patient records.

The results twice give 30 diabetes cases and 8.2%. Table 3 gives 130, with 1,460 noncases. That split matches both the percentage and cohort size. The adjusted analyses were not rerun. Seek the underlying frequency table and any correction history.

## 4. A bounded gain and a withheld control

[Li et al., CVPR 2019, Table 2](https://openaccess.thecvf.com/content_CVPR_2019/papers/Li_Bidirectional_Learning_for_Domain_Adaptation_of_Semantic_Segmentation_CVPR_2019_paper.pdf#page=7) · [Evaluation code](https://github.com/liyunsheng13/BDL/blob/a0e5821f79cf4cec85ef866e2cc3c8c60f6c3098/evaluation.py#L74-L83) · [Receipt](bdl.json) · [Replay](replay_bdl.py)

For all 19 finite classes from a common run, the public code's nanmean gives an equal-weight mean. The first-round M1 and M2 class totals are 892.0 and 893.7. With nearest-tenth rounding of each input, the change lies in [−1/95, 18/95] points. The two reported means require [0.30, 0.50]. Five other rows pass, including the final 48.5. A single hypothetical swap in wall, fence or traffic sign could reconcile the pair. There is no evidence for a specific swap. Different runs or aggregation rules should be checked against logs.

[Llama 2, Table 7](https://arxiv.org/pdf/2307.09288#page=12) is a [negative control](replay_llama.py). All four complete rows fail equal weighting. Weights proportional to (13, 12, 13, 4, 23, 6) reproduce every displayed average. These are constructed weights, unrelated to any claim about actual evaluation counts. Withhold a finding.

## Recognition and limits

The search on 2026-12-30 covered DOI and value combinations, correction metadata and selected public discussions. The original Wang, follow-up and Guan papers had 5,011, 1,584 and 2,320 Europe PMC citations respectively at lookup. Li had 797 in the OpenAlex snapshot. Citation counts vary by index and time. They informed selection only.

- [Earlier direction discussion](https://pubbug.org/cases/wang-2020-distress-direction), [related review](https://pubbug.org/cases/xiong-2020-risk-factor-review), [ScienceAudit record](https://scienceaudit.ai/paper/paper-574b0223dc5102ef), [MDPI history](https://www.mdpi.com/1660-4601/17/5/1729/notes) and [follow-up discussion](https://pubbug.org/cases/wang-2020-mask-coefficients) were checked. A [PubPeer thread](https://pubpeer.com/publications/595C56D24604E72AC6DED95448B201) could not be read. We found no earlier sign recovery using the two partitions in the material reviewed.
- The Guan receipt records the six linked comments examined, queries, correction checks and an inconsistent search snippet. The archived PDF and XML both display 1.6%.
- [Errata Hunt](https://errata-hunt-site-a23432.gitlab.io/index.html) entry 33 concerns a different bicycle-score discrepancy. A search of the [BDL project](https://github.com/liyunsheng13/BDL/issues?q=is%3Aissue) did not locate the two-row contrast above.

Earlier notices or corrections could have been missed. Original output, inclusion flags, code versions or counterexamples to the stated premises would materially change the interpretation. No referral or misconduct classification is made.
