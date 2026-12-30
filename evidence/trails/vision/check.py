"""Replay the published table arithmetic offline. Run with --write to rebuild the page."""
import argparse
import hashlib
import json
import re
from fractions import Fraction
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE.parents[2] / "docs/trails/vision/index.html"
SHA = "310f51c3b4d3a7a32c038b8eacfeef97bb91cdecd1f7ce14d04367e73b5c4438"
OMIT = {"wall", "fence", "pole"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def tenths(value):
    require(isinstance(value, str) and re.fullmatch(r"\d{1,3}\.\d", value), f"bad precision {value}")
    n = int(value.replace(".", ""))
    require(0 <= n <= 1000, "outside score scale")
    return n


def conflict(values, mean):
    """Each side may move half a tenth. Equality is inconclusive."""
    require(len(values) > 0, "empty group")
    n = len(values)
    # Independent replay with rational, bounded nearest-rounding intervals.
    lo = sum(max(0, 2*x-1) for x in values)
    hi = sum(min(2000, 2*x+1) for x in values)
    separate = hi < (2*mean-1)*n or lo > (2*mean+1)*n
    # The unclipped bound is sufficient for every flagged case in these data.
    require(separate == (abs(sum(values)-mean*n) > n), "endpoint sensitivity")
    return separate


def check_rows(rows, columns):
    tests = []
    for row in rows:
        table = row["table"]
        cells = row["cells"]
        require(len(cells) == len(columns[str(table)]), "wrong column count")
        data = dict(zip(columns[str(table)], cells))
        for count, metric in ([(19, "mIoU")] if table == 11 else [(16, "mIoU"), (13, "mIoU*")]):
            if data[metric] is None:
                require(count == 16 and all(data[k] is None for k in OMIT), "unexpected omission")
                continue
            xs = [tenths(x) for k, x in data.items()
                  if not k.startswith("mIoU") and (count != 13 or k not in OMIT)]
            require(len(xs) == count, "class count")
            tests.append((row, xs, data[metric], conflict(xs, tenths(data[metric]))))
    return tests


def percent(score, base):
    # Relative increase rounded to 0.1 percent, ties upward.
    return int(1000 * (Fraction(tenths(score), tenths(base)) - 1) + Fraction(1, 2))


def render():
    raw = (HERE / "inputs.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SHA, "check transcription against sources")
    papers = json.loads(raw)
    first, middle, last = [papers[k] for k in ("iccv2021", "tip2023", "srep2025")]
    cols = first["columns"]
    require(sorted(sum(first["groups"].values(), [])) == sorted(cols["11"][:-1]), "partition")
    full = [r for r in first["rows"] if r["table"] in (11, 12)]
    tests = check_rows(full, cols)
    flags = [(r["table"], r["ordinal"], len(v)) for r, v, _, fail in tests if fail]
    require(len(full) == 39 and len(tests) == 54 and flags == [
        (11, 12, 19), (11, 13, 19), (11, 20, 19),
        (12, 10, 13), (12, 11, 16), (12, 11, 13), (12, 18, 16)], "aggregate replay")

    group_hits, matched = [], 0
    for main in (r for r in first["rows"] if r["table"] == 1):
        other = [r for r in full if r["table"] == 11 and
                 (r["label"], r["arch"]) == (main["label"], main["arch"])]
        if not other:
            require(main["label"] == "DACS", "missing method")
            continue
        require(len(other) == 1, "ambiguous method")
        detail = dict(zip(cols["11"], other[0]["cells"]))
        for key, mean in zip(cols["1"][:5], main["cells"][:5]):
            xs = [tenths(detail[name]) for name in first["groups"][key]]
            matched += 1
            if conflict(xs, tenths(mean)):
                group_hits.append((main["ordinal"], key, xs, mean))
    require(matched == 85 and [r for r, *_ in group_hits] == [11]*5+[12]*5+[17]*5, "group checks")

    versions = {(r["table"], r["label"]): r["cells"] for r in full if r["arch"] == "A"}
    tip = {(r["table"], r["label"]): r["cells"] for r in middle["rows"]}
    sr = {(r["table"], r["label"]): r["cells"] for r in last["rows"]}
    for t, u in [(1, "II"), (2, "III")]:
        require(tip[u, "GTA [17]"] == versions[t+10, "Ours (w/o cPAE)"], "TIP baseline")
        require(tip[u, "Ours"] == sr[t, "UA"], "UA linkage")
        variant = "Ours (w/ cPAE)" if t == 1 else "Ours (w/o cPAE)"
        require(sr[t, "GtA"] == versions[t+10, variant], "GtA linkage")
    later = check_rows([dict(r, table=r["table"]+10) for r in last["rows"]], cols)
    require([(r["label"], len(v)) for r, v, _, f in later if f] ==
            [("GtA", 19), ("GtA", 13)], "downstream controls")
    a, b = sr[1, "GtA"], sr[1, "UA"]
    sums = [sum(map(tenths, cells[:-1])) for cells in (a,b)]
    margin = Fraction(sums[0]-sums[1]-19, 190)
    require(sums == [10239, 10207] and margin == Fraction(13, 190)
            and tenths(a[-1])+1 < tenths(b[-1]), "ranking bounds")
    scores = sr[1, "Ours (UITI)"][-1:] + sr[2, "Ours (UITI)"][-2:]
    require(scores == last["study_scores"], "study score")
    baseline = a[-1:] + sr[2, "GtA"][-2:]
    alternative = a[-1:] + versions[12, "Ours (w/ cPAE)"][-2:]
    gains = [[percent(x, y) for x, y in zip(scores, z)] for z in [baseline, alternative]]
    require(gains[0] == list(map(tenths, last["reported_relative_gains"])) and
            gains[1] == [92,27,20], "variant sensitivity")

    def tr(items, flagged=False):
        return ('<tr class="hit">' if flagged else '<tr>') + ''.join(
            '<td>'+escape(str(item))+'</td>' for item in items) + '</tr>'

    # Floats below are for display only.
    ledger = ''.join(tr([str(r["table"])+" · "+str(r["ordinal"]), r["arch"]+" / "+r["label"],
                         len(xs), mean, f"{sum(xs)/(10*len(xs)):.4f}", "Gap" if bad else "Fits"], bad)
                     for r,xs,mean,bad in tests)
    groups = ''.join(tr([i,k,mean,f"{sum(xs)/(10*len(xs)):.4f}"]) for i,k,xs,mean in group_hits)
    cells = ''.join(tr(row) for row in zip(cols["11"],a,b))
    return (HERE / "template.html").read_text(encoding="utf-8").replace(
        "@CELLS@", cells).replace("@LEDGER@", ledger).replace("@GROUPS@", groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    require(not conflict([500,500],501) and conflict([500,500],502)
            and conflict([500,500],498), "boundary controls")
    page = render().encode()
    if args.write:
        PAGE.write_bytes(page)
    require(PAGE.read_bytes() == page, "page out of date")
    print("Vision replay OK. ICCV 7/54 disjoint. GTA5 groups 15/85 disjoint. "
          "TIP and Scientific Reports rows linked. GtA minus UA lower bound 13/190. "
          "SYNTHIA sensitivity 2.7% and 2.0%.")


if __name__ == "__main__":
    main()
