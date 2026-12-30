#!/usr/bin/env bash
# Build the six modules, audit named axioms, then replay them in a fresh kernel.
set -euo pipefail
cd "$(dirname "$0")/.."
modules=(Investigation ReviewPlanner FundingUnion ReviewCredit NoticeTiming JointChecks)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
lean --version
for m in "${modules[@]}"; do
  if grep -nwE 'sorry|admit|native_decide|axiom|unsafe|implemented_by' "FraudLib/$m.lean"
  then echo "Forbidden word in $m" >&2; exit 1; fi
done
cat > "$out/Audit.lean" <<'LEAN'
import FraudLib.Investigation
#print axioms FraudLib.ReviewPlanner.mse_eq
#print axioms FraudLib.ReviewPlanner.worst_case
#print axioms FraudLib.ReviewPlanner.gain_eq
#print axioms FraudLib.ReviewPlanner.greedy_optimal
#print axioms FraudLib.ReviewPlanner.greedy_minimax
#print axioms FraudLib.ReviewPlanner.greedy_reaches
#print axioms FraudLib.ReviewPlanner.small_control
#print axioms FraudLib.FundingUnion.explains_iff
#print axioms FraudLib.FundingUnion.range
#print axioms FraudLib.FundingUnion.least_attained
#print axioms FraudLib.FundingUnion.three_lists
#print axioms FraudLib.ReviewCredit.split_bound
#print axioms FraudLib.ReviewCredit.split_tight
#print axioms FraudLib.ReviewCredit.first_optimal
#print axioms FraudLib.ReviewCredit.first_exists
#print axioms FraudLib.NoticeTiming.hindsight_le
#print axioms FraudLib.NoticeTiming.hindsight_attained
#print axioms FraudLib.NoticeTiming.breakEven_guarantee
#print axioms FraudLib.NoticeTiming.breakEven_unique
#print axioms FraudLib.NoticeTiming.three_months
#print axioms FraudLib.JointChecks.completion_bound
#print axioms FraudLib.JointChecks.all_or_nothing
#print axioms FraudLib.JointChecks.unfinished_worthless
#print axioms FraudLib.JointChecks.one_at_a_time_fails
#print axioms FraudLib.JointChecks.portfolio_blind
LEAN
lake build FraudLib.Investigation
lake env lean -DwarningAsError=true "$out/Audit.lean" | tee "$out/log"
python3 -I - "$out" <<'PY'
import sys, re, pathlib
folder = pathlib.Path(sys.argv[1])
names = re.findall(r'^#print axioms (\S+)', (folder/'Audit.lean').read_text(), re.M)
log = (folder/'log').read_text()
assert len(names) == len(set(names)) == 25
for name in names:
    m = re.search(re.escape(f"'{name}' depends on axioms: [") + r'([^\]]*)\]', log)
    if m:
        assert {a.strip() for a in m[1].split(',')} <= {
            'propext', 'Classical.choice', 'Quot.sound'}, name
    else:
        assert f"'{name}' does not depend on any axioms" in log, name
print('25 named axiom checks passed.')
PY
# One module imports the other five, so one fresh replay covers all of them.
lake env leanchecker --fresh FraudLib.Investigation
echo 'Fresh kernel replay passed.'
python3 -I economics/crosscheck.py
