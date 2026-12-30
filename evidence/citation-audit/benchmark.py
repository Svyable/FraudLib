#!/usr/bin/env python3
"""Reconstruct one historical forest plot and audit sensitivity to row omissions."""

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import NormalDist
import unittest


CSV = Path(__file__).with_name("figure2.csv")
SHA256 = "cd756e1a7bf3d3ac8b4ee3f948c03268f7cb6680c55d791c9ad6fb9cc3a4f5e2"
COUNTS = ("hes_events", "hes_n", "control_events", "control_n")
EFFECT = ("rr", "lo", "hi")
Z = NormalDist().inv_cdf(0.975)


def log_effect(row):
    a, n, b, m = (row[field] for field in COUNTS)
    if not (0 < a <= n and 0 < b <= m and (a < n or b < m)):
        raise ValueError("Need positive events, valid denominators and nonzero variance")
    return math.log((a * m) / (b * n)), (n - a) / (a * n) + (m - b) / (b * m)


def interval(mean, se):
    return dict(rr=math.exp(mean), lo=math.exp(mean - Z * se), hi=math.exp(mean + Z * se))


def read_rows(data):
    rows = []
    seen = set()
    for record in csv.DictReader(io.StringIO(data.decode("utf-8"))):
        row = {field: int(record[field]) for field in ("ref", "year", *COUNTS)}
        row["group"] = record["group"]
        ref = row["ref"]
        if ref in seen or row["group"] not in ("retained", "excluded"):
            raise ValueError(f"Duplicate reference or unknown group at ref {ref}")
        seen.add(ref)
        effect, variance = log_effect(row)
        row.update(interval(effect, math.sqrt(variance)))
        for key in EFFECT:
            if f"{row[key]:.2f}" != record["printed_" + key]:
                raise ValueError(f"Reference {ref} fails printed {key} check")
        rows.append(row)
    return rows


def pool(rows):
    """Inverse-variance pooling on the log scale with tau squared fixed at zero."""
    effects = [log_effect(row) for row in rows]
    weight = math.fsum(1 / v for _, v in effects)
    mean = math.fsum(y / v for y, v in effects) / weight
    se = math.sqrt(1 / weight)
    totals = {key: sum(row[key] for row in rows) for key in COUNTS}
    return dict(
        k=len(rows), n=totals["hes_n"] + totals["control_n"], **totals,
        **interval(mean, se), p=math.erfc(abs(mean) / (se * math.sqrt(2))),
        includes_one=abs(mean) <= Z * se,
    )


def build():
    data = CSV.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != SHA256:
        raise ValueError("Figure 2 CSV changed. Verify source and transcription before updating.")
    rows = read_rows(data)
    groups = {"all": rows}
    for group in ("retained", "excluded"):
        groups[group] = [row for row in rows if row["group"] == group]
    scenarios = {name: pool(group) for name, group in groups.items()}
    omissions = {}
    for name, group in groups.items():
        base = scenarios[name]
        omissions[name] = []
        for i, row in enumerate(group):
            result = pool(group[:i] + group[i + 1:])
            omissions[name].append(dict(
                ref=row["ref"], **result,
                threshold_change=result["includes_one"] != base["includes_one"],
                direction_change=(result["rr"] - 1) * (base["rr"] - 1) < 0,
            ))
    return dict(
        source=dict(
            article="https://jamanetwork.com/journals/jama/fullarticle/1653505",
            correction="https://jamanetwork.com/journals/jama/fullarticle/1672217",
            figure="Figure 2, p. 685, jce130004f2.png (historical rendering)",
            sha256=digest,
        ),
        model="Inverse-variance log risk ratio, fixed tau² = 0, two-sided 95% Wald interval",
        rows=rows, scenarios=scenarios, leave_one_out=omissions,
    )


class BenchmarkTest(unittest.TestCase):
    def test_figure(self):
        # Per-row printed effects and endpoints are checked on every load.
        report = build()
        expected = {
            "all": (35, 1238, 5391, 1201, 5489, 1.06, 1.00, 1.13, 0.07),
            "retained": (28, 1154, 5096, 1101, 5194, 1.09, 1.02, 1.17, 0.02),
            "excluded": (7, 84, 295, 100, 295, 0.94, 0.82, 1.09, 0.45),
        }
        for name, target in expected.items():
            scenario = report["scenarios"][name]
            keys = ("k", *COUNTS, *EFFECT, "p")
            self.assertEqual(tuple(round(scenario[k], 2) for k in keys), target)
        self.assertEqual({row["ref"] for row in report["rows"] if row["group"] == "excluded"},
                         {7, 29, 30, 31, 32, 33, 34})

    def test_every_omission(self):
        report = build()
        for name, changed in (("all", {43, 31, 7}), ("retained", {53}), ("excluded", set())):
            base = report["scenarios"][name]
            rows = [r for r in report["rows"] if name == "all" or r["group"] == name]
            results = report["leave_one_out"][name]
            self.assertEqual([r["ref"] for r in results], [r["ref"] for r in rows])
            self.assertEqual({r["ref"] for r in results if r["threshold_change"]}, changed)
            for row, result in zip(rows, results):
                self.assertFalse(result["direction_change"])
                self.assertEqual(result["k"], base["k"] - 1)
                self.assertEqual(result["includes_one"], result["p"] >= 0.05)
                for key in COUNTS:
                    self.assertEqual(result[key], base[key] - row[key])

    def test_arm_reversal(self):
        rows = build()["rows"]
        swapped = [dict(hes_events=r["control_events"], hes_n=r["control_n"],
                        control_events=r["hes_events"], control_n=r["hes_n"]) for r in rows]
        original, reverse = pool(rows), pool(swapped)
        for key, opposite in zip(EFFECT, ("rr", "hi", "lo")):
            self.assertAlmostEqual(original[key] * reverse[opposite], 1)
        self.assertAlmostEqual(original["p"], reverse["p"])

    def test_corrupt_input(self):
        data = CSV.read_bytes()
        for bad in (data + data.splitlines(True)[1], data.replace(b",5,9,", b",0,9,", 1),
                    data.replace(b",5,9,", b",10,9,", 1), data.replace(b",0.79,", b",0.90,", 1)):
            self.assertNotEqual(data, bad)
            with self.assertRaises(ValueError):
                read_rows(bad)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="run offline regression tests")
    if parser.parse_args().check:
        unittest.main(argv=[__file__])
    else:
        print(json.dumps(build(), allow_nan=False, ensure_ascii=False, indent=2))
