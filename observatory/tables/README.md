# Three checks on published aggregate tables

Snapshot of 29 December 2026. [Inputs and exact results](results.json) cover three selected public articles. Each result is a request for clarification under the assumptions below. No participant data, personal financial records or author profiles are included. These checks establish neither misconduct nor a treatment effect. The selected examples cannot estimate the frequency of errors.

From the repository root, run `python3 observatory/tables/check.py` with Python 3.11 or later. The offline check verifies the snapshot digest, recomputes the arithmetic with exact fractions, and compares every result. It does not fetch sources or verify the underlying participant data. Decimal strings preserve reported precision. Each rounding interval includes both endpoints to allow either choice at a tie.

## One endpoint and two nested definitions

[PMC10553200](https://pmc.ncbi.nlm.nih.gov/articles/PMC10553200/), eligibility on p. 4853 and Figure 1 and Table 1 on p. 4854. Both arms have 372 participants analyzed. For baseline MADRS score B ≥ 20, endpoint E ≤ 6 implies a drop of at least 70%. At a common endpoint in the same cohort, every remission must therefore also be a response under the stated 50% threshold.

| Arm | Remissions | Responses | Excess over responses |
| --- | ---: | ---: | ---: |
| Sertraline | 267 | 222 | 45 |
| Escitalopram | 232 | 176 | 56 |

The excess of 101 measures the discrepancy between counts across the two arms. It does not identify 101 erroneous records. The text discusses both 8 and 16 weeks. Check whether the visits, populations, definitions or row labels differ. Table 2 has a separate duration criterion and is excluded.

**Independent check using the means and standard deviations.** Assume equally weighted, paired scores and change Δ = E − B. Allow rounding to the nearest last displayed decimal. Use the empirical population SD, bounded above by either the population or ordinary sample SD. No independence assumption is needed.

* Sertraline response is equivalent to Z = −Δ − B/2 ≥ 0. The printed baseline 29.70 ± 0.46 and change −23.85 ± 0.89 give mean Z ≥ 3597/400 and SD(Z) ≤ 451/400 by the triangle inequality. Each nonresponse contributes at least (3597/400)² to the sum of squared deviations. Thus the nonresponse count is at most floor(372 × 451² / 3597²) = 5. At least **367 responses** would be necessary. Simply interchanging the two printed event labels cannot reconcile this bound.
* Escitalopram baseline 28.2 ± 0.47 and change −17.32 ± 4.86 imply mean E ≥ 10.825 and SD(E) ≤ 5.34. The empirical one-sided variance bound (Cantelli) gives at most floor(372 × 5.34² / (5.34² + 4.825²)) = **204 remissions**. For a centered score X with variance at most s², apply the squared-deviation bound to (X − s²/g)² on X ≤ −g to get s²/(s² + g²).
* The ordinary standard error of the mean change is SD/√372. The escitalopram change SD and reported SEM 0.04 fail this check even after rounding. The sertraline values are compatible. Model-based estimates, mislabeled columns, other populations or differently timed assessments would require separate checks.

## Counts in the completed-protocol columns

[PMC9647561](https://pmc.ncbi.nlm.nih.gov/articles/PMC9647561/), Table 1. In order, the two columns describe mindfulness-based stress reduction and escitalopram. Each of site, baseline severity and sex should partition its stated cohort. The sums are 102 and 107 for all three, against 102 and 106 in the header. Supplement 2, eTable 1, also gives 106. The article describes one missed endpoint assessment, so treatment completion and inclusion in the endpoint analysis could explain the difference. These are three checks of one denominator.

## One visit and four percentages

[PMC5495528](https://pmc.ncbi.nlm.nih.gov/articles/PMC5495528/), Table 5, month 8. In printed order the counts are 17, 19, 18 and 124. The corresponding percentages are 10, 11, 10 and 79. For count c and positive whole percentage p, a common positive integer denominator N must satisfy (2p − 1)N ≤ 200c ≤ (2p + 1)N. The first pair requires 162–178 and the last requires 156–157. Their intersection is empty even without assuming exhaustive categories. If the counts partition 178 observations, 124/178 would round to 70%. A transcription error or different denominators are possible. Only source clarification can establish the intended value.

## Source replay

NCBI EFetch XML, Europe PMC full text and PMC open-data XML independently yielded identical selected fields for PMC10553200. These are representations of one article. The published PDF was also checked visually. For a fresh comparison from this directory, use a trusted local copy of any of the three JATS sources.

```sh
curl -fsSL 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=10553200&retmode=xml' -o /tmp/PMC10553200.xml
python3 check.py --jats /tmp/PMC10553200.xml
```

| Source | SHA-256 of retrieved XML |
| --- | --- |
| [NCBI EFetch](https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=10553200&retmode=xml) | `a20b81bb9342db33a2e916f25c3f9e3def65048598b79a3a74a182d4a5a7d325` |
| [Europe PMC](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10553200/fullTextXML) | `39bebc1a952701c7e40dbed8082a5a0c8c20c1ecdf40e63f1f1579111d3c0d64` |
| [PMC archive](https://pmc-oa-opendata.s3.amazonaws.com/PMC10553200.1/PMC10553200.1.xml) | `b10ca42f347dbbdf319b39ff24d0a559117c5ffa8a016dc9c4f064d9b75a9de4` |

The other two NCBI XML responses contained front matter only. Their numbers were extracted from the publicly rendered PMC tables. To compare again, copy the [completed-protocol table](https://pmc.ncbi.nlm.nih.gov/articles/PMC9647561/table/yoi220075t1/) rows from the No. row through Male, retaining all columns. Copy the [month 8 row](https://pmc.ncbi.nlm.nih.gov/articles/PMC5495528/table/t5/) including its label. Use one row per line, with whitespace or vertical bars between cells. The comparison reads the first seven paired categorical rows after the sample sizes, so verify their order before running.

```sh
python3 check.py --text PMC9647561 /tmp/completed.txt --text PMC5495528 /tmp/month8.txt
```

## Prior reports and corrections

Indexed web searches used the DOIs and titles with correction, erratum, PubPeer and distinctive terms or numbers (267 and 222, 106 and 107, 124 and 79). No matching prior discussion was identified in the results reviewed. Indexing gaps, later updates and private correspondence preclude a priority claim. For any correction retain the old version, record the source and date, and rerun the relevant comparison before updating the public summary.
