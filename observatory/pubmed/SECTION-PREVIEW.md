# Isolated section-aware screening and 2027 release preview

The historic 2026 window and annual generation remain v1. Their counts and live
stage/index branches are unchanged. In v1 the primary abstract's text elements
are concatenated. A literal fraction at the end of one section can therefore
appear to be paired with a percentage beginning another. Such a parser match
is not evidence of a reporting discrepancy.

The opt-in v2 scanner checks each primary `Article/Abstract/AbstractText`
separately. Ordinary inline styling within one section is preserved as text. Section
labels may repeat; boundaries are determined by XML elements, not labels.
The private v2 hit layout is `[section ordinal, local normalized offset,
numerator, denominator, percent, outcome]`. Section ordinals are one-based,
including empty elements. The private row contains labels and NLM categories,
and retains normalized text of sections containing an outside/context hit.

The v2 preview also preserves normalized character spans of outermost `sub` and
`sup` content. Flattening `1/8<sup>2</sup> (12%)` would falsely manufacture the
denominator 82. A literal candidate whose arithmetic match depends on these
script characters is tagged `markup_context`, not counted as within/outside or
arithmetic-eligible. The original normalized section and candidate coordinates
remain available privately. Bold/italic styling and separate script annotations
which do not alter candidate matching remain eligible. This is conservative
syntax triage, not semantic interpretation of scientific notation.
Do not publish these records or interpret an arithmetic match as misconduct.

Both parsers use the existing exact checker. The C++ reader's opt-in S2M pipe
frames each section with delimiters forbidden by XML 1.0; the Python consumer
rejects mismatched/malformed frames. Its public-mask calculation retains
eligibility only, never individual screen outcomes. Legacy v1 mode stays the
default for both the historical window and the daily annual collector.
The v2 CLI accepts pre-fetched files only and writes a separate
`*-section-v2` directory; no v2 projection is stored in annual FORMAT=1 staging.

## Test, not cutover

NLM's [official 2027 announcement](https://www.nlm.nih.gov/pubs/techbull/so26/so26_pubmed_2027_baseline.html)
(updated November 25, 2026) describes a new FTP generation process and
`NotIndexed` citation attribute value, with baseline release expected in February
2027. The [test baseline](https://ftp.ncbi.nlm.nih.gov/pubmed/beta-pubmed-dump/baseline/)
and [test updates](https://ftp.ncbi.nlm.nih.gov/pubmed/beta-pubmed-dump/updatefiles/)
still have 2026-style filenames. They are a separate preview dataset, not the
released 2027 baseline, and must never be appended to production 2026.

The official beta baseline file `pubmed26n0009.xml.gz` declares the encoding
name `ascii` (lowercase); its observed NLM MD5 is
`cf55aeee20c22754cd1548bed85fbb02`. Stock Expat rejects that name. Preview mode
registers only this exact alias as strict seven-bit ASCII; non-ASCII bytes and
other unknown encoding names still fail. The raw gzip and input checksums are
unchanged; the probe independently checks every decompressed raw byte for
seven-bit ASCII and pins the observed compressed SHA-256 of both samples. The existing entity-declaration and malformed-input guards remain
active. The v1 parser does not register this new alias.

Run the exact regression and isolated read-only probes:

    python3 -B observatory/pubmed/test_section_screen.py
    g++ -O2 -std=c++17 -Wall -Wextra -Werror observatory/pubmed/stream.cpp -lexpat -lz -o /tmp/pubmed-stream
    python3 -B observatory/pubmed/beta_probe.py /tmp/pubmed-stream

The synthetic two-file test invokes the real scanner CLI and C++ projection,
checks replacement and deletion accounting, and includes the new attribute.
The beta probe downloads only one small baseline sample and one small update
sample, checks their paired NLM MD5 and compressed SHA-256, compares every
projected event against the independent ElementTree parser, and emits only
aggregate counts and hashes, including script-span and markup-context counts. Samples are not contiguous; they are not treated
as a complete baseline or applied to a live index. Temporary files are removed.

A future cutover needs reviewed complete inventory and receipts, a fresh
namespace and generation format, a full ordered baseline-plus-update replay,
independent census, and explicit publication review. Do not rename the beta
samples or silently mix v1 and v2 evidence.
