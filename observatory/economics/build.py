"""Rebuild the public award and notice analysis."""
from collections import Counter
from datetime import date
from fractions import Fraction
from pathlib import Path
import gzip
import hashlib
import json
import re


def load(path):
    return json.loads(path.read_bytes())


def ledger(d):
    apps = {a["id"]: a for a in d["nih"]["applications"]}
    assert len(apps) == len(d["nih"]["applications"])
    links = links_by_pmid(set(map(tuple, d["nih"]["wider"])))
    events = []
    for rid, _, doi, pmid, _, notice, kind, when, *_ in d["rows"]:
        if kind != "Retraction" or not pmid or pmid == notice:
            continue
        for core, pid, aid in sorted(links.get(pmid, [])):
            a = apps[aid]
            assert core == a["core"] and isinstance(a["usd"], int)
            days = (date.fromisoformat(a["notice"]) - date.fromisoformat(when)).days
            events.append(dict(record=rid, article=pmid, notice=notice, doi=doi,
                               event=when, application=aid, core=core, award=a["notice"],
                               usd=a["usd"], days=days))
    return events


def links_by_pmid(links):
    index = {}
    for entry in links:
        index.setdefault(str(entry[1]), []).append(entry)
    return index


def amounts(rows):
    unique = {}
    for r in rows:
        if unique.setdefault(r["application"], r["usd"]) != r["usd"]:
            raise ValueError("Conflicting values for one application")
    return [len(rows), len(unique), sum(r["usd"] for r in rows), sum(unique.values())]


def review(d, source):
    projection = load(source)
    federal = {i: dict(govinfo=url,linked_correction_pmids=corrections)
               for i,(url,corrections,digest) in projection["federal"].items()}
    links = {i: dict(doi=doi,federal_pmids=" ".join(ids))
             for i,(doi,ids,_,_) in projection["articles"].items()}
    records = {i: dict(ErratumIn=errata,RetractionIn=retractions)
               for i,(_,_,errata,retractions) in projection["articles"].items()}
    shared = {(i,j) for i,j,core in projection["shared"]}
    bad = set(projection["excluded"])
    events = []
    eligible = Counter()
    for rid, _, doi, pid, _, nid, kind, when, *_ in d["rows"]:
        if pid not in links or kind not in ("Retraction","Correction"):
            continue
        eligible[kind] += 1
        key = "ErratumIn" if kind == "Correction" else "RetractionIn"
        if (not nid or nid == pid or rid in bad or nid not in records[pid].get(key, [])
                or (doi and links[pid]["doi"] and doi != links[pid]["doi"])):
            continue
        for fid in links[pid]["federal_pmids"].split():
            f = federal[fid]
            start = re.search(r"/FR-(\d{4}-\d\d-\d\d)/",f["govinfo"])[1]
            delta = (date.fromisoformat(when)-date.fromisoformat(start)).days
            events.append(dict(kind=kind,record=rid,article=pid,notice=nid,date=when,
                               federal=fid,source=f["govinfo"],published=start,days=delta,
                               shared=(pid,fid) in shared, amendment=f["linked_correction_pmids"]))
    assert len({(x["record"],x["federal"]) for x in events}) == len(events)
    pmids = {str(i) for _,i,_ in d["nih"]["wider"]}
    return dict(events=events, candidates=eligible, references=len(links), findings=len(federal),
                overlap=len(pmids & links.keys()), shared=len({i for i,_ in shared}))


def stress(d, ids, sensitivity):
    # Removal from either side, conditional on unknown affiliation membership.
    # Preserve denominators and use only the known subfield and flag margins.
    works = [w for w in d["works"] if w[1] in ids and w[1]]
    assert len(works) == len({w[1] for w in works})
    counts = Counter("https://openalex.org/subfields/"+w[2] for w in works)
    world = {f["id"]: f["count"] for f in d["global"]["world"]["fields"]}
    out = {}
    for code, rec in sensitivity["groups"].items():
        r = rec["field"]
        rows = {x["key"]:x for x in r["rows"]}
        lo = hi = Fraction(r["residual"])
        for key, size in counts.items():
            assert size <= world[key]
            if key not in rows:
                continue
            row = rows[key]
            # l selected removals change the gap by -l + (size-l)*n/m.
            least, most = max(0,size-row["h"]), min(size,row["k"])
            assert least <= most
            slope = Fraction(row["n"],row["m"])
            lo += (size-most)*slope - most
            hi += (size-least)*slope - least
        scale = Fraction(10000,r["n"])
        out[code] = [rec["name"],str(scale*Fraction(r["residual"])),str(scale*lo),str(scale*hi)]
    return dict(works=len(works), groups=out)


def build(docs, source):
    blob = (docs/"observatory-data.gz").read_bytes()
    d = json.loads(gzip.decompress(blob))
    s = load(docs/"sensitivity.json")
    assert hashlib.sha256(blob).hexdigest() == s["sha256"]
    awards = ledger(d)
    timing = review(d, source)
    # Require the exact Retraction Watch row on the flagged work as well as the DOI.
    def matched(events):
        keys = {(e["record"],e["article"]) for e in events}
        pairs = {(r[0],r[2]) for r in d["rows"] if (r[0],r[3]) in keys and r[6]=="Retraction"}
        return {w[1] for w in d["works"] for event in w[4] if (event[0],w[1]) in pairs}
    return dict(awards=awards, timing=timing, sha256=s["sha256"],
                audit=hashlib.sha256(source.read_bytes()).hexdigest(),
                funding=stress(d,matched(awards),s),
                federal=stress(d,matched(timing["events"]),s))


if __name__ == "__main__":
    docs = Path(__file__).resolve().parents[2]/"docs"
    data = build(docs,Path(__file__).with_name("references.json"))
    (docs/"award-timing.json").write_text(json.dumps(data,sort_keys=True,separators=(",",":")))
