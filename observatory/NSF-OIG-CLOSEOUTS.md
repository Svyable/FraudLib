# NSF Office of Inspector General: bounded public closeout metadata pilot

**Observation date:** 29 December 2026 (UTC). This is a metadata-only, reviewed pilot, not a full archive or an allegation index.

This source complements ORI and publisher editorial-event sources by covering NSF oversight. The [official closeout catalog](https://oig.nsf.gov/home/group/investigations/page/case-closeout-memoranda?viewReport=false) separates investigated issue classifications from recorded outcome/action tags. The [NSF OIG investigation methodology](https://oig.nsf.gov/home/group/investigations/page/what-we-do-inv) describes closeout memoranda; its [FOIA page](https://oig.nsf.gov/home/group/resources-outreach/page/freedom-of-information-act) explains why the public records are redacted.

## Frozen observation and action-label counts

Before reviewing outcomes we chose the first 25 consecutive entries in the default catalog order, unfiltered, and retained same-date display order. The site showed 3,360 catalog entries. We read positions 1–25 from three result pages, then separately checked all 25 detail pages (including the full labels of two truncated classifications). The sampled close dates run from 2026-12-08 to 2026-05-05. This is not an incidence or prevalence sample of NSF funding or research; no denominator of funded projects or exposed people is available.

| Official action label | Count of sampled records carrying tag |
| --- | ---: |
| Administrative Action | 8 |
| Criminal/Civil Action | 3 |
| Monetary Recovery | 4 |
| Questionable Practice | 6 |
| Research Misconduct Finding | 1 |
| Unsubstantiated | 5 |
| Warning Letter | 3 |
| No action field shown | 1 |

Actions can overlap and are not a mutually exclusive partition. A classification such as fabrication or grant fraud identifies an investigated issue, not proof it occurred. An administrative action, warning or monetary recovery is not automatically a research misconduct finding, conviction, or attributable financial loss. The single explicit research-misconduct-finding **tag** is an official catalog assertion, not an independently verified adjudication or a new FraudLib finding. An unsubstantiated tag is distinct from an affirmative finding and does not alone establish innocence or exoneration. The record without a visible action field is indeterminate, not a no-action conclusion. No inference about any person, institution or publication is made.

## Reproducibility and access limits

- [Frozen metadata](nsf-oig-closeouts.json): report ID, detail URL, close date, observed order, separately transcribed issue and action tags, verification status and a SHA-256 of normalized public metadata. The aggregate is reconstructed offline by counting each tag once per valid record.
- Each digest hashes compact UTF-8 JSON, sorted keys, no ASCII escaping, excluding that row's digest field. The snapshot's rows digest hashes the complete ordered array, including row digests. These hashes bind our transcription, **not** original PDF or server bytes.
- The dynamic catalog was read with its public browser pagination. A plain HTTP request to the public UI data endpoint returned 406; no retries or undocumented automation path were used. The first document download control did not complete, and the viewer did not provide a stable public PDF href. Thus zero underlying memo PDFs are claimed verified. The detail pages remain direct, official source pointers.
- For later verification, open the detail URL, record source labels accurately, use its provided document control if accessible, and separately pin PDF bytes and documented factual findings when justified. Do not treat a changed catalog row or a missing tag as an adjudication. This pilot leaves the live source alone and does not schedule harvesting.
- Public evidence here is limited to official redacted source metadata. Do not attempt to reverse redaction, join cases to individuals or named awards, publish identifiers of subjects/witnesses, or infer a dollar loss. No full documents or case narratives are copied. No referrals or new allegations.

Run the offline checks from the repository root:

```sh
python3 scripts/verify_nsf_closeouts.py
python3 scripts/test_nsf_closeouts.py
```

The validator checks scope, consecutive rank, unique source IDs, descending dates, exact official detail URLs, known and nonduplicated tags, normalized row and aggregate digests. Synthetic tests ensure that investigated issue labels, multiple outcome tags, missing action fields, and explicit findings retain distinct meanings, and changed metadata is rejected. This validates the projection and aggregate, not the underlying authority's factual reasoning.
