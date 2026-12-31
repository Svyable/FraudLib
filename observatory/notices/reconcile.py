"""Offline review of notice direction. Inputs contain public record identifiers only."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def direction(left, right, db):
    """left is the catalog's original, right is its retraction notice."""
    if left == right or not left or not right or left not in db or right not in db:
        return "hold"
    a, b = db[left], db[right]
    normal = right in a.get("RetractionIn", []) and left in b.get("RetractionOf", [])
    reversed_pair = right in a.get("RetractionOf", []) and left in b.get("RetractionIn", [])
    if normal and reversed_pair:
        return "cycle"
    if not normal and not reversed_pair:
        return "hold"
    return "opposed" if reversed_pair else "aligned"


def kind(record):
    # Even a link without a numeric target establishes the relation type.
    if "RetractionOf" in record or "ErratumFor" in record or record["notice"]:
        return "notice"
    if "RetractedandRepublishedIn" in record:
        return "republished"
    if "RetractionIn" in record or record["retracted"]:
        return "retraction"
    if "ExpressionOfConcernIn" in record:
        return "concern"
    if "ErratumIn" in record:
        return "correction"
    return "no_selected_link"


def dual_doi(row, records):
    _, a, b, d, e = row
    return bool(d and e and d != e and d == records[a]["doi"] and e == records[b]["doi"])


def audit(data):
    db = data["records"]
    roots = data["findings"]
    edges = {(f, p) for f in roots for p in db[f].get("CommentOn", [])}
    require(all(f in db[p].get("CommentIn", []) for f, p in edges), "missing reverse comment")
    targets = sorted({p for f, p in edges})
    record_types = Counter(kind(db[p]) for p in targets)
    articles = [p for p in targets if kind(db[p]) != "notice"]
    rw = data["rw"]
    require(len(set(r[0] for r in rw)) == len(rw), "duplicate catalog ID")
    notice_ids = set(data["notice_ids"])
    require(all(db[x]["notice"] for x in notice_ids), "notice type changed")
    pairs = []
    by_id, by_doi = defaultdict(set), defaultdict(set)
    for row in rw:
        rid, a, b, d, e = row
        if a:
            by_id[a].add(rid)
        if d:
            by_doi[d].add(rid)
        if a not in notice_ids:
            continue
        state = direction(a, b, db)
        if state in {"opposed", "cycle"}:
            pairs.append([rid, a, b, d, e, state, dual_doi(row, db)])
    quarantine = {row[0] for row in pairs}
    work = []
    for p in articles:
        r = db[p]
        via = sorted(f for f, v in edges if v == p)
        matches = by_id[p] | by_doi[r["doi"]]
        back = sorted(n for n in r.get("RetractionIn", []) if direction(p, n, db) == "aligned")
        work.append([p, r["doi"], kind(r), " ".join(via), " ".join(back),
                     " ".join(sorted(matches)), bool(matches & quarantine)])
    out = {
        "findings_titles": len(roots),
        "linked_titles": len({f for f, p in edges}),
        "comment_edges": len(edges),
        "distinct_targets": len(targets),
        "target_types": dict(record_types),
        "article_candidates": len(work),
        "retraction_with_reverse": sum(bool(a[4]) for a in work if a[2] == "retraction"),
        "retraction_no_catalog_key": sum(not a[5] for a in work if a[2] == "retraction"),
        "catalog_rows": data["total"],
        "catalog_retractions": data["total_retractions"],
        "pubmed_notice_ids": data["notice_count"],
        "original_as_notice": len(notice_ids),
        "catalog_retractions_screened": sum(a in notice_ids for _, a, *_ in rw),
        "opposed": sum(x[5] == "opposed" for x in pairs),
        "cycles": sum(x[5] == "cycle" for x in pairs),
        "two_distinct_dois": sum(x[5] == "opposed" and x[6] for x in pairs),
    }
    return out, sorted(pairs), work


def overlay(pairs, reviews):
    """Return new role assignments on reviewed, unchanged rows. Never mutate sources."""
    index = {row[0]: row for row in pairs}
    result = []
    for item in reviews:
        key = item["rw_id"]
        row = index.pop(key, None)
        require(row and row[5] == "opposed" and row[6], "stale, duplicate or ambiguous pair")
        _, a, b, d, e, *_ = row
        require([a, b, d, e] == item["snapshot"], "changed evidence")
        require(item["evidence"].startswith("https://"), "source required")
        require(item["notice"] in (a, b), "unknown notice")
        if item["notice"] == a:
            a, b, d, e = b, a, e, d
        result.append(dict(rw_id=key, article=a, notice=b, article_doi=d, notice_doi=e,
                           evidence=item["evidence"]))
    return result


def write(source, output, reviewed=None):
    result, pairs, works = audit(json.loads(source.read_bytes()))
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    (output / "summary.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    if reviewed:
        fixes = overlay(pairs, json.loads(reviewed.read_bytes()))
        (output / "reviewed.json").write_text(json.dumps(fixes, indent=2) + "\n")
    for name, fields, rows in [
        ("quarantine", "rw_id rw_original_pmid rw_notice_pmid rw_original_doi rw_notice_doi direction two_distinct_dois", pairs),
        ("links", "pmid doi index_state federal_pmids reciprocal_notices rw_retraction_keys quarantined_key", works)
    ]:
        with (output / (name + ".csv")).open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(fields.split())
            writer.writerows(rows)


if __name__ == "__main__":
    write(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else None)
