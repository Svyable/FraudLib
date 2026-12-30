# From false alarms to a decision to review

All examples are synthetic. The unit of analysis is a prespecified check for a
verifiable discrepancy, such as a mismatch between a table and a source file.
A calibration exercise cannot assign intent. The conditional caps, prevalence,
null tree, error rates and losses must be separately justified for the intended
population. The modules estimate none of them.

## How many outcomes can trigger k checks?

[Simultaneous.lean](FraudLib/Simultaneous.lean) uses N equally weighted null
outcomes. A binary check with cap c is allowed at most c positives. With no
other restriction on dependence, the sharp maximum is the largest integer
r ≤ N satisfying

    k r ≤ Σⱼ min(r, cⱼ).

The forward proof counts entries in any r proposed rows after moving those
rows to the front. For the reverse proof, write min(r,cⱼ) consecutive ones
cyclically through the first r rows, continuing where the previous column
ended. The Lean construction starts with the rightmost column. No column
visits a row twice. Every row receives at least floor(Σ min(r,cⱼ)/r)
positives. Set the other rows to zero. Zero has a separate empty construction.
The exact count theorem requires k > 0.

Feasibility is downward closed. A certificate of optimality contains only the
count at r and the failure at r+1, or r=N. This justifies binary search without
enumerating all joint distributions. For k=1 the sharp maximum is the smaller
of N and the sum of caps. Two checks of size five can coincide perfectly.

For N=1,000 and caps 100, 3 and 2, two positives can occur on five rows.
The construction gives columns of sizes 5, 3 and 2. A sixth row requires
12 entries but has supply 11. This is a cap model. With fixed joint structure,
additional restrictions or exact marginals the construction needs rechecking.
The event tail problem has a long history, including
[k-out-of-n bounds](https://www.sciencedirect.com/science/article/pii/S0166218X15002735).
The implementation gives an integer witness on the declared grid.

## Two conditional laws and exact precision

[Voting.lean](FraudLib/Voting.lean) treats the two classes as separate
conditional populations of N atoms. For the target class, cap each check's
miss count. Missing the vote requires at least m−k+1 misses among m checks.
Write U for the sharp null alarm maximum and V for the sharp target miss
maximum. Every integer sensitivity and false positive pair in the box
[N−V,N] × [0,U] is attainable, in units of 1/N. The two panels can be
chosen separately. Fixed detector mechanisms can narrow that box.

For the three-check example, miss caps 20, 30 and 40 give V=45. The
sensitivity floor is 955/1,000. At prevalence 1/1,000 the worst precision is
955/(955 + 999×5) = 955/5,950. A target of 16% holds. A target of 17% fails.

[PredictiveValue.lean](FraudLib/PredictiveValue.lean) also covers arbitrary
integer boxes. For prevalence p/n and rates s,f on one common scale, true and
false positive masses are ps and (n−p)f. Undefined precision fails even a
zero target. To guarantee precision a/b throughout a box, test for positive
flag mass at both prevalence endpoints with both rates minimized. Then test
the precision inequality at minimum prevalence, minimum sensitivity and
maximum false positive rate. All three tests are necessary and sufficient.

With both rates positive the minimum prevalence count is

    ceil(n a f / ((b−a)s + a f)).

The module handles zero coefficient and zero flags separately. At sensitivity
and specificity 99% with prevalence 1/1,000, precision is just 99/1,098.
The smallest prevalence meeting a 50% target is 10/1,000.

## Repeated looks

[Anytime.lean](FraudLib/Anytime.lean) encodes a finite history tree. The mass
of a node is its descendant leaf weight. Its capital is the local score
times that mass. Each pair of children may use at most the parent's capital
in total. Under this condition the mass of first crossings at score t>0 is
at most min(N, floor(B/t)) for initial budget B. A single split attains it.
Two disjoint 1/20 looks can instead alert on 2/20 when the budget condition
is dropped. Fixed nonnegative portfolios of valid strategies preserve the
condition. The sequential cap can be used as a marginal input to a panel,
but unrestricted panel sharpness need not persist for fixed trees.

This is a finite integer specialization of the reasoning behind Ville's
inequality. See [Howard et al.](https://arxiv.org/abs/1808.03204).
A similarity score by itself supplies no valid capital process.

## Limited audit resources

[AuditPortfolio.lean](FraudLib/AuditPortfolio.lean) compares the best binary
follow-up decision before and after seeing an imperfect binary review. Use
joint masses TP, FP, FN and TN on a common denominator across items, with
losses M for a missed discrepancy and E for extra follow-up. The gain is

    min((TP+FN) M, (FP+TN) E) − min(TP M, FP E) − min(FN M, TN E).

It is positive exactly when the preferred action strictly switches between
signal outcomes. Paying for a review consumes a separate budget. The vector
dynamic program proves an attaining sublist and an upper bound against every
feasible sublist. An item can appear at most once per input position, even at
zero cost. Ties skip the current item. For (cost,gain) pairs (4,7), (5,8),
(5,8) with budget 10, choosing by density gives 15 while the optimum is 16.

This assumes gains add, losses share a unit, and reviews cannot change each
other's payoffs or inform a later choice of review. Shared evidence and
adaptive review portfolios need a different objective.

## Verification

Run the following from the repository root using its pinned Lean toolchain.

```sh
lake build
lake env leanchecker --fresh --verbose FraudLibTest
```

The proof workflow checks out the exact pull request commit, audits each new
named theorem against the standard axiom allowlist and replays the transitive
imports of FraudLibTest. The proofs apply to the Lean definitions. They do
not validate source data, a browser implementation or a decision about a person.
