# Publication and award crosswalk

[Connections](https://svyable.github.io/FraudLib/observatory.html#connections) · [A4 trial](https://svyable.github.io/FraudLib/observatory.html#a4) · [Table checks](https://svyable.github.io/FraudLib/observatory.html#checks)

## Coverage on 29 December 2026

This supplementary crosswalk checks 125 PubMed records. It combines the original 75-paper award view, 47 unique papers with trial IDs in the selected CMS panel and three separately selected [table checks](../tables). Baseline trial records in the [registry study](../registry) are a separate population. Their anonymous aggregate checks never join to this public explorer.

The 47 papers have 50 trial links in common between the original registry references and the PubMed accession lists. More than one link can describe a paper. Nineteen have a matching RePORTER publication pointer as well. Never add the amounts on different papers, roles, applications or trials as if they represented independent spending.

[RePORTER](https://api.reporter.nih.gov/) returned 100 publication pointers for 21 of the 50 supplementary papers. All resolve by application ID and exact core project number to 61 award years at 32 organization IDs involving 73 distinct PI profiles. Their institutional amounts sum to $184,217,698 counting each application once. No application ID overlaps the original award panel in this release. A pointer does not establish the date, cost, specific funding mechanism or responsible investigator of a publication. Shared facilities and later award years can appear. PubMed grant metadata may include support beyond a study's primary funder. For instance PMID 36350591 describes PCORI support. It also has an NIH index link.

The PubMed record for [PMID 37458272](https://pubmed.ncbi.nlm.nih.gov/37458272/) has 17 NIH grant entries. Removing whitespace gives 14 distinct strings and exactly matches the RePORTER cores on that paper. Keep U01AG010483 and U19AG010483 separate. The [CMS study query](../a4) uses an independent source and unit. No payment is allocated to a paper, grant or named investigator.

## Research roles

Byline positions are one-based PubMed AuthorList slots including collective authors. We retained repeated identifier links for ten checksum-valid ORCID groups covering 25 positions. No name matches are made. Sixteen selected unit and institution pairs are verified against affiliation fields on the same slots. The composite A4 affiliation also requires a matching initials group. These are co-affiliations. A department or laboratory is not necessarily controlled by the accompanying institution. RePORTER PI identifiers are numbered separately from the earlier NIH panel and byline groups. They must never be joined by ordinal. Investigator listings do not establish personal payment, responsibility, or intent.

## Reproduction

Use Python 3.11+ and curl. For an offline verification run the first command from the repository root. For live recapture use the second with a fresh private scratch folder outside the repository. That folder will contain original records with author and research personnel metadata. Only the minimized public projection belongs here. Compare receipts and field differences before making a revision. Source databases are mutable. Response order, timestamps and search IDs may change digests. The published bundle deliberately omits raw identifiers for people, contact information and individual payment histories.

    python3 observatory/paths/build.py
    python3 observatory/paths/collect.py /tmp/new-private-crosswalk

The final bundle combines checked files from the four directories. After reviewing any input changes, run `python3 observatory/paths/build.py --write` to rebuild the release and asset fingerprints. See [Lean verification](../registry/verify.sh) for the independent rational interval, nesting, minimum change and common denominator checks. The SD and moment bounds run separately in Python. Neither verification certifies the truth of source records.
