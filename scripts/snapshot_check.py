# SPDX-License-Identifier: 0BSD
"""Verify docs/snapshot.json against bridge/Snapshot.lean.

Independent of scripts/snapshot_manifest.py: this checker extracts the
Lean list literals by locating each definition and evaluating the
bracketed literal as data (after mapping Lean's true/false to Python),
recomputes every aggregate with Fraction/Decimal arithmetic, re-derives
the values pinned in the Lean theorem statements, and recomputes the
manifest content hash.  Any mismatch exits nonzero.

Run from anywhere:  python3 -B scripts/snapshot_check.py
"""
import hashlib
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "bridge" / "Snapshot.lean"
MANIFEST = ROOT / "docs" / "snapshot.json"

PAIR_LISTS = ["medicine", "selectedUS", "selectedCA", "selectedAU", "selectedGB"]
MONEY = ["settlements", "returns", "funding"]
FAILURES = []


def check(label, actual, expected):
    if actual != expected:
        FAILURES.append(f"{label}: manifest {actual!r} != recomputed {expected!r}")


def literal_after(text, marker):
    """Evaluate the first [...] literal after marker as plain Python data."""
    i = text.index(marker)
    j = text.index("[", i)
    depth = 0
    for k in range(j, len(text)):
        if text[k] == "[":
            depth += 1
        elif text[k] == "]":
            depth -= 1
            if depth == 0:
                literal = text[j:k + 1]
                break
    literal = literal.replace("true", "True").replace("false", "False")
    return eval(literal, {"__builtins__": {}}, {"True": True, "False": False})


def digits(text):
    out, cur = [], ""
    for ch in text:
        if ch.isdigit():
            cur += ch
        elif cur:
            out.append(int(cur))
            cur = ""
    if cur:
        out.append(int(cur))
    return out


def statement(text, name):
    i = text.index(f"theorem {name} ")
    return text[i:text.index(":= by", i)]


def percent4(numerator, denominator):
    with localcontext() as ctx:
        ctx.prec = 60
        value = (Decimal(numerator) * 100) / Decimal(denominator)
        return str(value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_EVEN))


def main():
    text = SOURCE.read_text(encoding="utf-8")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    check("source.file", manifest["source"]["file"], "bridge/Snapshot.lean")
    check("source.sha256", manifest["source"]["sha256"],
          hashlib.sha256(SOURCE.read_bytes()).hexdigest())

    body = {k: v for k, v in manifest.items() if k != "content_hash"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=True)
    check("content_hash", manifest["content_hash"],
          hashlib.sha256(canonical.encode("utf-8")).hexdigest())

    by_name = {e["name"]: e for e in manifest["aggregates"]["pair_lists"]}
    check("pair_lists.names", sorted(by_name), sorted(PAIR_LISTS))
    for name in PAIR_LISTS:
        pairs = [tuple(p) for p in literal_after(text, f"def {name} ")]
        entry = by_name[name]
        num = sum(a for a, _ in pairs)
        den = sum(b for _, b in pairs)
        check(f"{name}.strata", entry["strata"], len(pairs))
        check(f"{name}.numerator_sum", entry["numerator_sum"], num)
        check(f"{name}.denominator_sum", entry["denominator_sum"], den)
        rate = Fraction(num, den)
        check(f"{name}.rate_fraction", entry["rate_fraction"],
              f"{rate.numerator}/{rate.denominator}")
        check(f"{name}.rate_percent", entry["rate_percent"], percent4(num, den))
        check(f"{name}.all_pairs_valid", entry["all_pairs_valid"],
              all(0 < b and a <= b for a, b in pairs))
        best = max(pairs, key=lambda p: Fraction(p[0], p[1]))
        check(f"{name}.ratio_max.pair", entry["ratio_max"]["pair"], list(best))
        check(f"{name}.ratio_max.theorem", entry["ratio_max"]["theorem"],
              f"{name}Max")
        pinned_pair = digits(statement(text, f"{name}Max"))[:2]
        check(f"{name}.ratio_max.theorem_pin", pinned_pair, list(best))

    med = by_name["medicine"]
    pairs = [tuple(p) for p in literal_after(text, "def medicine ")]
    check("medicine.sum_theorem_pin", digits(statement(text, "worldSum"))[:2],
          [med["numerator_sum"], med["denominator_sum"]])
    top = max(a for a, _ in pairs)
    check("medicine.volume_max.pair", med["volume_max"]["pair"],
          list(next(p for p in pairs if p[0] == top)))
    vstmt = statement(text, "volumeMax")
    vpair = [int(x) for x in
             re.search(r"\((\d+),\s*(\d+)\)", vstmt).groups()]
    vtop = int(re.search(r"≤\s*(\d+)", vstmt).group(1))
    check("medicine.volume_max.theorem_pin", vpair + [vtop],
          med["volume_max"]["pair"] + [top])

    marks = [tuple(m) for m in literal_after(text, "def marks ")]
    part = manifest["aggregates"]["marks_partition"]
    cells = {
        "both": sum(1 for a, b in marks if a and b),
        "first_only": sum(1 for a, b in marks if a and not b),
        "second_only": sum(1 for a, b in marks if not a and b),
        "neither": sum(1 for a, b in marks if not a and not b),
    }
    check("marks.total", part["total"], len(marks))
    pinned = [int(x) for x in
              re.findall(r"=\s*(\d+)", statement(text, "noticePartition"))]
    check("marks.theorem_pin", pinned,
          [len(marks), cells["both"], cells["first_only"],
           cells["second_only"], cells["neither"]])
    for cell in part["cells"]:
        check(f"marks.{cell['key']}.count", cell["count"], cells[cell["key"]])
        check(f"marks.{cell['key']}.percent", cell["percent"],
              percent4(cells[cell["key"]], len(marks)))

    money = {e["name"]: e for e in manifest["aggregates"]["money_sums"]}
    check("money.names", sorted(money), sorted(MONEY))
    for name in MONEY:
        stmt = statement(text, name)
        nums = digits(stmt)
        components, total = nums[:-1], nums[-1]
        check(f"{name}.components", money[name]["components"], components)
        check(f"{name}.sum", money[name]["sum"], total)
        check(f"{name}.sum_recomputed", sum(components), total)

    if FAILURES:
        print("snapshot check FAILED:")
        for failure in FAILURES:
            print(f"  - {failure}")
        return 1
    print("snapshot check passed: every manifest value recomputed from "
          "bridge/Snapshot.lean, theorem pins match, content hash verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
