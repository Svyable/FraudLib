#!/usr/bin/env bash
# SPDX-License-Identifier: 0BSD
set -euo pipefail
cd "$(dirname "$0")/../.."
lake build FraudLib.EditorialStatus
lake env lean -DautoImplicit=false -DwarningAsError=true FraudLib/EditorialStatus.lean
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/Audit.lean" <<'LEAN'
import FraudLib.EditorialStatus
open FraudLib.EditorialStatus
#print axioms Key
#print axioms Status
#print axioms Observation
#print axioms isCurrent
#print axioms currentHas
#print axioms currentHas_spec
#print axioms stale_not_current
#print axioms currentHas_of_latest
#print axioms history_append
#print axioms currentHas_congr
#print axioms allStatuses
#print axioms currentStatuses
#print axioms View
#print axioms resolve
#print axioms resolve_congr
#print axioms resolve_no_record
#print axioms currentHas_append_stale
#print axioms resolve_append_stale
#print axioms k₁
#print axioms k₂
#print axioms old
#print axioms new
#print axioms tied
#print axioms separate
#print axioms noAssert
#print axioms synthetic_supersedes
#print axioms synthetic_conflict
#print axioms synthetic_distinct
#print axioms synthetic_missing
LEAN
lake env lean "$tmp/Audit.lean" | tee "$tmp/audit"
python3 - "$tmp/audit" <<'PY'
import re,sys
log=open(sys.argv[1]).read()
groups=re.findall(r'depends on axioms: \[([^\]]*)\]',log)
assert len(groups)+log.count("does not depend on any axioms")==29,log
for group in groups:
    assert set(map(str.strip,group.split(','))) <= {'propext','Classical.choice','Quot.sound'},group
PY
lake env leanchecker -v FraudLib.EditorialStatus
lake env leanchecker --fresh FraudLib.EditorialStatus
node scripts/record-status.test.mjs
echo 'Fresh native editorial observation replay passed'
