# The economics of an investigation

Five questions that a research-integrity office, journal or funder meets, each answered by a theorem in Lean. None of these results says anything about whether a person did something wrong. Every number below is synthetic.

| Question | Answer | Verdict |
| --- | --- | --- |
| Which records should we check next? | The group with the largest drop in worst-case error. No fixed plan with as many checks does better. | THEOREM |
| How much distinct funding is behind several overlapping lists? | Exactly the totals between two simple limits. | THEOREM |
| How should credit be shared among reviewers? | Equal splitting can leave almost half the value unchecked. A fixed priority order leaves none. | THEOREM |
| When should an interim notice go up? | When the harm it would have avoided equals its cost. | THEOREM |
| Can we price checks one at a time? | Not in general. Checks can be worthless apart and decisive together. | FALSIFIER |

The mathematics is classical in each case and is credited below. What is added is one machine-checked statement for each use, with an example that attains the bound. One search on 30 December 2026 did not surface an earlier Lean version. That is not evidence that none exists.

## 1. Which records to check next

**Verdict: THEOREM.** [FraudLib/ReviewPlanner.lean](../FraudLib/ReviewPlanner.lean)

**In plain words.** Flagged records sit in groups. You can check only some and want to estimate how many are true matches. Start with one check per group, then keep giving the next check to the group where it lowers the worst-case error most. At every budget, no other fixed plan with at most as many checks has a smaller worst case, however ties are broken. This is the rule in the site's review planner.

**Statement.** Group `i` has `N` records and gets `k` checks. Its largest possible contribution to the mean squared error is `floor(N²/4)(N − k)/((N − 1)k)`, attained when half its records match, and the contributions add across groups. The next check in a group lowers this by `N floor(N²/4)/((N − 1)k(k + 1))`.

**Example.** Groups of 3 and 10 records with one check each have worst-case errors 2 and 25. The next check lowers them by 3/2 or by 125/9, so it goes to the larger group.

**Units.** Squared records. The square root is in records.

**Limits.** Simple random sampling without replacement in each group, the usual expanded count, equal cost per check, at least one check per group and no reading errors. Plans that adapt to results are not compared. The square root is an error size, not a confidence interval. The proof covers the rule and formulas. It does not cover the JavaScript that runs them.

**Declarations.** `mse_eq`, `worst_case`, `gain_eq`, `greedy_reaches`, `greedy_optimal`, `greedy_minimax`, `small_control`.

**Remains.** Unequal costs, adaptive plans and imperfect readers.

