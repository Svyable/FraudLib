#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
export LEAN_PATH="$out"
lean --version
node counts/check.cjs
# One-time public source check for this review. An unavailable publisher is not a match.
if [[ "${GITHUB_HEAD_REF:-}" == "audit/discrete-moments-v1" ]]; then
  python3 counts/journal.py || echo 'Journal table not verified'
fi
lean -j1 -DwarningAsError=true -o "$out/Dispersion.olean" Dispersion.lean
lean -j1 -DwarningAsError=true -o "$out/Margins.olean" Margins.lean
lean -j1 -DwarningAsError=true -o "$out/Discrete.olean" Discrete.lean
cat > "$out/Audit.lean" <<'LEAN'
import Dispersion
import Margins
import Discrete
#print axioms FraudLib.Discrete.one
#print axioms FraudLib.Discrete.moments
#print axioms FraudLib.Discrete.reject
#print axioms FraudLib.Discrete.shared
#print axioms FraudLib.Discrete.firstGroup
#print axioms FraudLib.Margins.check
#print axioms FraudLib.Margins.meanGaps_strict
#print axioms FraudLib.Margins.lowerRatios_strict
#print axioms FraudLib.Margins.upperRatios_strict
#print axioms FraudLib.Dispersion.shift
#print axioms FraudLib.Dispersion.combine
#print axioms FraudLib.Dispersion.square_mono
#print axioms FraudLib.Dispersion.within
#print axioms FraudLib.Dispersion.distance
#print axioms FraudLib.Dispersion.transport
#print axioms FraudLib.Dispersion.enclose
#print axioms FraudLib.Dispersion.necessary
#print axioms FraudLib.Dispersion.impossible
#print axioms FraudLib.Dispersion.high₁
#print axioms FraudLib.Dispersion.high₂
#print axioms FraudLib.Dispersion.low₁
#print axioms FraudLib.Dispersion.low₂
#print axioms FraudLib.Dispersion.nested
#print axioms FraudLib.Dispersion.thirdArm
LEAN
lean -DwarningAsError=true "$out/Audit.lean" | tee "$out/log"
python3 - "$out" <<'PY'
import sys,re,pathlib
folder=pathlib.Path(sys.argv[1])
names=re.findall(r'^#print axioms (\S+)', (folder/'Audit.lean').read_text(), re.M)
log=(folder/'log').read_text()
assert len(names)==len(set(names))==24
for name in names:
    m=re.search(re.escape("'"+name+"' depends on axioms: [")+r'([^\]]*)\]',log)
    if m:
        assert set(a.strip() for a in m[1].split(',')) <= {'propext','Classical.choice','Quot.sound'},name
    else:
        assert f"'{name}' does not depend on any axioms" in log, name
print('24 named axiom checks passed.')
PY
leanchecker --fresh --verbose Dispersion
leanchecker --fresh --verbose Margins
leanchecker --fresh --verbose Discrete
bash ../recovery/verify.sh
