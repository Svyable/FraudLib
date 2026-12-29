"""Aggregate only source fields used for the monitor. Run in snapshot directory."""
import collections
import csv
import json
from pathlib import Path


def read(name):
    return json.loads(Path(name).read_text())


def cohort(key):
    rates = []
    numerator = {r["key"]: r["count"] for r in read(key+"1")["group_by"]}
    if len(key) == 2:
        allowed = {r["id"] for r in read(key+"meta")["results"]
                   if r["country_code"] == key and r["type"] == "education"}
    for row in read(key+"0")["group_by"]:
        uri, n = row["key"], row["count"]
        if n < 10000:
            continue
        if len(key) == 2 and uri not in allowed:
            continue
        m = numerator.get(uri)
        if m is None and len(key) == 2:
            m = read(uri.split("/")[-1])["meta"]["count"]
        if m is None:
            continue
        assert 0 <= m <= n
        rates.append([row["key_display_name"], key, n, m, uri.split("/")[-1]])
    return rates


def notices():
    counts = collections.Counter()
    journals = collections.defaultdict(lambda: [0]*5)
    seen = set()
    with open("rw.csv", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            assert row["Record ID"] not in seen
            seen.add(row["Record ID"])
            kind = row["RetractionNature"]
            counts[kind] += 1
            reasons = {s.strip() for s in row["Reason"].split(";")}
            flags = [kind == "Retraction", kind == "Correction", kind == "Expression of concern",
                     kind == "Reinstatement", kind == "Retraction" and "Duplication of/in Image" in reasons]
            v = journals[row["Journal"].strip() or "Unknown"]
            for j, state in enumerate(flags):
                v[j] += int(state)
    return dict(total=len(seen), kinds=counts, image=sum(v[4] for v in journals.values()),
                journals=[[k, *v] for k,v in sorted(journals.items(), key=lambda p:-p[1][0])
                          if v[0] >= 50])


if __name__ == "__main__":
    data = {k:cohort(k) for k in ["world", "field", "US", "GB", "CA", "AU"]}
    data["rw"] = notices()
    data["total"] = [read("field"+str(i))["meta"]["count"] for i in range(2)]
    Path("monitor.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
