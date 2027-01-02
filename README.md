# FraudLib

**Make evidence inspectable. Make inconsistency provable. Never confuse a flag with a verdict.**

FraudLib is an open Lean library for reproducible statistical and data-integrity checks. It is not a list of alleged wrongdoers, a clinical advice system, or an automated misconduct adjudicator. A kernel can certify a contradiction in a specified mathematical model; it cannot establish intent, data provenance, or clinical truth from arithmetic alone.

[Check a paper from a PDF or link](https://svyable.github.io/FraudLib/paper/) · [How the check works](evidence/paper/)

[Recover a missing result](https://svyable.github.io/FraudLib/reconstruction.html) · [Reproduction notes](evidence/reconstruction/)

[Test how many people the evidence represents](https://svyable.github.io/FraudLib/lineage/) · [Check rounded scores and baseline p-values](https://svyable.github.io/FraudLib/lineage/#scores) · [Trace a reported estimate](https://svyable.github.io/FraudLib/lineage/#path) · [Methods and proofs](evidence/lineage/)

[Trace a retraction through a meta-analysis](https://svyable.github.io/FraudLib/citation-audit/) · [15 credited methods](https://svyable.github.io/FraudLib/citation-audit/#methods) · [Data, computation and Lean](evidence/citation-audit/)

[Audit a survey](https://svyable.github.io/FraudLib/measurement/) · [Measurement methods, source replay and Lean proofs](evidence/measurement/)

[Public audit desk](https://svyable.github.io/FraudLib/) · [World map](https://svyable.github.io/FraudLib/atlas.html) · [Source registry](https://svyable.github.io/FraudLib/sources.html) · [All pages](https://svyable.github.io/FraudLib/pages.html) · [Cross-table desk](https://svyable.github.io/FraudLib/tables.html) · [Guides by reader](https://svyable.github.io/FraudLib/guides.html) · [Methods and limitations](https://svyable.github.io/FraudLib/methods.html) · [Claims you can cite](https://svyable.github.io/FraudLib/claims.html) · [Corrections and replies](https://svyable.github.io/FraudLib/corrections.html) · [Cite](https://svyable.github.io/FraudLib/cite.html) · [Task board](docs/tasks.md) · [Evidence standard](EVIDENCE.md) · [Source recon](SOURCES.md) · [LibLicense](LIBLICENSE.md)

## Evidence trails

[Trace the cardiovascular estimate](https://svyable.github.io/FraudLib/trails/) · [GPT-3 accuracy](https://svyable.github.io/FraudLib/trails/gpt3/) · [Cityscapes baselines](https://svyable.github.io/FraudLib/trails/vision/) · [Reproduce the checks](evidence/trails/)

A 2015 review assigns a risk ratio of 0.33 to ADVANCE in prose. Its own appendix gives 0.82 for ADVANCE. The 0.33 and both interval endpoints match the adjacent HOT subgroup. Replay all 32 comparisons, including four explained by time-to-event methods. No inference about intent or clinical guidance follows.

## Global research records

[Find an institution worldwide](https://svyable.github.io/FraudLib/world.html) · [Verify an ORCID assertion](https://svyable.github.io/FraudLib/world.html#orcid) · [Track PubMed corrections](https://svyable.github.io/FraudLib/world.html#changes) · [Methods and Lean proofs](observatory/world/)

Look up a ROR ID, inspect direct publication links and compare indexed roles across releases. The directory includes organizations outside the publication sample. Historical names assist discovery only. An affiliation cannot assign responsibility.

## Institutional review

[Check an institution](https://svyable.github.io/FraudLib/institutions.html) · [Check a publication list locally](https://svyable.github.io/FraudLib/portfolio.html#list) · [Awards](https://svyable.github.io/FraudLib/portfolio.html#grant) · [Journals](https://svyable.github.io/FraudLib/portfolio.html#journal) · [Reproduce the review](observatory/INSTITUTIONS.md)

Review selected affiliations and award organizations separately. Inspect article and notice identifiers, corrections, reinstatements and references to federal documents. Save a dated report and compare it on a later visit. An article link cannot establish institutional responsibility or determine an individual decision.

## Open investigation · Award and notice timing

[Interactive study](https://svyable.github.io/FraudLib/award-timing.html) · [Global sensitivity](https://svyable.github.io/FraudLib/sensitivity.html) · [Reproduce the analysis](observatory/economics/) · [Subfield and year methods](observatory/SENSITIVITY.md)

Five publication links point to four distinct NIH application records. Counting a shared application twice adds $569,142. No paper-level spending or financial loss is established. A separate analysis compares federal publication dates with journal events. The two samples have no shared article PMID in the frozen wider NIH index.

## Calibrate a screen

[Open the calibration desk](https://svyable.github.io/FraudLib/calibration/) · [Review assumptions and reproduce the calculations](docs/calibration/)

Find the largest possible overlap of false alarms, test a precision target across a range of rates and allocate a limited review budget. The desk uses synthetic examples and exact integer arithmetic. Each exported calculation includes the assumptions and a reproducible result.

## Founding scope

- Exact arithmetic constraints: rounded integer-valued sample means, counts, denominators and conservation identities.
- Reproducibility: immutable sources, assumptions, independently reproducible checks, correction history.
- Statistical calibration: false positives, sensitivity, multiplicity, selection effects and uncertainty.
- Inference boundaries: distinguish arithmetic inconsistency, missing evidence, honest error, and misconduct determinations.

An inconsistent reported summary may result from rounding conventions, transcription, missing observations, different denominators, weighting, or other legitimate explanations. A compatible summary does not prove the underlying study is authentic. The same observed evidence can be consistent with both honest and dishonest latent histories.

**Status:** founding Lean proof core passed a full Std-only build, warning-fatal source/test, 29 named standard-only audits and fresh transitive kernel replay ([focused receipt](https://github.com/Svyable/FraudLib/actions/runs/52402672938), source `d7a9979e`). The proof covers the exact rounded-mean feasibility check for nonempty bounded nonnegative integer observations with half-up rounding, constructive attainable totals, and an observation-only intent non-identifiability result. The library and the calculators start with invented examples. Other pages use public records about published papers, awards and payments, and contain no patient records. The calculator uses exact BigInt arithmetic on synthetic or voluntarily supplied aggregate numbers, entirely in the browser; it is not itself a Lean kernel.

## Cite and correct

Use [CITATION.cff](CITATION.cff) with the commit you used. The main theorems, headline figures, named comparisons and data sets have [permanent IDs](https://svyable.github.io/FraudLib/claims.html). Authors of a paper examined here can [reply or ask for a correction](https://svyable.github.io/FraudLib/corrections.html). The pages are built from [reference/](reference/).

## Contribute

Choose an unclaimed task. Read existing Mathlib, MathEconLib, LibLib and public statistical audit tools before adding definitions. Include precise assumptions, one attaining case, one falsifier, source attribution, reproducible tests and a narrow reviewable PR. No names, unverified allegations, identifiable or confidential data, scraped patient information, or attempts to infer intent from a statistical anomaly. Human adjudication is outside the library's scope.

[LibLib](https://svyable.github.io/LibLib/) · [Snowball](https://github.com/Svyable/snowball) · [Lightcone](https://github.com/Svyable/lightcone)

## F004 — joint evidence and distance

Three individually valid binary pair tables need not be jointly compatible. With a fixed, exact common population and fixed one-way margins, Lean proves an exact feasible triple-intersection interval, integer histogram witness, four triangle consistency inequalities, and an attaining minimum absolute pair-summary discrepancy. At most one global violation is positive under local feasibility. This is a diagnostic distance under assumptions, not a proposal to change observations. [Focused proof receipt](https://github.com/Svyable/FraudLib/actions/runs/52405772777); see [F004 verification](F004-VERIFICATION.md).

## Nested totals

Patients sit inside sites, sites inside arms and arms inside a trial. [NestedTotals](FraudLib/NestedTotals.lean) decides exactly whether every reported figure in such a hierarchy can hold at once. When they cannot, it names one total and one set of disjoint parts that contradict it. Lean proves that such a pair always exists, at any depth.

For example, suppose a report gives 37% of 30 participants overall, and 30%, 40% and 50% in three arms of 10. Each figure is possible alone. Together they require 11 people and 12 people. These numbers are invented.

Checking each total only against the level below it can miss a contradiction, and for every number of groups there is a case in which every figure is needed to see it. Both facts are proved. The underlying theory of nested interval constraints is classical (Hoffman, 1960); no priority is claimed. A contradiction does not show its cause.

### Withheld figures

[WithheldFigure](FraudLib/WithheldFigure.lean) computes exactly which values a missing or suppressed figure can take, given every other figure in the hierarchy. A reviewer can use it to recover a lost number. A data custodian can use it to check whether hiding a number protected it.

In an invented trial of 100 people, arm A reports 60, arm B is withheld, and one of arm B's two sites reports 25. The other site is also withheld, yet it must be 15. Withhold both sites and every value from 0 to 40 remains possible. Bounding suppressed cells is a classical problem (Cox, 1980); no priority is claimed.

## F011 · Publication provenance

[Figure and archive comparison](evidence/PMC6345402/README.md) includes a reproducible pixel comparison, Wayback CDX checks and source-linked publication, affiliation and funding records using paper-local author slots.

[Repeated panels across labels](evidence/paired-panels/README.md) covers grid matching, row centering, time-specific controls, archive replay and NIH project reconciliation.
[PDF image reuse](evidence/pdf-reuse/README.md) screens repeated objects and replays a caption conflict in Figure 1 of PMC9029762.

[International research record](docs/record.html) · [Figure 3C receipt and comparison methods](evidence/PMC6124398/README.md). The comparison distinguishes retraction flags, journal notices and image observations.

## Versioned evidence and cross-institution comparisons

The [optional LibLib bridge](bridge/README.md) verifies the effect of duplicate records, corrections and overlapping paper cohorts. Its [snapshot certificate](bridge/Snapshot.lean) checks arithmetic on encoded publication, notice and financial totals. Editorial status, identity and the scope of any decision require external source review.

## Global medical research observatory

[Explore coverage](https://svyable.github.io/FraudLib/observatory.html) · [Trace funding](https://svyable.github.io/FraudLib/observatory.html#funding) · [Methods](observatory/README.md) · [Payment overlap proof](bridge/payments/README.md)

Compare selected institutional affiliations, 220 country and territory codes and 42 medical subfields. Follow article identifiers to NIH RePORTER projects and compare CMS Open Payments totals by payer, year and payment class. These are bibliographic flags and reported financial relationships. They cannot measure hidden misconduct or infer responsibility.

## Private review of proof receipts

[Review and routing guide](referrals/) · Proof CI records a digest for independently replayed examples. Keep source review and recipient authorization private. A green run establishes only the encoded mathematical result.

[PubMed update review](observatory/pubmed/README.md) · [Search official editorial records](docs/pubmed.html)

[Annual PubMed coverage and PMID lookup](https://svyable.github.io/FraudLib/pubmed-index.html) · [Daily ingestion and replay](observatory/pubmed/ANNUAL.md)

[Review planner](https://svyable.github.io/FraudLib/review.html) · [Comparison method, allocation proof and field protocol](observatory/global/REVIEW.md)
