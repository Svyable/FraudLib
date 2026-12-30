"""Reproduce the estimate trail offline. Use --lean to generate closed checks."""
import argparse
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
from hashlib import sha256
from math import comb, exp, log, sqrt
from pathlib import Path
import json
from extract import SITE, ENDPOINTS, PINS

PIN = "70f21b0bbc663e69f2d9103c29e647e37309e2c2363b070bc794ed3c6ace1001"

def check(test, note):
    if not test:
        raise ValueError(note)

def fits(x, n, k, scale):
    return n > 0 and scale > 0 and abs(2*scale*x - 2*k*n) <= n

def match(rows, claim):
    """Do not break ties or silently change the endpoint."""
    same = [r for r in rows if r["endpoint"] == claim["endpoint"]]
    return [r["trial"] for r in same if r["estimate"] == claim["estimate"]]

def reconstruct(a, n, b, m):
    check(0 < a <= n and 0 < b <= m, "need positive risk in both arms")
    rr = Q(a, n) / Q(b, m)
    se2 = Q(n-a, n*a) + Q(m-b, m*b)
    with localcontext() as ctx:
        ctx.prec = 50
        center = D(rr.numerator)/rr.denominator
        step = D("1.959963984540054") * (D(se2.numerator)/se2.denominator).sqrt()
        exact = [f"{center * (sign * step).exp():.2f}" for sign in [0,-1,1]]
    # Independent ordinary double-precision implementation in log space.
    z = 1.959963984540054 * sqrt(1/a + 1/b - 1/n - 1/m)
    again = [f"{exp(log(a/n)-log(b/m)+s*z):.2f}" for s in [0,-1,1]]
    check(exact == again, "interval sensitivity to precision")
    return rr, exact

def fisher(a, n, b, m):
    # Conditional two-sided probability ordering. Use integer masses, even for ties.
    total = a+b
    weights = [comb(n,x)*comb(m,total-x) for x in range(max(0,total-m), min(total,n)+1)]
    obs = comb(n,a)*comb(m,b)
    check(sum(weights) == comb(n+m,total), "Fisher normalization")
    return Q(sum(w for w in weights if w <= obs), sum(weights))

def controls():
    check(fits(1,16,62,1000) and fits(1,16,63,1000), "both ties")
    check(not fits(0,0,0,100) and not fits(0,1,0,0), "invalid data")
    # Two alternative one-field changes to reach 44.3. No claim about raw data.
    check([x for x in range(502) if fits(x,501,443,1000)] == [222], "numerator")
    check([n for n in range(217,970) if fits(217,n,443,1000)] == [490], "denominator")
    for a,n,p in [(217,501,"0.36"),(222,501,"0.22"),(217,490,"0.21")]:
        check(f"{float(fisher(a,n,188,467)):.2f}" == p, "Fisher sensitivity")
    check(fisher(44,501,41,468) == 1, "hives control")
    for a,n,k in [(217,501,433),(188,467,403),(44,501,88),(41,468,88),
                  (422,5571,76),(443,5569,80),(4209,4651,905),(80,5026,16)]:
        check(fits(a,n,k,1000), "positive control")
    ds = [n for n in range(80,5570) if fits(80,n,16,1000)]
    check(ds == list(range(4849,5162)), "visit ceiling")
    check(not any(fits(a,n,2,100) for a,n in [(521,2363),(551,2371)]), "Appendix B10")
    check(all(not fits(150*m,n*144,111,100)
              for n in (2362,2363) for m in (2371,2372)), "denominator sensitivity")

def audit(lean=None):
    raw = (SITE / "appendix.json").read_bytes()
    check(sha256(raw).hexdigest() == PIN, "recheck changed inputs against PDFs")
    data = json.loads(raw)
    check(data["pins"] == PINS, "PDF versions")
    rows, prose = data["table"], data["prose"]
    check([(r["trial"],r["endpoint"]) for r in rows] ==
          [(t,e) for t,es in ENDPOINTS.items() for e in es], "coverage")
    check([match(rows,c) for c in prose] == [["ACCORD"],["ACCORD"],["ADVANCE"],["HOT"]], "trail")
    check([r["trial"] for r in rows if r["estimate"] == prose[3]["estimate"]] == ["HOT"], "uniqueness")
    check(len(match(rows+rows,prose[3])) == 2 and not match(rows,dict(prose[3],endpoint="all")),
          "preserve ambiguity and endpoints")
    check(match(rows,dict(prose[3],estimate=["0.33","0.15","0.75"])) == [], "CI mutation")
    tests = ["import Trails", "open FraudLib.Trails", "namespace TableReplay"]
    unmatched, bands, pct, size = [], [], [], []
    for i,row in enumerate(rows,1):
        (a,n,p),(b,m,q) = row["arms"]
        k = int(D(row["estimate"][0])*100)
        rr, triplet = reconstruct(a,n,b,m)
        hit = fits(a*m,n*b,k,100)
        check(hit == (abs(rr - Q(k,100)) <= Q(1,200)), "integer vs rational")
        check(hit == (triplet[0] == row["estimate"][0]), "rounded point")
        if not hit:
            unmatched.append(i)
        if triplet != row["estimate"]:
            bands.append(i)
        if n+m > row["sample"]:
            size.append(i)
        terms = [("" if hit else "¬ ") + f"RR {a} {n} {b} {m} {k}"]
        for arm,(x,d,t) in enumerate(row["arms"]):
            ok = fits(x,d,t,100)
            if not ok:
                pct.append((i,arm))
            terms.append(("" if ok else "¬ ") + f"Fits {x} {d} {t} 100")
        tests.append(f"theorem row{i} : " + " ∧ ".join(terms) + " := by decide")
    check(unmatched == [9,29,30,31,32], "point sensitivity")
    check(bands == [7,9,18,21,29,30,31,32], "interval sensitivity")
    check(pct == [(1,0),(1,1),(16,1)] and size == list(range(9,14)), "population and rounding")
    check(rows[16]["estimate"] == ["0.82","0.69","0.98"] and rows[21]["estimate"] ==
          ["0.33","0.15","0.74"], "source agreement")
    controls()
    if lean:
        lean.write_text("\n".join(tests + ["end TableReplay",""]))
    print("32 comparisons / 27 crude point matches / 24 full Katz matches / 61 of 64 percentages")
    print("Four prose triples. Three within trial. One unique cross-trial match (ADVANCE → HOT).")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lean",type=Path)
    audit(ap.parse_args().lean)
