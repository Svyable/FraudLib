#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
export LEAN_PATH="$out"
lean --version
lean -j1 -DautoImplicit=false -DwarningAsError=true -o "$out/Longitudinal.olean" Longitudinal.lean
cat > "$out/Audit.lean" <<'LEAN'
import Longitudinal
#print axioms FraudLib.Longitudinal.tally
#print axioms FraudLib.Longitudinal.Valid
#print axioms FraudLib.Longitudinal.tally_valid
#print axioms FraudLib.Longitudinal.balance
#print axioms FraudLib.Longitudinal.sharp
#print axioms FraudLib.Longitudinal.gain_unique
#print axioms FraudLib.Longitudinal.turnover
#print axioms FraudLib.Longitudinal.compose
#print axioms FraudLib.Longitudinal.accepts
#print axioms FraudLib.Longitudinal.accepts_iff
#print axioms FraudLib.Longitudinal.different_slot
#print axioms FraudLib.Longitudinal.december
LEAN
lean -DwarningAsError=true "$out/Audit.lean" | tee "$out/log"
python3 - "$out" <<'PY'
import sys,re,pathlib
folder=pathlib.Path(sys.argv[1])
names=re.findall(r'^#print axioms (\S+)', (folder/'Audit.lean').read_text(), re.M)
log=(folder/'log').read_text()
assert len(names)==len(set(names))==12
for name in names:
    m=re.search(re.escape("'"+name+"' depends on axioms: [")+r'([^\]]*)\]',log)
    if m:
        assert set(a.strip() for a in m[1].split(',')) <= {'propext','Classical.choice','Quot.sound'},name
    else:
        assert f"'{name}' does not depend on any axioms" in log, name
print('12 named axiom checks passed.')
PY
leanchecker --fresh --verbose Longitudinal
