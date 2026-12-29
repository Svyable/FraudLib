# NIH funding across 511 registry records

[RePORTER](https://reporter.nih.gov/) · [ExPORTER](https://reporter.nih.gov/exporter) · [API](https://api.reporter.nih.gov/) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/help/) · [Projection](summary.json)

The cohort is the union of the original mean and within-group variance checks. The snapshot is from 29 December 2026. No researcher, payer, applicant or institution is assessed for conduct.

| Evidence route | Trials linked to NIH | Distinct application IDs | Whole application amounts in USD |
| --- | ---: | ---: | ---: |
| Clinical study file with exact trial and core project IDs | 164 | 1,540 | 2,018,718,372 |
| RePORTER publication links | 128 | 396 | 528,049,063 |
| Intersection | 67 | 69 | 88,220,307 |
| Union | 225 | 1,867 | 2,458,547,128 |

Each column uses its own distinct unit. Applications can be shared by several trials. The intersection in the application columns requires the same application ID on both routes, potentially via different studies. We deduplicate before summing. The historical range in agency data is fiscal 1985–2027. A center, renewal or shared resource can support many studies outside the selected set. These amounts cannot be allocated to particular trials, papers, people, or discrepancies. Do not add them to CMS transfers.

## Linkage

- Exact trial IDs were searched in ClinicalTrials.gov secondary IDs and the NIH ExPORTER clinical studies file. Of 155 trials with NIH-labelled identifiers, 151 led to NIH-administered applications. The export covers all labelled core links and adds coverage, reaching 170 trial records before agency filtering. Agency codes are taken from the returned application. We excluded 19 VA, 14 AHRQ and one ALLCDC application across both routes.
- Search PubMed secondary-source identifiers for every trial and include registry-supplied non-background references as retrieval candidates. Of 444 candidate IDs, one did not return an article record. Only exact article databank accessions to this cohort qualify on the indexed path, giving 366 PMIDs across 217 studies. The 14 studies with group means in the main publication category also get a separate reviewed-table path using 16 PMIDs. These two paths yield 124 and four trials respectively with eligible funding links. An accession may refer to a protocol, secondary analysis or shared cohort. It does not certify a particular sample or outcome.
- Query RePORTER publications and require the application ID and core project number to agree with the projects response. Expand clinical cores through project histories and use only the precise application pointers for publications. Exclude subprojects. Keep PI profiles as release-local role numbers and the institutional labels as reported, without fuzzy matching to authors. One application has no role ID. Each publication is checked against its own trial on the reviewed route.
- [CMS](../cms/) finds nine exact trial matches, including one also present in the NIH union. The two sources together reach 233 of the 511 IDs. For the other 278 trials the result is unknown. There is no assessment of completeness outside these specific query routes.

## Reproduction

Run `python3 -B observatory/followup/nih/replay.py` from the repository root to check public totals. Private reconstruction uses a fresh private directory outside this repository containing `tables.json`, a manually reviewed dictionary from study ID to a list of article IDs as strings. A blank dictionary omits this supplementary route and changes the totals. Use the same reviewed evidence and study set for release comparisons. The collector keeps compressed responses and request hashes in that directory. Use Python 3.11 and curl.

```sh
python3 -B observatory/followup/nih/sources.py "$private" "$queue"
python3 -B observatory/followup/nih/replay.py "$private" "$cms/result.json"
```

The replay compares with the checked-in projection. Use `--write` only to regenerate a reviewed projection. Review changes, especially record additions, null fields and missing matches. Keep individual records, role mappings, names, article and application links outside the public repository.
