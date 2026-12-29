# From an official finding to the editorial record

[Investigation board](https://svyable.github.io/FraudLib/#board) · [Frozen projection](../../docs/actions.json)

On 29 December 2026 we reviewed three US federal notices with explicit editorial clauses mentioning Cancer Research. We included every paper in those clauses, across journals. This purposive sample cannot estimate journal performance or misconduct prevalence. ORI made the findings. The respondents neither admitted nor denied those findings concerning the publications. Read the full text for the scope of each agreement.

| Federal Register | Clause | Listed papers | Retraction | Correction | Open |
| --- | --- | ---: | ---: | ---: | ---: |
| [2021-20268](https://www.govinfo.gov/content/pkg/FR-2021-09-20/html/2021-20268.htm) | 3 | 4 | 1 | 1 | 2 |
| [2022-07632](https://www.govinfo.gov/content/pkg/FR-2022-04-11/html/2022-07632.htm) | 6 | 3 | 1 | 1 | 1 |
| [2022-27316](https://www.govinfo.gov/content/pkg/FR-2022-12-16/html/2022-27316.htm) | 3 | 2 | 0 | 1 | 1 |

## What changed

A prior review required a complete grant code. [PMID 22237628](https://pubmed.ncbi.nlm.nih.gov/22237628/) reports GM080771 without the activity prefix in the indexed grant field. The first notice gives R01 GM080771. Its action explicitly identifies the paper by journal, date, volume and pages. That citation and the earlier DOI in the same notice establish inclusion independently of the funding match. The partial code remains partial. For other rows, shared means the same activity, institute and six-digit serial appear on the indexed paper and somewhere in the notice. No amounts or individual responsibility follow from this comparison.

The three notices have 14 outgoing PubMed CommentOn targets. Only nine appear in the reviewed clauses. The paper is the unit. Six linked editorial records concern five papers. In particular, [the editor's note](https://doi.org/10.1158/0008-5472.CAN-22-1307) and [the correction](https://doi.org/10.1158/0008-5472.CAN-22-1308) share an ErratumIn classification on [one article](https://pubmed.ncbi.nlm.nih.gov/29440171/). Preserve both titles and count that article once.

## Verification and updates

1. Compare the clause and bibliography to each DOI and publication locator. Federal source hashes cover the captured GovInfo HTML. The JSON contains selected NLM PubMed relationship fields, hand-reviewed clause membership and grant overlaps. PubMed data are provided by the National Library of Medicine. [NLM terms](https://www.ncbi.nlm.nih.gov/home/about/policies/).
2. Run `python3 -B evidence/actions/build.py` and `python3 -B evidence/actions/test_actions.py` from the repo root. The renderer checks reciprocal CommentOn/CommentIn, RetractionIn/RetractionOf and ErratumIn/ErratumFor links and rejects duplicates and count drift. These tests verify the projection and rendered list. They cannot authenticate sources or verify the interpretation of a clause.
3. Open means no selected correction or retraction relationship in this snapshot. It does not establish noncompliance, journal inaction, or an undisclosed fraud. For each open item compare the publisher version history, Crossmark, later federal amendments and notice DOIs. Verify the precise figure and issue addressed before marking a remedy. A linked record alone cannot establish that the agreement caused or satisfied an action.
4. Submit a source and identifier for changes without personal allegations. Preserve this snapshot in version control, review new event types and multiple outcomes manually, update counts and tests, then rerender with `--write`.

## Separate two-paper investigation

[Trace data](../../docs/trace.json) · [Federal notice 2024-12167](https://www.govinfo.gov/content/pkg/FR-2024-06-04/html/2024-12167.htm) · [Publisher statement](https://doi.org/10.1080/17435889.2025.2488633)

This example was selected after observing a disagreement. It is outside the nine-paper denominator. The federal notice supplies the original and retraction DOI pair for the 2005 paper. The publisher statement for the 2013 paper identifies its DOI and the June 2024 ORI contact about Figure 3. Only the second paper appears in the request in action 6. These retractions were already documented. The contribution here is identifying complementary gaps in two exact lookups.

Use the Crossref Retraction Watch release credited to The Center For Scientific Integrity, commit 8dba7893f97ff393b4920bb56395bc2cc54d3306. Filter the 69,523 Retraction rows on original PMID or lowercase original DOI, excluding blank keys. Compare the set of Record IDs with catalogHits. For PubMed check RetractionIn from the original and RetractionOf from the notice. Both directions are required. The public extract preserves the lookup results and relevant NLM fields, not the full catalog. Offline tests check those results only. Reacquire the pinned catalog to audit a negative match. Neither a missed match nor a catalog entry establishes fault by an index or researcher.
