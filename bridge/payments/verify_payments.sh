#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT
export LEAN_PATH="$out"
lean --version
sha256sum PaymentOverlap.lean AuditPayments.lean
lean -DwarningAsError=true -o "$out/PaymentOverlap.olean" PaymentOverlap.lean
lean -DwarningAsError=true AuditPayments.lean | tee "$out/audit.log"
python3 - "$out/audit.log" <<'PY'
from pathlib import Path
import re, sys
expected = re.findall(r'^#print axioms (\S+)$',Path('AuditPayments.lean').read_text(), re.M)
if len(set(expected)) != 15 or len(expected) != 15:
    raise ValueError('audit roster changed')
log=Path(sys.argv[1]).read_text()
allowed={'propext','Classical.choice','Quot.sound'}
for name in expected:
    m=re.search("'" + re.escape(name) + r"' depends on axioms: \[([^\]]*)\]",log)
    if m:
        if not {x.strip() for x in m[1].split(',')} <= allowed:
            raise ValueError('unexpected axioms '+name)
    elif f"'{name}' does not depend on any axioms" not in log:
        raise ValueError('missing audit '+name)
print('All 15 named axiom checks passed.')
PY
leanchecker --verbose PaymentOverlap
echo 'PaymentOverlap rechecked.'
if [[ "${1:-}" == "--fresh" ]]; then
  leanchecker --fresh --verbose PaymentOverlap
  echo 'Fresh transitive replay passed.'
fi
