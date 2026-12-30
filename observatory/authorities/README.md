# Case counts published by public authorities

`counts.json` holds 34 yearly rows from seven bodies, read on 30 December 2026. Every row links its report and page. `held` lists six sources that were left out and what would settle each one.

These bodies do different jobs. Some decide cases, some review decisions made by institutions, and some only count reports. Definitions, stages and years differ, so the rows should not be compared or ranked. A case closed without a finding does not name or clear a person.

For four bodies the parts add up to the cases closed, and a share is shown. For the other three the reports do not give a denominator that fits, so only counts are shown.

To add a year, copy the counts from the report itself, give the page, and run `python3 observatory/ledger/build.py` and the tests.
