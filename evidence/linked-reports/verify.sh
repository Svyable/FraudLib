#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LEAN_PATH="$tmp"
lean -DwarningAsError=true -o "$tmp/Cover.olean" Cover.lean
lean -DwarningAsError=true -o "$tmp/Snapshot.olean" Snapshot.lean
lean -DwarningAsError=true -o "$tmp/Economics.olean" Economics.lean
printf 'import Snapshot\nimport Economics\n' > "$tmp/Audit.lean"
for decl in labelCoverage labelBound optimal checked minimum costEnvelope costSharp costWitness; do
  echo "#print axioms FraudLib.ReportCover.$decl" >> "$tmp/Audit.lean"
done
lean "$tmp/Audit.lean" | tee "$tmp/log"
python3 - "$tmp/log" <<'PY'
import re,sys
log=open(sys.argv[1]).read()
for name in 'labelCoverage labelBound optimal checked minimum costEnvelope costSharp costWitness'.split():
    key="'FraudLib.ReportCover."+name+"'"
    if key+' does not depend on any axioms' in log: continue
    m=re.search(re.escape(key+' depends on axioms: [')+r'([^\]]*)\]',log)
    assert m and set(m[1].split(', ')) <= {'propext','Quot.sound','Classical.choice'},name
PY
leanchecker --fresh --verbose Cover
leanchecker --fresh --verbose Snapshot
leanchecker --fresh --verbose Economics
