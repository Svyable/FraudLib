# NCT01272037 — registry prose/arm-label discrepancy

**Classification: source-confirmed reporting inconsistency, limited to the participant-flow description. Not a finding of fabrication, clinical error, altered outcomes, misconduct, or financial loss.**

## Scope and sources

The bounded audit sampled four predeclared publicly funded phase-3 randomized oncology trials with original public reports and posted registry results. It was not selected by a citation ranking. Europe PMC's MED record for this report returned 798 citations on 2026-12-29. Only this precise source-confirmed discrepancy is recorded here; the other sampled reports are not allegations.

* Official [ClinicalTrials.gov record](https://clinicaltrials.gov/study/NCT01272037?tab=results); [API v2 response](https://clinicaltrials.gov/api/v2/studies/NCT01272037), downloaded 2026-12-29 20:30:01 UTC. Raw 344,153 bytes, SHA-256 `6fd8233f944100ab6aeeb6c908a9a7cae1ec1aa228b2e307e66c609d1d058110`. Public data minimized to relevant fields in [source-fields.json](source-fields.json); complete source bytes preserved separately for replay.
* Original report [DOI 10.1056/NEJMoa2108873](https://www.nejm.org/doi/full/10.1056/NEJMoa2108873), [PMC9096864](https://pmc.ncbi.nlm.nih.gov/articles/PMC9096864/), [Figure 1](https://cdn.ncbi.nlm.nih.gov/pmc/blobs/ca67/9096864/48a636969fc3/nihms-1804078-f0001.jpg). Figure bytes independently retrieved and SHA-256 hashed; direct visual inspection and OCR agree. The image is linked, not copied.

The current API record lists 2023-06-27 as the first posting of results, 2026-12-29 as its latest update. PubMed's linked notices were checked: no indexed retraction or erratum was listed for PMID 34914339 as of 2026-12-29. The publisher states the paper was updated on 2022-09-29; no notice resolving this specific registry field was located. The registry's historical result versions were not retrievable in the bounded API pass (HTTP 403/404 on attempted history endpoints), so the date the discrepancy was introduced and worldwide novelty are not established.

## Exact reproduction

API field `resultsSection.outcomeMeasuresModule.outcomeMeasures[0].populationDescription` places 10 withdrawals in the chemotherapy plus endocrine therapy arm and 24 in the endocrine-only arm. The original Figure 1 assigns them the other way around.

| Group | Eligible (both) | Withdrawals, registry prose | Withdrawals, Figure 1 | Analyzed (both) |
|---|---:|---:|---:|---:|
| Chemoendocrine | 2511 | 10 | 24 | 2487 |
| Endocrine only | 2507 | 24 | 10 | 2497 |
| Total | 5018 | 34 | 34 | 4984 |

Using the stated prose counts alone gives 2501 and 2483 respectively, rather than the actual reported 2487 and 2497. The two deviations are exactly +14 and −14, and the aggregate total still agrees. Swapping the prose labels restores both identities and exactly matches Figure 1. The actual numeric registry denominators and subgroup survival figures match the publication. The registry also notes later changes in eligibility status for three participants; the comparison here is an exact cross-source label mismatch, not an inference that every population statement must be a disjoint subtraction under all data cuts. The most conservative explanation is a probable transposition in the registry prose; only its responsible party can establish the cause.

The primary comparative estimates agree: premenopausal 5-year IDFS 93.9% vs 89.0%, hazard ratio 0.60 (95% CI 0.43–0.83), P=.002; postmenopausal 91.3% vs 91.9%, hazard ratio 1.02 (95% CI 0.82–1.26), P=.89. These are Kaplan–Meier/Cox estimates, not crude integer event fractions. The reported recurrence-score interaction P=.35 and menopausal-status interaction P=.008 also agree. The original methods and registry specify the Cox model and the prespecified menopausal split after interim analysis. The registry hosts a combined protocol/SAP dated 2021-12-10; this pass did not reconstruct all earlier versions or rerun trial-level models without individual data.

## Funding provenance (not attribution of harm)

The registry lists NIH grant IDs U10CA032102, U10CA180830, and U10CA180888. Direct NIH RePORTER project search, FY 2011–2023, returned 59 project/subproject rows. These demonstrate the existence and public scope of group/infrastructure awards, not trial-specific spending. Representative independent award-year rows:

| Project | Fiscal year | Award amount reported by RePORTER | Scope |
|---|---:|---:|---|
| [5U10CA032102-32](https://reporter.nih.gov/project-details/8051574) | 2011 | $8,893,886 | SWOG treatment grant |
| [1U10CA180830-01](https://reporter.nih.gov/project-details/8605629) | 2014 | $629,001 | NCTN academic participating site |
| [1U10CA180888-01](https://reporter.nih.gov/project-details/8605343) | 2014 | $13,829,118 | SWOG network operations |

No sum of these awards is warranted as trial expenditure, and no financial loss is inferred. Parent projects, supplements and subprojects can overlap. Grant links are public bibliographic relations, not evidence of anyone's intent.

## Replay

```sh
python3 verify.py
# Optional exact source recheck with retained bytes:
python3 verify.py --raw /path/to/archived-NCT01272037-20261229.json
```

The exact raw source replay passed, including SHA-256, source field paths, arm identifiers, current result estimates and pairwise arithmetic. The negative control corrects only the labels and removes the mismatch; pooled totals cannot distinguish the cases. A successful test certifies this encoded reporting statement, not the underlying patient data.

No external contact was made, no alteration to the source was requested, and no individual was named as responsible.

## Historical follow-up

See [the dated archive and secondary timing-label audit](followup.md), with a separate reproducible verifier.
