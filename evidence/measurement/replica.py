"""Independent rational replay of printed reflective measurement summaries.

Requires aligned nonnegative standardized loadings, an unweighted composite
and uncorrelated residuals. An overlap alone is not a common witness.
"""
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import re


def _cell(text):
    """Closed nearest-unit cell, retaining trailing printed zeroes."""
    if not isinstance(text, str) or not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)", text):
        raise ValueError("Expected an unsigned decimal string")
    center = F(text)
    if center > 1:
        raise ValueError("Outside the standardized model")
    step = F(1, 2 * 10**len(text.partition(".")[2]))
    return max(F(0), center - step), min(F(1), center + step)


def _metrics(values):
    # Increasing a loading increases signal and decreases residual variance.
    noise = sum(1 - x*x for x in values)
    signal = sum(values)**2
    return 1 - noise / len(values), 1 - noise / (noise + signal)


def _bounds(loads):
    if not isinstance(loads, (list, tuple)) or not loads:
        raise ValueError("A nonempty row of loadings is required")
    corners = zip(*map(_cell, loads))
    return tuple(zip(*map(_metrics, corners)))


def _compare(printed, allowed):
    if printed[1] < allowed[0]:
        return "low"
    if printed[0] > allowed[1]:
        return "high"
    return "overlap"


def replay(row):
    """Classify by exact fractions. Float conversions are for display only."""
    loads = row["loads"]
    a, r = _bounds(loads)
    ave, cr = _cell(row["ave"]), _cell(row["cr"])
    q = ave[1]
    ceiling = len(loads)*q / (1 + (len(loads)-1)*q)
    return dict(a=_compare(ave, a), r=_compare(cr, r), joint=cr[0] > ceiling,
                ave=list(map(float, a)), cr=list(map(float, r)))


def _print_hundredths(value):
    # Integer nearest rounding, choosing the upper value at a tie.
    units = (200*value.numerator + value.denominator) // (2*value.denominator)
    return f"{units//100}.{units%100:02d}"


def check():
    """Enumerate every compatible twentieth-grid vector for one-decimal cells."""
    if not __debug__:
        raise RuntimeError("Run without optimization to enable checks")
    assert _cell(".50") == (F(99, 200), F(101, 200))
    assert _cell("0.5") == (F(9, 20), F(11, 20))
    assert _compare(_cell("0.4"), _cell("0.5")) == "overlap"
    assert _compare(_cell("0.40"), _cell("0.5")) == "low"
    assert _compare(_cell("0.60"), _cell("0.5")) == "high"
    # Opposite signs can cancel completely. Reject, never silently take abs.
    u = F(4, 5)
    assert _metrics((u, -u)) == (F(16, 25), F(0))
    for bad in (["0.8", "-0.8"], ["0.8", "1.01"], [], [0.8]):
        try:
            replay(dict(loads=bad, ave=".64", cr=".00"))
        except ValueError:
            continue
        raise AssertionError("Invalid loading was accepted")
    joint = replay(dict(loads=["0.7"]*3, ave="0.50", cr="0.79"))
    assert joint["a"] == joint["r"] == "overlap" and joint["joint"]

    boxes = witnesses = 0
    for n in (2, 3):
        for digits in product(range(11), repeat=n):
            loads = [f"{d//10}.{d%10}" for d in digits]
            # Work in twentieths independently of _cell and _metrics.
            grids = [range(max(0, 2*d-1), min(20, 2*d+1)+1) for d in digits]
            points = set()
            for vector in product(*grids):
                q = sum(x*x for x in vector)
                s = sum(vector)**2
                ave, cr = F(q, 400*n), F(s, s + 400*n - q)
                points.add((ave, cr))
                witnesses += 1
            limits = tuple((min(axis), max(axis)) for axis in zip(*points))
            assert _bounds(loads) == limits, loads
            for a, r in points:
                result = replay(dict(loads=loads, ave=_print_hundredths(a), cr=_print_hundredths(r)))
                assert result["a"] == result["r"] == "overlap" and not result["joint"]
            boxes += 1
    assert (boxes, witnesses) == (1452, 30752)
    print(f"{boxes} rounding boxes, {witnesses} compatible grid assignments, zero false exclusions")


if __name__ == "__main__":
    check()
    examples = Path(__file__).resolve().parents[2] / "docs/measurement/examples.json"
    if examples.exists():
        for entry in json.loads(examples.read_text(encoding="utf-8")):
            print(entry["id"], replay(entry))
