import FraudLib
import FraudLibTest.TrialDesignAudit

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

/-- A scaled synthetic triangle has discrepancy three, not merely a binary flag. -/
def crossGapThree : CrossTable := ⟨6, 3, 3, 3, 3, 0, 3⟩
def crossABBC : EditablePairs := ⟨true, false, true⟩
def crossNoEdit : EditablePairs := ⟨false, false, false⟩

theorem crossGapThree_local : crossGapThree.LocallyValid := by
  unfold crossGapThree CrossTable.LocallyValid
  decide

theorem crossGapThree_exact : crossGapThree.discrepancy = 3 := by decide

/-- Caps two and one on the two mutable pairs attain the gap. -/
theorem crossGapThree_caps :
    (∃ k : CrossTable, crossGapThree.SameMargins k ∧ k.Possible ∧
      crossGapThree.WithinCaps k 2 0 1) ∧
    ¬ (∃ k : CrossTable, crossGapThree.SameMargins k ∧ k.Possible ∧
      crossGapThree.WithinCaps k 1 0 1) := by
  constructor
  · apply (crossGapThree.possible_with_caps_iff crossGapThree_local 2 0 1
      (by decide) (by decide) (by decide)).mpr
    decide
  · intro h
    have hf := (crossGapThree.possible_with_caps_iff crossGapThree_local 1 0 1
      (by decide) (by decide) (by decide)).mp h
    rw [crossGapThree_exact] at hf
    omega

/-- Two mutable coordinates require maximum absolute deviation two, not one. -/
theorem crossGapThree_minimumRadius :
    crossGapThree.minimumRadius crossABBC = 2 ∧
    crossGapThree.RadiusFeasible crossABBC 2 ∧
    ¬ crossGapThree.RadiusFeasible crossABBC 1 := by
  have hc : 0 < crossABBC.count := by decide
  have hmin : crossGapThree.minimumRadius crossABBC = 2 := by decide
  refine ⟨hmin, (crossGapThree.radiusFeasible_iff_minimum crossGapThree_local crossABBC hc 2).mpr
    (by omega), ?_⟩
  intro hf
  have h := (crossGapThree.radiusFeasible_iff_minimum crossGapThree_local crossABBC hc 1).mp hf
  rw [hmin] at h
  omega

theorem crossGapThree_no_edit : ¬ crossGapThree.RadiusFeasible crossNoEdit 100 := by
  intro hf
  have h := (crossGapThree.radiusFeasible_no_edit_iff crossGapThree_local crossNoEdit (by decide) 100).mp hf
  rw [crossGapThree_exact] at h
  omega

/-- The cheapest allowed weight is two even when an immutable field has
weight zero. The exact hypothetical weighted distance is six. -/
theorem crossGapThree_weighted :
    (∃ k : CrossTable, crossGapThree.SameMargins k ∧ k.Possible ∧
      crossGapThree.RespectsMask k crossABBC ∧ crossGapThree.weightedDistance k 5 0 2 = 6) ∧
    ∀ k : CrossTable, crossGapThree.SameMargins k → k.Possible →
      crossGapThree.RespectsMask k crossABBC → 6 ≤ crossGapThree.weightedDistance k 5 0 2 := by
  have ht := crossGapThree.weightedMinimum crossGapThree_local crossABBC (by decide)
    5 0 2 (by decide) (by decide) (by decide)
  rw [show crossABBC.minWeight 5 0 2 * crossGapThree.discrepancy = 6 by decide] at ht
  exact ht

/-- Zero distance cost can coexist with positive discrepancy. Cost is not
an arithmetic compatibility or authenticity verdict. -/
theorem crossGapThree_zero_weight :
    crossGapThree.discrepancy = 3 ∧
    (∃ k : CrossTable, crossGapThree.SameMargins k ∧ k.Possible ∧
      crossGapThree.RespectsMask k crossABBC ∧ crossGapThree.weightedDistance k 0 4 2 = 0) := by
  refine ⟨crossGapThree_exact, ?_⟩
  have ht := crossGapThree.weightedMinimum_attained crossGapThree_local crossABBC (by decide)
    0 4 2 (by decide) (by decide) (by decide)
  rw [show crossABBC.minWeight 0 4 2 * crossGapThree.discrepancy = 0 by decide] at ht
  exact ht


