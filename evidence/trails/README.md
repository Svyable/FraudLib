# Evidence trails · 30 December 2026

[Clinical review](https://svyable.github.io/FraudLib/trails/) · [GPT-3](gpt3/) · [Cityscapes](vision/) · [Proofs](Trails.lean) · [Arithmetic](check.py)

## When an estimate belongs to another trial

In the 2015 [Annals review](https://doi.org/10.7326/M14-2221), the cardiovascular mortality estimate for the 11,140-person trial on p. 768 differs from its own Appendix Table 4. The control in this comparison is the all-cause estimate in the same sentence, which correctly matches the ADVANCE row. We checked all four individual mortality estimates in the paragraph against all 32 tabulated comparisons. The sample size, intervention, references and endpoint determine the intended row independently of the numerical match.

| Record | Cardiovascular mortality | Interpretation |
|---|---|---|
| [Article p. 768](https://www.uspreventiveservicestaskforce.org/home/getfilebytoken/TjDzC7rzm3WzCDHFC4sJhQ#page=4), references 72–73 | 0.33 (0.15–0.74) | Text describes ADVANCE |
| [Appendix Table 4](https://www.uspreventiveservicestaskforce.org/home/getfilebytoken/TjDzC7rzm3WzCDHFC4sJhQ#page=22), ADVANCE | 0.82 (0.69–0.98) | 211/5,569 vs 257/5,571 |
| Same table, HOT diabetes subgroup, next row | 0.33 (0.15–0.74) | 7/499 vs 42/1,002 |
| [Original ADVANCE publication](https://pubmed.ncbi.nlm.nih.gov/17765963/) | 0.82 (0.68–0.98) | 18% relative reduction, also in [reference 73](https://pubmed.ncbi.nlm.nih.gov/19483505/) |

The [archived HTML](https://uspstf.ahrq.gov/uspstf/index.php/document/evidence-summary25/screening-for-abnormal-blood-glucose-and-type-2-diabetes-october-2015) retains the discrepancy. [Evidence Synthesis 117](https://www.uspreventiveservicestaskforce.org/Home/GetFile/1/4260/type2finales/pdf) assigns the estimates separately on printed pp. 13, 27 and 77–78. The review pools two HOT comparator targets. The numerical match is unique within this table, even without filtering for endpoint. A row transfer is plausible. Only the underlying editorial record could establish the mechanism. The 49-point difference concerns relative reduction, with both estimates below 1. No policy or treatment inference is made.

### Other checks and controls

* The article's four UKPDS 16-year ratios differ from crude reconstruction. All four match the [time-to-event estimates](https://doi.org/10.1056/NEJMoa0806359) for those outcomes. These controls show why a failed crude reconstruction alone cannot identify a reporting error.
* [ACCORD BP](https://pmc.ncbi.nlm.nih.gov/articles/PMC4123215/) randomized 4,733 people. Table 2 uses 2,362 and 2,371, Table 3 uses 2,363 and 2,371, and the review states 4,732. The review's printed all-cause mortality ratio of 1.11 cannot be the crude ratio of the displayed counts. Substituting any combination of the two first-arm and two second-arm denominators appearing across those records still fails. The original trial reports a hazard ratio of 1.07. The review's estimator needs clarification. The reconstructed and reported intervals all contain 1.
* Appendix B10 of the long report, p. 192, prints 2% beside both 521/2,363 and 551/2,371. Crude proportions round to 22% and 23%. The trial includes nonfatal heart failure in its composite label and gives annual rates. Those are separate measures.
* In ACCORD Table 2 the intensive-arm dizziness count implies 43.3%, versus 44.3% printed. Two-sided Fisher probability ordering yields 0.3614 from both arms. Replacing only 217 by 222 or 501 by 490 makes the displayed percentage fit but gives 0.2163 or 0.2142. The Fisher calculation is corroborative. No claim about the row-specific test or the underlying observations follows.
* [ADVANCE glucose control](https://research-repository.griffith.edu.au/bitstreams/5f1f7db9-47f2-4cb9-bd02-0d99c30c80b2/download#page=7), DOI 10.1056/NEJMoa0802987, Table 1 and Figure 1. Standard-arm modified-release gliclazide at follow-up is 80 (1.6%). Under nearest rounding, 4,849–5,161 observations are required, above the 4,741 attendees allowed by the footnote. A different denominator such as 5,026 survivors or truncation could explain the value. The intensive-arm control admits 4,651 as a hypothetical denominator. Medication use is separate from the blood pressure comparison.

## Reproduce

From the repository root, use Python 3.11 or later, Node, and the pinned Lean toolchain. The main replay works offline. The browser check additionally uses Playwright and Chromium.

```sh
bash evidence/trails/verify.sh
node --check docs/trails/trails.js
python3 -B evidence/trails/browser.py
```

For an independent source check use Poppler and these public copies. The [frozen input](../../docs/trails/appendix.json) records both PDF SHA-256 values. Each arm is [events, denominator, integer percent]. Each estimate is [ratio, lower, upper] in preserved decimal strings. The extractor verifies both file versions, row counts, all 32 paired records, four prose estimates and longer-report anchors. Outcome names and cited-trial assignments require human reading. A changed PDF stops this check. Keep versions separate.

```sh
work=$(mktemp -d)
curl -fLsS 'https://www.uspreventiveservicestaskforce.org/home/getfilebytoken/TjDzC7rzm3WzCDHFC4sJhQ' -o "$work/article.pdf"
curl -fLsS 'https://www.uspreventiveservicestaskforce.org/Home/GetFile/1/4260/type2finales/pdf' -o "$work/report.pdf"
python3 -B evidence/trails/extract.py "$work/article.pdf" "$work/report.pdf"
```

For arms a/n and b/m, crude RR = am/(nb). The log Katz standard error is √(1/a − 1/n + 1/b − 1/m). The approximate 95% interval uses ±1.959963984540054 standard errors. Decimal and floating-point implementations must agree after rounding. Only point and fraction logic is kernel-checked. For the 32 rows, 27 points and 24 entire triples agree under this method. Sixty-one of 64 arm percentages fit one-step nearest rounding. Intermediate rounding and different methods can give different results. Five ACCORD denominator sums exceed the article's stated sample. These observations overlap.

Verification regenerates 32 joint certificates from the frozen table and checks 15 named results, audits axioms and runs fresh transitive replay. It also checks the two AI investigations. This does not certify transcription, estimator choice, study quality, causal effects or intent.

## Prior reporting and limits

On 30 December 2026 we checked the review's [PubMed record](https://pubmed.ncbi.nlm.nih.gov/25867111/), Europe PMC MED 25867111 and Crossref metadata, searched for the DOI with correction and erratum terms, and searched indexed journal, PubPeer and Retraction Watch pages for the trial names and numerical triples. The PubMed and Europe PMC records linked five comments and no indexed erratum. No correction addressing this attribution surfaced. Full texts of all correspondence were not checked. We cannot claim first discovery. The [vision record](vision/) explicitly credits prior reporting. No external notification or automated referral is part of this workflow.