**Credit.** Neyman (1934) for stratified allocation; Gross (1956) and Fox (1966) for marginal allocation; [Federgruen and Groenevelt (1986)](https://pubsonline.informs.org/doi/fpi/10.1287/opre.34.6.909) for when greedy allocation is optimal.

## 2. Distinct funding behind overlapping lists

**Verdict: THEOREM.** [FraudLib/FundingUnion.lean](../FraudLib/FundingUnion.lean)

**In plain words.** Several lists each report a funding total, and the same money can appear on more than one list. If no unit is on more than `r` lists, the distinct total can be anything between two limits and nothing else. Report the range, not the sum.

**Statement.** For list totals `b₁, …, bₘ`, the possible distinct totals are exactly the whole numbers from `max(largest bᵢ, ceil(Σbᵢ/r))` to `Σbᵢ`.

**Example.** Lists of 60, 50 and 40 with nothing on all three leave 75 to 150 distinct units. The largest list alone would suggest 60.

**Units.** Whole units of one currency in one price year.

**Limits.** `r` must be known. Units may be split between lists. If awards cannot be split, both limits still hold, but some totals between them may be impossible. Funding attached to a paper is exposure, not loss and not misuse.

**Declarations.** `explains_iff`, `range`, `least_attained`, `three_lists`.

**Remains.** The exact set of totals for awards that cannot be split.

**Credit.** [McNaughton (1959)](https://econpapers.repec.org/RePEc:inm:ormnsc:v:6:y:1959:i:1:p:1-12) for the wrap-around argument.

## 3. Credit rules and who checks what

**Verdict: THEOREM.** [FraudLib/ReviewCredit.lean](../FraudLib/ReviewCredit.lean)

**In plain words.** Reviewers choose cases themselves. If the credit for a case is split equally among everyone who checks it, they can crowd onto one prominent case and nobody gains by leaving. Almost half the value can stay unchecked. If credit goes to whoever comes first in an order fixed in advance, every stable outcome is as good as the best assignment.

**Statement.** With `k` reviewers and equal splitting, every stable assignment covers at least `k/(2k − 1)` of the best possible value. For every `k` some stable assignment covers exactly that share.

**Example.** Three reviewers, one case worth 3 and two worth 1. All three on the first case is stable and covers 3 of a possible 5.

**Units.** Any one scale for the value of a completed check. The share has no unit.

**Limits.** Everyone knows the values, each reviewer takes one case, effort is free and one check settles a case. A second reading has no value in this model, so it is no argument against planned double review.

**Declarations.** `split_bound`, `split_tight`, `first_optimal`, `first_exists`.

**Remains.** Private information, checks that can fail and planned double review.

**Credit.** Vetta (2002) for the limit 1/2; Kleinberg and Oren (2011) for the matching factor in scientific credit, read here through [a later report](https://ngruver.github.io/data/incentives.pdf); [Marden and Wierman (2013)](https://scispace.com/pdf/distributed-welfare-games-23k45s4uvj.pdf) for the same share in distributed welfare games.

## 4. When to post an interim notice

**Verdict: THEOREM.** [FraudLib/NoticeTiming.lean](../FraudLib/NoticeTiming.lean)

**In plain words.** An investigation is open and nobody knows when it will end. An interim notice lowers the harm to readers but has a cost of its own. Wait until the harm the notice would have avoided equals its cost, then post. This never costs more than `2 − r/h` times what perfect foresight would have cost. Every other fixed waiting time, including never posting, has a worse guarantee.

**Statement.** Harm runs at rate `h` without a notice and `r < h` with one, and posting costs `c > 0`. The best waiting time is `c/(h − r)`, its guarantee is `2 − r/h`, and it is the only waiting time with that guarantee.

**Example.** With `h = 10` and `r = 2` per month and `c = 24`, post after three months. The guarantee is 9/5, and it is attained when the investigation ends as the notice goes up: 54 against 30.

**Units.** Harm per month for `h` and `r`, harm for `c`, months for the wait.

**Limits.** The three inputs are judgements the user must supply. The rule is fixed in advance and ignores evidence that arrives during the wait. It does not replace a journal's own policy or say that a concern is justified.

**Declarations.** `hindsight_le`, `hindsight_attained`, `breakEven_guarantee`, `breakEven_unique`, `three_months`.

**Remains.** Randomized rules and evidence that arrives over time.

**Credit.** Karlin, Manasse, Rudolph and Sleator (1988) for the factor 2; [Lotker, Patt-Shamir and Rawitz (2008)](https://arxiv.org/abs/0802.2832) for two options with a remaining rate; [Cui and Dinitz (2025)](https://arxiv.org/abs/2508.06809), who state the ratio `2 − a`.

## 5. Checks that only work together

**Verdict: FALSIFIER.** [FraudLib/JointChecks.lean](../FraudLib/JointChecks.lean)

**In plain words.** The rule "buy a check only if it is worth its price alone" can fail completely. Think of unlabelled group results and the sealed allocation key. Neither says which group did better, and together they settle it. For every number of checks there is a design in which any plan that stops short gains nothing and the full set gains everything.

**Statement.** Take `n` fair yes/no checks where the decision depends on whether the number of positives is odd. For every set of actions and payoffs, a plan gains at most the full-information gain times the share of cases in which it reads all `n`. With a price per check, the best plan reads all of them or none.

**Example.** Acting pays 1 if the answer is yes and loses 1 if it is no, and doing nothing pays 0. Every plan that stops short averages 0 at best. Reading everything averages 1/2, which is what perfect knowledge would earn.

**Units.** The payoff scale of the decision, averaged over the `2ⁿ` equally likely patterns.

**Limits.** This is a counterexample to pricing checks singly. It does not say that real checks behave this way. The library's additive [audit portfolio](../FraudLib/AuditPortfolio.lean) needs checks whose values add, and gives this kind of check a benefit of 0.

**Declarations.** `completion_bound`, `all_or_nothing`, `unfinished_worthless`, `one_at_a_time_fails`, `portfolio_blind`.

**Remains.** A usable condition on real checks under which pricing them singly is safe.

**Credit.** Parity as a one-time pad is classical; Radner and Stiglitz (1984) on the small value of a little information; [Börgers, Hernando-Veciana and Krähmer](https://mpra.ub.uni-muenchen.de/29124/) on signals that complement each other.

## Check it yourself

From the repository root, with the Lean version in `lean-toolchain`:

```sh
bash economics/verify.sh
```

This builds the six files with warnings as errors, checks 25 named theorems against Lean's three standard axioms, and replays the compiled proofs and everything they import in a fresh kernel process. A separate [Python script](crosscheck.py) then compares the formulas with brute force on small cases in exact arithmetic. The script tests the statements, and the proofs do not depend on it.

## Why there is no Mathlib dependency

All five results need only whole numbers and fractions, so they live in the library core and use Lean's standard library. Two of them reuse `FraudLib.Simultaneous`, and the last uses `FraudLib.AuditPortfolio`. Mathlib or MathEconLib would make every user download and build much more for no gain here. A future result that needs measure theory, or that connects to a MathEconLib theorem, belongs in a separate optional package, as the LibLib bridge already does.
