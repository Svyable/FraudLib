#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LEAN_PATH="$tmp"
lean -DwarningAsError=true -o "$tmp/Overlap.olean" Overlap.lean
echo 'import Overlap' > "$tmp/Audit.lean"
for decl in overlap_iff attained forced_iff distinct_iff exampleRange; do
  echo "#print axioms FraudLib.Overlap.$decl" >> "$tmp/Audit.lean"
done
lean "$tmp/Audit.lean" | tee "$tmp/log"
python3 - "$tmp/log" <<'PY'
import re,sys
log=open(sys.argv[1]).read()
for name in "overlap_iff attained forced_iff distinct_iff exampleRange".split():
    key="'FraudLib.Overlap."+name+"'"
    if key+' does not depend on any axioms' in log: continue
    m=re.search(re.escape(key+' depends on axioms: [')+r'([^\]]*)\]',log)
    assert m and set(m[1].split(', ')) <= {'propext','Quot.sound','Classical.choice'},name
PY
leanchecker --fresh --verbose Overlap
