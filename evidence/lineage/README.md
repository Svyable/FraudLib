# How many people does the evidence represent?

[Interactive board](https://svyable.github.io/FraudLib/lineage/) · [Study passages, dates and denominators](downstream.md) · [Independent plot calculations](delirium.md) · [Machine-readable files](../../docs/lineage/)

The investigative unit is an **endpoint in a particular version of a report**. A citation is a lead. To confirm reuse, check the outcome, treatment arms, follow-up, article identity and the values entering the analysis. Even matching arm totals cannot establish participant identity. We publish conditional calculations, avoid investigator scores and leave unreviewed matches aggregated.

## Whose work informed this?

| Research approach | What we implemented | Check against overinterpretation |
| --- | --- | --- |
| [Tramèr and colleagues on overlapping trial reports](https://pubmed.ncbi.nlm.nih.gov/9310564/) | Align dates, group labels, counts and outcomes across languages. Bound distinct people in each synthesis. | Repeated reporting, translation and secondary analyses can be legitimate. Obtain the trial crosswalk before merging records. |
| [Steven Greenberg on tracing claims](https://doi.org/10.1136/bmj.b2680) and [Jodi Schneider and colleagues on citation context](https://doi.org/10.1007/s11192-020-03631-1) | Verify linked references, follow an estimate to the specific passage and check which numbers entered trial planning. | The protocol repeats an estimate in discussion but cites separate pilot rates for its sample size. |
| [GRIM and GRIMMER, Brown, Heathers, Anaya and Allard](https://cran.case.edu/web/packages/scrutiny/vignettes/grimmer.html) and [Analytic-GRIMMER](https://aurelienallard.netlify.app/post/anaytic-grimmer-possibility-standard-deviations/) | Use exact reachable integer moments and prove lower and upper dispersion limits in Lean. | Relax the assumed eligibility threshold and test sample and population denominators separately. |
| [Earlier FraudLib methods and credits](../citation-audit/README.md) | Carry the dated notice screen through a second citation, then replay single omissions, retraction exclusions and endpoint substitutions. | Keep stable estimates visible. Historical notices cannot by themselves explain earlier analysis choices. |

The implementations here are independent. A method credit implies no involvement or endorsement by the researchers.

## From 219,886 references to two case studies

[network.py](network.py) reuses the [pinned sampling frames and notice rules](../citation-audit/README.md). It read 4,048 version-one full texts, including 3,049 from the meta-analysis query. Two unavailable records in that search are excluded. The combined citation graph requires one normalized DOI and one PMID per linked reference and a uniquely identified target. Ambiguous DOI ↔ PMID associations are removed globally from these links. Edges into the notice catalogue retain the earlier screen's separate identifier rules.

* 598 directed links within the samples and 207 article-to-retracted-original links yield 49 distinct two-step paths from 44 sources through 35 intermediates to 32 originals. Eight paths also contain a direct citation to the same original. Ten paths have a table link on the second step. An intermediate outside the sample is invisible.
* Within the synthesis frame, 1,451 documents link at least one table bibliography entry to an unambiguous DOI and PMID pair. Of 4,646,676 unordered article pairs, 904 share at least one such reference. Deduplicate within articles before comparing. Exclusion tables count too. Missing identifiers, untagged ranges and supplements reduce sensitivity.
* Parse decimal RR, OR or HR plus two ordered 95% limits from body paragraphs, skipping tables and figures. Keep precision and normalize the measure label. Among 12,651 matches in 1,541 articles, 1,215 article pairs share at least one triple. Four share two distinct triples adjacent in the extracted sequence, which can span paragraphs.
* **Negative control.** [Spine surgery](https://pmc.ncbi.nlm.nih.gov/articles/PMC11227242/) and [breathing trials](https://pmc.ncbi.nlm.nih.gov/articles/PMC11162018/) both give RR 1.08 (1.04–1.12) followed by 1.13 (1.07–1.19) for different questions. The replay requires that collision. Numerical resemblance cannot establish a shared study.

The case selection is exploratory. We followed the [earlier cognitive endpoint case](../citation-audit/README.md) through its other endpoints and the 13 PMC versions among 17 citing records in a separate [dated search](citations.json). The corpus and this supplemental roster are different samples. Four contexts remain unresolved. Roles are manual readings. No incidence or prevalence estimate follows.

## What can be verified?

**The trial pair.** [scores.py](scores.py) checks the publisher PDF and JATS fingerprints and parses Tables 1–3. For 30 equally weighted integer scores, use deficits from 30. After each observation, an array indexed by total deficit stores bitsets of possible squared sums. Adding deficit d to a state with sum t shifts its mask left by d² into state t+d. Compare the resulting variance numerators to both closed rounding limits using integers. Brute-force small samples test every bit. [Scores.lean](Scores.lean) proves the sharp dispersion bounds used in the two baseline checks. A reported 27.6 ± 0.4 conflicts with integer scores even without a lower cutoff. The other report's 27.6 ± 3.2 passes when screening and baseline may differ.

**Table 1.** The reports give the same five printed p-values. [baseline.py](baseline.py) tests all four continuous rows under an ordinary independent, equal-variance, four-group ANOVA with 30 observations per arm and sample SDs. The published methods leave the row-specific test unclear. The categorical rows are outside this calculation.

| Field | Printed p | Reconstructed p at displayed values | Approximate p range allowing rounding |
| --- | ---: | ---: | ---: |
| Age | 0.627 | 0.00001883 | 0.000008413–0.00004046 |
| Weight | 0.782 | 0.07753 | 0.05638–0.1038 |
| Height | 0.526 | 0.1019 | 0.02013–0.2960 |
| Operating time | 0.263 | 0.0007196 | 0.0003887–0.001286 |

For means m and sample SDs s, F is 10 times the sum over six squared pairwise mean differences divided by the sum of four squared SDs. Each printed number ranges independently over half a unit of its final digit either way. These are exact rational F extrema for that box. For the maximum use the smallest SDs and maximize the convex numerator over the 16 corners. For the minimum use the largest SDs and minimize squared distances to a free center. Project the center onto each mean interval. A center equal to the average of its projections minimizes this convex objective. Enumerate the lower, free and upper cases for each group. The algorithm also covers common intersection.

For F with 3 and 116 degrees of freedom, evaluate the beta CDF by a finite series at 70-digit precision. SciPy independently checks all 12 tail areas, the midpoint F statistics and numerical minima. The ranges omit sampling uncertainty. All four published p-values are outside these ranges even after rounding the p-values. Age and operating time stay below 0.05 throughout, while weight stays above and height crosses. A different comparison, adjustment, dispersion definition or analysis set could explain differences. No conclusion about randomization or treatment efficacy follows. This ANOVA check is numerical.

**Participant counts and overlap.** [reach.py](reach.py) extracts the five endpoint lists and checks the inputs of [Overlap.lean](Overlap.lean). The least capacity satisfying all five inequalities is 195. This is a necessary condition for a distinct-person reading under the stated size ceilings. It does not identify an actual cohort size. For two sets of eligible reports of sizes A, B with K shared, if x, y reports contribute to the same endpoint, every integer overlap from max(0, x+y−(A+B−K)) to min(K,x,y) is attainable. These are report counts. [bounds.py](bounds.py) exhausts 87,637 subset pairs for 3,164 choices of margins.

**Delirium.** [audit.py](audit.py) checks two separately transcribed numerical implementations over 23 models, including all 20 single-row omissions. Lean verifies that only one whole-row deletion set reaches 4,304. Both implementations share a model and underlying publications. The full analysis and tested omissions stay on the same side of the null. Dated extraction sheets would help distinguish analysis versions. See [remaining uncertainties](delirium.md) and the [citation-by-citation review](downstream.md).

## Reproduce from the repository root

Use Python 3.12 with assertions enabled and the repository Lean toolchain. The default checks read committed data. The browser test starts a loopback server.

```sh
set -e
python3 -m pip install lxml playwright scipy
python3 -m playwright install chromium
for check in bounds network scores baseline reach audit browser; do
  python3 "evidence/lineage/$check.py"
done
bash evidence/lineage/verify.sh
```

The verification script runs named axiom checks for 23 theorems and a fresh Lean kernel replay of both modules. Lean certifies implications about the supplied inputs. It cannot verify the accuracy of the source tables, clinical definitions, or manual readings.

For full source replay install Poppler's pdftotext and allow network access. The cache holds thousands of files. Stop on hash mismatches and review any new source version separately. The [workflow](../../.github/workflows/lineage.yml) includes this as a manual job.

```sh
set -e
cache=$(mktemp -d)
python3 evidence/citation-audit/screen.py "$cache" --download
for check in network audit scores reach; do
  python3 "evidence/lineage/$check.py" --cache "$cache"
done
```

Raw source files remain with the original providers. Source replay verifies the manifests, fingerprints, table extractions, citation identifiers and generated summaries. The figure images are fingerprinted for visual comparison with the transcriptions. No personal records were used.
