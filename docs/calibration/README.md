# Calibration desk

[Open the desk](https://svyable.github.io/FraudLib/calibration/) or open
`index.html` in a local browser. No input is uploaded. Synthetic examples
illustrate a discrepancy defined by a review protocol. Inputs are hypothetical,
not estimates for FraudLib screens or indicators of misconduct.

## Overlapping checks

Give each class the same finite grid size N. Supply marginal upper bounds
for positives among clean records and misses among target records. Use the
same check order. The voting rule flags at least k positives out of m checks.
A target record is missed exactly when at least m−k+1 checks are negative.

For each panel, search for the largest r ≤ N with k r ≤ Σ min(r, cap).
Use m−k+1 for k in the miss panel. Each column can contribute at most one
entry per row. Conversely, lay those clipped column totals out cyclically,
starting at the final column. Every one of the r rows receives enough entries.
The remaining rows can be blank because the constraints are upper bounds.
For the displayed example five rows are possible. Six require 12 positives,
while 11 are available.

The export contains both full constructions in compressed form. In a group,
count j from **zero at the right**. Place width ones in consecutive rows,
starting at (start + j × width) modulo r. Row numbering is zero based. For
r=0 every entry is zero. The visible sample is at most 10 rows by 16 checks.
A group such as `73*1000000` uses one bin. A search takes O(groups × log N)
integer operations and memory linear in groups. No independence assumption
is required. The two class laws must be free to vary separately for sharpness.

## Repeated looks

At every node in a finite tree assign a mass and nonnegative capital.
Masses sum from children to parent. Capital may decrease at a split but
cannot grow in total. A crossing occurs if capital is at least threshold
times mass. With starting capital at most B, the maximum mass crossing by
any time is min(N, floor(B/threshold)). The example attains 5 of 103 at
threshold 20. The user must justify the tree condition for their analysis.

## Base rates

For target count p per N, sensitivity s per N and false positive rate f per N,
precision is ps / (ps + (N−p)f). For a box of rates, check flag mass at both
prevalence endpoints with the lowest rates. If either is zero the overall
guarantee is undefined. Otherwise compare precision at the lowest prevalence,
lowest sensitivity and largest false positive rate to the goal. All comparisons
are exact. The displayed percentages round to four decimal places and guard
against rounding a nontrivial probability to zero or one.

For goal a/N, solve p((N−a)s + af) ≥ Naf using the same adverse rates.
If the coefficient is zero this inequality is automatic. Start at the
first solution, advancing from zero to one if the minimum false positive
rate is zero. Reject a candidate outside the grid or with possible zero
flag mass. If s=0, positive mass may also fail at the right endpoint.

## Audit budget

Each row contains cost, TP, FP, FN, TN, miss loss and unnecessary follow-up
loss. The four joint masses sum to a common positive scale across all rows.
Compare the lower of the two losses before a signal with the sum of the
two conditional minima after a signal. This gives the value of an independent
review in scaled loss units. Gains must add. A suffix dynamic program finds a
maximum-value subset under a separate cost cap. Ties skip the earlier item.
Costs can be zero. In the example rows 2 and 3 earn 16/20 against 15/20 for
a density-first choice.

## Reproduction

From the repository root run

```sh
node scripts/calibration.test.cjs
node scripts/replay-calibration.cjs FraudLib-voting.json
```

The second command takes a saved calculation. The replay checks internal
arithmetic consistency. It cannot authenticate input history. The tests
enumerate binary matrices, compare box tests to direct enumeration and
compare the portfolio result to unrestricted subset searches. Browser CI
checks the page at 320, 390 and 1,280 pixels, including a downloaded replay.

See [the Lean companion](https://github.com/Svyable/FraudLib/pull/75) for
formal statements and verification status. Browser and Node implementations
are separate from Lean. No patient-level data, identifiers or private records
are required.
