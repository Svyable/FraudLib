#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
export LEAN_PATH="$out"
lean --version
node counts/check.cjs
node counts/generate.cjs
lean -j1 -DwarningAsError=true -o "$out/Dispersion.olean" Dispersion.lean
lean -j1 -DwarningAsError=true -o "$out/Margins.olean" Margins.lean
lean -j1 -DwarningAsError=true -o "$out/Discrete.olean" Discrete.lean
lean -j1 -DwarningAsError=true -o "$out/IntegerFloor.olean" IntegerFloor.lean
lean -j1 -DwarningAsError=true -o "$out/Batch.olean" Batch.lean
python3 -B counts/confirm.py
python3 -B counts/compare.py
lean -j1 -DwarningAsError=true -o "$out/Semantics.olean" Semantics.lean | tee "$out/route.log"
lean -j1 -DwarningAsError=true -o "$out/Proportion.olean" Proportion.lean
(
  cd counts
  python3 -B evidence_check.py "$out/route.log"
  python3 -B replay_model_size.py
  python3 -B sem.py --lean "$out/SEMExamples.lean"
  python3 -B inventory.py
  python3 -B rates.py "$out/RateExamples.lean"
)
lean -j1 -DwarningAsError=true -o "$out/BoundedSEM.olean" BoundedSEM.lean
lean --root="$out" -DwarningAsError=true -o "$out/SEMExamples.olean" "$out/SEMExamples.lean"
lean --root="$out" -DwarningAsError=true -o "$out/RateExamples.olean" "$out/RateExamples.lean"
lean --root="$out" -DwarningAsError=true -o "$out/Eligible.olean" "$out/Eligible.lean"
(
  cd ../../evidence/reconstruction
  python3 -B wang.py
  python3 -B same_outcome.py
  python3 -B integer_scores.py
  python3 -B guan.py
  python3 -B replay_bdl.py
  python3 -B replay_llama.py
  lean -j1 -DwarningAsError=true -o "$out/BlindSign.olean" BlindSign.lean
  lean -j1 -DwarningAsError=true -o "$out/IntegerOutcome.olean" IntegerOutcome.lean
  lean -j1 -DwarningAsError=true -o "$out/SameOutcome.olean" SameOutcome.lean
  lean -j1 -DwarningAsError=true -o "$out/Reconstruct.olean" Reconstruct.lean
)
cat > "$out/Audit.lean" <<'LEAN'
import Dispersion
import Margins
import Discrete
import IntegerFloor
import Batch
import Semantics
import Proportion
import BoundedSEM
import Reconstruct
import SameOutcome
import IntegerOutcome
#print axioms FraudLib.BlindSign.squareFloor
#print axioms FraudLib.BlindSign.lower
#print axioms FraudLib.BlindSign.upper
#print axioms FraudLib.BlindSign.recover
#print axioms FraudLib.BlindSign.partial_le
#print axioms FraudLib.BlindSign.recoverFull
#print axioms FraudLib.Reconstruction.noNumerator
#print axioms FraudLib.Reconstruction.twoRoutes
#print axioms FraudLib.Reconstruction.secondCount
#print axioms FraudLib.Reconstruction.adjusted
#print axioms FraudLib.Reconstruction.opposite
#print axioms FraudLib.Reconstruction.aggregate
#print axioms FraudLib.Reconstruction.contrast
#print axioms FraudLib.SameOutcome.ceiling
#print axioms FraudLib.SameOutcome.cap
#print axioms FraudLib.SameOutcome.nn
#print axioms FraudLib.SameOutcome.force
#print axioms FraudLib.SameOutcome.recoverThree
#print axioms FraudLib.IntegerOutcome.squareEven
#print axioms FraudLib.IntegerOutcome.parity
#print axioms FraudLib.IntegerOutcome.mask
#print axioms FraudLib.IntegerOutcome.wash
#print axioms FraudLib.IntegerOutcome.conflict
#print axioms FraudLib.BoundedSEM.bounds
#print axioms FraudLib.BoundedSEM.upper
#print axioms FraudLib.BoundedSEM.necessary
#print axioms FraudLib.BoundedSEM.reject
#print axioms FraudLib.BoundedSEM.example977
#print axioms FraudLib.BoundedSEM.controls
#print axioms FraudLib.Semantics.route_iff
#print axioms FraudLib.Semantics.flag_iff
#print axioms FraudLib.Semantics.withhold
#print axioms FraudLib.Semantics.sound
#print axioms FraudLib.Semantics.controls
#print axioms FraudLib.Proportion.chain
#print axioms FraudLib.Proportion.necessary
#print axioms FraudLib.Proportion.reject
#print axioms FraudLib.Proportion.example961
#print axioms FraudLib.Proportion.controls
#print axioms soundCell
#print axioms lateCount
#print axioms FraudLib.IntegerFloor.adjacent
#print axioms FraudLib.IntegerFloor.lower
#print axioms FraudLib.IntegerFloor.box
#print axioms FraudLib.IntegerFloor.exclude
#print axioms FraudLib.Discrete.anySize
#print axioms FraudLib.Discrete.one
#print axioms FraudLib.Discrete.moments
#print axioms FraudLib.Discrete.reject
#print axioms FraudLib.Discrete.shared
#print axioms FraudLib.Discrete.firstGroup
#print axioms FraudLib.Margins.check
#print axioms FraudLib.Margins.meanGaps_strict
#print axioms FraudLib.Margins.lowerRatios_strict
#print axioms FraudLib.Margins.upperRatios_strict
#print axioms FraudLib.Dispersion.shift
#print axioms FraudLib.Dispersion.combine
#print axioms FraudLib.Dispersion.square_mono
#print axioms FraudLib.Dispersion.within
#print axioms FraudLib.Dispersion.distance
#print axioms FraudLib.Dispersion.transport
#print axioms FraudLib.Dispersion.enclose
#print axioms FraudLib.Dispersion.necessary
#print axioms FraudLib.Dispersion.impossible
#print axioms FraudLib.Dispersion.high₁
#print axioms FraudLib.Dispersion.high₂
#print axioms FraudLib.Dispersion.low₁
#print axioms FraudLib.Dispersion.low₂
#print axioms FraudLib.Dispersion.nested
#print axioms FraudLib.Dispersion.thirdArm
LEAN
lean -DwarningAsError=true "$out/Audit.lean" | tee "$out/log"
python3 - "$out" <<'PY'
import sys,re,pathlib
folder=pathlib.Path(sys.argv[1])
names=re.findall(r'^#print axioms (\S+)', (folder/'Audit.lean').read_text(), re.M)
log=(folder/'log').read_text()
assert len(names)==len(set(names))==70
for name in names:
    m=re.search(re.escape("'"+name+"' depends on axioms: [")+r'([^\]]*)\]',log)
    if m:
        assert set(a.strip() for a in m[1].split(',')) <= {'propext','Classical.choice','Quot.sound'},name
    else:
        assert f"'{name}' does not depend on any axioms" in log, name
print('70 named axiom checks passed.')
PY
leanchecker --fresh --verbose Dispersion
leanchecker --fresh --verbose Margins
leanchecker --fresh --verbose Discrete
leanchecker --fresh --verbose IntegerFloor
leanchecker --fresh --verbose Batch
# Replay the measurement and reconstruction proofs and all 437 named decisions from scratch.
cat > "$out/MeasurementReplay.lean" <<'LEAN'
import Reconstruct
import SameOutcome
import IntegerOutcome
import SEMExamples
import RateExamples
import Eligible
LEAN
lean --root="$out" -DwarningAsError=true -o "$out/MeasurementReplay.olean" "$out/MeasurementReplay.lean"
leanchecker --fresh --verbose MeasurementReplay
bash ../recovery/verify.sh
