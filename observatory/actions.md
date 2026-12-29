# Federal action follow-up

[Action leaderboard](../docs/actions.html) · [Data](../docs/actions-data.js) · [ORI directory](https://ori.hhs.gov/content/case_summary)

## Sampling and provenance

On 29 December 2026 we enumerated the 28 links in the U.S. ORI case directory in displayed order. Keys ORI-01 through ORI-28 are local snapshot labels. Keep the URL as identity when the directory changes. ORI groups by closure year and omits expired actions. The index is neither a lifetime census nor a determination of current eligibility. Read the underlying decision, response, scope and any subsequent amendment.

For each summary, collect unique matches of the following patterns in its visible text, dropping a terminal period. The public inventory preserves case. No attachments were mined.

    funding-shaped     \b[A-Z]{2}\s?\d{5,6}\b
    DOI-shaped         10\.\d{4,9}/[^\s】]+

There are 368 summary-token pairs and 314 distinct case-insensitive strings, including 110 DOI-shaped and 204 funding-shaped strings. Whitespace splits a DOI in ORI-11. The inventory includes article and notice DOIs, partial references, applications, contracts, and possible transcription errors. Two pages yielded no matches. Never interpret these strings as confirmed awards, aggregate money from them or join every paper to every token. Multiple summaries can describe one record.

## Trace sample

Read the journal follow-up lists in ORI-02 (11 articles), ORI-08 (8), ORI-17 (3), ORI-19 (2) and ORI-12 (1). Add four bibliographic checks from ORI-11, ORI-12 and ORI-20/21. The 29 articles are a targeted sample. Five citation variants are preserved with proposed PubMed matches on title, journal and bibliographic details. ORI-12 gives two spellings for one review. ORI-20 and ORI-21 share one article. ORI-11 includes a malformed notice DOI as well as a spaced article DOI. Check the rendered source before proposing an amendment.

Query PubMed by DOI and check the notice title and relationship to the paper. Each row links to its original and each included notice. Count distinct article PMIDs, then distinct notice PMIDs. Keep withdrawals separate in the packet. PubMed can code an editor's note as ErratumFor (42219997). Articles 22653837 and 21987453 each have an erratum and a retraction. A linked notice need not address an ORI finding. Earlier editorial material on three ORI-02 articles is listed separately by DOI and excluded from the 23 notice PMIDs. The eight open checks concern evidence captured here. Some source pages were inaccessible directly, so indexed PubMed results were also used. No inference of noncompliance or delay follows.

## Independent check

Run from repository root with Node 22 and Python 3.11 or newer.

    node scripts/actions.test.cjs
    python3 observatory/test_actions.py
    python3 observatory/actions.py

The last command prints 52 PMIDs. Retrieve those IDs as a PubmedArticleSet XML file from NLM, preserving retrieval date and file digest. For example, use the following commands with public identifiers only.

    curl --fail --get https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi --data-urlencode db=pubmed --data-urlencode retmode=xml --data-urlencode "id=$(python3 observatory/actions.py)" -o snapshot.xml
    sha256sum snapshot.xml
    python3 observatory/actions.py snapshot.xml

The comparator checks article DOI, both relationship directions, additional selected update links and the repaired notice DOI. It cannot establish the meaning of a notice or adjudicate an obligation. Missing reciprocal metadata is a review prompt.

## Routing and amendments

Export the filtered worksheet. University reviewers should verify the institution's actual role and compare repository versions. Editors should compare affected claims, figures, dates and linked versions. Agency reviewers should use original award and action files. Keep private records and correspondence outside Git. Record contrary evidence, withdrawals of findings and exonerations explicitly. Seek a second review before any referral. No notification is sent.

For a public bibliographic correction submit the source URL, PMID, field, prior and proposed value, retrieval date and independent support in a pull request. Preserve the previous snapshot in Git. Recheck links, counts, inclusion decisions and terminology before updating the release.
