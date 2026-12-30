# Survival analysis across NIH-indexed cancer papers

[Public desk](https://svyable.github.io/FraudLib/survival-scale.html) · [Lean proof](Censoring.lean) · [Screen receipts](screen.json) · [Cohort selection](../citation-review/README.md)

## What was screened

The frozen Europe PMC selection has 1,200 papers with at least 50 citations at capture. The search includes NIH extramural indexing, cancer terms and selected PLOS journals. Methods papers can qualify. The selection excluded indexed retracted publication types at capture. Database omissions, later notices and changes to publication status remain possible. We do not claim priority or misconduct.

The [discovery run](https://github.com/Svyable/FraudLib/actions/runs/52643213122) retrieved 1,174 first-version PMC XMLs with matching DOI. There were 26 failures. A survival vocabulary matched 225 article bodies and 248 papers with figure text, 291 distinct papers in their union. The [image pass](https://github.com/Svyable/FraudLib/actions/runs/52643862087) read 415 images with Tesseract. Twenty produced a standalone risk token. This is a locator with both false positives and false negatives. It does not verify a curve. The radiotherapy example illustrates the limitation. Its Figure 2 matched the token while Figures 1 and 3 required manual inspection.

Within the union, 132 candidate tables returned 1,545 decimal triples. Comparing the first value to the next two produced 34 leads. Header review eliminated 24 p-value matches in [Tables 4–7](https://doi.org/10.1371/journal.pone.0115383) and two dispersion/range matches in [Table 1](https://doi.org/10.1371/journal.pone.0024217.t001). Integers, unusual typography and nonadjacent cells can escape the pattern. These counts cannot estimate prevalence. The full Actions artifacts have limited retention. The frozen selection, summary hashes, all 34 leads and all 20 risk-token image identifiers are retained here.

## What a reader can reproduce

* [Colorectal cancer, 127 citations](https://doi.org/10.1371/journal.pone.0046684). Table 2 lists 58 people under age 60 in stages II and III but 92 in stage III. This violates nesting if the age rule and populations agree. Subtracting implies −34 in stage II. Exchanging 33 and 92 restores feasibility but is not an established correction. Check the handling of age 60. The age controls appear in survival models, so the underlying analysis table matters. Figure 2A starts at 62 low-expression patients and Figure 2D at 44 versus 63 and 45 in Table 2. An exclusion, event at time zero, or different boundary convention could account for this. All 12 displayed disease-free stage sums agree. Censoring examples use the plotted baselines. The five-year percentages in the text and subgroup counts need the same analysis population for those bounds to apply.
* [Head and neck cancer, 107 citations](https://doi.org/10.1371/journal.pone.0149886). Tables 3–5, PDF pages 9, 11 and 12. The chemotherapy interval descends. The oral-cavity adjusted and moderate-comorbidity univariate estimates fall below the lower endpoints.
* [Oligometastatic cancer, 104 citations](https://doi.org/10.1371/journal.pone.0195149). Tables 2–3, PDF pages 7 and 8, lung metastasis rows. One interval excludes its estimate and the other descends. Separately, in Figures 1 and 3 all 21 pooled counts equal the sums of the dose groups. The caption cites 361 patients while the body describes the smaller endpoint cohorts. The 36-month floors use the printed rates minus 0.5 percentage point. These are separate endpoints, never additive.
* [Advanced cancer, 75 citations](https://doi.org/10.1371/journal.pone.0025806). Tables 4–5, PDF pages 8 and 10. The papillary thyroid hazard ratio is below its lower limit. Two survival medians have descending limits. A row repeated in the text counts once.
* [Melanoma secondary analysis](https://doi.org/10.1371/journal.pone.0224137). A reverse-time calculation uses integer products and cumulative risk sets to independently check the [supplement replay](../citation-review/supplement_replay.py). The 31-person count at month nine was omitted in the supplement. The restored value changes the subgroup pseudo-event calculation from 0.372015 to 0.680938. This does not recover a valid clinical logrank test.

The publisher PDF and PMC XML are separate renderings of the same reports. They document what was printed. They provide no independent verification of patient data. Ordinary two-sided intervals from compatible procedures generally contain their estimates, but alternate constructions may differ. Request model output and version history before inferring the intended values. Submit corrections by DOI, table, row and source link.

## Funding provenance

[Publication and project receipts](https://github.com/Svyable/FraudLib/actions/runs/52644415725) are linked through PubMed IDs and NIH RePORTER application IDs. The papers acknowledge projects including CA72851 and CA129286 for colorectal cancer, CA97248 for head and neck cancer, CA14599 for radiotherapy and RR024148 for the BRAF study. The melanoma paper lists other support beyond the two RePORTER pointers. The seven application amounts describe the returned administrative records. Four notices are later than publication. No paper-level dollar allocation, recovery estimate or culpability is established.

## Proof and replay

A History starts with product 1/1. An event at risk count r+1 multiplies by r/(r+1), and a censoring leaves the product unchanged. There is no delayed entry, re-entry or weighting. At tied times, event factors precede censoring. The theorem envelope proves N times the product is at most R+C by induction. The eventPrefix and attain proofs construct an event-first path reaching equality. For b positive and a ≤ b, necessary and sharp prove the exact minimum for survival at least a/b is max(0, ceil(Na/b) − R). Sharpness uses only that threshold and the counts. Additional timing constraints can change it. Lean certifies arithmetic given the inputs. It cannot validate a graph reading or determine intent.

From repository root use the pinned Lean toolchain and the Python dependencies listed in the [workflow](../../.github/workflows/survival-scale.yml).

    bash evidence/survival-scale/verify.sh
    python3 evidence/survival-scale/curves.py
    python3 evidence/survival-scale/intervals.py
    python3 evidence/survival-scale/colorectal.py
    python3 evidence/survival-scale/grants.py
    python3 evidence/survival-scale/browser.py

The first two commands are offline after toolchain setup. The source replays use requests, Poppler and Tesseract. The browser uses Playwright and Chrome. To refresh discovery run scan.py then figures.py in a scratch checkout, or dispatch the workflow. Check changed sources and failures manually. The board stores the transcribed counts and published comparisons in its downloadable JSON. The two figures were read visually, with OCR corroboration of the colorectal pooled rows. No fabricated individual observations or patient-level reconstruction enter this audit.
