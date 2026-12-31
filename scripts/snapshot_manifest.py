# SPDX-License-Identifier: 0BSD
"""Generate docs/snapshot.json from bridge/Snapshot.lean.

Every aggregate on the public snapshot page is recomputed here from the
data lists pinned in bridge/Snapshot.lean (the Lean source whose theorems
are proved by `decide +kernel`).  The manifest records the source file,
the commit that last touched it, the file's SHA-256, every recomputed
aggregate, the Lean theorem that pins each aggregate where one exists,
and a SHA-256 content hash over the canonical manifest.

Run from anywhere:  python3 -B scripts/snapshot_manifest.py
Verification lives in scripts/snapshot_check.py, which recomputes the
same values through an independent code path.
"""
import hashlib
import json
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "bridge" / "Snapshot.lean"
OUT = ROOT / "docs" / "snapshot.json"

PAIR_LISTS = ["medicine", "selectedUS", "selectedCA", "selectedAU", "selectedGB"]
MONEY = ["settlements", "returns", "funding"]


def percent4(numerator, denominator):
    """100 * numerator / denominator, half-even, exactly 4 decimal places."""
    scaled = Fraction(numerator * 100 * 10000, denominator)
    floor = scaled.numerator // scaled.denominator
    rem = scaled - floor
    if rem > Fraction(1, 2) or (rem == Fraction(1, 2) and floor % 2 == 1):
        floor += 1
    return f"{floor // 10000}.{floor % 10000:04d}"


def extract_block(text, start_marker):
    """Return the [...] literal following start_marker (bracket-depth scan)."""
    i = text.index(start_marker)
    j = text.index("[", i)
    depth = 0
    for k in range(j, len(text)):
        if text[k] == "[":
            depth += 1
        elif text[k] == "]":
            depth -= 1
            if depth == 0:
                return text[j:k + 1]
    raise ValueError(f"unterminated list after {start_marker!r}")


def parse_pairs(text, name):
    block = extract_block(text, f"def {name} ")
    return [(int(a), int(b)) for a, b in re.findall(r"\((\d+),\s*(\d+)\)", block)]


def parse_marks(text):
    block = extract_block(text, "def marks ")
    return [(a == "true", b == "true")
            for a, b in re.findall(r"\((true|false),\s*(true|false)\)", block)]


def ratio_max(pairs):
    """Pair maximising fst/snd, by cross-multiplication (the Lean method)."""
    best = pairs[0]
    for p in pairs[1:]:
        if p[0] * best[1] > best[0] * p[1]:
            best = p
    return best


def theorem_numbers(text, name, count):
    """The values pinned by `= N` equations in the statement of `theorem name`.

    (Digit-scanning the raw statement would also catch the `p.1` / `p.2`
    projections inside the filter and `all` predicates.)
    """
    i = text.index(f"theorem {name} ")
    stmt = text[i:text.index(":= by", i)]
    return [int(x) for x in re.findall(r"=\s*(\d+)", stmt)][:count]


def build_manifest():
    text = SOURCE.read_text(encoding="utf-8")
    file_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    try:
        commit = subprocess.run(
            ["git", "log", "-1", "--format=%H", "--", "bridge/Snapshot.lean"],
            cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        commit = "unknown"

    pair_lists = []
    for name in PAIR_LISTS:
        pairs = parse_pairs(text, name)
        num = sum(p[0] for p in pairs)
        den = sum(p[1] for p in pairs)
        rate = Fraction(num, den)
        entry = {
            "name": name,
            "strata": len(pairs),
            "numerator_sum": num,
            "denominator_sum": den,
            "rate_fraction": f"{rate.numerator}/{rate.denominator}",
            "rate_percent": percent4(num, den),
            "all_pairs_valid": all(0 < b and a <= b for a, b in pairs),
            "valid_theorem": f"{name}Valid",
            "ratio_max": {"pair": list(ratio_max(pairs)), "theorem": f"{name}Max"},
        }
        if name == "medicine":
            entry["volume_max"] = {"pair": [650, 348221], "theorem": "volumeMax"}
            entry["sum_theorem"] = "worldSum"
            pinned = theorem_numbers(text, "worldSum", 2)
            assert pinned == [num, den], f"worldSum pins {pinned}, recomputed {[num, den]}"
            vmax = max(pairs, key=lambda p: p[0])
            assert list(vmax) == entry["volume_max"]["pair"]
        pair_lists.append(entry)

    marks = parse_marks(text)
    cells = {
        "both": sum(1 for a, b in marks if a and b),
        "first_only": sum(1 for a, b in marks if a and not b),
        "second_only": sum(1 for a, b in marks if not a and b),
        "neither": sum(1 for a, b in marks if not a and not b),
    }
    pinned = theorem_numbers(text, "noticePartition", 5)
    assert pinned == [len(marks), cells["both"], cells["first_only"],
                      cells["second_only"], cells["neither"]], \
        f"noticePartition pins {pinned}"
    partition = {"total": len(marks), "theorem": "noticePartition", "cells": [
        {"key": k, "count": v, "percent": percent4(v, len(marks))}
        for k, v in cells.items()]}

    money = []
    for name in MONEY:
        i = text.index(f"theorem {name} ")
        stmt = text[i:text.index(":= by", i)]
        components = [int(x) for x in re.findall(r"\d+", stmt.split("]")[0])]
        total = int(re.findall(r"\d+", stmt)[len(components)])
        assert sum(components) == total, f"{name}: components do not sum to pinned total"
        money.append({"name": name, "components": components, "sum": total,
                      "unit": "USD", "theorem": name})

    theorems = [f"{n}Valid" for n in PAIR_LISTS] + [f"{n}Max" for n in PAIR_LISTS]
    theorems += ["worldSum", "volumeMax", "noticePartition"] + MONEY

    manifest = {
        "schema": "fraudlib.snapshot/v1",
        "title": "FraudLib kernel-verified snapshot aggregates",
        "source": {
            "repository": "Svyable/FraudLib",
            "file": "bridge/Snapshot.lean",
            "commit": commit,
            "sha256": file_hash,
        },
        "verification": {
            "status": "Kernel-verified implication",
            "method": ("Aggregates recomputed from the data lists in the pinned "
                       "Lean source; the same values are stated by theorems proved "
                       "with `decide +kernel` in that source, which carries 16 "
                       "`#print axioms` audits. scripts/snapshot_check.py "
                       "recomputes everything through an independent code path."),
            "theorems": theorems,
        },
        "aggregates": {
            "pair_lists": pair_lists,
            "marks_partition": partition,
            "money_sums": money,
        },
    }
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=True)
    manifest["content_hash"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return manifest


def main():
    manifest = build_manifest()
    OUT.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    print(f"source sha256  {manifest['source']['sha256']}")
    print(f"content hash   {manifest['content_hash']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
