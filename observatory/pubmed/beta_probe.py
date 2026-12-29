"""Read-only NLM beta probe. Test files are not the released 2027 baseline.

The two small files are separate samples, not a contiguous annual sequence.
Only aggregate event counts and immutable input/output digests are printed.
Raw XML and derived events remain in a temporary private directory.
"""
import argparse
import hashlib
import gzip
import re
import json
from pathlib import Path
import tempfile
import subprocess

import ingest
import scan


BETA_ROOT = "https://ftp.ncbi.nlm.nih.gov/pubmed/beta-pubmed-dump/"
NAMESPACE = "nlm-beta-preview-section-v2"
SAMPLES = (("baseline", "pubmed26n0009.xml.gz"), ("updatefiles", "pubmed26n1721.xml.gz"))
EXPECTED_SHA256 = {
    "pubmed26n0009.xml.gz": "da3bc6d1da16c80694585c009b1d7fdf78206c14e2a8add1ba513cf29dd9b08a",
    "pubmed26n1721.xml.gz": "c98605467862f44935a38ef1694e464af0e0bb6d0700c6633f849fb717f78776",
}


def independent_projection(path):
    """Independent ElementTree parser and direct event mask construction."""
    data = bytearray()
    counts = dict(articles=0, books=0, deletes=0, within=0, outside=0, context=0, markup_context=0)
    structural = dict(sections_with_script_spans=0, script_spans=0)
    for row in scan.events(path, section_aware=True):
        if row.get("deleted"):
            mask = 0
            counts["deletes"] += 1
        elif row.get("book"):
            mask = 2048
            counts["books"] += 1
        else:
            counts["articles"] += 1
            mask = 1 | (2 if row["abstract"] else 0)
            for section in row["sections"]:
                spans = section.get("script_spans", [])
                structural["sections_with_script_spans"] += bool(spans)
                structural["script_spans"] += len(spans)
            for hit in row["hits"]:
                counts[hit[-1]] += 1
                if hit[-1] not in ("context", "markup_context"):
                    mask |= 4
            for role in row["flags"]:
                mask |= 8 << ingest.ROLES.index(role)
        data.extend(ingest.EVENT.pack(int(row["pmid"]), mask))
    return bytes(data), counts, structural


def probe(exe, folder, group, filename):
    url = BETA_ROOT + group + "/" + filename
    for suffix in (".md5", ""):
        subprocess.run(["curl", "--fail", "--silent", "--show-error",
                        "--retry", "1", "--connect-timeout", "20", "--max-time", "90",
                        "--max-filesize", "30000000", "--output",
                        str(folder / (filename + suffix)), url + suffix], check=True)
    receipt = scan.capture(folder, filename)
    if receipt["sha256"] != EXPECTED_SHA256[filename]:
        raise ValueError("NLM preview sample changed; review the new bytes separately")
    with gzip.open(folder / filename) as stream:
        header = stream.read(65536)
    declaration = re.search(rb"<!DOCTYPE\s+([A-Za-z0-9_:.-]+)", header)
    root = re.search(rb"<(PubmedArticleSet|PubMedArticleSet)(?:\s|>)", header)
    declaration_header = re.match(rb"(?:\xef\xbb\xbf)?<\?xml[^?]*\?>", header)
    encoding = re.search(rb"encoding\s*=\s*['\"]([A-Za-z0-9_.-]+)['\"]",
                         declaration_header.group(0)) if declaration_header else None
    schema = dict(encoding=encoding.group(1).decode("ascii") if encoding else None, doctype=declaration.group(1).decode("ascii") if declaration else None,
                  root_hint=root.group(1).decode("ascii") if root else None,
                  entity_declaration=bool(re.search(rb"<!ENTITY\s", header)))
    if schema["encoding"] == "ascii":
        with gzip.open(folder / filename) as stream:
            for chunk in iter(lambda: stream.read(65536), b""):
                if not chunk.isascii():
                    raise ValueError("Non-ASCII raw bytes in declared ascii preview sample")
        schema["raw_ascii_verified"] = True
    print(json.dumps(dict(receipt, namespace=NAMESPACE, source=url, schema=schema),
                     sort_keys=True), flush=True)
    data, counts = ingest.project_file(exe, folder / filename, section_aware=True)
    expected, independent_counts, structural = independent_projection(folder / filename)
    if data != expected or counts != independent_counts:
        raise ValueError("section-aware beta projection differs between independent parsers")
    # Do not encode as annual v1 staging data or invoke the public reducer.
    receipt.update(namespace=NAMESPACE, screen_format=2, source=url,
                   records=len(data) // ingest.EVENT.size, aggregate=counts, structural=structural,
                   events_sha256=hashlib.sha256(data).hexdigest())
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix=NAMESPACE + "-") as temp:
        for group, filename in SAMPLES:
            # Separate source namespaces avoid same-name collisions across generations.
            folder = Path(temp) / group
            folder.mkdir(mode=0o700)
            receipt = probe(args.exe.resolve(), folder, group, filename)
            print(json.dumps(receipt, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
