# SPDX-License-Identifier: 0BSD
"""Check exact, directed PubMed metadata links. No inference about notice scope.

Bit 1 means the original points to the specified notice, bit 2 the reverse.
The frozen update window can supply positive evidence only. A zero requires
two uniquely returned EFetch articles and means no matching pointers in that
response. A failed lookup never replaces a previous observation.
"""
import datetime as dt
import gzip
from hashlib import sha256
from http.client import HTTPException
import io
import json
from pathlib import Path
import re
import time
import urllib.request
import xml.etree.ElementTree as ET

WINDOW_DATE = "2026-12-28"
FETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&retmode=xml&id="
MAX_BYTES = 48_000_000
BATCHES = 4
PAIRS = 60
REFRESH_DAYS = 30
PMID = re.compile(r"[1-9][0-9]{0,9}")
DOI = re.compile(r"10\.\d{4,9}/\S{1,500}")
DIGEST = re.compile(r"[0-9a-f]{64}")
# Public window labels, then the exact NLM CommentsCorrections RefTypes.
TYPES = {
    "Correction": ("corrected", "erratum", "ErratumIn", "ErratumFor"),
    "Retraction": ("retracted", "retraction_notice", "RetractionIn", "RetractionOf"),
    "Expression of concern": ("concern", "concern_notice",
                              "ExpressionOfConcernIn", "ExpressionOfConcernFor"),
}


# Name both directions explicitly. An update cannot corroborate a retraction.
RELATIONS = {
    "RetractionIn": "RetractionOf", "ErratumIn": "ErratumFor",
    "ExpressionOfConcernIn": "ExpressionOfConcernFor",
    "UpdateIn": "UpdateOf", "CommentIn": "CommentOn",
    "RetractedandRepublishedIn": "RetractedandRepublishedFrom",
    "RepublishedIn": "RepublishedFrom", "ReprintIn": "ReprintOf",
}
RELATIONS.update({v: k for k, v in RELATIONS.items()})


def other_links(refs, triple):
    article, notice, kind = triple
    return sorted(f for f, r in RELATIONS.items() if f != TYPES[kind][2]
                  and (f, notice) in refs[article] and (r, article) in refs[notice])


def seed(path):
    """Replay only the exact pair and relation fields in the public projection."""
    data = json.loads(Path(path).read_bytes())
    checks = {}
    for batch in data['batches']:
        ids = set(batch['ids'])
        if (len(ids) != len(batch['ids']) or len(ids) > 120 or
                not all(PMID.fullmatch(p) for p in ids) or not DIGEST.fullmatch(batch['sha256'])):
            raise ValueError('Invalid PubMed request receipt')
        for a, n, kind, left, right, ad, nd in batch['pairs']:
            if a == n or {a, n} - ids or (set(left) | set(right)) - RELATIONS.keys():
                raise ValueError('Unexpected directed relation')
            triple = a, n, kind
            refs = {a: {(t, n) for t in left}, n: {(t, a) for t in right}}
            rec = dict(source='efetch', date=data['date'], sha256=batch['sha256'],
                       directions=_directions(refs, triple), dois=[ad, nd])
            other = other_links(refs, triple)
            if other:
                rec['other'] = other
            key = '/'.join(triple)
            old = checks.setdefault(key, rec)
            if any(old.get(k) != rec.get(k) for k in ('directions', 'other', 'dois')):
                raise ValueError('Conflicting duplicate pair')
    return dict(schema=1, checks=checks)


def _window(path):
    raw = Path(path).read_bytes()
    data = json.loads(gzip.decompress(raw))
    if [s["file"] for s in data["sources"]] != [f"pubmed26n{i}.xml.gz" for i in range(1766, 1782)]:
        raise ValueError("Review the PubMed window date before updating the projection")
    refs = {}
    for pmid, _, _, _, targets in data["notices"]:
        if pmid in refs or not PMID.fullmatch(pmid):
            raise ValueError("Invalid PubMed window identifier")
        refs[pmid] = {(kind, target) for kind, target in targets if target}
    return refs, sha256(raw).hexdigest()


def _directions(refs, triple, window=False):
    article, notice, kind = triple
    forward, reverse = TYPES[kind][:2] if window else TYPES[kind][2:]
    return (int((forward, notice) in refs.get(article, ())) +
            2 * int((reverse, article) in refs.get(notice, ())))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _fetch(ids):
    # Only canonical decimal PMIDs enter a fixed public endpoint. Keep raw XML in memory.
    time.sleep(0.45)
    client = urllib.request.build_opener(_NoRedirect)
    with client.open(FETCH + ",".join(ids), timeout=20) as response:
        if response.status != 200:
            raise ValueError("Unexpected NLM response")
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Oversize NLM response")
    return raw


def _project(raw, requested, dois=None):
    """Drop all occurrences of a duplicate PMID, even if they agree."""
    if b"<!ENTITY" in raw or b"\0" in raw:
        raise ValueError("Unexpected XML declarations")
    items = ET.iterparse(io.BytesIO(raw), events=("start", "end"))
    _, root = next(items)
    if root.tag != "PubmedArticleSet":
        raise ValueError("Unexpected XML root")
    refs = {}
    seen = set()
    for event, paper in items:
        if event != "end" or paper.tag != "PubmedArticle":
            continue
        ids = paper.findall("MedlineCitation/PMID")
        if len(ids) != 1 or ids[0].text not in requested:
            raise ValueError("Unexpected response identifier")
        pmid = ids[0].text
        if pmid in seen:
            refs.pop(pmid, None)
            if dois is not None:
                dois.pop(pmid, None)
        else:
            seen.add(pmid)
            if dois is not None:
                values = {node.text.strip().lower() for node in paper.findall(
                    'PubmedData/ArticleIdList/ArticleId[@IdType="doi"]') if node.text}
                dois[pmid] = sorted(d for d in values if DOI.fullmatch(d))
            refs[pmid] = {(x.get("RefType"), x.findtext("PMID")) for x in
                          paper.findall("MedlineCitation/CommentsCorrectionsList/CommentsCorrections")}
        paper.clear()
    if any(child.tag != "PubmedArticle" for child in root):
        raise ValueError("Unsupported PubMed response")
    return refs


