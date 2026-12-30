#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LEAN_PATH="$tmp"
lean -DwarningAsError=true -o "$tmp/Censoring.olean" Censoring.lean
echo 'import Censoring' > "$tmp/Audit.lean"
for decl in positive envelope eventPrefix attain arithmetic necessary sharp overall subgroup radiotherapy colorectal nestedAge; do
  echo "#print axioms FraudLib.Censoring.$decl" >> "$tmp/Audit.lean"
done
lean "$tmp/Audit.lean" | tee "$tmp/log"
python3 - "$tmp/log" <<'PY'
import re,sys
log=open(sys.argv[1]).read()
for name in 'positive envelope eventPrefix attain arithmetic necessary sharp overall subgroup radiotherapy colorectal nestedAge'.split():
    key="'FraudLib.Censoring."+name+"'"
    if key+' does not depend on any axioms' in log: continue
    m=re.search(re.escape(key+' depends on axioms: [')+r'([^\]]*)\]',log)
    assert m and set(m[1].split(', ')) <= {'propext','Quot.sound','Classical.choice'},name
PY
leanchecker --fresh --verbose Censoring
