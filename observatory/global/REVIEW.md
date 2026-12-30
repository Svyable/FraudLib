# Planning an independent notice audit

[Review planner](https://svyable.github.io/FraudLib/review.html) · [Source and coverage](README.md)

Use the frozen OpenAlex Medicine cohort from 29 December 2026. The 2015–20 dates refer to publication. Choose one affiliation code or the worldwide frame. Choose either primary subfield or publication year before looking at verification outcomes. The two marginal tables do not identify their joint distribution. Do not sum across countries.

## Descriptive comparison

For article volumes Aᵢ, indexed flag counts Nᵢ, worldwide group rates rᵢ and worldwide overall rate r, compute B = r ΣAᵢ and E = Σ Aᵢrᵢ. The difference ΣNᵢ − B splits exactly into a composition term E − B and a within-group term Σ(Nᵢ − Aᵢrᵢ). The reference includes the selected cohort. This is a descriptive identity. It cannot isolate causes or estimate hidden misconduct.

For the US, 936,967 articles yield B = 817.43 and E = 802.38 by subfield. The 574 flags give a mix term of −15.05 and a remaining difference of −228.38. A smaller count could reflect less detection. A larger one could reflect more active correction.

## Fixed-cost design and proof

Target the number of flagged articles with a documented matching publisher retraction notice under a prespecified search protocol. Each completed review costs one slot. Take kᵢ independent-of-other-groups simple random draws without replacement within each nonempty group, at least one and at most Nᵢ. With yᵢ documented matches the unbiased expanded total is Σ Nᵢ yᵢ/kᵢ.

For a group of N records with M matches the sampled count is hypergeometric. Multiplying its variance by (N/k)² gives M(N−M)(N−k)/((N−1)k). A census has zero variance, including a singleton. The largest M(N−M) is floor(N²/4), attained at either nearest integer to N/2. Those worst cases can occur together and independent group variances add.

After one slot per nonempty group, the next slot reduces this worst variance by

    floor(N²/4) N / ((N−1) k (k+1)).

Each group's reductions decrease, so the largest remaining reduction is always an available next step. Choosing it repeatedly captures the largest feasible sum of reductions for the budget. The planner compares fractions by integer cross multiplication and breaks ties in source order. This minimizes worst variance among these fixed stratified designs with this estimator. Unequal costs, unresolved outcomes and verification errors require separate treatment. The displayed standard error is a design bound, not a confidence interval.

With 100 US slots and 37 nonempty subfields the worst standard error is 27.52 records. With 574 slots it is zero. Neither figure measures errors in the index itself.

## Field protocol

1. Archive the JSON export, eligibility criteria, cutoff date and query receipts. Obtain an authorized work-level frame with stable IDs, deduplicate within the selected cohort and reconcile every stratum against the snapshot. Stop on mismatch. Aggregates alone cannot supply a sample.
2. Freeze the ordered frame and record its digest, random generator, version and seed. Draw separately in each stratum using the exported checks column. Keep a private selection log. Do not replace hard-to-resolve records.
3. Have two reviewers independently check the publisher history, article identifier, notice direction, dates and any rescission. Record source URL, retrieval time, archived digest and disagreement resolution. Distinguish an explicit match, completed search without a match and incomplete review.
4. If checks remain incomplete, report expanded totals with those outcomes coded first zero and then one as a sensitivity range. Do not report the complete-response precision as covering missingness. Preserve corrections and avoid releasing personal allegations.

Run `node --test scripts/review.test.cjs` from the repository root. The tests reconcile both margins and compare the allocation to exhaustive small designs. The allocation rule and its error formulas are proved in [FraudLib/ReviewPlanner.lean](../../FraudLib/ReviewPlanner.lean). The JavaScript and its rounded display are checked by these tests, not by Lean.
