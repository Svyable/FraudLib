# Evidence across institutions

Two questions drive this optional Lean bridge. Which papers are covered by at least one current decision? When do two cohorts have a strict ordering even if review is incomplete?

## Paper identity and revisions

[FindingLedger.lean](FindingLedger.lean) imports [LibLib.Registry](https://github.com/Svyable/LibLib/blob/a5974823742601754dfa802add974f8e261a7363/LibLib/Registry.lean) and [FraudLib.IntentBoundary](https://github.com/Svyable/FraudLib/blob/9ceee87a0d728c4d8e47f1d65330088d018a4491/FraudLib/IntentBoundary.lean). Each input finding has to be validated by a human against a source that explicitly covers the paper. Use stable, canonical identifiers. Keep a separate upstream record of source URLs and versions. One decision covering three papers needs three paper keys. A finding about a grant alone supplies no paper key.

The ledger combines raw events before any counting. A withdrawal cancels only the specified paper, authority, decision and revision. A replacement finding must have a fresh revision. Active findings are projected to paper IDs, then deduplicated by LibLib. Two active decisions covering the same paper contribute one paper. Withdrawing one keeps the other active.

Theorems prove exact membership, uniqueness, batch-order and repeated-import count invariance. An arbitrary batch consisting only of signals, retractions and settlements leaves that count unchanged. A retraction does not automatically withdraw a finding. A designated authority has to change the decision. Attribution, canonicalization, decision authenticity, scope and intent stay outside the kernel. The small executable list specification can serve as an oracle for testing faster database implementations.

## Comparing cohorts with shared papers

[SharedCoverage.lean](SharedCoverage.lean) models a binary review outcome on a fixed set of distinct papers, assigned once per paper. Use one review definition, period and source policy for both cohorts. Enter resolved positives, resolved negatives and unknowns separately. Silence in a source is insufficient to classify a paper as negative. A missing denominator rules out this comparison.

Let the cohort sizes be `nA, nB > 0`. Let `a,b` count resolved positives and `u,v` count unresolved papers unique to each cohort. Let `s` count unresolved papers included in both. For each cohort, positives plus unresolved papers cannot exceed its size. Define

```text
H(x,y,z) = (a + x + z) * nB > (b + y + z) * nA
```

Distinct unresolved papers can each take either outcome. Shared papers have the same outcome in both cohorts. Under these assumptions the exact tests are

| Question | Necessary and sufficient condition |
|---|---|
| Does A have a strictly higher share in every completion? | `H(0,v,0) AND H(0,v,s)` |
| Does A have a strictly higher share in some completion? | `H(u,0,0) OR H(u,0,s)` |

The private counts move the comparison in opposite directions. Each additional shared positive changes the signed cross-product gap by the same amount, `nB − nA`. Both endpoints are attainable. For equal cohort sizes the shared term cancels, and a strict lead is guaranteed exactly when `a > b + v`. If further constraints tie different unresolved papers together, the corner assignments may be infeasible.

Both controls are synthetic. Five positives versus four, each out of 100 with 20 shared unresolved papers and no other unknowns, always gives A a strict lead. With unequal denominators, 6/200 exceeds 2/100. Counting ten shared unknowns as positive reverses the comparison to 16/200 versus 12/100. These tests describe a specified review outcome and do not infer misconduct prevalence from a collection of cases.

## Reproduce

Use Lean 4.36.0, Bash and Python 3. Put LibLib at revision `a5974823742601754dfa802add974f8e261a7363` next to FraudLib, or set `LIBLIB_ROOT` to its absolute root. The script checks the three imported files by SHA-256 against that revision and FraudLib base `9ceee87a0d728c4d8e47f1d65330088d018a4491`. It uses a clean temporary build directory and leaves the parent Lake project unchanged.

```bash
bash bridge/verify.sh
python3 bridge/crosscheck.py
```

The first command compiles with warnings fatal, checks 32 named declarations (29 bridge declarations and three imported ones) against the standard axiom list, replays each target separately and replays both with all transitive imports in a fresh Lean kernel environment. The second compares the two endpoint tests with exact rational enumeration for every feasible pair with denominators through six. It exercises 11,767 pairs and 96,315 assignments. It is a bounded implementation test. The general results are Lean theorems.

## Frozen arithmetic inputs

[Snapshot.lean](Snapshot.lean) adds 16 closed checks on the 2026-12-29 review. These cover 42 worldwide OpenAlex Medicine subfields for 2015–2020, four education panels with at least 5,000 articles each, a separate 74-article comparison of two retraction indicators, and three currency-specific totals. Each `(a,b)` is an indexed count with its denominator. Each boolean pair records PubMed and Retraction Watch labels, respectively. The dollar totals represent US settlement principal, Australian grant refunds and Canadian study funding. They have distinct units and purposes. Identifying information and named case records are excluded.

The base source revisions above remain the provenance of these files. Their checked source hashes are identical on the later branches used in CI.
