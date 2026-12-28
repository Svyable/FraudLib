import FraudLib

/-! Synthetic arithmetic regression controls only. No real records. -/

set_option autoImplicit false

namespace FraudLibTest

open FraudLib

/-- A three-observation report of 1.1 is impossible under the declared
integer-observation and half-up assumptions. -/
theorem impossible_one_point_one :
    ¬ ReportPossible 3 10 11 0 5 :=
  rejected_report_impossible 3 10 11 0 5 (by decide)

/-- A nearby report of 1.3 is compatible; the canonical witness has
total four and is explicitly constructed. -/
theorem possible_one_point_three :
    ReportPossible 3 10 13 0 5 :=
  (checkReport_eq_true_iff 3 10 13 0 5).mp (by decide)

theorem witness_one_point_three :
    sampleFor 0 5 3 (minimumTotal 3 10 13 0) = [4, 0, 0] := by
  decide

/-- Exact midpoint behavior: 0.5 rounds up to 1, not down to 0. -/
theorem half_up_tie :
    HalfUpMatches 2 1 1 1 ∧ ¬ HalfUpMatches 2 1 0 1 := by
  decide

/-- The claimed range matters: a fixed range of three cannot report two. -/
theorem fixed_range_rejects : checkReport 2 1 2 3 3 = false := by
  decide

theorem fixed_range_accepts :
    checkReport 2 1 3 3 3 = true ∧ sampleFor 3 3 2 6 = [3, 3] := by
  decide

/-- Empty samples, zero scale, and contradictory bounds are not silently
interpreted as valid rounded reports. -/
theorem invalid_inputs :
    checkReport 0 10 0 0 5 = false ∧
    checkReport 3 0 0 0 5 = false ∧
    checkReport 3 10 10 5 0 = false := by
  decide

/-- Binary observations are included: 1/3 can round to 0.3, but no
three-member binary sample rounds to a proportion of 0.1. -/
theorem binary_proportion :
    checkReport 3 10 3 0 1 = true ∧ checkReport 3 10 1 0 1 = false := by
  decide

/-- Even a rejected report has no logical latent-label identification
in the explicit synthetic teaching model. -/
theorem intent_boundary :
    syntheticReport.compatible = false ∧
      ¬ ∃ classify : Report → Bool,
        ∀ w : SyntheticWorld, classify w.observed = w.latentLabel :=
  ⟨syntheticReport_rejected, synthetic_label_not_identified⟩

/-- Artificial 2-member table: all pairwise tables are locally valid,
but the common triple is forced simultaneously above one and below zero. -/
def crossTriangle : CrossTable := ⟨2, 1, 1, 1, 1, 0, 1⟩

theorem crossTriangle_local : crossTriangle.LocallyValid := by
  unfold crossTriangle CrossTable.LocallyValid
  decide

theorem crossTriangle_rejected :
    crossTriangle.lower = 1 ∧ crossTriangle.upper = 0 ∧ crossTriangle.check = false ∧
      ¬ crossTriangle.Possible := by
  refine ⟨by decide, by decide, by decide, ?_⟩
  exact (crossTriangle.rejected_impossible (by decide)).2

/-- Synthetic count: both endpoints of the integer triple interval are feasible. -/
def crossTwoWitnesses : CrossTable := ⟨4, 2, 2, 2, 1, 1, 1⟩

theorem crossTwoWitnesses_interval :
    crossTwoWitnesses.lower = 0 ∧ crossTwoWitnesses.upper = 1 ∧
      crossTwoWitnesses.check = true := by
  decide

theorem crossTwoWitnesses_endpoints :
    (∃ h : BinaryHistogram, h.Nonnegative ∧ crossTwoWitnesses.Matches h ∧ h.abc = 0) ∧
    (∃ h : BinaryHistogram, h.Nonnegative ∧ crossTwoWitnesses.Matches h ∧ h.abc = 1) := by
  exact ⟨(crossTwoWitnesses.triple_iff 0).mpr (by decide),
    (crossTwoWitnesses.triple_iff 1).mpr (by decide)⟩

theorem crossTwoWitnesses_explicit :
    crossTwoWitnesses.witness = some ⟨0, 1, 1, 1, 0, 0, 0, 1⟩ := by
  decide

/-- Contradictory negative count is not silently truncated to a valid count. -/
theorem crossNegativeCount :
    (CrossTable.mk 2 (-1) 0 0 0 0 0).check = false := by decide

/-- The minimum hypothetical discrepancy is one, and any one coordinate
can pay it in the correcting direction. This is not record editing. -/
theorem crossTriangle_distance :
    crossTriangle.discrepancy = 1 ∧
      (crossTriangle.correctingAllocation 1 0 0).check = true ∧
      (crossTriangle.correctingAllocation 0 1 0).check = true ∧
      (crossTriangle.correctingAllocation 0 0 1).check = true := by decide

theorem crossTriangle_minimum :
    ∀ k : CrossTable, crossTriangle.SameMargins k → k.Possible →
      1 ≤ crossTriangle.pairDistance k := by
  intro k hs hk
  have ht := crossTriangle.discrepancy_le_distance k hs hk
  rw [show crossTriangle.discrepancy = 1 by decide] at ht
  exact ht

end FraudLibTest
