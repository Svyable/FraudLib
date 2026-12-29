# Global medical research observatory

[Trial follow-up](followup/) · [View publication checks, funding and variance](https://svyable.github.io/FraudLib/observatory.html#review)

[Open the site](https://svyable.github.io/FraudLib/observatory.html) · [Follow funding](https://svyable.github.io/FraudLib/observatory.html#funding) · [Coverage checks](validate.py) · [Payment overlap model](../bridge/payments/README.md)

Frozen 29 December 2026. Serve the docs directory with a static HTTP server. The site reads its own compressed JSON data. No private input, external database credentials, live search or analytics are needed. Filtered exports retain source identifiers. Refresh the script and data fingerprints in the HTML together. From the repository root run the following checks.

    python3 observatory/validate.py
    node --check docs/observatory-app.js
    python3 scripts/mobile_site_test.py docs
    bash bridge/payments/verify_payments.sh --fresh

The mobile test requires Playwright and Chrome. Kernel replay uses the pinned Lean toolchain. Arithmetic is conditional on source evidence. No Lean result classifies an individual.

## Publication cohorts

The primary cohort contains 5,716,263 OpenAlex articles published in 2015–20 with primary field 27, Medicine. Both queries include pulled records. The numerator adds the OpenAlex retraction flag. Each article has one primary subfield. A single work can have multiple institutional and country affiliations. Compare like filters and never aggregate country totals as independent papers. Follow-up, indexing errors, detection effort and reporting practices vary. An affiliation does not assign responsibility. The flags cannot estimate fraud prevalence.

The [global collector](global/README.md) records 93 queries, paired numerators and denominators for 220 country and territory codes, 7,195 populated country–subfield cells and 1,275 country–year cells. These are separate breakdowns. An annual subfield series cannot be reconstructed from them. Sources and access terms are linked in the collector guide.

The [institution collector](schools.py) retains the first 200 institution groups by output worldwide and separately in eight countries. It keeps local education IDs in each country query. The [expansion](global/expand.py) repeats this for the other 132 country codes with at least 500 articles, requiring at least 500 articles for newly added institutions. Combined coverage is 1,420 education IDs in 110 country codes. Global top groups can also occur in country groups. Each ID appears once. The first 200 groups can include foreign collaborators and hospitals, so the result is a sample. No language filter was applied. Entity names, ROR IDs, and article addresses are source metadata. Different campuses, hospitals and parent institutions can have separate IDs. Numerators count distinct flagged work IDs with a listed affiliation. The default minimum of 5,000 articles is adjustable.

To recapture, run the following from this directory in an isolated copy. Install Python 3.11+ and curl, observe the API budget and preserve earlier snapshots. Changed sources may fail snapshot checks and require reconciliation. New data must be reviewed before rebuilding this release.

    python3 schools.py data/oa
    cd global
    python3 global_medicine.py
    python3 expand.py ../data global.json

The [alternate Europe PMC series](cohort.py) uses MED journal articles and the Retracted Publication label. It tests 72 selected affiliation phrases and 32 selected title phrases. Terms can overlap. The historical comparison adapts [Sebo and Sebo, JMIR 2025, Appendix 1](https://doi.org/10.2196/65775) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The dashboard reproduces the attribution, recalculates ratios and keeps the historical definition separate.

The [Crossref Retraction Watch data](https://gitlab.com/crossref/retraction-watch-data/-/commit/8dba7893f97ff393b4920bb56395bc2cc54d3306) snapshot dated 28 December 2026 contains 75,022 records. The notice view retains the 24,890 records with an HSC tag. We credit Retraction Watch and Crossref for these records. The 4,987 global flags are matched against all fields on normalized original DOI. An exact shared identifier still requires checking the cited document. Reason tags are source classifications. A retraction can be for error and a retraction notice can itself be withdrawn. The site has no public register of personal findings.

## Funding evidence

[NIH RePORTER](https://api.reporter.nih.gov/) supplies project, organization, award and publication metadata. A selected SSRI corpus and a small supplementary set gave 594 distinct articles, of which 590 had a PMID. The data combine archive identifiers, PubMed grants and RePORTER publication pointers. Of 195 pointers, 190 resolve to 157 included applications for 71 papers. Across all three methods 75 papers link to 168 project numbers. The separate 12,108-PMID index expands 70 of those projects and overlaps the original articles.

The full histories span FY 1985–2026 and count each of 1,958 application IDs once. They include renewals, supplements and shared centers, including periods after publication. Subprojects are excluded. A RePORTER pointer describes an association at project level. It cannot allocate dollars to a paper, author or lab. Department fields are distinct from explicit lab labels in article affiliations. PI numbers displayed on the public site are release-local ordinals. A PI may share awards with other investigators. Do not add PI portfolios.

[CMS Open Payments](https://openpaymentsdata.cms.gov/about/api) reports transfers, including noncash benefits. Our 2021–25 panel covers six selected profile matches. General, direct research and associated research records have different recipient roles. A study investigator can be associated with research support received by another party. Count each dataset and record ID once. The public release retains aggregates by payer, program year and class. A separate study-wide query spans 2019–25 and selects the exact ClinicalTrials.gov ID [NCT04124614](https://clinicaltrials.gov/study/NCT04124614), also present on [PMID 39693081](https://pubmed.ncbi.nlm.nih.gov/39693081/). The two views overlap by two records. Neither transfers nor awards imply misconduct, and their totals cannot be added as research spending or losses.

The [payment theorem](../bridge/payments/PaymentOverlap.lean) proves weighted inclusion–exclusion for a stable common record key with a single value. The [external verifier](../bridge/payments/verify_panel.py) needs private evidence inputs. The public CI verifies the released aggregates, replay of the conditional theorem and the browser interface. It does not independently resolve identities or certify source authenticity.

For a correction open a repository issue referencing only a dataset version, paper or institution identifier, the disputed field and its authoritative source. Keep all personal allegations, identity tables, named case materials and individual financial histories out of the public repository.

## Independent screens and funding crosswalk

[Check baseline arithmetic](https://svyable.github.io/FraudLib/observatory.html#checks) · [Explore publication connections](https://svyable.github.io/FraudLib/observatory.html#connections) · [A4 research transfers](https://svyable.github.io/FraudLib/observatory.html#a4)

The [registry methods](registry), [published tables](tables), [crosswalk](paths) and [CMS receipts](a4) use different populations. A screen cannot adjudicate research misconduct. We publish registry results in aggregate and keep the individual review queue separate. The three selected published examples give source locators, explicit assumptions and possible explanations.

Run `bash observatory/registry/verify.sh` to audit the seven named Lean theorems and replay the pooled-mean and count implications. The proof treats each interval as an independent rational band and includes both rounding ties. Actual participant membership, individual score distributions, variance bounds and empirical inputs remain outside those implications.

[Check article and notice roles](notices/) using Federal Register references, PubMed and Retraction Watch. Review both directions before assigning a notice to an article.
