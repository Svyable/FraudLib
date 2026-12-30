# FraudLib • task board

[F007, F008 and F012](../CALIBRATION.md) include exact integer bounds, attaining examples and model limits. Their verification status follows the proof workflow for the revision in use.

F004 compatibility and minimum L1 discrepancy have [focused Lean verification](https://github.com/Svyable/FraudLib/actions/runs/52405772777). The separate limits, least equal limit and weighted versions are also verified, see [F004 budget verification](../F004-BUDGET-VERIFICATION.md). F001 and F002 have exact focused Lean verification at [d7a9979e](https://github.com/Svyable/FraudLib/actions/runs/52402672938). Unlisted results require separate verification. Each requires exact scope, independent replay, an attaining example and a broken-assumption control. Start small, prefer existing upstream APIs, and avoid duplicate work.

| ID | Task | Exact deliverable |
|---|---|---|
| F001 | Rounded mean consistency | Necessary/sufficient exact integer aggregate feasibility for bounded integer observations, under half up and under any rule that rounds to a nearest value. |
| F002 | Intent non-identifiability | Identical observed evidence compatible with opposite latent histories; no observation-only classifier can distinguish both. |
| F003 | Count/denominator coherence | Exact integer feasibility of rounded reported percentages and sample sizes. |
| F004 | Cross-table consistency | Joint marginals with a constructive feasibility certificate or counterexample. |
| F005 | Conservation ledger | Opening + inflows − outflows = closing; identify arithmetic discrepancies without attributing intent. |
| F006 | Missing observations | Tight valid mean/ratio ranges under explicit missing-value and bound assumptions. |
| F007 | Multiple testing | Provable false-alarm control under dependence (union bound), clear threshold assumptions. |
| F008 | Base-rate calibration | Positive predictive value as a function of sensitivity, specificity and prevalence; synthetic examples. |
| F009 | Model sensitivity | Same data, alternative plausible assumptions; exact robust bounds when available. |
| F010 | Duplicate summaries | Distinguish collision and identity; no claim that matching summary values identify duplicated subjects. |
| F011 | Evidence versioning | Exact receipt/claim matching with LibLib; correction/supersession preservation. |
| F012 | Audit allocation | Expected value of an independent audit under explicit costs/error rates, using MEL where appropriate. |

A successful check is not a verdict. Use only lawfully public aggregate sources or synthetic inputs. No private data, public accusation lists or health recommendations.
