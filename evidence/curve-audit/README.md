# Survival curve audit

[Board](../../docs/curve-audit.html) · [Snapshot](../../docs/curve-audit.json) · [Lean](Completion.lean)

## Reproduction

From the repository root run the following with Python 3.12, requests, numpy, Pillow, Playwright, Chrome and Tesseract English. Lean uses the repository toolchain.

```sh
python3 evidence/curve-audit/read.py
python3 evidence/curve-audit/replay.py
python3 evidence/curve-audit/calibrate.py
python3 evidence/curve-audit/browser.py
bash evidence/curve-audit/verify.sh
```

Manual Actions dispatch reruns the full second OCR pass. On PR and push the tests cover the fixed roster, exact rational witnesses, image calibration, browser and kernel replay.

## Inputs and scope

[Second OCR](https://github.com/Svyable/FraudLib/actions/runs/52671666491) uses the prior trial-figures.json, validates SHA-256 and uses Tesseract PSM 11 on doubled images. The snapshot index gives zero-based figure number, original width, height and indices of sequences located in spatial order. PSM 6 and 11 share an OCR engine. Agreement on a sequence cannot validate its meaning. Independent here means separate measurement and code, with a shared underlying source.

The three reviewed records were selected for overlapping panels and complete-looking rows. The sources array copies indices 8, 9 and 71 including original URLs and fingerprints. The figure label and time alignment were visually checked with [segmentation](https://github.com/Svyable/FraudLib/actions/runs/52671754823) and [panel review](https://github.com/Svyable/FraudLib/actions/runs/52671996409). In MORPHO figure 3D the initial read gave 75 and 57 for the negative gilteritinib group at months 12 and 36. The second OCR gave 715 and 5/7. The figure and cross-panel sums support 75 and 57.

- [MORPHO](https://pmc.ncbi.nlm.nih.gov/articles/PMC11095884/) figures 2A/B and 3A–D. RFS and OS risk rows are aligned at months 0 through 72 in 12-month increments. RFS is relapse-free survival and OS is overall survival. The OS comparison uses the sum across arms versus the sum across MRD groups. Four RFS identities share cells. Their agreement cannot detect every common-mode error.
- [S0016](https://pubmed.ncbi.nlm.nih.gov/41746629/) figure 1A–C. Compare pooled OS and progression-free survival counts with the sums of R-CHOP and CHOP-RIT at years 0, 5, 10, 15 and 20. No averaging of survival curves.
- [Publication pointers](https://github.com/Svyable/FraudLib/actions/runs/52671996409) and [applications](https://github.com/Svyable/FraudLib/actions/runs/52672225017) are provenance links. The latter run's trace job passed while its separate proof job used an obsolete working directory. The selected application years include later renewals.

## Image uncertainty

Inspect the two MORPHO panels at original resolution. Origin x = 571 or 2532, 215.2 pixels per year, month 24 near 1002 or 2963. The vertical anchors are tick centers 218 and 1008. Monthly median color height in a nine-column strip can include censor ticks. The second method counts horizontal support over 17 columns under stricter RGB thresholds. At 24 months the RFS modal spans are y = 389–393 and 443–447. The median estimates are 78.10% and 71.27%. Moving the sample center seven pixels either way changes the medians by at most one pixel for RFS. Printed RFS is 77.2% and 69.9%. Printed OS is 80.7% and 77.5%. Compare estimates with original plotting data and the exact landmark convention before interpreting differences. Pixel measurements are diagnostic and have no inferential error bars.

## What is proved

For ordinary unweighted Kaplan–Meier histories with all participants present initially, let n be initial size, r still at risk, c censored and d observed events. Expand tied events before censoring. Lean proves r q + c p ≤ n p for product p/q. Thus r/(r+d) ≤ p/q when r+d is positive. This lower bound is attained with all censorings first. The script exhaustively checks histories ending at positive risk through n = 9. Given a survival upper bound a/b in the comparison arm and a guaranteed count L in the other, (n+r−L)a < rb suffices for strict completed-count ordering.

The MORPHO specialization assumes 116 still at risk in the placebo arm and a rounded upper limit of 69.95%, with at least 129 event-free in the other arm. Matching pre/post-event conventions at exactly 24 months are essential. Each witness block is [censored before, events, censored after]. Synthetic completions assume censored participants can have either binary outcome at the landmark. The printed RFS one-person margin is sharp for the retained summaries. Alternative histories match only arm sizes, 12/24-month risk counts and rounded 24-month rates. They do not reconstruct patient records, full trajectories, MRD-specific timing, confidence intervals or log-rank tests. No reversal of a published finding has been established.
