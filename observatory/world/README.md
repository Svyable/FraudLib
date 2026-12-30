# Global research records

[Directory](https://svyable.github.io/FraudLib/world.html) · [Publisher authentication](https://svyable.github.io/FraudLib/world.html#orcid) · [Correction history](https://svyable.github.io/FraudLib/world.html#changes) · [Lean](Longitudinal.lean)

## What each record supports

An organization profile is a starting point for a source review. Check the campus, dates, original article, role of each contributor, publisher updates and responses. Consult the actual decision and any amendments before acting. A label can change as indexing improves. Records without links may simply be outside the sample. There is no ranking or decision rule.

### Organization identity

The [Research Organization Registry v2.17](https://github.com/ror-community/ror-updates/releases/tag/v2.17) is a [CC0 release](https://ror.readme.io/docs/data-dump). The importer pins its Git revision, Git blob and SHA-256, requires unique IDs and keeps active, inactive and withdrawn records. Of 153,858 entries, 149,903 are active. Locations cover 232 country or territory codes. Aliases can be historical. Never assign a parent’s, successor’s or similarly named organization’s publications to the record being viewed.

The fixed [medical panel](../README.md) connects by exact ROR. The additional selection uses the [Retraction Watch catalog from the Center for Scientific Integrity via Crossref](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/), [release 8dba7893](https://gitlab.com/crossref/retraction-watch-data/-/commit/8dba7893f97ff393b4920bb56395bc2cc54d3306). This catalog is CC0. The selection uses the repository seed before any rolling feed refresh. It can differ from the funding network.

- Exclude the 34 quarantined record IDs, missing or identical article and notice DOIs, identical nonempty PMIDs and DOI strings containing query separators. An uncertain article or event date is withheld.
- Include corrections and reinstatements directly. For a retraction or expression of concern, also require distinct original and notice PMIDs bearing the corresponding PubMed roles on 29 December. These checks support direction. To verify the actual relationship, read the documents.
- Request the original DOIs in batches from [OpenAlex](https://help.openalex.org/). Require one exact DOI result, compatible available PMIDs and at least one exact direct authorship ROR in the pinned directory. An institution can appear on many articles. Each article can have several RORs and several notices. The record counts are neither misconduct findings nor rates.
- The public projection [world-links.gz](https://svyable.github.io/FraudLib/world-links.gz) preserves query URLs, response SHA-256 values, scope, retrieval day and missing batches. No author names are retained. A complete selection with the same target can be reused from Pages. A fresh public API response may differ. Preserve an export for comparisons. The browser can separately request a recent OpenAlex sample of up to 100 flagged works by organization. It rechecks the OpenAlex and ROR identifiers on the same authorship.

### Researcher identifier

The user supplies an article DOI and ORCID. [ORCID check digits](https://support.orcid.org/hc/en-us/articles/360006897674-Structure-of-the-ORCID-Identifier) detect some transcription errors. The optional [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-filters/) request sends only the DOI. Check the returned DOI, exact iD and Boolean authentication field on the same author. Repeated slots require manual review. An unmarked iD, a missing field or a network failure remains inconclusive.

The two eLife examples are open-science training papers, selected solely as positive controls. Credit the authors of [10.7554/eLife.64719](https://doi.org/10.7554/eLife.64719) and [10.7554/eLife.89736](https://doi.org/10.7554/eLife.89736) and eLife. The [versioned publisher XML](https://github.com/elifesciences/elife-article-xml/tree/35b095bc4b3b9d1d9f7c66e0f27c923b6e97c804/articles) is CC BY 4.0. We extract only article DOI, author position, authenticated ORCID, explicit affiliation RORs and source receipts. The 57 authenticated positions represent 55 distinct iDs. Each affiliation uses the author’s explicit XML reference. These examples are separate from the review sample. A source assertion cannot identify the person presently operating a device or establish responsibility for a result.

### Longitudinal audit

Derived from U.S. National Library of Medicine data. The snapshot may be incomplete or outdated. No NLM, NIH or HHS endorsement. See [annual replay](../pubmed/ANNUAL.md).

The comparison uses the union of distinct active PMIDs on [28 December](https://github.com/Svyable/FraudLib/tree/f80772c7c5bf615537eb76ce9d6205a4895d93bb) and [29 December 2026](https://github.com/Svyable/FraudLib/tree/7decdadab5ea4d417077ae131c053bd5c1d8ed96). We check every block against its manifest before reading 16-bit masks. The build counts gains, losses and retained labels with bit operations and independently enumerates changed keys. Earlier intervals show aggregate totals only. On deployment, the build also attempts a comparison from 29 December to the latest later commit on the 2026 PubMed branch. A failed refresh is shown. The underlying annual collector must be rolled over separately for a new year.

[New PubMed labels](https://svyable.github.io/FraudLib/world.html#updates) are a separate selection. For the pinned interval, take PMIDs gaining a retracted article, article with erratum or article with concern role. Exclude mixed records with any notice or replacement bit on either date. Resolve by PMID in OpenAlex. For unmatched IDs, request an unambiguous DOI from NCBI ESummary and retry by DOI. Both routes require an exact returned PMID, a single work and a direct authorship ROR in the directory. The [projection and request receipts](https://svyable.github.io/FraudLib/article-changes.gz) retain each selected PMID, work, available DOI, RORs, role masks, retrieval day and request failures. Unlinked records remain in the complete comparison with the reason for withholding a link. The directory filter includes this selection and any changed article or notice in the older catalog. The samples can overlap.

Each profile includes a date-by-date role history for its available PMIDs. In JSON a null state means absent. Zero means present with no selected role. Read bits from least significant to most significant using the supplied role list. The profile tracks indexed labels on a fixed publication selection. It cannot infer editorial dates or resolution, lab accountability or changes between checkpoints.

For population N, initial count B, final count A and gain G, Lean proves the sharp count interval

    max(0, A − B) ≤ G ≤ min(A, N − B).

Every integral gain in this interval has a feasible contingency table. Joining on keys identifies the gain and loss, and B + gained = A + lost. The source file proves all eight fixed count witnesses, including 152 gains of the article-with-erratum role. The build compares all six fields in each witness with the two releases. Lean also proves an exact same-slot authentication criterion and a counterexample to combining two author slots. External data, validity of an identity assertion, and the Python and JavaScript implementations remain outside those mathematical proofs.

## Reproduction

Run from the repository root with Python 3.11+, curl, Node 22, the pinned Lean toolchain and Chrome with Playwright installed.

```sh
python3 -B observatory/world/build.py
node --check docs/world.js
node --test scripts/world.test.cjs
bash observatory/world/verify.sh
python3 -m http.server 8000 -d docs
```

The full Pages pipeline also runs `bash observatory/economics/verify.sh` and `python3 scripts/mobile_site_test.py docs`. It uses controlled responses for interactive third-party calls. A desktop CI pass also tries public OpenAlex and Crossref lookups in Chromium, using only the public example inputs. Remote outages are reported separately. Article links fill the DOI locally and leave the researcher field empty. The Lean pipeline runs the new proof from the registry verification script. All data collection is read-only. Keep private review records, correspondence and allegations out of public issues. For a correction, specify the exact public key, snapshot date, field and authoritative source.
