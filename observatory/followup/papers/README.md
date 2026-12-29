# Comparison with published baseline ages

On 29 December 2026 we followed up 89 trial registry tables where the absolute difference between the count-weighted group means and the displayed total exceeded one year. This selected set cannot estimate error rates or misconduct. Checks concern reported ages in years. They have no direct interpretation for efficacy or safety.

## What could be compared

The registry supplied non-background references for 40 studies, covering 65 distinct PubMed IDs. Exact identifier searches in Europe PMC returned at least one result for 69 studies. The 364 search hits contained 349 distinct PubMed IDs. A hit may describe a protocol, commentary, review, subset, companion analysis or unrelated cohort. Counts across search routes overlap.

We recorded some age figures for 44 studies, including figures that could not be joined. For 17 studies we found publication means and sample sizes corresponding to every registry group, sometimes across more than one article. Four of the 17 count-weighted intervals overlap the registry total after allowing rounding of the published group means and the registry total. The other 13 remain disjoint under this specific pooling assumption. Some articles explicitly separate participants and caregivers or use a larger comparison cohort. A disjoint interval can therefore identify a change of population. It cannot establish why a number was entered.

Five linked corrections associated with three studies addressed other fields, including attribution, measurement units and a demographic count. No prior report of the specific age comparisons was identified in the material reviewed. Search coverage is incomplete and priority is unknown.

## Search and comparison rules

1. Use the frozen registry list, preserving original decimal strings and group order with the total last. Capture registry references excluding those labelled background.
2. Search the [Europe PMC REST service](https://europepmc.org/RestfulWebService) with the exact quoted registration ID, including indexed full text. Search [PubMed and PMC](https://www.ncbi.nlm.nih.gov/books/NBK25501/) for the IDs in batches. Follow article identifiers into PubMed records, PMC full-text XML and journal tables where available. Supplement with targeted title and trial searches. No assumption of complete article access is made.
3. Check registration and cohort evidence separately. Compare intervention labels, counts, participant roles, dates and sites where reported. Withhold joins on conflicting designs or title resemblance alone. An explicit registration ID can occur in the wrong context. Exclude median-only tables from the mean calculation. Do not substitute standard errors for standard deviations.
4. For selected and registration-linked PubMed records inspect linked corrections, retractions and expressions of concern. Search groups of up to three registration IDs with age, discrepancy, correction and erratum terms. Inspect potentially relevant notices. Two indexed candidates lacked parsed article metadata. This review cannot exclude unpublished correspondence, later corrections, inaccessible material or unindexed reports.
5. Give each study one primary review category. The categories describe the best evidence available. Three studies assigned to the subpopulation category also provide sufficient means for the complete arithmetic comparison. This yields 17 complete comparisons from 14 in the reported-arm category and three in the subpopulation category.
6. For each printed mean take half a unit in its final decimal place on either side. Multiply both endpoints by the corresponding positive count, sum over groups, and divide by total count. Test this closed interval against the similarly expanded registry total with exact rational numbers. An overlap only establishes compatibility of the displayed means under the assumptions.

## Replay

Run `python3 observatory/followup/papers/replay.py` from the repository root with Python 3.11 or later. This public run checks accounting identities and synthetic controls. It cannot reconstruct source matches. Only aggregate counts are published here.

An authorized reviewer with the private projection can supply `--private /path/to/result.json` to recompute all aggregate counts, recheck the one-year inclusion criterion and independently reconstruct interval comparisons. Review of the underlying articles and any superseding correction remains necessary. The script performs no network requests.
