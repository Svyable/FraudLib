# How much censoring is required by the trial figure?

[Interactive comparison](https://svyable.github.io/FraudLib/censoring.html) · [Earlier audit](../citation-review/) · [2015 trial, Fig. 1A and C](https://cinj.org/sites/cinj/files/documents/Combined%20Nivolumab%20and%20Ipilimumab%20or%20Monotherapy%20in%20Untreated%20Melanoma.pdf#page=6) · [2019 secondary analysis, Figs. 8 and 9](https://doi.org/10.1371/journal.pone.0224137)

## Two checks

The trial reports combination-arm median progression-free survival of 11.5 and 11.2 months. At the month 11 risk table boundary, survival must still exceed half under the ordinary first-crossing definition. The 314-person overall combination arm has 116 at risk. At least 158 − 116 = 42 departures must have been censorings. In the 210-person PD-L1-negative subgroup the corresponding calculation gives 106 − 79 = 27. This check needs no digitization.

For month 12 we instead use conservative graphical floors. The displayed percentages in the secondary study are measured from its own axes at the step near month 12.5. The risk numbers below refer to month 12, before the sampled region. Both source formats from the secondary study agree on the six vertical centers used here.

| Population | Arm | Baseline | Risk set | Trial floor | Secondary step | Minimum censored |
|---|---|---:|---:|---:|---:|---:|
| Overall | Nivolumab | 316 | 50 | 40% | 15.85% | 77 |
| Overall | Ipilimumab | 315 | 24 | 15% | 7.76% | 24 |
| Overall | Combination | 314 | 65 | 45% | 20.73% | 77 |
| PD-L1 negative | Nivolumab | 208 | 31 | 30% | 15.07% | 32 |
| PD-L1 negative | Ipilimumab | 202 | 12 | 10% | 4.05% | 9 |
| PD-L1 negative | Combination | 210 | 42 | 40% | 19.95% | 42 |

The populations overlap. The arm sums are 178 overall and 83 in the subgroup. Reducing all thresholds by five percentage points gives 130 and 53 respectively. These are lower bounds conditional on graphical readings, not estimated censoring totals. They need not remain sharp given the full trajectory. A censoring can reflect administrative cutoff, among other reasons.

## Why the count bound is sharp

Start N equally weighted observations at one time, without delayed entry or returns. At the risk table boundary let R remain, with C earlier censorings and D = N − R − C observed events. Use survival immediately before that boundary, with matching conventions for ties. An event with Y at risk multiplies the estimate by (Y−1)/Y. A censoring removes one participant without changing the estimate. A tied event block expands into sequential event factors with the same product.

Swapping a censoring followed by an event into event-first order increases the event denominator. Repeating puts all D events first. The maximum possible product telescopes to (N−D)/N = (R+C)/N. A floor L therefore forces C ≥ max(0, ceil(NL)−R). This is attained given just the floor and counts by placing events first. A later survival floor also bounds the earlier product because the curve cannot rise. For a strict half threshold use floor(N/2)+1 in place of ceil(NL).

## Measurement and independent replay

The thresholds were chosen after inspecting Figure 1, rounded down conservatively. The source replay renders PDF page 6 at two resolutions with Poppler. In coordinates on a 1134 × 1512 grid the month axis runs from x ≈ 332 to 974 over 21 months. The strip x = 704 through 721 lies within months 12–13. The 100% and 0% anchors are y = 150.5 and 383 in A, 973 and 1205.5 in C. Blue, green and orange ink are separated by color dominance. The script requires multiple occupied columns and the lowest sampled height to exceed the stated floor. Sampling ink does not bound all rendering or transcription errors. The two renders use the same PDF. The sensitivity slider addresses a common downward shift in the selected floors.

Primary PDF SHA-256 is `23892fc13522a3d900badd0c60b9a55299ad1385be051a91ec506a825383ca28`. The independent risk-row transcription and PLOS vertical coordinates are checked against the [six-curve release](../../docs/survival.html). The secondary values use 100 × (1052.5 − y)/1025. The earlier review describes the four shifted steps and source hashes. The new comparison requires neither a next-month fit nor a chosen risk-fraction tolerance.

    python evidence/censoring/check.py
    python evidence/censoring/source.py
    python evidence/censoring/browser.py

The first check uses the Python standard library and enumerates every ordered event/censoring history through N = 11. The second needs internet, Poppler, Pillow, NumPy and requests. The third uses Playwright and Chrome. See the [workflow](../../.github/workflows/censoring.yml) for versions.

The question concerns whether both displays represent the same endpoint, population and cutoff. Reconstructed data, other cutoffs and alternative transformations require clarification. Neither this calculation nor the published plots determine which data were used for the reported logrank tests. No finding about intent, funding loss or trial conduct follows. To correct this audit, provide the panel, time, identifier and authoritative evidence in a repository issue.
