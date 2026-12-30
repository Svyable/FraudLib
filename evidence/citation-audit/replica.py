#!/usr/bin/env python3
"""Independent decimal replay of PMC11025279.1, Figures 4 and 9.

Data are hand transcriptions in display order. IDs use the Figure 4 row
number, so Figure 9 is intentionally out of sequence. M1 and M2 refer to
the first and second Mohamed2014 rows (2 and 3). Row 5 is SHI2020.
The alternatives test sensitivity. They do not resolve cohort overlap.
RevMan 5 statistical algorithms, pp. 5, 7–8 (RR, MH Q, moment estimator)
https://imaging.mrc-cbu.cam.ac.uk/statswiki/FAQ/meta?action=AttachFile&do=get&target=cochraneor.pdf
"""

from decimal import Decimal as D, localcontext
import json


# row -> experimental events and total, comparator events and total
# SHA256 bb3aa466fae2b9d43b2b9016ccf1b657c34a538dc26fee57f8543b5168cdb79e
F4 = {
    1: (8, 40, 11, 40),
    2: (2, 25, 10, 25),
    3: (6, 25, 5, 25),
    4: (10, 60, 21, 60),
    5: (7, 53, 19, 53),
    6: (9, 80, 10, 40),
    7: (22, 55, 38, 109),
}
# SHA256 c3f1ebb65d7109e5a8b84d2a2037861245adeb038ce52840d12e952b43198798
F9_GENERAL = {
    1: (8, 40, 11, 40),
    2: (2, 25, 10, 25),
    3: (6, 25, 5, 25),
    5: (7, 53, 19, 53),
    6: (9, 80, 10, 40),
}
F9_REGIONAL = {4: (10, 60, 21, 60), 7: (22, 55, 38, 109)}
F9 = {**F9_GENERAL, **F9_REGIONAL}
OMIT = {
    "all": (),
    "no_shi": (5,),
    "m1": (3,),
    "m1_no_shi": (3, 5),
    "m2": (2,),
    "m2_no_shi": (2, 5),
}
Z975 = D("1.95996398454005423552459443052055152795555007786954839847695")
PI = D("3.14159265358979323846264338327950288419716939937510582097494")


def two_sided_p(z):
    """Integrate the normal density by its series on the short interval [0, |z|]."""
    term = area = abs(z)
    for j in range(1, 200):
        term *= -z * z / (2 * j)
        increment = term / (2 * j + 1)
        area += increment
        if abs(increment) < D("1e-53"):
            return 1 - (2 / PI).sqrt() * area
    raise ArithmeticError("Normal integral failed to converge")


def estimate(table, omitted, random):
    sample = [counts for row, counts in table.items() if row not in omitted]
    r = s = p = D(0)
    studies = []
    for counts in sample:
        a, n, c, m = map(D, counts)
        if not (0 < a < n and 0 < c < m):
            raise ValueError("Only interior counts supported in this replay")
        size = n + m
        r += a * m / size
        s += c * n / size
        p += (n * m * (a + c) - a * c * size) / size**2
        studies.append(((a * m / (c * n)).ln(), 1 / a + 1 / c - 1 / n - 1 / m))
    centre = (r / s).ln()
    variance = p / (r * s)
    q = sum((y - centre)**2 / v for y, v in studies)
    df = len(sample) - 1
    tau2 = D(0)
    if random:
        # RevMan's MH option centres Q at the fixed MH estimate and uses
        # inverse within-study variance weights for Q and the DL denominator.
        w = sum(1 / v for _, v in studies)
        denom = w - sum(1 / v**2 for _, v in studies) / w
        tau2 = max(D(0), (q - df) / denom)
        variance = 1 / sum(1 / (v + tau2) for _, v in studies)
        centre = variance * sum(y / (v + tau2) for y, v in studies)
    se = variance.sqrt()
    z = abs(centre) / se
    totals = tuple(map(sum, zip(*sample)))
    values = dict(rr=centre.exp(), lo=(centre - Z975 * se).exp(),
                  hi=(centre + Z975 * se).exp(), z=z, p=two_sided_p(z),
                  q=q, tau2=tau2, se=se, i2=max(D(0), 1 - df / q) * 100 if q else D(0))
    return dict(k=len(sample), n=totals[1] + totals[3], totals=totals,
                includes_one=z <= Z975, **{k: float(x) for k, x in values.items()})


def build():
    """Return per-figure scenarios, converting to floats only at the output boundary."""
    if F9 != F4:
        raise ValueError("Arm counts differ between plots")
    with localcontext() as ctx:
        ctx.prec = 60
        return {
            "f4": {name: estimate(F4, rows, True) for name, rows in OMIT.items()},
            "f9": {name: estimate(F9, rows, False) for name, rows in OMIT.items()},
            "general": {name: estimate(F9_GENERAL, rows, False) for name, rows in OMIT.items()},
            "regional": {"all": estimate(F9_REGIONAL, (), False)},
        }


def check(report):
    # Check directly against the displayed forest plots, including both
    # subgroups. Printed effects, CIs, Q and absolute Z have two decimals.
    for name, counts, printed in (
        ("f4", (64, 338, 114, 352), (0.60, 0.38, 0.96, 14.98, 2.14)),
        ("f9", (64, 338, 114, 352), (0.65, 0.50, 0.84, 14.98, 3.24)),
        ("general", (32, 223, 55, 183), (0.50, 0.34, 0.74, 5.80, 3.47)),
        ("regional", (32, 115, 59, 169), (0.84, 0.60, 1.19, 4.99, 0.96)),
    ):
        result = report[name]["all"]
        actual = tuple(round(result[key], 2) for key in ("rr", "lo", "hi", "q", "z"))
        if actual != printed or result["totals"] != counts:
            raise ValueError(f"Plot check failed for {name}: {result}")
    if round(report["f4"]["all"]["tau2"], 2) != 0.21:
        raise ValueError("Between-study variance differs from Figure 4")
    for label in OMIT:
        if report["f4"][label]["totals"] != report["f9"][label]["totals"]:
            raise ValueError(f"Population mismatch for {label}")


if __name__ == "__main__":
    results = build()
    check(results)
    print(json.dumps(results, indent=2, allow_nan=False))
