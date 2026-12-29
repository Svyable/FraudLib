#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
lean -DwarningAsError=true -o "$out/Snapshot.olean" Snapshot.lean | tee "$out/axioms"
python3 - "$out/axioms" <<'PY'
import re, sys
from pathlib import Path
src=Path("Snapshot.lean").read_text()
text=Path(sys.argv[1]).read_text()
names=re.findall(r"^#print axioms (\S+)$",src,re.M)
assert len(set(names))==len(names)==16
for n in names:
    name="'FraudLib.Snapshot."+n+"'"
    assert name+" does not depend on any axioms" in text or name+" depends on axioms: [propext, Classical.choice, Quot.sound]" in text, name
print("Snapshot axiom checks passed")
PY
LEAN_PATH="$out" leanchecker --verbose Snapshot
