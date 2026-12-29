"""Collect in an EMPTY private folder outside the checkout. Python 3.11+, requests."""
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import xml.etree.ElementTree as ET
import requests

PIN = "8dba7893f97ff393b4920bb56395bc2cc54d3306"
RW_HASH = "af6c0d02c4ad8cc617ed6445fb385183505ffeba05ca131e8840cfa6aa3bf777"
YEARS = [(1800, 2009), (2010, 2017), (2018, 2021), (2022, 2023), (2024, 2025), (2026, 2026)]
QUERY = 'SRC:MED AND JOURNAL:"Fed Regist" AND TITLE:"research misconduct"'
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def download(path, url, params=None):
    if not path.exists():
        time.sleep(.6)
        response = requests.get(url, params=params, timeout=120)
        response.raise_for_status()
        path.write_bytes(response.content)
    return path.read_bytes()


def notices(root, a, b):
    term = f'("Retraction of Publication"[pt] OR "Retraction Notice"[pt]) AND {a}:{b}[dp]'
    raw = download(root / f"{a}-{b}.json", EUTILS + "esearch.fcgi",
                   dict(db="pubmed", term=term, retmode="json", retmax=9999))
    result = json.loads(raw)["esearchresult"]
    count = int(result["count"])
    need(not result.get("errorlist") and count > 0, "search failed")
    if count > len(result["idlist"]):
        need(a < b, "split this year into smaller date windows")
        m = (a + b) // 2
        return notices(root, a, m) | notices(root, m + 1, b)
    ids = set(result["idlist"])
    need(count == len(ids), "partial or duplicate notice IDs")
    return ids


def pmid(value):
    return value if re.fullmatch("[1-9][0-9]*", value) else ""


def doi(value):
    s = (value or "").lower().strip()
    return s if re.fullmatch(r"10\.[0-9]{4,9}/\S+", s) else ""


def compact(row):
    tags = {x.text for x in row.findall(".//PublicationType")}
    result = {"doi": doi(row.findtext(".//ArticleId[@IdType='doi']")),
              "notice": bool(tags & {"Retraction Notice", "Retraction of Publication"}),
              "retracted": "Retracted Publication" in tags}
    for x in row.findall(".//CommentsCorrections"):
        field = x.attrib["RefType"]
        if field in {"CommentOn", "CommentIn", "RetractionIn", "RetractionOf", "ErratumIn",
                     "ErratumFor", "RetractedandRepublishedIn", "ExpressionOfConcernIn"}:
            values = result.setdefault(field, [])
            if x.findtext("PMID"):
                values.append(x.findtext("PMID"))
    return result


def fetch(ids, folder):
    rows = {}
    ordered = sorted(ids)
    for i in range(0, len(ordered), 80):
        sub = ordered[i:i + 80]
        q = ",".join(sub)
        path = folder / (hashlib.sha256(q.encode()).hexdigest() + ".xml")
        raw = download(path, EUTILS + "efetch.fcgi", dict(db="pubmed", id=q, retmode="xml"))
        root = ET.fromstring(raw)
        tmp = {r.findtext("MedlineCitation/PMID"): r for r in root}
        need(len(root) == len(sub) and set(tmp) == set(sub), "incomplete PMID batch")
        rows.update(tmp)
    return rows


def build(root):
    gaps, nlm = root / "gaps", root / "nlm"
    raw = download(root / "epfr.json", "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                   dict(query=QUERY, format="json", resultType="core", pageSize=500))
    resp = json.loads(raw)
    pool = {x["id"] for x in resp["resultList"]["result"]}
    need(resp["request"]["queryString"] == QUERY and len(pool) == resp["hitCount"], "discovery truncated")
    idx = fetch(pool, nlm)
    roots = sorted(k for k, x in idx.items() if x.findtext(".//ArticleTitle") in
                   {"Findings of Research Misconduct.", "Findings of Misconduct in Science/Research Misconduct."}
                   and x.findtext(".//NlmUniqueID") == "7808722")
    db = {k: compact(x) for k, x in idx.items()}
    # Fetch links from all hits for QC. Exclude errata and policy hits as roots.
    articles = fetch({v for x in db.values() for v in x.get("CommentOn", [])}, nlm)
    db.update({k: compact(x) for k, x in articles.items()})
    follow = {v for a in articles.values() for x in a.findall(".//CommentsCorrections")
              if x.attrib["RefType"] in {"RetractionIn", "ErratumIn", "ExpressionOfConcernIn",
                                         "CorrectedandRepublishedIn"} and (v := x.findtext("PMID"))}
    db.update({k: compact(x) for k, x in fetch(follow, nlm).items()})
    ids = set().union(*(notices(gaps, a, b) for a, b in YEARS))
    path = root / "rw.csv"
    url = f"https://gitlab.com/crossref/retraction-watch-data/-/raw/{PIN}/retraction_watch.csv"
    need(hashlib.sha256(download(path, url)).hexdigest() == RW_HASH, "catalog hash")
    rw, candidates, total, retractions = [], set(), 0, 0
    papers = {v for k in roots for v in db[k].get("CommentOn", [])}
    dois = {db[x]["doi"] for x in papers} - {""}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for w in csv.DictReader(stream):
            total += 1
            a, b = pmid(w["OriginalPaperPubMedID"]), pmid(w["RetractionPubMedID"])
            if a in ids:
                candidates.add(a)
            if w["RetractionNature"] != "Retraction":
                continue
            retractions += 1
            d, e = doi(w["OriginalPaperDOI"]), doi(w["RetractionDOI"])
            if a in ids or a in papers or d in dois:
                need(pmid(w["Record ID"]), "invalid catalog key")
                rw.append([w["Record ID"], a, b, d, e])
    matches = {k: compact(x) for k, x in fetch(candidates, gaps).items()}
    targets = {v for a in matches.values() for v in a.get("RetractionOf", [])}
    for part in [matches, {k: compact(x) for k, x in fetch(targets, gaps).items()}]:
        for k, record in part.items():
            need(k not in db or db[k] == record, "record drift")
            db[k] = record
    return dict(findings=roots, notice_ids=sorted(candidates), notice_count=len(ids),
                records=db, total=total, total_retractions=retractions, rw=rw)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    need(not root.is_relative_to(Path(__file__).resolve().parents[2]), "use private storage")
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name in ("gaps", "nlm"):
        (root / name).mkdir()
    (root / "input.json").write_text(json.dumps(build(root), sort_keys=True))
