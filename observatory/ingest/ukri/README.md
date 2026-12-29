# UKRI project and publication links

The collector reads [UKRI Gateway to Research](https://gtr.ukri.org/find-research-and-innovation/getting-started-with-the-gtr-api) using [API v3](https://gtr.ukri.org/openapi.yaml). The former GTR endpoints have retired. The v3 API works without credentials. The collector requires Python 3.11+ and curl.

## Operation

Run from this directory or specify the script path. Use a fresh destination for each dated release. Publish the public projection only.

    python3 refresh.py --public --out public.json
    python3 -m unittest -v test_refresh

The default fetch makes up to 136 read-only calls, at most two simultaneously, with a pause after each. It reads the first relevance-ranked 100 awards from each of eight MRC queries for depression, dementia, cancer, cardiovascular, diabetes, malaria, infection and asthma. For each query take the first eight closed positive-value research grants or fellowships ending in 2013 or later, with a named lead and a grant reference ending in /1. This restriction excludes later suffixes, many transfers and other reference forms. A /1 record can itself have a successor. Shared grant references and repeated financial identifiers trigger review. The sample can change as rankings, reporting and eligibility change. The grant reference is the display key. Preserve the GTR award UUID, receipt hashes and source date when comparing releases. Selection changes must not be interpreted as funding changes.

The default bounded window can be adjusted with --per-topic from 1 to 20. For much larger runs prefer the UKRI bulk export. Daily polling checks the latest published source version. UKRI may publish updates less often. If requests, source dates, role checks or article joins conflict, the process fails before replacing the requested output. Keep the previous successful release.

## Evidence

- The lead organization, lead department and individual team roles come from the award detail record. Departments can be used for affiliation navigation. They need not identify a laboratory. An investigator on a GTR award need not be an author of every output or a direct recipient of the money.
- The GTR outcomes API supplies award-linked publications. Both parent UUID and reference must agree. Retain journal articles and systematic reviews with structurally valid DOIs, normalize DOI case and remove resolver prefixes. Count one edge per grant and DOI. A paper can belong to multiple projects. GTR output identifiers remain available in outputIds.
- Report the total grant value per distinct award in nominal GBP. The source sometimes reports fractions of a penny. The amount field rounds each award half up to pence. The amountRaw field preserves the source precision. These values cannot measure actual expenditure, personal compensation, costs per publication or loss.
- The public projection removes personal names and person UUIDs and replaces them with role slots, stable within one release only. It substitutes category labels for grant titles and suppresses publication titles. Check the linked original records for full metadata. These sampled links establish no research-integrity finding.
- UKRI Gateway to Research supplies the source data under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) subject to [GTR terms](https://gtr.ukri.org/terms-of-use-for-gtr). FraudLib has selected and normalized metadata and linked publication identifiers. UKRI is not responsible for this interpretation.

## Optional private checks

In a separate private location, create a named graph, project a shareable version and compare publication metadata to [NLM PubMed](https://pubmed.ncbi.nlm.nih.gov/).

    python3 refresh.py --out graph.json
    python3 refresh.py --project-from graph.json --public --out public.json
    python3 check_publications.py --live

Keep private files out of the public repository. The optional NLM capture uses EFetch by PMID, compares exact lowercased DOIs, and checks the award reference after removing spaces and hyphens and uppercasing. A missing grant in PubMed leaves the GTR link uncorroborated by that field. No names are matched. The private frozen release contains minimized projections of the original GTR responses and NLM metadata, with original response hashes. It excludes address records, grant abstracts and full papers. Rebuild both graph projections and replay the PubMed comparison from those frozen files.

    python3 replay.py
    python3 check_publications.py
    python3 -m unittest -v test_refresh

The replay uses reduced source fields with separately retained original hashes. Verifying an original response digest requires the original source bytes. The frozen checks use the 2 December 2026 GTR source release captured 29 December. New releases require explicit review of changed totals. Run production jobs without the private frozen fixtures.
