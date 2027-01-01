# Source reconnaissance

Two lists live here. The inventory of data FraudLib reads today is [observatory/ledger/sources.json](observatory/ledger/sources.json), shown on [the measures page](https://svyable.github.io/FraudLib/contributors.html?measure=sources) with terms, limits and the sources that could not be used. The table below is the founding survey of methods and libraries.

Public sources inspected at founding. This is a selective survey, not proof that no similar library exists.

| Source | Relevant contribution | FraudLib opportunity |
|---|---|---|
| [Brown and Heathers (2017), The GRIM Test](https://doi.org/10.1177/1948550616673876) | Granularity-related inconsistency of means for integer data | Exact half-up interval, bounds and explicitly scoped constructive theorem. |
| [scrutiny](https://github.com/lhdjung/scrutiny) | Statistical summary consistency tools, including GRIM | Exact integer arithmetic specifications, independently checked boundaries. |
| [statcheck](https://github.com/MicheleNuijten/statcheck) | Recomputes reported test statistics/p-value consistency | Precise rounding and test-family contracts, with uncertainty and missing assumptions made explicit. |
| [U.S. Office of Research Integrity](https://ori.hhs.gov/definition-research-misconduct) | Separates research misconduct from honest error/disagreement | Explicit evidence/intent distinction; no automated adjudication. |
| [Wainwright–Jordan, Graphical Models, Exponential Families, and Variational Inference (2008)](https://statistics.berkeley.edu/tech-reports/649) | Classical marginal-polytope conditions and binary triangle inequalities | Explicit integer audit and minimum discrepancy certificate. |
| [Atserias–Kolaitis (ICDT 2026)](https://doi.org/10.4230/LIPIcs.ICDT.2026.16) | General annotated relation gluing and consistency | Concrete integer three-table client; Svyable/500 #544/#547 prior gluing work. |
| [MathEconLib](https://github.com/matheconlib/matheconlib) | Finite distributions, identification, econometric and decision theory | Share calibrated error/identification theorems upstream when supported. |
| [Mathlib](https://github.com/leanprover-community/mathlib4) | Mathematical foundations | Import only when needed; generic reusable lemmas should live upstream. |
| [LibLib](https://github.com/Svyable/LibLib) | Typed federated evidence and public registry | Link exact-source receipt identity rather than duplicate registry. |

No donor source code was copied; licenses and provenance must be respected. Search results did not establish a like-for-like Lean library. No clinical or misconduct claim is made about any person or publication.

## Comparator benchmark

[COMPARATORS.md](COMPARATORS.md) (2026-12-31) benchmarks FraudLib against
PubPeer, the Crossref / Retraction Watch database, the Problematic Paper
Screener, Scite, the commercial image-integrity tools, the STM Integrity
Hub, sleuth journalism, ORI case summaries and downstream alerting
(Zotero, OpenAlex) across coverage, taxonomy, evidence standard,
denominators, exoneration handling, openness, due process and latency —
with the adopt/reject decisions and the costed backlog that follow from
the comparison. The Crossref / Retraction Watch snapshot adopted there is
pinned at [observatory/retraction-watch/](observatory/retraction-watch/).
