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


def normalized(text):
    return " ".join(text.split())


SCRIPT_MARK = "\x1d"  # XML 1.0 forbids this private protocol delimiter.


def marked_text(node):
    """Preserve inline styling, but explicitly mark outermost sub/sup content."""
    parts = [node.text or ""]
    for child in node:
        if child.tag in ("sub", "sup"):
            # itertext excludes the child's own tail; append it below.
            parts.extend((SCRIPT_MARK, "".join(child.itertext()), SCRIPT_MARK))
        else:
            parts.append(marked_text(child))
        parts.append(child.tail or "")
    return "".join(parts)


def section_text(payload):
    """Normalize display text and retain exact script spans in character coordinates."""
    if SCRIPT_MARK not in payload:
        return {"text": normalized(payload)}
    parts = payload.split(SCRIPT_MARK)
    if len(parts) % 2 != 1:
        raise ValueError("unbalanced script frame")
    raw = "".join(parts)
    mask = [marked for i, part in enumerate(parts)
            for marked in [bool(i % 2)] * len(part)]
    words, spans, pos = [], [], 0
    for m in re.finditer(r"\S+", raw):
        if words:
            pos += 1
        words.append(m.group())
        for i in range(m.start(), m.end()):
            if mask[i]:
                if spans and spans[-1][1] == pos:
                    spans[-1][1] += 1
                else:
                    spans.append([pos, pos + 1])
            pos += 1
    result = {"text": " ".join(words)}
    if spans:
        result["script_spans"] = spans
    return result


def abstract_sections(art):
    """Keep primary AbstractText elements distinct, including empty sections."""
    return [dict(ordinal=i, label=t.get("Label", ""), category=t.get("NlmCategory", ""),
                 **section_text(marked_text(t)))
            for i, t in enumerate(art.findall("Abstract/AbstractText"), 1)]


def extract_sections(sections):
    """Keep literal hit provenance, but classify script-dependent pairs as ambiguous."""
    for section in sections:
        display = section["text"]
        spans = section.get("script_spans", [])
        masked = list(display)
        for start, end in spans:
            masked[start:end] = "X" * (end - start)
        ordinary = {tuple(h) for h in extract("".join(masked))} if spans else None
        for hit in extract(display):
            if ordinary is not None and tuple(hit) not in ordinary:
                # Numeric superscripts/subscripts are not ordinary denominator
                # digits. This is a parser-context exclusion, not a finding.
                hit[-1] = "markup_context"
            yield [section["ordinal"], *hit]


def projection_sections(payload):
    """Decode the section-aware transient C++ protocol. XML 1.0 excludes both delimiters."""
    marker, *parts = payload.split(b"\x1f")
    if marker != b"S2M":
        raise ValueError("section protocol mismatch")
    sections = []
    for ordinal, part in enumerate(parts, 1):
        fields = part.split(b"\x1e")
        if len(fields) != 4 or fields[0] != str(ordinal).encode("ascii"):
            raise ValueError("invalid section frame")
        label, category, text = (f.decode("utf8") for f in fields[1:])
        sections.append(dict(ordinal=ordinal, label=label, category=category,
                             **section_text(text)))
    return sections


def article(node, source, *, section_aware=False):
    c = node.find("MedlineCitation")
    pid = c.findtext("PMID")
    art = c.find("Article")
    sections = abstract_sections(art) if section_aware else []
    abstract = "" if section_aware else normalized(
        " ".join("".join(t.itertext()) for t in art.findall("Abstract/AbstractText")))
    has_abstract = any(section["text"] for section in sections) if section_aware else bool(abstract)
    types = {t.text for t in art.findall("PublicationTypeList/PublicationType")}
    links = [[REL[t.get("RefType")], t.findtext("PMID", "")]
             for t in c.findall("CommentsCorrectionsList/CommentsCorrections")
             if t.get("RefType") in REL]
    flags = sorted({f for f, _ in links} | {PT[t] for t in types if t in PT})
    hits = (list(extract_sections(sections)) if section_aware else
            list(extract(abstract)) if "%" in abstract else [])
    ids = node.find("PubmedData/ArticleIdList")
    def ident(k):
        return ids.findtext(f"ArticleId[@IdType='{k}']", "") if ids is not None else ""
    result = dict(pmid=pid, source=source, journal=c.findtext("MedlineJournalInfo/MedlineTA", ""),
                year=art.findtext("Journal/JournalIssue/PubDate/Year", ""),
                doi=ident("doi"), pmc=ident("pmc"), flags=flags, links=links,
                abstract=has_abstract, hits=hits,
                text=abstract if not section_aware and any(h[-1] != "within" for h in hits) else "")
    if section_aware:
        flagged = {h[0] for h in hits if h[-1] != "within"}
        result["screen_format"] = 2
        result["sections"] = [dict(section, text=section["text"] if section["ordinal"] in flagged else "")
                              for section in sections]
    return result


def events(path, *, section_aware=False):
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
                yield article(node, path.name, section_aware=section_aware)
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


def run(folder, prefix, start, end, fetch, section_aware=False):
    if end < start:
        raise ValueError("empty window")
    if section_aware and fetch:
        raise ValueError("section-aware tests require pre-fetched isolated data")
    rows, receipts = {}, []
    for no in range(start, end+1):
        name = f"pubmed{prefix:02}n{no:04}.xml.gz"
        receipt = capture(folder, name, fetch)
        receipt.update(reduce_file(rows, events(folder/name, section_aware=section_aware)))
        receipts.append(receipt)
        print(receipt, flush=True)
    out = folder/(f"{prefix}-{start}-{end}" + ("-section-v2" if section_aware else ""))
    out.mkdir(exist_ok=False, mode=0o700)
    result = report(rows.values())
    result["sources"] = receipts
    if section_aware:
        result["screen_format"] = 2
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
    p.add_argument("--section-aware", action="store_true", help="isolated v2; never mix with released v1")
    run(**vars(p.parse_args()))
