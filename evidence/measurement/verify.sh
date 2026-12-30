#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LEAN_PATH="$tmp"
lean -DwarningAsError=true -o "$tmp/Joint.olean" Joint.lean
echo 'import Joint' > "$tmp/Audit.lean"
for decl in cauchy joint planted fourItems fiveItems tenNeeded varianceFloor varianceConflict; do
  echo "#print axioms FraudLib.Measurement.$decl" >> "$tmp/Audit.lean"
done
lean "$tmp/Audit.lean" | tee "$tmp/log"
python3 - "$tmp/log" <<'PY'
import re,sys
log=open(sys.argv[1]).read()
for name in "cauchy joint planted fourItems fiveItems tenNeeded varianceFloor varianceConflict".split():
    key="'FraudLib.Measurement."+name+"'"
    if key+' does not depend on any axioms' in log: continue
    m=re.search(re.escape(key+' depends on axioms: [')+r'([^\]]*)\]',log)
    assert m and set(m[1].split(', ')) <= {'propext','Quot.sound','Classical.choice'},name
PY
leanchecker --fresh --verbose Joint
