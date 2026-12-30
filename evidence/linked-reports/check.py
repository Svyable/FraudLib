"""Offline replay. No generator imports or network requests."""
from ast import literal_eval
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
import json
from math import exp, sqrt
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[1] / "docs"
REPORTS = DOCS / "reports"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_plan():
    queue = read(DOCS / "evidence-map.json")["queue"]
    metadata = read(REPORTS / "metadata.json")
    plan = read(REPORTS / "plan.json")
    required = defaultdict(set)
    links = Counter()
    for nct, edges in queue.items():
        assert re.fullmatch(r"NCT[0-9]{8}", nct)
        assert len(edges) == len({p for p, _, _ in edges})
        start = min(y for _, y, _ in edges)
        for pmid, year, flags in edges:
            assert re.fullmatch(r"[RD]F?S?Q?N?", flags)
            links[pmid] += 1
            if year == start:
                required[nct + "/early"].add(pmid)
            else:
                for topic in set(flags) & set("FSQ"):
                    required[nct + "/" + topic].add(pmid)
    assert len(queue) == 159 and sum(links.values()) == 874
    assert Counter(links.values()) == {1: 805, 2: 24, 3: 7}
    assert len(metadata) == 836 and set(metadata) == set(links)
    notices = Counter()
    reverse = read(REPORTS / "links.json")
    pairs = {}
    missing = Counter()
    for pmid, (title, author, journal, amendments) in metadata.items():
        assert re.fullmatch(r"[0-9]+", pmid)
        assert all(isinstance(x, str) and x.strip() for x in (title, author, journal))
        for relation, target in amendments:
            assert re.fullmatch(r"[0-9]*", target) and target != pmid
            notices[relation, bool(target)] += 1
            required["notice/" + pmid].add(pmid)
            if target:
                assert target not in pairs
                pairs[target] = [[{"UpdateIn":"UpdateOf","ErratumIn":"ErratumFor"}[relation], pmid]]
            else:
                missing[pmid] += 1
    assert reverse["backlinks"] == pairs
    assert missing == {p:len(cites) for p,cites in reverse["unresolved"].items()}
    assert all(c.strip() for cites in reverse["unresolved"].values() for c in cites)
    assert notices == {("ErratumIn", True): 47, ("ErratumIn", False): 8, ("UpdateIn", True): 4}
    assert Counter("notice" if s.startswith("notice/") else s.split("/")[1]
                   for s in required) == {"early": 159, "F": 51, "S": 93, "Q": 64, "notice": 57}

    codes, order, k = plan["codes"], plan["order"], plan["minimum"]
    assert len(order) == len(required) == 424 and set(order) == set(required)
    assert set(codes) == set(metadata) and len(set(codes.values())) == len(codes)
    assert all(type(code) is int and code >= 0 for code in codes.values())
    selected = {p for p, code in codes.items() if code < k}
    assert len(selected) == k == 364
    # Lower bound directly on PMID sets, independent of the Lean residue encoding.
    seen = set()
    for name in order[:k]:
        assert required[name].isdisjoint(seen), name
        seen.update(required[name])
    # Decode each Lean row back to original IDs, including all alternatives.
    lean = (HERE / "Snapshot.lean").read_text(encoding="utf-8")
    matrix = literal_eval(lean.split("def snapshot : List (List Nat) := ", 1)[1]
                          .split("theorem checked", 1)[0].strip())
    decode = {code: p for p, code in codes.items()}
    assert len(matrix) == len(order)
    for name, row in zip(order, matrix):
        assert len(row) == len(required[name])
        assert {decode[code] for code in row} == required[name], name
        assert selected & required[name], name
    print(f"{len(selected)} PMIDs cover all {len(required)} requirements, "
          f"including {k} pairwise disjoint sets. All Lean rows decoded.")


def peto(a, b, n, m):
    """Single stratum. Keep exact rational O−E and hypergeometric variance."""
    assert 0 <= a <= n and 0 <= b <= m and n > 0 and m > 0
    total = n + m
    cases = a + b
    variance = Fraction(n * m * cases * (total - cases), total**2 * (total - 1))
    if variance == 0:
        raise ValueError("Peto interval undefined with no variation")
    beta = (a - Fraction(n * cases, total)) / variance
    half_width = 1.96 / sqrt(variance)
    return tuple(exp(float(beta) + s * half_width) for s in (0, -1, 1))


def excludes_one(a, b, n, m):
    """Compare the squared score to (49/25)² without floating-point rounding."""
    t, total = a + b, n + m
    if t == 0 or t == total:
        return None
    return 625 * (a * m - b * n)**2 * (total - 1) > 2401 * n * m * t * (total - t)


