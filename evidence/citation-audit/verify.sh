#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LEAN_PATH="$tmp"
lean -DwarningAsError=true -o "$tmp/Influence.olean" Influence.lean
echo 'import Influence' > "$tmp/Audit.lean"
for decl in upper attained crossing reversal minimum fig4Four fig4ReducedThree allFour retainedSix excludedNoReversal attainableUnion pairedRange; do
  echo "#print axioms FraudLib.Influence.$decl" >> "$tmp/Audit.lean"
done
lean "$tmp/Audit.lean" | tee "$tmp/log"
python3 - "$tmp/log" <<'PY'
import re,sys
log=open(sys.argv[1]).read()
for name in "upper attained crossing reversal minimum fig4Four fig4ReducedThree allFour retainedSix excludedNoReversal attainableUnion pairedRange".split():
    key="'FraudLib.Influence."+name+"'"
    if key+' does not depend on any axioms' in log: continue
    m=re.search(re.escape(key+' depends on axioms: [')+r'([^\]]*)\]',log)
    assert m and set(m[1].split(', ')) <= {'propext','Quot.sound','Classical.choice'},name
PY
leanchecker --fresh --verbose Influence
