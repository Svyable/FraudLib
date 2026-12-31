# Daily review leaderboards

[Open the board](https://svyable.github.io/FraudLib/leaderboards/) · [Priority list](https://svyable.github.io/FraudLib/leaderboards/today.json) · [Pages runs](https://github.com/Svyable/FraudLib/actions/workflows/pages.yml)

Use a task, notice type, journal or publisher to open a queue. Select **Role gaps** to compare labels or **Expected links** to read the scope of a documented notice. Every result includes an RW record number, the available source identifiers and a next step. Check the current notice and any later corrections or reinstatements before drawing conclusions.

The rankings measure work in the indexed sample. They lack the publication denominators needed to estimate journal or publisher performance. A missing label, shared identifier or one-way link cannot establish a research error or misconduct. No individual rankings, referrals, private evidence or outbound messages are generated.

## Counting rules

Count each Crossref / Retraction Watch record ID once, including records without an original DOI. A single publication or notice may contribute many rows. Journal and publisher labels are used as supplied. The rank number is an ordinal position by descending selected count, then alphabetical label. Zero counts are omitted. Filter the queue separately and export the visible selection or the entire ranked table.

Each record takes the first applicable path.

1. Hold source exclusions, conflicting nonempty original PMIDs for one original DOI and identifiers shared by original and notice. Review shared identifiers even on reinstatements.
2. Check remaining reinstatements at the publisher. There is no corresponding role test.
3. If either PMID is missing or invalid, look it up. Some journals are outside PubMed.
4. For all other rows, look up each PMID in both verified [annual snapshots](../pubmed/ANNUAL.md). If either record lacks an indexed article, check availability.
5. If both articles are present, compare their roles for retraction, correction or expression of concern. A gap means at least one expected role is absent.
6. If both roles are present, read the exact references and scope. Labels do not show that the two records point to one another.

Within the same catalog, compare the last two available frames from the [world build](../world/). The earlier frame may be the fixed reference, not yesterday. The first priorities are lost full matches, other changes in expected labels or availability, then DOI differences, then explicit EFetch pairs without both pointers. Stable gaps and unavailable citations follow, then held records and reinstatements, incomplete IDs and full role matches. Within a priority, order by known notice date descending, then RW number ascending. Unknown or future dates are omitted and sort last.

## First review batch

The [December 30 EFetch projection](relations.json) covers all 824 role gaps in the seed, plus 39 positive controls with reciprocal links in the update window. Two duplicated triples agree. The resulting 861 unique checks cover 863 catalog rows. Among the 824 gaps, 481 rows have a reciprocal link of a different type and 343 have no direct link in either direction between those exact PMIDs. One of the 39 controls carries an additional relationship. This makes 482 rows with another reciprocal link in the full board.

For example, record 68222 carries the catalog label Correction. [PubMed 41235429](https://pubmed.ncbi.nlm.nih.gov/41235429/) identifies [38244228](https://pubmed.ncbi.nlm.nih.gov/38244228/) with RetractionOf. The [publisher's notice](https://doi.org/10.1093/mtomcs/mfaf037) explains a retraction and replacement. A review should distinguish the [earlier notice](https://doi.org/10.1093/mtomcs/mfae021) and the [replacement](https://doi.org/10.1093/mtomcs/mfae048). This example illustrates why the dashboard keeps both sources.

Each batch stores the ordered request IDs and raw response SHA-256. The pair fields are article PMID, notice PMID, catalog kind, direct reference types from article to notice direct types in reverse, and the two DOI lists from PubMed ArticleIdList. Only pairs with both records uniquely returned were included. Unavailable records stay outside the projection. To independently compare these fields with current XML, run `python3 -B observatory/leaderboards/replay.py --fetch`. A response digest may change even when the selected links remain the same.

## Identifier review

A reciprocal link verifies a relation between two PMIDs. Check their DOI fields before assigning that relation to the two DOIs in the catalog. The EFetch projection lowercases and trims the supplied DOI strings. A nonempty, different list on either side takes priority over missing information on the other. Missing DOI evidence stays separate from a disagreement.

Of the 824 seed gaps, 755 match both DOI fields, 32 have a difference and 37 have incomplete DOI evidence. In 39 rows the expected action is a correction or expression of concern and the PMID relation is a retraction. Of these 39, 31 match both DOIs, five have a DOI difference and three have incomplete evidence. A disagreement can reflect multiple notices or versions. Never overwrite one source automatically.

## Directional evidence

The [December update window](../pubmed/) supplies positive observations only. For example, an observed ErratumIn without a corresponding ErratumFor in this window does not rule out the reverse relationship in older files. Count both directions only for the exact original PMID, notice PMID and event type. Eligible pairs are deduplicated by that triple before lookup. The summary distinguishes distinct lookup triples from catalog records.

On main, the Pages build restores the previous public checkpoint. Each scheduled run attempts up to 20 NLM EFetch batches of 60 pairs. Pushes and dispatches use up to four batches. The builder stops starting batches after two minutes. Never-tried pairs come first, followed by oldest attempts. A successful result becomes eligible again after 30 days. Responses missing either unique PMID cannot overwrite an earlier result. Failed pairs wait until another UTC day. The number of eligible triples may exceed one month's processing capacity. Check each receipt date. No check is a guarantee of current status.

An explicit EFetch observation replaces earlier window evidence for that triple. A zero requires both requested articles to have been returned exactly once. It means neither expected relation was present in that response. The in-memory XML is discarded. The public checkpoint keeps only identifiers, lookup dates, response digests and relationship indicators. Retain the original source when independently reviewing an item.

## Releases and local tracking

The existing [Pages job](../../.github/workflows/pages.yml) runs on main pushes, dispatch and a daily schedule at 11:17 UTC. The scheduled and dispatched runs refresh the [catalog](../ingest/) first. Pull requests test the pinned sources without live EFetch. The workflow summary lists the first five items. The board and 90-day Actions artifacts contain the following files.

- **summary.json** includes the source versions, totals, daily history, task definitions, field order and SHA-256 of queue.gz.
- **queue.gz** contains all priority-ordered rows. The browser verifies the digest before rendering. The before and after fields use bits 1 and 2 for original and notice roles, 4 and 8 for unavailable records. Null means outside scope.
- **today.json** supplies the first 25 records, their suggested checks, source versions and direct board links. Repeated releases can contain the same work. Use the RW number and fingerprint to deduplicate.
- **state.gz** stores link receipts and the last successful build per observed UTC day for up to 90 days. Directions use 1 for original to notice and 2 for notice to original. Missing evidence is null in the queue. A missing checkpoint starts a labeled baseline. Older source snapshots pause history.

Review marks stay in local browser storage. A changed identifier, label, notice date, link result or evidence source reopens the local check. Export before clearing site data. Treat exported local statuses as private. No status is counted as a public result.

## Offline replay

Use Python 3.11+, Git, Node 22 and a clean checkout. Fetch the two public index commits from the release summary. The example uses the initial December 28 and 29 snapshots with the tracked catalog seed.

```sh
git worktree add --detach ../roles-before f80772c7c5bf615537eb76ce9d6205a4895d93bb
git worktree add --detach ../roles-after 7decdadab5ea4d417077ae131c053bd5c1d8ed96
python3 -B -m unittest discover -s observatory/leaderboards
python3 -B observatory/leaderboards/build.py --indexes ../roles-before ../roles-after
node --check docs/leaderboards/board.js
python3 -B observatory/leaderboards/browser.py
python3 -m http.server --directory docs 8080
```

The browser test requires Playwright and Chromium. For a shallow clone, fetch both commits from origin first. Local replay verifies block lengths and manifest hashes. It reconstructs the seed, the dated EFetch projection and the positive window, without loading deployment history or making new XML requests. Use the matching archived network and checkpoint to inspect a later public release.

Crossref / Retraction Watch data from The Center For Scientific Integrity. See [source attribution](../ingest/README.md) and [NLM terms](https://www.ncbi.nlm.nih.gov/home/about/policies/). PubMed records may be incomplete or out of date. No endorsement by NLM, NIH or HHS is implied.
