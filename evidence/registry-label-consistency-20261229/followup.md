# Follow-up: archived registry provenance and a separate timing-label control

**Evidence status:** independently reproduced registry reporting inconsistencies, not findings of fabricated data, altered clinical results, fraud, or financial loss. All dates are observations of public records; no patient-level data were acquired.

## RxPONDER: the same error in two dated observations

The [February 2, 2025 Wayback capture](https://web.archive.org/web/20250202064600id_/https://clinicaltrials.gov/api/v2/studies/NCT01272037) returned the archived official JSON (HTTP 200, Memento-Datetime 2025-02-02 06:46 UTC, SHA-256 `98cad67837917342e5aa065bafb5a4d0f168163fae57cc74618d44db7e3425b9`). Its source record labels January 20, 2025 as an estimated update date. The primary IDFS prose assigns ten withdrawals to chemoendocrine treatment and twenty-four to endocrine-only treatment. The analyzed denominators are still 2,487 and 2,497. The current December 29, 2026 official JSON has the same values and prose. The two observations are 695 calendar days apart; neither establishes the first erroneous version nor continuous persistence between captures. The original publication's Figure 1 has the opposite assignment, as recorded in the main audit.

A [March 30, 2023 archived classic results page](https://web.archive.org/web/20230330054729id_/https://clinicaltrials.gov/ct2/show/results/NCT01272037) reports that results had not been posted. Both JSON observations give June 27, 2023 as the first results posting date. The history interface returned a browser challenge and the internal history endpoints returned HTTP 403. No attempt was made to bypass either. Indexed history metadata is not the same as archived field contents.

An exhaustive exact-pattern traversal of the current JSON locates the disputed phrase once, at the primary IDFS population-description field; no secondary outcome repeats it. A [later analysis](https://pmc.ncbi.nlm.nih.gov/articles/PMC12058262/) uses a distinct subset and does not resolve the arm-specific wording. No extrapolation to patient-level outcomes is justified.

## Separate CALGB/SWOG 80702 registry timing labels

[ClinicalTrials.gov NCT01150045 official JSON](https://clinicaltrials.gov/api/v2/studies/NCT01150045) (updated May 19, 2026; SHA-256 `14370e69bbd1b2eab312bb9ef274cc141e6b9fbb941ba328064c7ced38336c9c`) and the [original JAMA report, Figure 3B](https://cdn.jamanetwork.com/article-minimal/2778113) have the following exact agreement and discrepancy. This is a secondary outcome follow-up in a trial from the original four-trial pilot; it is not an estimate of population prevalence.

| Field | Registry secondary OS entry | Original paper |
| --- | --- | --- |
| Outcome horizon | 3 years (time-frame and prose) | 5 years |
| Celecoxib treatment duration | 5 years (outcome prose) | 3 years |
| Placebo OS estimate (95% CI) | 81.6% (79.4–83.9) | 81.6% (79.4–83.9) |
| Celecoxib OS estimate (95% CI) | 84.3% (82.2–86.5) | 84.3% (82.2–86.5) |

The registry's own two celecoxib arm descriptions and primary disease-free survival (DFS) description specify three years of treatment, agreeing with the article. The primary 3-year DFS numerical estimates are 73.4% and 76.3% (placebo and celecoxib), and the secondary OS numerical estimates and confidence limits agree with the paper's five-year values. Two different time concepts appear transposed in the secondary outcome text. The responsible registry party can determine the cause and verify whether three fields should be amended (OS time-frame, OS description's treatment duration, and OS description's reported time horizon). Kaplan–Meier values are not recomputed from crude denominators, and the registry does not contain a secondary OS hazard-ratio analysis in this entry.

DOI 10.1001/jama.2021.2454, [PMID 33821899](https://pubmed.ncbi.nlm.nih.gov/33821899/); Europe PMC MED returned 118 citations on December 29, 2026. Registry-listed NIH grant U10CA031946 maps to a [Cancer and Leukemia Group B award record](https://reporter.nih.gov/project-details/8461702); a bounded NIH RePORTER search returned ten related project-year rows in FY2010–2021. This is a group-award relationship, not a direct allocation of trial spending or loss.

No claim is made of worldwide novelty, intention, a numerical change in published clinical outcomes, or a finding against any author or institution. No external communication occurred. For correction routing, ask the registry responsible party to reconcile the exact fields against the original paper, preserve the old version, and publish a corrected date; do not infer misconduct or clinical advice.

## Replay

Run `python3 verify_followup.py` in this directory. Optionally pass `--archive /path/to/archived.json`, `--current /path/to/current-rxponder.json`, and `--second /path/to/current-calgb.json` to reproduce the archived and current exact source checks. Raw source snapshots may contain unrelated contact information and are not republished. The source links and cryptographic receipts are sufficient for refetching publicly available versions, with date-bound hash checks. `source-fields.json` and the original verifier remain unchanged.
