"""Screen a contiguous PubMed update window. Keep the working directory private."""
import argparse
import gzip
import hashlib
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

BASE = "https://ftp.ncbi.nlm.nih.gov/pubmed/updatefiles/"
REL = {
    "RetractionIn": "retracted", "RetractionOf": "retraction_notice",
    "ErratumIn": "corrected", "ErratumFor": "erratum",
    "ExpressionOfConcernIn": "concern", "ExpressionOfConcernFor": "concern_notice",
    "CorrectedandRepublishedIn": "republished", "CorrectedandRepublishedFrom": "replacement",
}
PT = {"Retracted Publication": "retracted", "Retraction of Publication": "retraction_notice",
      "Retraction Notice": "retraction_notice", "Published Erratum": "erratum",
      "Expression of Concern": "concern_notice", "Corrected and Republished Article": "replacement"}
NUM = r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,10})"
PCT = r"([0-9]{1,3}(?:[.·][0-9]{1,4})?)\s*%"
RATIO = rf"({NUM})(?:\s*/\s*|\s+of\s+(?:the\s+)?)({NUM})"
PATTERNS = [
    re.compile(rf"(?<![\w.,/−+-]){RATIO}\s*\(\s*{PCT}\s*\)", re.I),
    re.compile(rf"(?<![\w.,/−+-]){PCT}\s*\(\s*{RATIO}\s*\)", re.I),
]


def check(a, b, pct):
    # Both ties accepted. Avoid binary floating point at the boundary.
    whole, _, frac = pct.partition(".")
    scale = 10**len(frac)
    units = int(whole + frac)
    if not (0 <= a <= b and b > 0 and 0 <= units <= 100 * scale):
        return "context"
    return "outside" if 2 * abs(100 * a * scale - b * units) > b else "within"


def extract(s):
    for i, pattern in enumerate(PATTERNS):
        for m in pattern.finditer(s):
            x, y, z = m.groups()
            a, b, pct = (x, y, z) if not i else (y, z, x)
            a, b = int(a.replace(",", "")), int(b.replace(",", ""))
            pct = pct.replace("·", ".")
            yield [m.start(), a, b, pct, check(a, b, pct)]


def article(node, source):
    c = node.find("MedlineCitation")
    pid = c.findtext("PMID")
    art = c.find("Article")
    abstract = " ".join("".join(t.itertext()) for t in art.findall("Abstract/AbstractText"))
    abstract = " ".join(abstract.split())
    types = {t.text for t in art.findall("PublicationTypeList/PublicationType")}
    links = [[REL[t.get("RefType")], t.findtext("PMID", "")]
             for t in c.findall("CommentsCorrectionsList/CommentsCorrections")
             if t.get("RefType") in REL]
    flags = sorted({f for f, _ in links} | {PT[t] for t in types if t in PT})
    hits = list(extract(abstract)) if "%" in abstract else []
    ids = node.find("PubmedData/ArticleIdList")
    def ident(k):
        return ids.findtext(f"ArticleId[@IdType='{k}']", "") if ids is not None else ""
    return dict(pmid=pid, source=source, journal=c.findtext("MedlineJournalInfo/MedlineTA", ""),
                year=art.findtext("Journal/JournalIssue/PubDate/Year", ""),
                doi=ident("doi"), pmc=ident("pmc"), flags=flags, links=links,
                abstract=bool(abstract), hits=hits,
                text=abstract if any(h[-1] != "within" for h in hits) else "")


def events(path):
    with gzip.open(path) as stream:
        parser = ET.iterparse(stream, events=("start", "end"))
        _, root = next(parser)
        if root.tag != "PubmedArticleSet":
            raise ValueError(root.tag)
        depth = 0
        for action, node in parser:
            depth += 1 if action == "start" else -1
            if depth != 0 or action != "end":
                continue
            if node.tag == "PubmedArticle":
                yield article(node, path.name)
            elif node.tag == "DeleteCitation":
                for child in node.findall("PMID"):
                    yield dict(pmid=child.text, deleted=True)
            elif node.tag == "PubmedBookArticle":
                yield dict(pmid=node.findtext("BookDocument/PMID"), book=True)
            else:
                raise ValueError(node.tag)
            root.clear()


def capture(folder, name, fetch=False):
    if not re.fullmatch(r"pubmed[0-9]{2}n[0-9]{4}\.xml\.gz", name):
        raise ValueError(name)
    path = folder/name
    for p in [folder/(name+".md5"), path]:
        if fetch and not p.exists():
            with urllib.request.urlopen(BASE+p.name, timeout=180) as r:
                tmp = p.with_suffix(p.suffix+".part")
                tmp.write_bytes(r.read())
                tmp.replace(p)
    expected = (folder/(name+".md5")).read_text().strip()
    with path.open("rb") as f:
        md5 = hashlib.file_digest(f, "md5").hexdigest()
    if expected != f"MD5({name})= {md5}":
        raise ValueError(f"checksum mismatch {name}")
    with path.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(file=name, md5=md5, sha256=sha, size=path.stat().st_size)


def reduce_file(rows, stream):
    counts = dict(articles=0, deletions=0, books=0, replaced=0, removed=0)
    for r in stream:
        key = r["pmid"]
        if not key or not key.isdigit():
            raise ValueError("bad PMID")
        if r.get("deleted") or r.get("book"):
            counts["deletions" if r.get("deleted") else "books"] += 1
            counts["removed"] += int(rows.pop(key, None) is not None)
        else:
            counts["articles"] += 1
            counts["replaced"] += int(key in rows)
            rows[key] = r
    return counts


def report(records):
    totals, flags, tests, journals = Counter(), Counter(), Counter(), Counter()
    notices = []
    for r in records:
        totals["records"] += 1
        journals[r["journal"]] += 1
        totals["abstracts"] += int(r["abstract"])
        flags.update(r["flags"])
        if r["flags"]:
            notices.append([r["pmid"], r["year"], r["journal"], r["flags"], r["links"]])
        states = Counter(h[-1] for h in r["hits"])
        tests.update(states)
        totals["tested"] += int(bool(states["within"] + states["outside"]))
        totals["outside"] += int(bool(states["outside"]))
        totals["multiple"] += int(states["outside"] > 1)
        totals["linked_outside"] += int(bool(states["outside"] and r["flags"]))
    return dict(totals=dict(totals), flags=dict(flags), tests=dict(tests),
                journals=len(journals.keys()-{""}), notices=notices)


def run(folder, prefix, start, end, fetch):
    if end < start:
        raise ValueError("empty window")
    rows, receipts = {}, []
    for no in range(start, end+1):
        name = f"pubmed{prefix:02}n{no:04}.xml.gz"
        receipt = capture(folder, name, fetch)
        receipt.update(reduce_file(rows, events(folder/name)))
        receipts.append(receipt)
        print(receipt, flush=True)
    out = folder/f"{prefix}-{start}-{end}"
    out.mkdir(exist_ok=False, mode=0o700)
    result = report(rows.values())
    result["sources"] = receipts
    print({k:v for k,v in result.items() if k not in ("notices","sources")})
    with gzip.open(out/"private.jsonl.gz", "wt") as f:
        for row in rows.values():
            print(json.dumps(row, ensure_ascii=False), file=f)
    (out/"summary.json").write_text(json.dumps(result, separators=(",",":"))+"\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    for k in ("prefix", "start", "end"):
        p.add_argument(k, type=int)
    p.add_argument("--fetch", action="store_true")
    run(**vars(p.parse_args()))
