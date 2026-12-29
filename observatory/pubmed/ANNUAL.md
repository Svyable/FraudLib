# Annual PubMed index

[PMID lookup](https://svyable.github.io/FraudLib/pubmed-index.html) · [Source ledger](https://github.com/Svyable/FraudLib/blob/pubmed-index-26/ledger.json) · [Workflow](https://github.com/Svyable/FraudLib/actions/workflows/pubmed.yml) · [NLM data](https://pubmed.ncbi.nlm.nih.gov/download/) · [NLM readme](https://ftp.ncbi.nlm.nih.gov/pubmed/baseline/README.txt)

This is a derived index of PubMed citations. The primary key is PMID. Only availability, test eligibility and selected editorial roles are retained per article. Books are indexed without article checks. Full text, titles, names, affiliations, abstracts, patient data and individual screening outcomes are excluded from this public store. NLM data may change. This independent snapshot may be incomplete or outdated. There is no NLM, NIH or HHS endorsement.

## Sequence and persistence

The [workflow](../../.github/workflows/pubmed.yml) checks the NLM directories at 18:47 UTC daily, on manual dispatch and on changes to this collector. Scheduled jobs can be delayed. The 2026 series has 1,334 baseline files. The first update is 1,335. We require contiguous filenames and fail on a gap or shorter published series. A series rollover requires a fresh reviewed baseline and new branch namespace. Never append a new annual generation to the preceding one.

1. The inventory fixes one target sequence for an entire run. Eight workers split *preparation* by file number modulo eight. Each runs one downloader, overlaps at most two parser tasks and checkpoints after files 1, 5 and every 15 within that worker. An interruption loses at most the uncommitted tail. An exception stops that worker. No credentials are needed for the source. GitHub's repository token writes only the derived data branches.
2. Each compressed XML file is checked against the NLM MD5. The receipt also includes compressed SHA-256, format, code revision and event SHA-256. A streaming Expat reader rejects malformed XML, entity declarations and gzip failures. Abstract text passes transiently into the same exact integer checker as the [window study](README.md). The article mask includes whether a valid proportion could be tested. Numeric outcomes are retained only as aggregate counts over input versions. No per-PMID verdict can be read from that mask.
3. Staging branches pubmed-26-stage-0 through pubmed-26-stage-7 hold gzip files named by four-digit sequence number. Each contains a JSON line and then little-endian unsigned 32-bit PMID and unsigned 16-bit mask pairs in XML order. Zero means delete. Mask 2048 denotes a book. For articles the low bits are presence, primary abstract and testable pair, followed by the eight ordered role bits in coverage.json. Readers should require the correct format and hashes. Files already staged are checked locally and reused. A date change triggers review. Same-day replacements upstream cannot be detected from dates alone. Stored SHA-256 values allow a fresh historical source audit.
4. A single reducer reads 1 through 1334, then each update in exact numeric and XML order. It replaces all prior fields for a revised PMID. Deletions remove an existing record once. It records the baseline, then groups updates into intervals spanning at most 15 calendar days, retaining all same-day parts. It checks the input against the published ledger, verifies the accounting identity and independently recounts final masks. Each refresh replays every projection. A failed refresh leaves the previous complete snapshot online.
5. One fast-forward push to pubmed-index-26 publishes coverage.json, ledger.json and 100,000-ID blocks. Each gzip block holds unsigned little-endian 16-bit masks. Block number is floor(PMID / 100000), byte offset is 2 × (PMID mod 100000). The browser verifies the uncompressed SHA-256 before displaying an answer. Check the latest source date and workflow history for freshness. Raw file caches may briefly lag publication.

The article count includes indexed notices. Multiple roles can overlap. An aggregate arithmetic count includes revisions, including superseded or deleted versions. Compare like populations only. A journal action or unexpected division cannot establish misconduct, authorship responsibility or the accuracy of underlying data. No new Lean claim is made. Review the published source, analysis population, changes and alternative explanations before considering a discrepancy.

## Verify and recover

Python 3.11+, Git with orphan worktree support, curl, a C++17 compiler, Expat and zlib are required. Run from the project root.

    python3 -B observatory/pubmed/test_scan.py
    python3 -B observatory/pubmed/test_ingest.py
    python3 -B observatory/validate.py
    python3 -B scripts/mobile_site_test.py docs

The last command needs Playwright and Chrome. A manual run on main resumes missing files without force-pushing. If the source or format changed, preserve the prior generation and reconcile the new inputs before switching. Never remove the current public branch to bypass a failed consistency check. The [December review](README.md) remains a historical version and is not added to the annual totals.
