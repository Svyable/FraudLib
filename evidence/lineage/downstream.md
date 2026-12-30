# Following a result through a bibliography

[PMC11025279](https://doi.org/10.1186/s40001-024-01838-z) reports several outcomes. In the downstream articles we could check, one protocol repeats the **delirium** estimate from the prose. A separate review cites a qualitative conclusion on **cognitive dysfunction**. None of the inspected passages establishes that the seven-day cognitive risk ratio determined a guideline recommendation. The [delirium reconstruction](delirium.md) and [cognitive outcome analysis](../citation-audit/README.md) address different endpoints.

## Selection and checks

On 30 December 2026, a [Europe PMC search](https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=CITES%3A38637853_MED&format=json&pageSize=200) for `CITES:38637853_MED` returned 17 records. The [source list](downstream.json) includes **all 13** with PMCIDs in that response. This is a dated index sample. Coverage changes, and preprints and later articles may describe the same work.

For each citing PMCID, retrieve the version-one JATS file at `https://pmc-oa-opendata.s3.amazonaws.com/{PMCID}.1/{PMCID}.1.xml`, using the full string including PMC. Check the raw SHA-256 against the list, then verify the article version, PMID and DOI. The reference with the stated `rid` contains DOI `10.1186/s40001-024-01838-z`, PMID `38637853` and PMCID `PMC11025279` in structured identifiers. Every bibliography entry passed this identity check. In [PMC12692366](https://pmc.ncbi.nlm.nih.gov/articles/PMC12692366/), reference 104 has conflicting byline information. Retain the link for disambiguation only.

There are **14 explicit body links in 12 documents**, counting an XML `xref` if its type is `bibr` and its space-separated `rid` list contains that reference. The remaining article, [PMC12866248](https://pmc.ncbi.nlm.nih.gov/articles/PMC12866248/), cites a range encompassing the reference. Its range endpoints alone are tagged. Count an article once even when it uses the review in a table and in the text. The `year` field uses the year of the day-resolved JATS publication date. Roles are manual interpretations of the specified passages. They do not measure overall reliance, establish participant identity or classify investigators.

Four search records lacked a PMCID in the response. Their citation roles remain unresolved. The two brain-surgery records may be versions of the same study.

| Record | DOI | Scope |
| --- | --- | --- |
| MED 42869281 | [10.1016/j.bbr.2026.116533](https://doi.org/10.1016/j.bbr.2026.116533) | Translational research |
| MED 42151722 | [10.1007/s12028-026-02533-z](https://doi.org/10.1007/s12028-026-02533-z) | Brain surgery review |
| PPR1103333 | [10.21203/rs.3.rs-7474988/v1](https://doi.org/10.21203/rs.3.rs-7474988/v1) | Brain surgery preprint |
| MED 39847584 | [10.1097/FJC.0000000000001674](https://doi.org/10.1097/FJC.0000000000001674) | Atrial fibrillation |

## Which estimate reached the trial protocol?

The [BMJ Open protocol](https://doi.org/10.1136/bmjopen-2023-083312) describes a factorial comparison of dexmedetomidine and placebo under lighter or deeper anaesthesia. It identifies [ChiCTR2300073271](https://www.chictr.org.cn/showprojEN.html?proj=199567) in its registration and ethics sections. The protocol defines its primary endpoint as delirium through postoperative day seven or discharge, whichever comes first. These are the protocol’s statements. The registration history and trial outcomes were not independently established here.

- **Discussion, reference 22.** RR 0.54 (95% CI 0.46–0.64) matches the 19-trial wording in the parent review. Figure 3 instead gives RR 0.55 (0.47–0.64) for 20 rows. The protocol’s sample-size paragraph also displays reference 22 beside 15, but the single XML link points to 15.
- **Sample size calculation.** The authors describe pilot rates of 7.7% and 17.9% for the drug comparison. They report a required 406 participants and plan for 420. The review is supporting context. No evidence here establishes that substituting its figure estimate would change enrollment.
- **Chronology.** The [v1 preprint](https://doi.org/10.21203/rs.3.rs-2707738/v1) is dated 21 March 2023. Its [PDF](https://assets-eu.researchsquare.com/files/rs-2707738/v1/3876d3d0-bfdb-40cf-a938-578a8654d5ae.pdf?c=1714602944) already contains the conflicting counts and estimates on pages 7 and 18. The protocol’s Study status section gives 1 August 2023 as first enrollment. Protocol receipt was 17 December 2023. The review appeared online on 18 April 2024. Dates neither establish direct copying nor rule out access to the preprint.
- **A distinct path.** The protocol also cites the hip-fracture trial directly as reference 30 in its Discussion. That report is reference 35 in the parent review. Its [notice](https://doi.org/10.3389/fphar.2024.1483859) is dated 26 August 2024, after enrollment began and before protocol acceptance on 11 October 2024. This establishes an ordering, not awareness of the notice.

## An apparent citation switch

[PMC12549641](https://doi.org/10.3389/fphar.2025.1702862) Table 1 and §4.1 attribute a regional anaesthesia delirium result to the bibliography entry tagged B52. Yet [Figure 8 of that review](https://pmc.ncbi.nlm.nih.gov/articles/PMC11025279/figure/Fig8/) gives RR 0.53 (0.38–0.73) for four non-general anaesthesia rows. The broader subgroup label also differs.

The same bibliography contains B54. [That review’s Figure 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC10885557/figure/Fig4/) reports the exact regional estimate in the mini-review, RR 0.48 (0.37–0.63). It displays nine rows totaling 1,955. Its abstract mentions 18 trials overall and ten for delirium, while the results and plot support nine for this comparison. Separate the overall trial count from the endpoint-specific denominator. A swapped reference label is plausible. The underlying citation files could confirm it.

## Direct input versus indirect discussion

In [PMC11346340](https://doi.org/10.3389/fneur.2024.1422049), the Discussion cites the parent review as reference 1. The study table independently identifies its reference 28 as the report that is reference 16 in the parent review. The [notice](https://doi.org/10.3892/etm.2024.12492) is dated 19 March 2024. The network review was received on 23 April and published on 12 August 2024. Its day-three Mini-Mental State Examination (MMSE) paragraph lists reference 28 among 13 studies. The original [Table II](https://pmc.ncbi.nlm.nih.gov/articles/PMC7444346/) reports group means 27.43 and 27.55 at day three, with SD 0.72 in each arm. The network review’s endpoint is a score. Recomputing a separate binary endpoint does not assess the effect on its ranking.

### A second pair to reconcile before pooling

The same network review's Table 1 lists four groups of 30 for reference 25 and four of 20 for reference 26. Both numbers merit an extraction check against the original reports. [Reference 25](https://pmc.ncbi.nlm.nih.gov/articles/PMC8110441/) (§1.1 and Tables 1–3, original-language article, 20 April 2021) and [reference 26](https://pmc.ncbi.nlm.nih.gov/articles/PMC8457728/) (Methods and Tables 1–3, Spring 2021) each describe 120 participants in four equal groups. Both give the same enrollment window of October 2015 through April 2017 and identify the same ethics site. Reference 26's Table 1 sex counts also sum to 30 per arm. Its analyzed denominator in any particular endpoint requires separate confirmation.

We aligned groups by label and checked the manual comparison against a separate extraction of the publisher PDF and the second report’s JATS XML. These counts describe matches at reported precision. Individual people cannot be linked from aggregate tables.

| Source | Aligned cells | Observation |
| --- | ---: | --- |
| Table 1 | 24 | All four group entries match for age, sex counts, weight, height, physical-status counts and operative time. Count a mean and dispersion or category tuple as one entry. |
| Table 3 | 12 | All four groups have matching event counts on days 1, 3 and 7. |
| Table 2 | 16 | Four groups at baseline and three follow-ups. Fourteen means match. None of the 16 reported SDs match. The control baseline means differ (27.7 and 28.7), as do group S day-seven means (25.7 and 27.1). |

The two reports may cover one cohort. A translation, a change in analysis, transcription or a subset could explain some differences. The network review explicitly examines joint exclusion of references 25 and 26 for heterogeneity. Its day-three and day-seven study lists include both. Request the source-to-trial mapping, analyzed arm sizes and a reconciliation of the dispersions before treating the reports as independent. No inference about intention follows.

**Conditional check on the score scale.** The first report's Table 2, group S at baseline, gives 27.6 ± 0.4. If all 30 observations are unweighted integers and the summaries are a mean and sample SD rounded to tenths, only totals 827, 828 and 829 qualify. Moving any pair at least two units apart one unit closer preserves the sum and strictly lowers its sum of squares. A minimizing sample therefore has only 27s and 28s. For k = 17, 18 or 19 scores of 28, its SD is √(k(30−k)/(30·29)), at least √(209/870) ≈ 0.4901, beyond the 0.45 upper rounding limit. Check for scaled or averaged scores, a different dispersion measure or a transcription issue. The arithmetic is conditional on that measurement model.

**The second dispersion depends on timing.** For reference 26, the Methods exclude scores below 24, and Table 2 labels baseline as immediately before induction. If that measurement itself lies in [24,30], its maximum sample SD with 30 observations is √(270/29) ≈ 3.051, below 3.15. The printed 3.2 cannot then be attained. If eligibility was assessed separately, the baseline could fall below 24 and the conflict disappears. On a 0–30 integer scale with no additional restriction the second cell is feasible. For scale assumptions see [NIDA](https://datashare.nida.nih.gov/instrument/mini-mental-state-exam).

**What changes downstream?** Use the five endpoint lists in the network review and expand the printed reference ranges. Let O be the sum of all other reports’ Table 1 arm sizes. Let U be the maximum distinct people available from reports 25 and 26 together. If the endpoint count N is a distinct-person count and each other report is bounded by its printed sample size, then N ≤ O + U. Loss to follow-up or overlap elsewhere cannot increase this ceiling. The necessary minimum U is the positive part of N − O.

| Endpoint | Reported N | Other reports O | Required U | Shortfall if U = 120 |
| --- | ---: | ---: | ---: | ---: |
| MMSE day 1 | 2,041 | 1,939 | 102 | 0 |
| MMSE day 3 | 1,279 | 1,089 | 190 | 70 |
| MMSE day 7 | 950 | 755 | 195 | 75 |
| IL-6 | 1,110 | 947 | 163 | 43 |
| TNF-α | 1,073 | 911 | 162 | 42 |

If the pair describes one 120-person cohort, four totals cannot count distinct people under those assumptions. If the review summed report entries or the other denominators are incomplete, those assumptions need revision. The figures are bounds on an interpretation, not a count of actual duplicate patients. The sharp threshold 195 applies to a relaxed model allowing any allocation under the caps and a different subset per endpoint. At the printed 120 + 80 the arithmetic can fit all five. Even then, distinctness does not follow. Neither report identity, the actual weights nor the effect on network rankings is established. Resolve with a trial crosswalk, recruitment dates, arm and time-specific extraction sheets, and a covariance-aware reanalysis.

## Source fingerprints

SHA-256 over retrieved bytes. The 13 checked downstream XMLs have individual hashes in [downstream.json](downstream.json). PMC image files live next to their version-one XML under the same versioned prefix. For PMC8110441, the version-one XML was unavailable. We used the [publisher PDF](https://www.j-smu.com/CN/article/downloadArticleFile.do?attachType=PDF&id=18300) on printed pages 602–603 and checked against PMC HTML. See [scores.py](scores.py) and [reach.py](reach.py) for extraction and numerical replay.

| Source | SHA-256 |
| --- | --- |
| Europe PMC query response, 30 December 2026 | `75d5bd5540fd441b17e00b77c0f0ee8a7fc5e5486bbc9919b155cd9a1636824c` |
| Preprint v1 PDF | `10855ab1f93d45fc2b2c7ebafd320ecd491db0e16581769cf4592fc2550cfe48` |
| PMC11025279.1.xml | `66ac7709b7352540c277c3b2434f154d47f5c42043471080573459841ba2ffc7` |
| 40001_2024_1838_Fig3_HTML.jpg | `e8208100bd9f899ea04daee61dc81c288fec3781a07b210940002446d81f3e53` |
| 40001_2024_1838_Fig8_HTML.jpg | `edcda1943f2f6b761bf3c6e1cd59cb9ef6efc980fb46700e7bbe14a6e0f678a9` |
| PMC10885557.1.xml | `d7e42d09919bb19f2bda8b1d5113391cd5d044f83556f6d73ac6c3d89acca3a5` |
| 12871_2024_2453_Fig4_HTML.jpg | `e92f20d935a23150cc5cd741c32263d2724e6fcef948f00fdbce4f4b5b6e61e2` |
| PMC7444346.1.xml | `dce3fc84b5ae157337dfec7823dc9e8fe9471962a5c7773749e7fc4d6c74b579` |
| PMC8457728.1.xml | `d6a2d175dcc55d5baaa116d56e2db116abbbcac5b29a4435b1bf957c54699620` |
| Reference 25 publisher PDF | `464d21290bb1e134c1abe1040f579d826fc7c771e315038bb20a401968228300` |
