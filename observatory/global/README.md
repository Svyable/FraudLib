# Global medicine series

This aggregate uses the [OpenAlex Works API](https://help.openalex.org/data/works/attributes/) on 29 December 2026. It counts 5,716,263 works of type article with a 2015–2020 publication date and Medicine as primary field (27). The numerator adds the OpenAlex retraction flag. Both queries request pulled records. The cohort years refer to publication, so follow-up varies across years. These are indexed flags. Withdrawals of retractions, attribution errors, coverage and reporting delays can affect them. No flag assigns responsibility to a person or institution.

The output provides 220 country and territory codes based on institutional affiliations. Cross-border articles count in each country. The sum of country flags is 5,566. The worldwide total of 4,987 is measured separately. The OpenAlex unknown group is preserved separately. Missing values in nested affiliations may overlap known values. See the [grouping rules](https://help.openalex.org/api/grouping/). A code with no matching records is outside this analysis. A matched code with no flagged records means no flags observed in the complete paired query. A zero denominator has no rate.

## How to reproduce

Use Python 3.11+ and curl. In a clean folder run the following commands beside the source files.

```sh
python3 global_medicine.py
python3 -m unittest test_global_medicine
python3 compact_global.py
```

The default responses folder caches each aggregate query by the SHA-256 digest of its URL. Each receipt records the query, UTC time, hash of unmodified response bytes, number of groups and number of matching works. The frozen tests check the original snapshot. New API runs can change with source updates. Use a new folder for later releases and review changes against the frozen comparison. The optional compact format replaces the fields of each country and the unknown group with triples of subfield index, denominator and flags. Indices refer to world.fields starting at zero. The conversion checks an exact round trip.

## Validation

Each country has separate publication-year and primary-subfield breakdowns. These are two marginal tables. Do not infer a country by year by subject joint table. Years are ordered 2015 through 2020 with each pair giving article count and flag count. Only positive article denominators appear in the subfield list. The collector checks both sums against every country, the worldwide totals and the unknown bucket.

The service caps grouped results at 200 in a single response. A full window triggers a second query with the opposite key order. The merger requires a nonempty overlap, identical shared values and contiguous key windows after sorting. Missing middle groups, changed counts, incomplete years, source errors or unpaired flags stop the build. A null response cannot supply a zero numerator.

OpenAlex data are available under [CC0](https://help.openalex.org/access/pricing/). This release includes only aggregate bibliographic counts. Use source-specific IDs, avoid interpreting small rates in isolation and retain the distinction between corrections, retractions, administrative findings and civil resolutions.

## Frozen release checks

All 93 decoded query responses passed digest replay. Among the 220 country and territory codes, 112 had one or more flagged works. There are 7,195 country and primary-subfield combinations with positive article denominators, and 1,275 nonempty country and publication-year combinations. All 378 pairs of denominators and flags from the earlier worldwide and eight-country panel agree with the new grouped queries. The largest country grouping returned 221 buckets including the unknown group. Two opposite 200-entry windows overlapped on 179 keys and agreed on every shared value after matching the years by key.

[Plan a stratified review](REVIEW.md) · [Interactive planner](https://svyable.github.io/FraudLib/review.html)
