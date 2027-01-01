-- SPDX-License-Identifier: 0BSD
import FraudLib.TrialDesignAudit

set_option autoImplicit false

namespace FraudLib.TrialDesignAudit

-- Synthetic 2-stage binary trial: independent endpoint controls.
example : countWeights 1 2 3 = [1,3,3,1] := by decide
example : rejectNumerator ⟨1,0,1,2,2⟩ 1 2 = 2 := by decide
example : enrollmentNumerator ⟨1,0,1,2,2⟩ 1 2 = 4 := by decide

-- Immutable primary rows: Qin 2020 Table 2 and Mander–Thompson 2010
-- Table 3 (comparator strict notation translated to inclusive counts).
def qin80 : Design := ⟨18,6,11,42,18⟩
def mander80 : Design := ⟨15,5,12,46,19⟩
def qin90 : Design := ⟨25,8,14,56,23⟩
def mander90 : Design := ⟨24,8,15,63,25⟩

-- Cap eligibility does not require evaluating the operating probabilities.
theorem cap80 : Eligible 45 qin80 ∧ ¬ Eligible 45 mander80 ∧ Eligible 46 mander80 :=
  by decide
theorem cap90 : Eligible 62 qin90 ∧ ¬ Eligible 62 mander90 ∧ Eligible 63 mander90 :=
  by decide

-- These published numerical checks are intentionally separate from a
-- general optimality search and do not infer the original hidden cap.
set_option maxRecDepth 20000 in
set_option maxHeartbeats 5000000 in
theorem qin80_check : Meets qin80 4 5 ∧ Meets mander80 4 5 ∧ LowerEN mander80 qin80 ∧
    ¬ Meets (shiftStrict qin80) 4 5 := by decide +kernel

set_option maxRecDepth 20000 in
set_option maxHeartbeats 5000000 in
theorem qin90_check : Meets qin90 9 10 ∧ Meets mander90 9 10 ∧ LowerEN mander90 qin90 ∧
    ¬ Meets (shiftStrict qin90) 9 10 := by decide +kernel

end FraudLib.TrialDesignAudit

#print axioms FraudLib.TrialDesignAudit.rejection_boundary_shift
#print axioms FraudLib.TrialDesignAudit.early_boundary_shift
#print axioms FraudLib.TrialDesignAudit.eligible_mono
#print axioms FraudLib.TrialDesignAudit.shift_preserves_cap
#print axioms FraudLib.TrialDesignAudit.cannot_be_optimal_under_same_cap
#print axioms FraudLib.TrialDesignAudit.cap80
#print axioms FraudLib.TrialDesignAudit.cap90
#print axioms FraudLib.TrialDesignAudit.qin80_check
#print axioms FraudLib.TrialDesignAudit.qin90_check
