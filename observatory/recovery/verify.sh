#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
export LEAN_PATH="$out"
lean --version
lean -j1 -DautoImplicit=false -DwarningAsError=true -o "$out/Recovery.olean" Recovery.lean
cat > "$out/Audit.lean" <<'LEAN'
import Recovery
#print axioms FraudLib.Recovery.completion
#print axioms FraudLib.Recovery.feasible
#print axioms FraudLib.Recovery.value
#print axioms FraudLib.Recovery.upper
#print axioms FraudLib.Recovery.attain
#print axioms FraudLib.Recovery.width
#print axioms FraudLib.Recovery.marginal
#print axioms FraudLib.Recovery.exposure
#print axioms FraudLib.Recovery.exclusiveFirstLoss
LEAN
lean -DwarningAsError=true "$out/Audit.lean" | tee "$out/log"
python3 - "$out" <<'PY'
import sys,re,pathlib
folder=pathlib.Path(sys.argv[1])
names=re.findall(r'^#print axioms (\S+)', (folder/'Audit.lean').read_text(), re.M)
log=(folder/'log').read_text()
assert len(names)==len(set(names))==9
for name in names:
    m=re.search(re.escape("'"+name+"' depends on axioms: [")+r'([^\]]*)\]',log)
    if m:
        assert set(a.strip() for a in m[1].split(',')) <= {'propext','Classical.choice','Quot.sound'},name
    else:
        assert f"'{name}' does not depend on any axioms" in log, name
print('9 named axiom checks passed.')
PY
leanchecker --fresh --verbose Recovery
