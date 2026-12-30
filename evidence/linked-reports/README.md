# Follow the evidence

[Open the board](https://svyable.github.io/FraudLib/reports/) · [Data](../../docs/reports/) · [Upstream roster](../../docs/evidence-map.json)

This edition of 30 December 2026 asks what a reader would miss by stopping at one paper. The cases illustrate four distinct problems chosen after inspecting sources. They cannot estimate how often conclusions change.

## What is counted

The upstream screen started with 4,465 NIH-linked trial IDs. There were 1,633 with reciprocal dated publication links and 521 with different publication years. The 159 IDs with later title cues contribute 874 links to 836 unique PubMed IDs. There are 805 single-trial, 24 two-trial and seven three-trial papers. A link can be ancillary. It does not attest that NIH paid for a particular analysis.

We preserve each trial–paper–year–role tuple. A paper can satisfy multiple tasks across trials. Counting each PMID once prevents counting the same article twice. It cannot deduplicate participants across separate articles. Before pooling any outcomes, recover the enrollment, treatment, comparator, endpoint, population and time window. Do not add longitudinal samples or reuse a control group as an independent replication.

- **metadata.json** maps a PMID to title, first listed author, journal abbreviation and [relationship, target PMID] pairs from [NLM PubMed XML](https://www.nlm.nih.gov/bsd/licensee/elements_descriptions.html). Follow each PubMed record for full credit. Title flags come from the [original screen](../recovery/), not a claim about prespecification.
- **links.json** records reciprocal links and unmatched citation strings. The prior publication-type screen found no notice records in its queue. Reading *outgoing* CommentsCorrections from the original reports finds 55 ErratumIn links on 53 papers and four UpdateIn links on four others. The query also checks for retraction, partial retraction, concern and corrected republication relationships. Of 59 links, 47 corrections and four updates have target PMIDs with matching ErratumFor or UpdateOf on a second fetch. Eight citations lack target IDs. Preserve their literal text, including possible typos. Reciprocity checks metadata within one database. It does not independently confirm the contents or importance of a correction.
- **cases.json** contains manual, source-specific readings described below. Other than the selected examples, the contents of notices remain unassessed. The board stores read markers locally by PMID and exports the filtered list, including those markers, as CSV. No telemetry or automatic referrals.

## Four checks a reader can repeat

### A version difference with a known resolution

[Brown et al., PMID 27458945](https://pubmed.ncbi.nlm.nih.gov/27458945/) · [JAMA correction](https://jamanetwork.com/journals/jama/fullarticle/2695648) · [updated results](https://cdn.jamanetwork.com/article-minimal/2536637)

NCT00377156, overall quality of life at three months, a secondary endpoint. Each row is label, mean change with radiosurgery alone, mean change with additional whole-brain radiotherapy, difference, 95% limits, P and source. The indexed abstract on the snapshot date still contained the earlier values and linked to the erratum. JAMA identifies duplicate patient data in supplement eTable 4. The corrected difference is −1.3 − (−10.9) = 9.6 points. The earlier difference was −0.1 − (−12.0) = 11.9. Both reported intervals exclude zero in the same direction. We checked subtraction and the notice, without reconstructing uncertainty from individual data. Cite the correction with the corrected estimate. Future index alignment should be recorded as resolution.

### Follow-up can change what an interval excludes

[USPSTF evidence update, Table 12, WHS colorectal cancer incidence](https://www.uspreventiveservicestaskforce.org/home/getfilebytoken/Zqg9xJHo_B8EVbsasuB3vX#page=135) · [Cook et al.](https://pubmed.ncbi.nlm.nih.gov/23856681/)

NCT00000479. Rows give years, aspirin cases a, placebo cases b, Peto odds ratio, 95% limits and minimum changes. All denominators are those used by the review (n = 19,934 and m = 19,942). The first period plus the two separate later periods reproduces the 26-year count in each arm. The three cumulative rows are dependent. The later observational periods have attrition and changes in exposure. The review incorporates extended data from investigator communication. The aggregate calculation cannot recover censoring, adherence or a hazard ratio. The 2013 follow-up reports gastrointestinal bleeding and ulcer harms. These values cannot establish net clinical benefit.

With N = n + m and t = a + b, use V = nm t(N − t) / [N²(N − 1)] and log OR = (a − nt/N)/V. Exponentiate the estimate ± 1.96/√V. For 0 < t < N, the interval excludes 1 exactly when

    625 (am − bn)² (N − 1) > 2401 nm t (N − t).

This follows by squaring the strict inequality for the absolute score and using 1.96 = 49/25. Equality includes 1. Skip zero-variance tables. At fixed arm sizes minimize |Δa| + |Δb| over valid tables that switch this classification. The browser enumerates complete distance shells until the first witness. Python independently searches growing squares until the best distance is no larger than the square radius. Any omitted table then costs more. We compare with full enumeration for every pair of arm sizes 1 through 8. These are hypothetical, one-window changes. They do not imply miscoding, reverse the sign necessarily or test a time interaction. No window was selected for a new efficacy test.

### One pooled comparison, four reports

NCT00066690 and NCT00066703. Compare exemestane plus ovarian suppression with tamoxifen plus ovarian suppression. Rows give years, disease-free rates in that order, overall survival rates in that order and PMID. Read the full combined population at each cutoff, separate from SOFT alone or a HER2 subgroup.

| Years | Report and figure | Disease-free (%) | Overall (%) |
| --- | --- | --- | --- |
| 5 | [Pagani et al., Fig 2](https://doi.org/10.1056/NEJMoa1404037) | 91.1 / 87.3 | 95.9 / 96.9 |
| 8 | [Francis et al., Fig 5](https://doi.org/10.1056/NEJMoa1803164) | 86.8 / 82.8 | 93.4 / 93.3 |
| 12 | [Pagani et al., Fig 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC10419413/) | 80.5 / 75.9 | 90.1 / 89.1 |
| 15 | [Francis et al., Fig 4](https://doi.org/10.1016/j.annonc.2026.05.704) | 74.9 / 71.3 | 87.8 / 87.0 |

The final analysis includes 3,047 − 1,017 + 2,660 = 4,690 participants (2,346 + 2,344). These are analysis counts. Hazard ratios use time-to-event information and cannot be reconstructed by subtracting survival percentages. The last report is an external supplement outside the 836-PMID roster. Its absence here is a retrieval gap. The [2023 correction](https://ascopubs.org/doi/10.1200/JCO.23.01370) refers to switched labels in a different [SOFT-only report](https://pubmed.ncbi.nlm.nih.gov/36493334/), Fig 1D.

### Recovering a missing decimal in economic evidence

[DPP Research Group, PMID 22442395](https://pubmed.ncbi.nlm.nih.gov/22442395/) · [2013 correction, Table 3](https://doi.org/10.2337/dc13-er12c) · [updated journal abstract](https://doi.org/10.2337/dc11-1468)

The index contains a citation to the notice without its PMID. We matched the journal correction by title, year, issue, DPP/DPPOS comparison and reciprocal article DOI. The index reports $10,037 per QALY for lifestyle vs placebo. The journal reports $12,878 after revision (+$2,841, +28.3%). The authors describe missing inpatient costs, additional data and changes in classification, and state that their conclusions did not change. The ratio difference cannot be attributed solely to the cost error. A cost-effectiveness ratio does not measure funds spent or lost.

[economics.json](../../docs/reports/economics.json) uses the corrected ten-year, survival-adjusted comparison, with 3% discounting on both costs and quality-adjusted life-years. We use just the lifestyle vs placebo column. Health system, modified societal and societal rows give incremental cost c and ratio r. An apparent problem arises when dividing $1,748 by the printed 0.14 QALY gain. That gives about $12,486 per QALY.

Suppose all three perspectives share an unrounded positive gain q. Let the costs and ratios vary independently by up to half a dollar each, with either decision permitted at ties. The products q × [r−0.5, r+0.5] must overlap [c−0.5, c+0.5]. Equivalently each row requires (2c−1)/(2r+1) ≤ q ≤ (2c+1)/(2r−1). Intersect with [0.135, 0.145].

[Economics.lean](Economics.lean) proves that these four constraints on a rational q reduce exactly to **3495/25757 ≤ q ≤ 5377/39623** and checks the endpoints. The closed model covers all nearest-rounding tie conventions. A specified convention may exclude a boundary. The strict interior example q = 0.1357 works even with ratios fixed at their printed values. Multiplication gives $1,747.5446, $3,202.1129 and $2,688.4884. All three round as reported. Python independently reconstructs the intersection with exact fractions. This is a feasibility result. We do not know the actual unrounded values.

## What Lean checks

A task is a set of eligible PMIDs. Require one paper in each earliest indexed year (159), one for each available later follow-up, secondary or quality/harms category per trial (51 + 93 + 64), and each paper with a notice (57 singleton tasks). The 424 sets admit a cover by 364 papers. This leaves 472 others for fuller review plus the notices themselves. No claim of uniqueness, clinical sufficiency, minimum reading time or optimality for an individual filter.

[build.py](build.py) enumerates subsets within small connected components and independently looks for equally many pairwise disjoint tasks. It stops if a matching certificate is unavailable or a component exceeds its limits. [plan.json](../../docs/reports/plan.json) stores the task order and a one-to-one numeric encoding. The first k = 364 disjoint tasks receive distinct residues k−1 through 0. The chosen member of each is coded by the residue itself. Alternatives use higher multiples of k plus that residue. Other records have fresh codes above the selected range.

[Cover.lean](Cover.lean) proves that a plan meeting the packed tasks contains every residue, hence has length at least k even with repeats. [Snapshot.lean](Snapshot.lean) kernel-checks both the packing and coverage by codes 0 through k−1. [check.py](check.py) independently decodes every row, checks disjointness on PMIDs and compares all tasks with the original files. The proof starts at the numeric matrix. It does not validate medical interpretations, bibliographic completeness or the Python extraction.

## Reproduce from the repository root

```sh
python3 evidence/linked-reports/check.py
python3 evidence/linked-reports/build.py
git diff --exit-code -- docs/reports/plan.json evidence/linked-reports/Snapshot.lean
bash evidence/linked-reports/verify.sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 evidence/linked-reports/browser.py
python3 -m http.server --directory docs 8000
```

Open /reports/ on the local server. The Lean run uses the repository toolchain, prints the axioms, checks the allowlist and invokes fresh kernel replay for all three modules.

For an optional live refresh install requests and run index.py followed by reverse.py metadata.json from the root, both under evidence/linked-reports/. The manual Actions run uploads these two candidate files and flags drift. Review changes before replacing a snapshot. PubMed can change after retrieval.

| SHA-256 input | Digest |
| --- | --- |
| docs/evidence-map.json | adbf2ff1e7d9bf0694797637ebe9e750f43b79e2ec0390383168b05634012865 |
| metadata.json | cee131d768d2c63939001c2db61c7bf5a2b9b718b48cf1a75b01c05c833c7440 |
| links.json | 6644306d17bba6ccc6339bdf55044b217c53235e489c5f2ade592738f9421d98 |
| economics.json | c14699bed61796506ee35d4e9f2446b06754d63de60567454549dae433821b53 |
| cases.json | 5d5157e29a54b4cd17134a765bfdbbb28773e4ce5a701dcf9693f51284c66a46 |

## Review and correction protocol

Document a question before searching. Record every window, subgroup and outcome searched, including null results and harms. Compare with the protocol and statistical analysis plan, distinguish prespecified tests from exploration, and require appropriate multiplicity control and independent confirmation for new inferential claims. Reconcile analysis population, competing events, denominators, units and endpoint definitions. Do not infer interactions from differences in significance. Test alternative explanations including errata, version differences and missing follow-up.

For a public change, preserve exact source locations, arithmetic, a second extraction, contrary evidence and reviewer credit. Record a resolution or withdrawal with equal prominence. Obtain subject-matter review and invite a response before attributing an unresolved issue. Do not infer intent or competence from an anomaly. Reserve misconduct labels for explicit findings by a competent authority. No personal scores, automated complaints or attribution of losses.