def _valid_date(value, today):
    return (isinstance(value, str) and len(value) == 10 and
            dt.date.fromisoformat(value).isoformat() == value and value <= today)


def _restore(previous, keys, today):
    # Rebuild the frozen window locally. Project only well-formed EFetch results
    # from the previous public release, never arbitrary payload fields.
    checks, retries = {}, {}
    if previous is None:
        return checks, retries
    if previous.get("schema") != 1:
        raise ValueError("Unexpected link schema")
    for key, row in previous["checks"].items():
        if key not in keys or row.get("source") == "window":
            continue
        if (row.get("source") != "efetch" or type(row["directions"]) is not int
                or row["directions"] not in range(4) or not DIGEST.fullmatch(row["sha256"])
                or not _valid_date(row["date"], today)):
            raise ValueError("Invalid EFetch receipt")
        checks[key] = {k: row[k] for k in ("source", "directions", "sha256", "date")}
        if "dois" in row:
            pair = row["dois"]
            if (not isinstance(pair, list) or len(pair) != 2 or
                    not all(isinstance(ids, list) and ids == sorted(set(ids)) and
                            all(DOI.fullmatch(d) and d == d.lower() for d in ids) for ids in pair)):
                raise ValueError("Invalid DOI projection")
            checks[key]["dois"] = pair
        if row.get("other"):
            other = row["other"]
            if (not isinstance(other, list) or other != sorted(set(other))
                    or any(t not in RELATIONS or t == TYPES[keys[key][2]][2] for t in other)):
                raise ValueError("Invalid alternate link")
            checks[key]["other"] = other
    for key, date in previous.get("retries", {}).items():
        if key in keys:
            if not _valid_date(date, today):
                raise ValueError("Invalid retry date")
            retries[key] = date
    return checks, retries


def check(triples, window_path, previous=None, live=False, batches=BATCHES):
    """Select a bounded set of batches, ordered by oldest attempt then caller priority.

    Pass the prior result to continue. Never-tried pairs go first. A refresh
    is due after 30 days, with at most one attempt per pair per UTC day.
    """
    keys = {}
    for article, notice, kind in triples:
        if (kind in TYPES and isinstance(article, str) and isinstance(notice, str)
                and PMID.fullmatch(article) and PMID.fullmatch(notice) and article != notice):
            keys[f"{article}/{notice}/{kind}"] = (article, notice, kind)
    now = dt.datetime.now(dt.timezone.utc).date()
    today = now.isoformat()
    cutoff = (now - dt.timedelta(days=REFRESH_DAYS)).isoformat()
    refs, digest = _window(window_path)
    warnings = []
    try:
        checks, retries = _restore(previous, keys, today)
    except (TypeError, AttributeError, ValueError, KeyError):
        checks, retries = {}, {}
        warnings.append("Invalid prior PubMed receipts. Only newly verified links are shown.")
    due = []
    for key, triple in keys.items():
        saved = checks.get(key)
        if not saved:
            bits = _directions(refs, triple, window=True)
            if bits:
                checks[key] = dict(source="window", date=WINDOW_DATE, sha256=digest, directions=bits)
        if live and (not saved or saved["date"] <= cutoff) and retries.get(key) != today:
            due.append((max(retries.get(key, ""), saved["date"] if saved else ""), key))
    due.sort(key=lambda item: item[0])
    attempted = refreshed = 0
    deadline = time.monotonic() + 120
    for start in range(0, min(len(due), batches * PAIRS), PAIRS):
        if time.monotonic() >= deadline:
            warnings.append("Stopped at the lookup time budget. Remaining pairs stay queued.")
            break
        batch = [key for _, key in due[start:start + PAIRS]]
        ids = list(dict.fromkeys(p for key in batch for p in keys[key][:2]))
        attempted += len(batch)
        retries.update(dict.fromkeys(batch, today))
        try:
            raw = _fetch(ids)
            dois = {}
            found = _project(raw, set(ids), dois)
        except (OSError, HTTPException, ValueError, ET.ParseError, LookupError):
            continue
        digest = sha256(raw).hexdigest()
        for key in batch:
            article, notice, _ = keys[key]
            if article in found and notice in found:
                checks[key] = dict(source="efetch", sha256=digest, date=today,
                                   dois=[dois[article], dois[notice]],
                                   directions=_directions(found, keys[key]))
                other = other_links(found, keys[key])
                if other:
                    checks[key]["other"] = other
                retries.pop(key)
                refreshed += 1
    if retries:
        warnings.append(f"{len(retries)} PubMed pairs await retry. Earlier evidence retained where available.")
    return dict(schema=1, checks=checks, retries=retries, warnings=warnings, eligible=len(keys),
                attempted=attempted, refreshed=refreshed, failed=attempted - refreshed,
                pending=len(keys) - sum(r["source"] == "efetch" for r in checks.values()))
