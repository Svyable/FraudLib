# A4 research transfers

[PubMed 37458272](https://pubmed.ncbi.nlm.nih.gov/37458272/) identifies [NCT02008357](https://clinicaltrials.gov/study/NCT02008357). The [CMS Open Payments](https://openpaymentsdata.cms.gov/about/api) query uses that exact identifier in each 2019–25 Research Payment Data release. The [snapshot](public.json) records query URLs, UTC retrieval times and SHA-256 digests of responses. The collector retains no personal details or individual transfers.

The 962 records sum to USD 34,332,513.83. Each annual dataset and record ID pair counts once. The year and recipient-type tables each describe those same records. The 33 selected profile links in the original panel overlap this study. Never add these views. Exact-ID coverage excludes absent or differently formatted IDs and other years. Zero matches means only that the query returned none. These research transfers cannot establish the trial budget, paper costs, author compensation or misconduct.

Two separate record queries reproduce USD 13,167.00 in teaching-hospital transfers for NCT04124614. They check the [payment overlap](../../bridge/payments/README.md) example. They contribute nothing to the A4 totals. The two positive matches alone cannot establish that the original intersection was exhaustive.

## Replay

Use Python 3.11+ from the repository root. Offline tests check the projection and frozen aggregates. An optional online run queries the [catalog](https://openpaymentsdata.cms.gov/data.json), seven annual datasets and both institutional controls. It refuses incomplete pages, changed release dates on returned rows, unknown recipient types and inconsistent totals. It only writes to a new destination after successful validation.

    python3 -B observatory/a4/test_a4.py
    python3 -B observatory/a4/fetch.py /tmp/a4-replay.json

Compare the aggregates and response digests with the snapshot. Retrieval timestamps will differ. A changed digest requires a source check because even ordering or metadata changes can alter response bytes.
