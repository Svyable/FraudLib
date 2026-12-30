#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
export LEAN_PATH="$out"
python3 -B check.py --lean "$out/TableReplay.lean"
python3 -B gpt3/check.py
python3 -B vision/check.py
lean -DwarningAsError=true -o "$out/Trails.olean" Trails.lean
lean --root="$out" -DwarningAsError=true -o "$out/TableReplay.olean" "$out/TableReplay.lean"
cat > "$out/Audit.lean" <<'LEAN'
import TableReplay
LEAN
for name in rr_bounds exclude_subsets advance_bp hot_diabetes accord_sensitivity accord_mortality accord_symptom appendix_b10 advance_glucose visit_cap larger_population overlap_split three_evaluations envelope class_order; do
    echo "#print axioms FraudLib.Trails.$name" >> "$out/Audit.lean"
done
for i in {1..32}; do echo "#print axioms TableReplay.row$i" >> "$out/Audit.lean"; done
lean -DwarningAsError=true "$out/Audit.lean" | tee "$out/log"
python3 - "$out" <<'PY'
import sys, re, pathlib
p = pathlib.Path(sys.argv[1])
names = re.findall(r"^#print axioms (.+)$", (p/'Audit.lean').read_text(), re.M)
log = (p/'log').read_text()
assert len(set(names)) == 47
for name in names:
    m = re.search("'" + re.escape(name) + r"' depends on axioms: \[(.*?)\]", log, re.S)
    if m:
        assert set(re.split(r",\s*", m[1])) <= {'propext','Classical.choice','Quot.sound'}, name
    else:
        assert f"'{name}' does not depend on any axioms" in log, name
print(len(names), "named axiom checks passed")
PY
leanchecker --fresh --verbose TableReplay
