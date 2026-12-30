#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
export LEAN_PATH="$out"
lean --version
lean -j1 -DwarningAsError=true -o "$out/Pooling.olean" Pooling.lean
cat > "$out/Audit.lean" <<'LEAN'
import Pooling
#print axioms FraudLib.Pooling.radius_nonneg
#print axioms FraudLib.Pooling.attainable_iff
#print axioms FraudLib.Pooling.agrees_iff
#print axioms FraudLib.Pooling.nested
#print axioms FraudLib.Pooling.minimum
#print axioms FraudLib.Pooling.no_common_denominator
#print axioms FraudLib.Pooling.two_arm_cost
LEAN
lean -DwarningAsError=true "$out/Audit.lean" | tee "$out/log"
python3 - "$out" <<'PY'
import sys,re,pathlib
folder=pathlib.Path(sys.argv[1])
names=re.findall(r'^#print axioms (\S+)', (folder/'Audit.lean').read_text(), re.M)
log=(folder/'log').read_text()
assert len(names)==len(set(names))==7
for name in names:
    m=re.search(re.escape("'"+name+"' depends on axioms: [")+r'([^\]]*)\]',log)
    if m:
        assert set(a.strip() for a in m[1].split(',')) <= {'propext','Classical.choice','Quot.sound'},name
    else:
        assert f"'{name}' does not depend on any axioms" in log, name
print('Seven named axiom checks passed.')
PY
leanchecker --fresh --verbose Pooling
bash ../world/verify.sh
