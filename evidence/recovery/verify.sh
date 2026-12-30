#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LEAN_PATH="$tmp"
lean -DwarningAsError=true -o "$tmp/Recovery.olean" Recovery.lean
echo 'import Recovery' > "$tmp/Audit.lean"
for decl in feasible_iff recoverCells cap tenYearGap s0016Range s0016Fifteen direction shareConflict; do
  echo "#print axioms FraudLib.Recovery.$decl" >> "$tmp/Audit.lean"
done
lean "$tmp/Audit.lean" | tee "$tmp/log"
python3 - "$tmp/log" <<'PY'
import re,sys
log=open(sys.argv[1]).read()
for name in 'feasible_iff recoverCells cap tenYearGap s0016Range s0016Fifteen direction shareConflict'.split():
    key="'FraudLib.Recovery."+name+"'"
    if key+' does not depend on any axioms' in log: continue
    m=re.search(re.escape(key+' depends on axioms: [')+r'([^\]]*)\]',log)
    assert m and set(m[1].split(', ')) <= {'propext','Quot.sound','Classical.choice'},name
PY
leanchecker --fresh --verbose Recovery
