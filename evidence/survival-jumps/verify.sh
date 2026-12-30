#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export LEAN_PATH="$tmp"
lean -DwarningAsError=true -o "$tmp/JumpChain.olean" JumpChain.lean
echo 'import JumpChain' > "$tmp/Audit.lean"
for decl in fits_mono ceiling_spec forward_extremal backward_attain backward_extremal feasible_iff feasible_forward_iff events_mono events_bound conservation sharp_bounds sharp_censors individuallyNotTogether gapBetweenExtrema; do
  echo "#print axioms FraudLib.JumpChain.$decl" >> "$tmp/Audit.lean"
done
lean -DwarningAsError=true "$tmp/Audit.lean" | tee "$tmp/log"
python3 - "$tmp/log" <<'PY'
import re,sys
log=open(sys.argv[1]).read()
for name in 'fits_mono ceiling_spec forward_extremal backward_attain backward_extremal feasible_iff feasible_forward_iff events_mono events_bound conservation sharp_bounds sharp_censors individuallyNotTogether gapBetweenExtrema'.split():
    key="'FraudLib.JumpChain."+name+"'"
    if key+' does not depend on any axioms' in log: continue
    m=re.search(re.escape(key+' depends on axioms: [')+r'([^\]]*)\]',log)
    assert m and {x.strip() for x in m[1].split(',')} <= {'propext','Quot.sound','Classical.choice'},name
print('14 named axiom audits passed')
PY
leanchecker --fresh --verbose JumpChain
python3 check.py
