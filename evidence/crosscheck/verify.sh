#!/usr/bin/env bash
# SPDX-License-Identifier: 0BSD
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
export LEAN_PATH="$out"
modules=(Proportion Exposure Average Harmonic)
lean --version
for mod in "${modules[@]}"; do
  lean -j2 -DwarningAsError=true -DautoImplicit=false -o "$out/$mod.olean" "$mod.lean"
  echo "import $mod" >> "$out/Audit.lean"
done
python3 - "$out" <<'PY'
from pathlib import Path
import sys, re
audit=Path(sys.argv[1])/'Audit.lean'
names=[]
for mod in re.findall(r'^import (\w+)$',audit.read_text(),re.M):
    source=Path(mod+'.lean').read_text()
    assert not re.search(r'\b(sorry|admit|axiom|native_decide|unsafe)\b',source)
    names.extend('FraudLib.'+mod+'.'+name for name in re.findall(r'^theorem (\w+)',source,re.M))
assert len(names)==len(set(names))==25, names
with audit.open('a') as f:
    f.writelines('#print axioms '+n+'\n' for n in names)
PY
lean -DwarningAsError=true --root="$out" -o "$out/Audit.olean" "$out/Audit.lean" | tee "$out/results"
python3 - "$out" <<'PY'
from pathlib import Path
import sys,re
out=Path(sys.argv[1])
log=(out/'results').read_text()
for name in re.findall(r'^#print axioms (\S+)',(out/'Audit.lean').read_text(),re.M):
    m=re.search(re.escape("'"+name+"' depends on axioms: [")+r'([^\]]*)\]',log)
    if m:
        assert set(s.strip() for s in m[1].split(',')) <= {'propext','Classical.choice','Quot.sound'},name
    else:
        assert f"'{name}' does not depend on any axioms" in log,name
PY
LEAN_SYSROOT="$(lean --print-prefix)" leanchecker --fresh --verbose Audit
