# Funding links and the limits of attribution

[Funding.lean](Funding.lean) imports LibLib.Registry. Every incidence links one vertex to an externally reconciled key consisting of funder, award reference and currency. The function visible discards unselected links, partitions by currency and applies LibLib's deduplication. One award amount is assigned per key, independently of the path used to find it. Names never resolve identities.

Fix a single currency, a common reporting basis and a counterfactual allocation rule. A project has a nonnegative integer budget in minor units and a nonempty set of allowed destinations. Split the destinations into a selected group and its complement. Each eligible side can receive an arbitrary nonnegative integer amount subject only to conservation. Keep unobserved uses outside unless a closed list is an explicit assumption.

- The minimum sums the budgets whose only possible destinations are selected.
- The maximum sums the budgets having at least one selected destination.
- Every integer between these bounds is attained. The inductive proof assigns max(low, target − remaining upper bound) to the next selected side and recurses.
- The answer is ambiguous exactly when a positive amount can go to either side of the cut.
- Reordering, repeating or merging duplicate incidence records leaves the entire attainable set unchanged for a fixed budget map. A changed award is a new observation. Resolve it before aggregating.

The synthetic tests use budgets 110, 25 and 40. The first can only go inside, the second can go either way and the last can only go outside. A target of 122 is attainable. Both 109 and 136 fail. A second control checks two currencies and repeated vertices.

This model cannot infer an historical allocation from an award, an agency pointer or an affiliation. Award values, name resolution, publication matching, API completeness and the browser implementation are external to Lean.

Run bash bridge/network/verify.sh under Lean 4.36.0 from a FraudLib checkout with a sibling LibLib checkout, or set LIBLIB_ROOT to its absolute path. The script checks 24 named declarations and replays both compiled modules and their dependencies.

## Comparing two journal selections

[Journals.lean](Journals.lean) treats a portfolio as a partition of distinct, reconciled awards in one currency. Each amount is in integer minor units. An award can be eligible for A, B, other uses, or any nonempty combination. A and B are disjoint publication groups. The model imposes budget conservation and eligibility only.

For each of A, B and their union, the minimum is the amount confined to that set and the maximum is the amount eligible for it. The six inequalities for x, y and x+y are necessary and sufficient for a simultaneous allocation. The constructive proof allocates the compulsory shared pool first, then uses amounts restricted to each side before the flexible pool. It disaggregates integer pool totals into conserving per-award splits.

For any attainable allocation x to A, the conditional interval for B is

    max(minB, minUnion − x) ≤ y ≤ min(maxB, maxUnion − x).

Both endpoints and every integer between them are attainable. Both individual maxima can occur together exactly when no positive award is eligible for both. The proof assumes eligibility and amounts supplied by the user or application. It establishes no paper costs, personal payments or findings of misconduct.
