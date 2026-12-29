"""Build the offline comparison desk from the public OpenAlex snapshot."""
import argparse
import gzip
import hashlib
import json
from fractions import Fraction as F
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def cells(group, axis):
    if axis == "year":
        return {str(2015 + i): (n, k) for i, (n, k) in enumerate(group["years"])}
    result = {r["id"]: (r["total"], r["count"]) for r in group["fields"]}
    if len(result) != len(group["fields"]):
        raise ValueError("Duplicate field")
    return result


def compare(local, world):
    """Pairs are (article count, flagged count). Use exact fractions until display."""
    if local.keys() - world.keys():
        raise ValueError("Unmatched stratum")
    n = sum(a for a, _ in local.values())
    k = sum(b for _, b in local.values())
    m = sum(a for a, _ in world.values()) - n
    h = sum(b for _, b in world.values()) - k
    if n <= 0 or m <= 0:
        raise ValueError("Empty comparison")
    rows = []
    for key, (total, flags) in world.items():
        a, b = local.get(key, (0, 0))
        c, d = total - a, flags - b
        if not (0 <= b <= a and 0 <= d <= c) or (a and not c):
            raise ValueError(f"Invalid complement or no support in {key}")
        if a:
            rows.append(dict(key=key, n=a, k=b, m=c, h=d,
                             gap=F(b) - F(a*d, c)))
    residual = sum(r["gap"] for r in rows)
    raw = k - F(n*h, m)
    # A local flip moves the residual by one. A complement flip moves it by a/c.
    choices = [(F(1), k if residual > 0 else n-k, "local")]
    for r in rows:
        choices.append((F(r["n"], r["m"]), r["m"]-r["h"] if residual > 0
                        else r["h"], r["key"]))
    remaining = abs(residual)
    witness = []
    for weight, capacity, key in sorted(choices, reverse=True):
        if not remaining:
            break
        take = min(capacity, -(-remaining // weight))
        if take:
            witness.append([key, take])
            remaining -= take * weight
            if remaining <= 0:
                assert remaining + weight > 0
                break
    assert remaining <= 0
    return dict(n=n, k=k, m=m, h=h, raw=raw, mix=raw-residual,
                residual=residual, witness=witness, rows=rows)


def build():
    blob = (DOCS / "observatory-data.gz").read_bytes()
    g = json.loads(gzip.decompress(blob))["global"]
    assert g["years"] == list(range(2015, 2021))
    world = g["world"]
    data = dict(sha256=hashlib.sha256(blob).hexdigest(),
                labels={r["id"]: r["name"] for r in world["fields"]}, groups={})
    for group in g["countries"]:
        record = dict(name=group["name"])
        for axis in ("field", "year"):
            result = compare(cells(group, axis), cells(world, axis))
            for key, key2, attr in (("n","m","total"), ("k","h","count")):
                assert result[key] == group[attr]
                assert result[key] + result[key2] == world[attr]
            record[axis] = result
        data["groups"][group["country"]] = record
    return json.dumps(data, default=str, separators=(",", ":"), sort_keys=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    target = DOCS / "sensitivity.json"
    output = build()
    if parser.parse_args().write:
        target.write_text(output)
    elif target.read_text() != output:
        raise SystemExit("Comparison data drift. Review source and regenerate.")
