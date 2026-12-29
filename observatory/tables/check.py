"""Offline replay of selected aggregate table checks. Optional source verification below."""
import argparse
from fractions import Fraction as F
import hashlib
import json
from math import ceil, floor
from pathlib import Path
import re
import xml.etree.ElementTree as ET

FILE = Path(__file__).with_name("results.json")
PIN = "c92f359a68141fdbd2eb499871fc9d188277e0eb06d98f267732e3dc19ce3f58"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def extract_madrs(raw):
    """Read Table 1 and the baseline eligibility condition from PMC10553200 JATS."""
    root = ET.fromstring(raw)
    ids = {e.text for e in root.findall(".//article-id")}
    require({"37811114", "10.1097/MS9.0000000000001185"} <= ids, "wrong paper")
    body = root.find(".//body")
    prose = " ".join("".join(body.itertext()).split())
    floor_score = re.search(r"at least (\d+) on the MADRS at both screening and baseline", prose)
    rows = [["".join(c.itertext()).strip().replace("−", "-") for c in r]
            for r in body.findall(".//table-wrap[@id='T1']//tr")]
    require(rows[0][1:] == ["Mean±SD", "P", "SEM"], "column labels changed")
    arms, remission, response = rows[-3:]
    limit = re.search(r"MADRS score of ≤(\d+) at the end", remission[0])
    drop = re.search(r"at least (\d+)% decrease in MADRS score from baseline", response[0])
    require(floor_score and limit and drop, "definitions changed")
    data = {"baseline_min": int(floor_score[1]), "remission_max": int(limit[1]),
            "response_pct": int(drop[1]), "arms": {}}
    for i, arm in enumerate(("sertraline", "escitalopram"), 1):
        header = re.fullmatch(arm + r"-group n=(\d+) \(%\)", arms[i])
        require(header, "unexpected group order")
        base, = [r for r in rows if r[0] == f"MADRS - {arm} group (baseline)"]
        change, = [r for r in rows if r[0] == f"Change in MADRS from baseline - {arm} group"]
        data["arms"][arm] = dict(n=int(header[1]), remission=int(remission[i].split()[0]),
                                  response=int(response[i].split()[0]),
                                  baseline=base[1].split("±"), change=change[1].split("±"),
                                  change_sem=change[3])
    return data


def extract_text(pmcid, text):
    """Parse the selected rows copied from a rendered PMC table, one row per line."""
    rows = [" ".join(l.replace("|", " ").split()) for l in text.splitlines()]
    if pmcid == "PMC5495528":
        row, = [l for l in rows if l.startswith("Visit 8 mo ")]
        pairs = re.findall(r"(\d+)\s*\((\d+)\)", row)
        require(len(pairs) == 4, "expected four percentage cells")
        return {"counts": [int(c) for c, _ in pairs], "percents": [int(p) for _, p in pairs]}
    require(pmcid == "PMC9647561", "unknown table")
    head, = [l for l in rows if l.startswith("No. ") and "NA" in l]
    groups = [int(s) for s in head.split() if s.isdigit()]
    cells = []
    for line in rows[rows.index(head)+1:]:
        pairs = re.findall(r"(\d+)\s*\(\d+\)", line)
        if len(pairs) == 4:
            cells.append([int(s) for s in pairs[2:]])
        if len(cells) == 7:
            break
    require(len(groups) == 4 and len(cells) == 7, "expected four groups and seven rows")
    return {"n": groups[2:], "site": cells[:3], "severity": cells[3:5], "sex": cells[5:7]}


def bounds(s):
    radius = F(1, 2 * 10**len(s.split(".")[1]))
    return F(s) - radius, F(s) + radius


def madrs(d):
    remaining = 1 - F(d["response_pct"], 100)
    require(d["baseline_min"] > 0 and 0 <= remaining <= 1 and
            d["remission_max"] <= remaining*d["baseline_min"], "no nesting implication")
    out = {}
    for arm, x in d["arms"].items():
        n = x["n"]
        b, sb = map(bounds, x["baseline"])
        delta, sd = map(bounds, x["change"])
        sem = bounds(x["change_sem"])
        # For Z = -change - (1-remaining)*baseline, nonresponse implies Z < 0.
        mu = -delta[1] - (1-remaining)*b[1]
        sigma = sd[1] + (1-remaining)*sb[1]
        r = {"excess_remissions": max(0, x["remission"] - x["response"]),
             "ordinary_sem_possible": sd[0]**2 <= n*sem[1]**2 and n*sem[0]**2 <= sd[1]**2}
        if mu > 0:
            r.update(z_mean_lower=str(mu), z_sd_upper=str(sigma),
                     responses_at_least=n - min(n, floor(n*sigma**2 / mu**2)))
        # Cantelli for endpoint score = baseline + change, with upper bound on SD.
        gap = b[0] + delta[0] - d["remission_max"]
        s = sb[1] + sd[1]
        if gap > 0:
            r.update(endpoint_gap_lower=str(gap), endpoint_sd_upper=str(s),
                     remissions_at_most=floor(n*s**2 / (s**2 + gap**2)))
        out[arm] = r
    out["combined_excess"] = sum(x["excess_remissions"] for x in out.values())
    return out


def partitions(d):
    sums = {key: [sum(col) for col in zip(*d[key], strict=True)]
            for key in ("site", "severity", "sex")}
    sums["mismatches_by_arm"] = [
        sum(total[i] != n for total in sums.values()) for i, n in enumerate(d["n"])]
    return sums


def percentages(d):
    # Closed half-unit intervals allow either rounding direction at a tie.
    intervals = []
    for c, p in zip(d["counts"], d["percents"], strict=True):
        require(c > 0 and 0 < p <= 100, "positive count and percent required")
        intervals.append([max(c, ceil(F(200*c, 2*p+1))), floor(F(200*c, 2*p-1))])
    return {"count_sum": sum(d["counts"]), "percent_sum": sum(d["percents"]),
            "denominators": intervals,
            "common_denominator_possible": max(a for a, b in intervals) <= min(b for a, b in intervals)}


CHECKS = {"PMC10553200": madrs, "PMC9647561": partitions, "PMC5495528": percentages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jats", type=Path, help="local NCBI EFetch XML for PMC10553200")
    parser.add_argument("--text", nargs=2, action="append", metavar=("PMCID", "FILE"),
                        help="check a local copy of rendered table rows")
    args = parser.parse_args()
    raw = FILE.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PIN, "snapshot changed, review source and results")
    records = json.loads(raw)
    require(set(records) == set(CHECKS), "missing or unexpected paper")
    for k, check in CHECKS.items():
        record = records[k]
        require(check(record["input"]) == record["result"], f"{k} result mismatch")
    if args.jats:
        require(extract_madrs(args.jats.read_bytes()) == records["PMC10553200"]["input"],
                "Table 1 inputs changed")
    for pmcid, path in args.text or []:
        require(extract_text(pmcid, Path(path).read_text(encoding="utf-8")) == records[pmcid]["input"],
                f"{pmcid} inputs changed")
    print("Replayed 3 article-level arithmetic checks. Interpretation depends on stated assumptions.")


if __name__ == "__main__":
    main()
