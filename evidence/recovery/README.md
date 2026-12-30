# Evidence recovery

[Interactive review](https://svyable.github.io/FraudLib/evidence-map.html) · [Data and typed relationships](../../docs/evidence-map.json) · [Public review](https://github.com/Svyable/FraudLib/pull/69)

Ask what information is lost when outcomes, time points and analysis populations are read separately. Check whether a reader might miss a benefit, an adverse outcome, a null result, an honest correction or an already published qualification. This is a direction-neutral audit. Never score a person, infer competence or intent from a discrepancy, or count repeated reports as independent confirmations.

## Reviewed case and scope

SWOG S0016, [NCT00006721](https://clinicaltrials.gov/study/NCT00006721), was selected because the previous [figure audit](../curve-audit/) verified pooled and arm risk counts. It was not chosen from a statistical ranking. The case is exploratory. This project did not receive patient data. The linked reports use separate cutoffs and may use different evaluable samples. Do not pool their rates.

- [First report, PMID 23233710](https://pmc.ncbi.nlm.nih.gov/articles/PMC3732010/) abstract and Figure 4. [Longer follow-up, PMID 29356608](https://pmc.ncbi.nlm.nih.gov/articles/PMC6553811/) abstract. [Fifteen-year report, PMID 41746629](https://cdn.jamanetwork.com/article-minimal/2845507) Long-Term Efficacy, Figure 1A, timing of progression, Table 2, Prognostic Factors and Cause of Death. [PMC copy](https://pmc.ncbi.nlm.nih.gov/articles/PMC12947078/) and the publisher are two renderings of one report.
- The 2, 10 and 15 year outcome estimates are already published. At 15 years, read PFS, OS and sparse AML/MDS mortality together. The displayed p-values are study comparisons. They cannot be treated as independent tests of differences at the displayed landmarks. No treatment recommendation, new treatment finding or claim about suppression is made.
- Reconciliation is separate. The principal source problems are the opposite follow-up percentage gaps, inconsistent shares of first events and different FLIPI subgroup cure estimates. The totals alone cannot choose a replacement model estimate. An earlier output, different adjustment, rounding policy, a denominator change or a transcription problem could explain discrepancies. We did not quantify the effect on fitted results. The paper includes sensitivity analyses for missed progressions.
- The controls are the [MORPHO abstract](https://pubmed.ncbi.nlm.nih.gov/38471061/) and [RTOG reconstruction](../trial-risk/). MORPHO's authors already called attention to the subgroup. A difference in nominal subgroup significance does not establish an interaction. Verify the exact cutoff, statistical analysis plan and multiplicity controls before drawing a subgroup inference.
- For comparison see an [actual ORI finding](https://grants.nih.gov/grants/guide/notice-files/NOT-OD-18-186.html) in an unrelated case. Keep the scope of a finding exact. It cannot transfer to coauthors or institutions by association.

## An exact test for linked aggregates

All counts must describe the same population. Write A for living at last contact, D for deaths, E for observed first progressions or deaths, O and R for OS and PFS risk sets at the landmark, K for first events after it, and L for living people followed past it. The report defines PFS through first progression or death and censors living progression-free people at last contact. Require matched time origins and risk conventions. In particular, compare the use of registration and randomization, potential ties and the exact cutoff. If these differ, withhold the inference.

Among L people, those never recorded to progress occupy at most R−K slots. The others occupy at most E−D slots because each deceased person contributes one first event. So L+K+D ≤ R+E. This requires only the disjoint inclusions, not exact equality of the risk set at the cutoff. At ten years, K = 41+13 = 54, R = 243, E = 316, D = 171. This gives L ≤ 334 independently of 322. Nearest rounding to 99% with denominator 360 requires at least 355. The minimum conflict of 21 refers to counts under the model, not affected patients or fabricated records.

For the sharp one-landmark interval additionally exclude boundary ties. Among people observed beyond it, the three final states have counts R−K, L−(R−K), O−L. Their totals in the whole study are A+D−E, E−D and D. Feasibility is equivalent to

- D ≤ E ≤ A+D, K ≤ R ≤ O, R−K ≤ A+D−E
- max(0, O−D, R−K) ≤ L ≤ min(O, A, R−K+E−D).

[Recovery.lean](Recovery.lean) proves necessity and sufficiency for this aggregate model. Its constructive split puts as many late first events as possible among the long-followed living who progressed and assigns the rest to later deaths. This does not certify all patient histories or curve shapes. The two-landmark reconstruction subtracts nested late counts by state. The script checks nonnegative cells and sufficient capacity for first events in each suffix. The event-time bins and final contact bins are different variables. No individual linkage is inferred. Every percentage check allows half-point ties in either direction.

## Discovery pipeline

The [roster](../../docs/trial-risk.csv) contains 4,465 registry IDs with NIH sponsor or collaborator involvement, including prevention and supportive care. [Discovery run](https://github.com/Svyable/FraudLib/actions/runs/52689679778) reused the [frozen registry download](https://github.com/Svyable/FraudLib/actions/runs/52651607364). Artifacts can expire. For live regeneration run the commands below. Live results may drift. Record new versions separately.

1. Retain RESULT or DERIVED registry references with numeric PMIDs. The snapshot has 1,927 such trials and 3,362 distinct PMIDs.
2. Match exact NCT tokens in the PubMed Article element, including indexed accession numbers, and require a publication year. Among 3,045 reciprocal edges, 1,633 trials have a match, 561 have multiple and 521 have different years. A co-mention is insufficient evidence of identical samples.
3. Identify title cues in years strictly after the first linked year. Follow-up and updates, secondary analyses and patient-reported outcomes are overlapping search categories. N is a separate publication-type check for selected notices. The absence of an N tag does not establish current uncorrected status. The 159 retained IDs link 874 trial-publication pairs and 836 distinct articles. Missing links, same-year follow-ups and references without clear titles can escape the screen.
4. The JSON queue maps each trial to [PMID, publication year, flags]. R or D is the registry reference type. F, S, Q and N are the flags above. The graph records a multiway relation among trial, report, endpoint, both arms and horizon. The coverage relations share input vertices across methods, text and risk tables. The registry queue has no effect or integrity labels.

## Reproduce

Use Python 3.12, requests, Playwright with Chrome, and the pinned Lean toolchain. Run at repository root.

```sh
python3 evidence/recovery/replay.py
python3 evidence/recovery/source.py
python3 evidence/recovery/browser.py
bash evidence/recovery/verify.sh
# Optional live discovery
python3 evidence/trial-risk/scan.py
python3 evidence/recovery/scan.py
```

The fresh Lean kernel replay and axiom checks cover only the stated model. Python independently enumerates multisets of eight person states through size eight and checks even infeasible aggregate inputs through size five. This is independent arithmetic, not independent data collection.

## Publication and correction policy

Record a source version and locator, unit, population, missingness, hypotheses searched, competing endpoints, reasonable alternative explanations and what could falsify the proposed interpretation. Preserve disconfirming results. Verify the stated protocol and history of amendments, avoid post hoc threshold tuning, request interaction tests, and reserve independent replication for a separate sample. For a proposed new effect freeze one analysis plan before validation and disclose selection and multiplicity. Cases may be already reported, unresolved, computationally reproduced, corrected, superseded or externally adjudicated. Evidence strength and importance must stay separate.

A source check is a request for clarification. Seek independent statistical and domain review, give the investigators a fair chance to respond, and preserve dated correction links and credit. Retain the previous snapshot in Git history. Record what changed in a new reviewed version. If a concern resolves, make the resolution as prominent as the question. No automatic notifications or institutional risk scores. The [project evidence standard](../../EVIDENCE.md) applies throughout.

## Snapshot notes

The [source check](https://github.com/Svyable/FraudLib/actions/runs/52689838332) reads version 1 of PMC12947078. Its SHA-256 is recorded in the JSON. No PubMed correction link was returned for PMID 41746629 during this check. Indexing can lag. Check the publisher before using this snapshot. The external benchmark [CO.17](https://pubmed.ncbi.nlm.nih.gov/18946061/) is separate from the NIH-linked roster. Its KRAS analysis uses an available-tissue subset of the [original sample](https://pubmed.ncbi.nlm.nih.gov/18003960/), with a reported interaction, unlike a comparison of two subgroup significance labels.