def min_changes(a, b, n, m):
    """Search growing squares. When a witness costs at most the radius,
    any better point lies inside the same square. Ignore undefined intervals.
    """
    assert 0 <= a <= n and 0 <= b <= m and n > 0 and m > 0
    original = excludes_one(a, b, n, m)
    if original is None:
        return None
    radius = 1
    while True:
        best = min((abs(i - a) + abs(j - b)
                    for i in range(max(0, a-radius), min(n, a+radius) + 1)
                    for j in range(max(0, b-radius), min(m, b+radius) + 1)
                    if excludes_one(i, j, n, m) is (not original)), default=None)
        if best is not None and best <= radius:
            return best
        if radius >= max(n, m):
            return None
        radius *= 2


def check_small():
    for n, m in product(range(1, 9), repeat=2):
        classes = {}
        for a, b in product(range(n + 1), range(m + 1)):
            if a + b in (0, n + m):
                assert min_changes(a, b, n, m) is None
                continue
            _, low, high = peto(a, b, n, m)
            classes[a, b] = low > 1 or high < 1
            assert classes[a, b] == excludes_one(a, b, n, m)
        for (a, b), state in classes.items():
            exhaustive = min((abs(i-a) + abs(j-b) for (i, j), flipped in classes.items()
                              if state != flipped), default=None)
            assert min_changes(a, b, n, m) == exhaustive
    print("Peto classification and minimum changes agree with full enumeration for arms 1–8.")


def check_costs():
    cost = read(REPORTS / "economics.json")
    assert cost["pmid"] == "22442395" and cost["indexed"] == 10037
    assert cost["pmid"] in read(REPORTS / "links.json")["unresolved"]
    assert [(c,r) for _,c,r in cost["rows"]] == [(1748,12878),(3202,23597),(2688,19812)]
    q = Fraction(str(cost["example"]))
    displayed = Fraction(str(cost["qaly"]))
    assert q == Fraction(1357,10000) and displayed == Fraction(14,100)
    half = Fraction(1,2)
    lows, highs = [displayed-half/100], [displayed+half/100]
    for _, c, r in cost["rows"]:
        lows.append((c-half)/(r+half))
        highs.append((c+half)/(r-half))
        assert abs(q*r-c) < half
    assert max(lows) == Fraction(3495,25757) < q < min(highs) == Fraction(5377,39623)
    assert displayed > min(highs)
    print("All three cost per QALY cells reconcile with a common gain within rounding.")


def check_cases():
    cases = read(REPORTS / "cases.json")
    whs = cases["whs"]
    n, m = whs["arms"]
    assert (n, m) == (19934, 19942)
    periods = whs["periods"]
    assert [r[0] for r in periods] == ["0–10.3", "0–17.5", "0–26", "10.3–17.5", "17.5–26"]
    for arm in (1, 2):
        assert periods[0][arm] + periods[3][arm] == periods[1][arm]
        assert periods[1][arm] + periods[4][arm] == periods[2][arm]
    for label, a, b, odds, low, high, changes in periods:
        reconstructed = [round(x, 2) for x in peto(a, b, n, m)]
        assert reconstructed == [odds, low, high], label
        assert min_changes(a, b, n, m) == changes, label

    differences = []
    for _, first, second, gap, low, high, _, _ in cases["jama"]:
        delta = Fraction(str(first)) - Fraction(str(second))
        assert delta == Fraction(str(gap)) and 0 < low < gap < high
        differences.append(delta)
    assert differences == [Fraction(119, 10), Fraction(96, 10)]
    assert differences[0] - differences[1] == Fraction(23, 10)
    assert ["ErratumIn", "30087988"] in read(REPORTS / "metadata.json")["27458945"][3]
    queue = read(DOCS / "evidence-map.json")["queue"]
    combined = {r[0] for r in queue["NCT00066690"]} & {r[0] for r in queue["NCT00066703"]}
    assert [r[0] for r in cases["pooled"]] == [5, 8, 12, 15]
    assert all(r[-1] in combined for r in cases["pooled"][:3])
    latest = cases["pooled"][-1]
    assert latest[-1] == "42229584" and latest[-1] not in read(REPORTS / "metadata.json")
    assert round(latest[1]-latest[2], 1) == 3.6 and round(latest[3]-latest[4], 1) == 0.8
    assert 3047-1017+2660 == 2346+2344 == 4690
    print("Five Peto ORs, 95% intervals and change counts replayed. JAMA gap decreases by 2.3.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    check_plan()
    check_small()
    check_cases()
    check_costs()
