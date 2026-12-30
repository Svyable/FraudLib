# Eight publication outcomes · 29 December 2026

[Action board](../../docs/actions.html) · [Source replay](https://github.com/Svyable/FraudLib/actions/runs/52606668444) · [Selected source fields](source-checks.json)

| Records office and federal reviewer | Specific task |
|---|---|
| [Penn, ORI and NINDS](R01NS090998.md) | Verify the journal request on the 2019 review and trace five source retractions. Distinguish the Washington R21 from the Penn R01. |
| [Rice, ORI and NIGMS](R01GM072614.md) | Reconcile six journal notifications with the relevant figures and text. Compare three earlier updates with the action. |
| [Purdue, ORI and NCI](P30CA023168.md) | Locate the correction request and verify the scope and dates of facility use. |

## What changed

All eight article records link to a Federal Register notice. None of those comments by itself establishes an editorial outcome. In this snapshot we could not establish a final journal response for any of the eight. A missing public link cannot establish that an institution or publisher failed to act. Some direct publisher pages were unavailable. Public indexes may lag, omit unnumbered notices or share the same source. The checks are not independent votes.

The 2014 Drug Discovery Today addendum is linked in both directions by Crossref and covers two works. The original board captured the 2006 Structure material and the 2013 Cancer Research correction. All three precede the 2026 action. Their full scope remains unverified. Five retraction notices for studies named by ORI are separate from the 2019 review's own publication status.

## Accounting

Fourteen PubMed grant strings collapse to nine distinct article–project pairs and four NIH projects. The six Rice papers share four R01 applications totaling $1,163,736. Joining that project total once per paper would overstate project funding by $5,818,680. This is an illustration of a counting error, not evidence that an agency made duplicate payments. The Penn R01 totals $1,757,715 and the Washington R21 totals $461,751. No grant is allocated to a paper. Award notices are not payment dates.

For the long-running Purdue center, compare only the two FY 2015 non-subproject rows to the article's issue date. The full NIH query returned 206 records before subproject exclusion. The selected rows are a timing diagnostic only. Grants with different scopes, support periods, supplements and beneficiaries must not be combined into a loss or exposure total. No industry or philanthropic amounts were verified.

## Replay

From the repository root run these commands.

    node observatory/outcomes/build.cjs --check
    python3 observatory/outcomes/refresh.py

The first command checks the frozen data, PMIDs, notice direction, financial totals and all three generated packets. The second writes a fresh outcome-receipts.json with each request, response digest, time, selected fields and failures. A green capture job means that the collection script ran. Inspect every failure, empty response, record count, date and identifier before proposing a new snapshot.

The [first capture](https://github.com/Svyable/FraudLib/actions/runs/52606372993) returned empty NIH wildcard matches. The second used activity, institute and serial separately with fiscal years 2005–20. Keep parent rows by application ID and exclude subprojects. The frozen projection retains the 13 selected rows, relevant PubMed and Europe PMC links, Crossref updates and five notice targets. The NIH applications are accessible through the packet links. Preserve amendments with dated source evidence and independent review. Do not commit correspondence or private financial records.