/-- The same native F004 comparison drives the general budget interface. -/
theorem crossTriangle_certificate_budget (B : Int) :
    (∃ k : CrossTable, (crossTriangle.SameMargins k ∧ k.Possible) ∧
      crossTriangle.pairDistance k ≤ B) ↔ 1 ≤ B := by
  have h := (crossTriangle.exactDiscrepancy crossTriangle_local).budget_iff B
  rw [show crossTriangle.discrepancy = 1 by decide] at h
  exact h

/-- A shared requirement costs one even when counted twice; two truly
independent summaries instead cost two. This is a synthetic control. -/
theorem overlap_not_additive :
    ExactDiscrepancy (fun x : Int => 1 ≤ x ∧ 1 ≤ x) (fun x => x) 1 ∧
    ¬ ExactDiscrepancy (fun x : Int => 1 ≤ x ∧ 1 ≤ x) (fun x => x) 2 := by
  have h : ExactDiscrepancy (fun x : Int => 1 ≤ x) (fun x => x) 1 :=
    ⟨by decide, fun _ hx => hx, ⟨1, by decide, rfl⟩⟩
  have hi : ExactDiscrepancy (fun x : Int => 1 ≤ x ∧ 1 ≤ x) (fun x => x) 1 := by
    have he := (h.intersection_exact_iff h).mpr ⟨1, by decide, by decide, by decide⟩
    rw [show max (1 : Int) 1 = 1 by decide] at he
    exact he
  refine ⟨hi, ?_⟩
  intro h₂
  have he := hi.unique h₂
  omega

/-- Two genuinely independent F004 comparisons compose additively. -/
theorem crossTriangle_product :
    ExactDiscrepancy
      (fun k : CrossTable × CrossTable =>
        (crossTriangle.SameMargins k.1 ∧ k.1.Possible) ∧
        (crossTriangle.SameMargins k.2 ∧ k.2.Possible))
      (fun k => crossTriangle.pairDistance k.1 + crossTriangle.pairDistance k.2) 2 := by
  have h := crossTriangle.exactDiscrepancy crossTriangle_local
  have hp := h.product h
  rw [show crossTriangle.discrepancy = 1 by decide] at hp
  exact hp

/-- A feasible intersection can require strictly more than its maximum
individual bound; the two isolated minima are one and two. -/
theorem overlap_strict_max :
    ExactDiscrepancy (fun x : Int => x = 1 ∨ 3 ≤ x) (fun x => x) 1 ∧
    ExactDiscrepancy (fun x : Int => x = 2 ∨ 3 ≤ x) (fun x => x) 2 ∧
    ExactDiscrepancy (fun x : Int => (x = 1 ∨ 3 ≤ x) ∧ (x = 2 ∨ 3 ≤ x))
      (fun x => x) 3 := by
  refine ⟨⟨by decide, ?_, ⟨1, by decide, rfl⟩⟩,
    ⟨by decide, ?_, ⟨2, by decide, rfl⟩⟩,
    ⟨by decide, ?_, ⟨3, by decide, rfl⟩⟩⟩
  · intro x hx
    change x = 1 ∨ 3 ≤ x at hx
    omega
  · intro x hx
    change x = 2 ∨ 3 ≤ x at hx
    omega
  · intro x hx
    change (x = 1 ∨ 3 ≤ x) ∧ (x = 2 ∨ 3 ≤ x) at hx
    omega

/-- Eight answers from 0 to 5 with total 17 have mean 2.125. Half up prints
2.13 and half to even prints 2.12, so half up alone rejects a correct 2.12. -/
theorem correct_report_needs_its_own_rule :
    halfUpRound 8 100 17 = 213 ∧ halfEvenRound 8 100 17 = 212 ∧
      checkReport 8 100 212 0 5 = false ∧ checkNearest 8 100 212 0 5 = true := by
  decide

/-- The same report is attained by an explicit sample under half to even. -/
theorem half_even_attains :
    PossibleUnder halfEvenRound 8 100 212 0 5 :=
  ⟨by decide, by decide, [5, 5, 5, 2, 0, 0, 0, 0], ⟨rfl, by decide⟩, by decide⟩

/-- Three answers from 0 to 5 cannot print as 1.1 under any nearest rule. -/
theorem one_point_one_impossible_under_every_rule :
    ∀ r : Nat → Nat → Nat → Nat, NearestRule r → ¬ PossibleUnder r 3 10 11 0 5 :=
  rejected_under_every_nearest_rule 3 10 11 0 5 (by decide)

end FraudLibTest
