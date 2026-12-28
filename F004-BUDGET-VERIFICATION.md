# F004 budget-constrained diagnostic proof receipt

Verified proof source: [ec61e18a](https://github.com/Svyable/FraudLib/tree/ec61e18a6ddfcf23ea4e810435370847d5439111), exact [focused run 52407423136 / job 162110796056](https://github.com/Svyable/FraudLib/actions/runs/52407423136/job/162110796056). Lean 4.36.0, Std only. Full Lake build (17 jobs), explicit warning-fatal source and synthetic test checks, 112 named standard-only declaration audits (32 additional), and independent `lake env leanchecker --fresh --verbose FraudLibTest` all passed. The new source file contains 14 public theorems, seven definitions and one structure; the test module adds seven theorem controls and three synthetic definitions.

The clean integration branch preserves the merged F004 source blobs and desk. It carries the identical budget source (Git blob `70fba73825742377ed51d727e9d92632b554c30b`), umbrella and test source from the verified focused head; only the temporary branch trigger is removed from the proof workflow. A new native PR run must still establish CI at the integration head.

## Scope

Fix the exact common population, one-way margins and locally valid pair overlaps. Let (v) be the previously proved F004 minimum total absolute deviation among mathematically compatible hypothetical summaries.

- `possible_with_caps_iff`: nonnegative integer coordinate caps permit a compatible hypothetical comparison iff their sum is at least (v).
- `radiusFeasible_iff_minimum`, `minimumRadius_attained`: for a nonempty editable mask of size (m), the least common integer radius is `ceilDiv v m`. Zero caps fix immutable coordinates. `radiusFeasible_no_edit_iff` handles the empty mask.
- `weightedMinimum`: with nonnegative weights and nonempty mask, the attained least weighted absolute deviation is (v) times the minimum allowed weight. A zero weight can make this distance cost zero even when (v>0); that is not compatibility.

The synthetic control with margins (3,3,3), population 6 and overlaps (3,0,3) has discrepancy 3. Allowing AB and BC only gives minimum maximum deviation 2; caps (2,0,1) suffice and (1,0,1) do not. With weights (5,0,2), the minimum weighted cost is 6 even though immutable AC has weight zero.

Independent exact arithmetic controls, not proofs: enumeration N=1..8, 12,869 histograms, 17,026 locally valid summaries. 32,564 positive-gap editable-subset minimax and weighted minima with weights (0,2,5), and 459,702 cap triples with each cap in {0,1,2}; zero discrepancies against enumerated compatible summaries.

This is a mathematical diagnostic of required aggregate discrepancy budgets. No source record was edited or inferred, no particular actual correction was suggested, and no authenticity, intent, health or world-first claim follows. The inherited F004 references disclose classical binary marginal-polytope feasibility and local-to-global gluing prior art.
