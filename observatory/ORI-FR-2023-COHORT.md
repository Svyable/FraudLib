# A source-reconciled 12-paper cohort: two official findings, twelve editorial events

**Evidence observation: 2026-12-29 UTC.** This is an independent bibliographic reconciliation of already published authority findings, not a new research-misconduct finding or a proof of financial loss.

The complete cohort is the twelve publication/retraction DOI pairs enumerated in [ORI's official case summary](https://ori.hhs.gov/content/case-summary-dannenberg-andrew) and in [Federal Register document 2023-19779](https://www.govinfo.gov/content/pkg/FR-2023-09-13/pdf/2023-19779.pdf) dated September 13, 2023. ORI's summary explicitly distinguishes Andrew J. Dannenberg, formerly of Weill Cornell Medical College, from the unrelated namesake Andrew L. Dannenberg at the University of Washington. Do not match by name alone or extend the documented respondent's findings to other authors. There is also a separate [Federal Register document 2023-19780](https://www.govinfo.gov/content/pkg/FR-2023-09-13/pdf/2023-19780.pdf), whose publication and grant identifier lists match this cohort. The two notices concern distinct respondents and actions, and neither should be discarded as a duplicate.

## Verified reconciliation

| Evidence unit | Count |
| --- | ---: |
| Original publications (unique DOI and PMID) | 12 |
| Retraction notices (unique DOI and PMID) | 12 |
| Original-to-notice and notice-to-original reciprocal NLM links | 24 |
| Federal Register notices | 2 |
| Original-to-federal notice associations (12 × 2) | 24 |
| Reciprocal original/federal comment direction links | 48 |
| Prior linked expression of concern | 1 |
| Raw Crossref notice update entries | 32 |
| Unique original/notice DOI edges | 12 |
| Exact duplicate source/type/date update rows within the captured metadata | 8 |

All 24 exact original and notice DOIs returned one matching PubMed record. All originals carry the retracted-publication type, all notices carry the retraction-notice type, and all twelve pairs have the exact reciprocal `RetractionIn`/`RetractionOf` references. These are catalog checks, not re-analysis of the papers.

Each original also has both Federal Register PMIDs as `CommentIn` targets, and both Federal records reciprocally list the same twelve original PMIDs as `CommentOn` targets: [37736072](https://pubmed.ncbi.nlm.nih.gov/37736072/) is pages 62800–62803 (FR 2023-19780); [37736073](https://pubmed.ncbi.nlm.nih.gov/37736073/) is pages 62803–62807 (FR 2023-19779). Shared journal title, date and overlapping boundary page are not sufficient evidence of duplicate notices. Conversely, summing the two case lists as publications would count the same twelve papers twice. The two official documents list the same nine grant identifiers (manual source check); this is neither an award disbursement nor financial loss calculation.

All notices in the twelve-pair cohort were published before the September 2023 authority announcement, with the following issue-date distribution:
- January 2020: 4
- May 2021: 1
- June 2022: 7

The [2019 editorial expression of concern](https://pubmed.ncbi.nlm.nih.gov/31371325/) is a distinct event with a reciprocal NLM link to PMID 22576212, not another retraction or authority finding.

## Why the Crossref deposit is a useful deduplication control

Every one of the twelve Crossref notice records contains a publisher-provided update targeting exactly the original DOI enumerated by ORI, and a Retraction Watch update to that same DOI. The eight AACR notices each have two identical publisher source/type/date update entries in the captured record; the four JBC notices have one each. Therefore the 32 raw rows have 24 distinct source/type/date observations and twelve distinct DOI-pair events.

Keep all source clocks: the four JBC publisher update records call the action a withdrawal, dated 2020-01-03, whereas Retraction Watch classifies each as a retraction dated 2019-12-02. For Cancer Discovery the issue date is 2021-05-01 and online/Retraction Watch date 2021-05-04. These are preserved metadata distinctions, not evidence of reporting inconsistency. Publisher-deposited catalog metadata verifies a bibliographic relationship but does not independently verify the scientific finding; Retraction Watch and publisher rows are different sources, not automatically separate editorial events.

## Full paired evidence

| Original | Retraction notice | PubMed notice issue date |
| --- | --- | --- |
| [22576212](https://pubmed.ncbi.nlm.nih.gov/22576212/) | [33947719](https://pubmed.ncbi.nlm.nih.gov/33947719/) | 2021 May |
| [18083712](https://pubmed.ncbi.nlm.nih.gov/18083712/) | [31900377](https://pubmed.ncbi.nlm.nih.gov/31900377/) | 2020 Jan 03 |
| [19158084](https://pubmed.ncbi.nlm.nih.gov/19158084/) | [31900379](https://pubmed.ncbi.nlm.nih.gov/31900379/) | 2020 Jan 03 |
| [24451373](https://pubmed.ncbi.nlm.nih.gov/24451373/) | [31900371](https://pubmed.ncbi.nlm.nih.gov/31900371/) | 2020 Jan 03 |
| [27467582](https://pubmed.ncbi.nlm.nih.gov/27467582/) | [31900372](https://pubmed.ncbi.nlm.nih.gov/31900372/) | 2020 Jan 03 |
| [19138996](https://pubmed.ncbi.nlm.nih.gov/19138996/) | [35652225](https://pubmed.ncbi.nlm.nih.gov/35652225/) | 2022 Jun 02 |
| [21372033](https://pubmed.ncbi.nlm.nih.gov/21372033/) | [35652231](https://pubmed.ncbi.nlm.nih.gov/35652231/) | 2022 Jun 02 |
| [22374940](https://pubmed.ncbi.nlm.nih.gov/22374940/) | [35652229](https://pubmed.ncbi.nlm.nih.gov/35652229/) | 2022 Jun 02 |
| [22787115](https://pubmed.ncbi.nlm.nih.gov/22787115/) | [35652223](https://pubmed.ncbi.nlm.nih.gov/35652223/) | 2022 Jun 02 |
| [23430756](https://pubmed.ncbi.nlm.nih.gov/23430756/) | [35652226](https://pubmed.ncbi.nlm.nih.gov/35652226/) | 2022 Jun 02 |
| [24736433](https://pubmed.ncbi.nlm.nih.gov/24736433/) | [35652230](https://pubmed.ncbi.nlm.nih.gov/35652230/) | 2022 Jun 02 |
| [25623217](https://pubmed.ncbi.nlm.nih.gov/25623217/) | [35652224](https://pubmed.ncbi.nlm.nih.gov/35652224/) | 2022 Jun 02 |

The [frozen metadata projection](ori-fr-2023-cohort.json) records all DOI pairs, source URLs, NLM directional relations, publication types, issue dates, Crossref update-to source/type/date rows, and exact response hashes for the ORI HTML, both GovInfo PDF responses, NLM JSON/XML and the twelve Crossref responses. The linked government PDF files include adjacent material on shared printed pages; the identity comparison is document/page scoped. Raw PDFs, article full texts, and unrelated content are not redistributed. No unpublished leads, new named allegations, identity profiling, referrals, or financial conclusions are included.

Recheck the **projection** offline from the repository root:

```sh
python3 scripts/verify_ori_fr_cohort.py
python3 scripts/test_ori_fr_cohort.py
```

The validator preserves reciprocal roles, exact DOI/PMID identities, both authority records, distinct source types, and complete cohort association counts; synthetic mutations reject swapped roles, wrong targets, missing links and collapsed authority IDs, and verify that added repeated metadata does not create a new event. Hashes attest to the recorded source responses and projection, not the original experiments. Reacquiring current metadata from the pinned URLs may produce changed bytes; such changes require versioned review, not automatic new conclusions.
