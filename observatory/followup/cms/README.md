# CMS research disclosures for the combined review set

Nine of 511 registry IDs match 1,322 distinct research payment records totaling USD 8,467,644.53 across eight payer IDs. The other 502 IDs returned no exact match. The 35 trial batches required 36 pages, including one second page.

The input contains one study per exact registry identifier in the union of the two age-summary checks. The 89 studies in the earlier sensitivity check are a subset. Both the year and recipient-class breakdowns in [the snapshot](summary.json) describe the same records. Adding the earlier sample, the two margins or NIH awards to this amount would double count or mix distinct measures.

The [CMS Open Payments](https://openpaymentsdata.cms.gov/about/api) research datasets cover US program years 2019 through 2025. The publication date on the retrieved records is 30 June 2026. The query requires the exact registry identifier in the clinical trial field, excluding partial, missing or differently formatted identifiers. A zero only means that this query returned no matches. A disclosed transfer may go to an institution or another entity. These values cannot assign funding to individual authors, price a paper or establish any relationship between funding and reporting accuracy.

## Reproduction

Use Python 3.11+ from the repository root. The public test checks aggregate margins, synthetic response validation and page completeness. To fetch fresh data, supply the private JSON array of 511 objects with an id field and use a separate private directory. Never commit that directory. It includes exact query URLs, trial-linked summaries and projected records. The public test runs without these inputs.

```sh
python3 -B observatory/followup/cms/test_cms.py
private=$(mktemp -d)
python3 -B observatory/followup/cms/collect.py "$queue" "$private"
python3 -B observatory/followup/cms/verify.py "$queue" "$private"
diff -u observatory/followup/cms/summary.json "$private/summary.json"
```

The collector requests only eight fields. It excludes recipient names and investigator identifiers. Each year is queried in five disjoint batches of up to 110 sorted trial IDs. Every page must echo the requested filter, selected fields and offset. The verifier checks all page lengths against reported counts, rejects duplicate annual dataset and record ID pairs using their SHA-256 digests, and reconciles exact cents by study, program year, recipient type and payer ID. Each private receipt includes the request URL, timestamp and response digest. Only aggregate margins and the number of payer IDs are public. Replaying the private projection checks the arithmetic. A fresh source retrieval can change the results.
