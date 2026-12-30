# Ledger and measures

[Open the measures](https://svyable.github.io/FraudLib/contributors.html) · [Every finding](https://svyable.github.io/FraudLib/contributors.html?measure=findings) · [Sources](https://svyable.github.io/FraudLib/contributors.html?measure=sources)

* `findings.json` lists every finding published on the site on 30 December 2026: the claim, where the fact comes from, an ordinary explanation, whether the check ran again, who else confirmed it and the decision. Papers are listed by DOI, never by author. FL-C numbers point to the case register in pull request 18.
* `sources.json` lists what FraudLib reads, the terms and limits of each source, and the sources left out with the reason.
* `build.py` turns these files, the [authority counts](../authorities) and the committed snapshots into `docs/measures.json`. The file records the SHA-256 of every input.

```sh
python3 observatory/ledger/build.py          # rebuild
python3 observatory/ledger/build.py --check  # compare with the committed file
python3 observatory/ledger/test_ledger.py
node --test observatory/ledger/page.test.cjs
```

Standard library only. No network. The daily refresh of `docs/network.gz` does not change this file, so the page always matches a fixed release.

## The six measures

There is no combined score.

| Measure | Counted | Denominator | Not yet measurable |
|---|---|---|---|
| Coverage and depth | Articles marked retracted that lead to a retraction notice | Medicine articles marked retracted, 2015 to 2020 | How deeply each institution's papers were read |
| Confirmed discrepancies | Questions confirmed by a journal or reported earlier by someone else | Published questions about numbers or images | A rate by journal, country or institution |
| Official findings and actions | Yearly case outcomes, and notices by type | Cases closed by each authority | Outcomes by institution or country |
| Correction speed and openness | Retraction notices that give a reason, and the middle wait | Retraction notices that could be read | Time since the journal was told |
| Resolutions | Papers with one dated concern that later had a retraction, correction or reinstatement | Papers followed for the whole period | People cleared |
| Reviewers and reuse | Credits with a public source | None. The list was collected by hand | Hours and reuse |

**Intervals** are 95% Wilson score intervals. They describe sampling noise only. The notices are close to a full list, not a random sample, so read them as a guide to how little a small group can say.

**Waits.** The notice data gives the paper's year, not its date. The shortest wait assumes 31 December and the longest assumes 1 January. The middle of each is reported. Undated notices and notices older than their paper are left out.

**Other assumptions.** Each group can be counted again with same-day batches from one journal counted once, with notices since 2021 only, and for countries with one-country papers only.

**Places** are shown for journals only, as the best and worst place the interval allows. Countries and institutions get none, because journals write the notices.

**Concerns** use the cohort in [recovery](../recovery), so the retraction counts match that study: 952 of 3,323 within one year, 1,383 of 3,238 within two and 1,488 of 2,900 within three. This measure also counts a later correction or reinstatement.

## Adding or changing a finding

Edit `findings.json`, rebuild and run the tests. Only a public authority makes a finding official. A page that the ledger does not cover yet is printed by the test and does not fail it.
