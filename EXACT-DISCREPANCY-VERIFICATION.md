# Attained exact discrepancy certificates

The generic integer interface packages a nonnegative lower bound and a matching admissible witness. It certifies a budget threshold, monotonicity under restrictions, an additive minimum for independent products with additive costs, and a maximum lower bound for intersecting admissibility requirements on a shared choice. The intersection bound is exact iff a matching common witness exists. No general existence or novelty claim is made.

The actual F004 client packages the existing exact pair-overlap discrepancy theorem. Synthetic tests consume the budget theorem and independent product theorem. Separate shared-cost controls show a common requirement with minimum one is not additive, and a feasible intersection can require three when isolated optima are one and two.

## Verification

Frozen focused verification source: `9def8f75e3d695d489d86966bd4fe93d2ffdd072` ([run and job](https://github.com/Svyable/FraudLib/actions/runs/52408389067/job/162114016565)).

- Lean 4.36.0, Std only, full Lake build: 21 jobs.
- Explicit warning-fatal source and test compilation passed.
- 124 named standard-only declarations, including all 12 new declarations and controls listed in the audit.
- Independent fresh transitive kernel replay `lake env leanchecker --fresh --verbose FraudLibTest` passed.
- Exact source blobs: `FraudLib/ExactDiscrepancy.lean` = `af7a0ed73867a19cb1c3c8f7716b57f624da5637`; `FraudLib/CrossTableCertificate.lean` = `a5c511954e816e94106e67a641a73349d64ff391`; `FraudLib.lean` = `e619fec1fdc669f5572db35d93d6b750887a99e2`; `FraudLibTest.lean` = `951ffc4a870854a53db8ab92700e8e33ab4823ea`.
- Ported atop merged F004 budget base `9d19448f713c7dd476d575c5e933476e12a4203d` with verified source bytes unchanged; existing workflow branch trigger restored to normal main/pull requests. Native port CI is a separate gate.

These results concern mathematical hypothetical comparisons, not changing observed data, authenticity, or intent.
