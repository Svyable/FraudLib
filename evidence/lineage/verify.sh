#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LEAN_PATH="$tmp"
for module in Overlap Scores; do
  lean -DwarningAsError=true -o "$tmp/$module.olean" "$module.lean"
  echo "import $module" > "$tmp/Audit.lean"
  if [[ $module == Overlap ]]; then
    names="overlap_iff attained forced_iff distinct_iff exampleRange complete rowCertificate onlyDeletion fits_iff jointMinimum sameCohort"
  else
    names="adjacent squareSum integerBound numeratorFloor floorAttained sampleConflict populationConflict rangeSquares rangeBound belowThreshold rangeConflict ceilingAttained"
  fi
  for decl in $names; do
    echo "#print axioms FraudLib.$module.$decl" >> "$tmp/Audit.lean"
  done
  lean "$tmp/Audit.lean" | tee "$tmp/log"
  python3 - "$tmp/log" "$module" $names <<'PY'
import re,sys
log=open(sys.argv[1]).read()
for name in sys.argv[3:]:
    key="'FraudLib."+sys.argv[2]+"."+name+"'"
    if key+' does not depend on any axioms' in log: continue
    m=re.search(re.escape(key+' depends on axioms: [')+r'([^\]]*)\]',log)
    assert m and set(m[1].split(', ')) <= {'propext','Quot.sound','Classical.choice'},name
PY
  leanchecker --fresh --verbose "$module"
done
