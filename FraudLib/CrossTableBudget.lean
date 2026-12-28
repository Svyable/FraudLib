import FraudLib.CrossTableDistance
import FraudLib.CountConsistency

/-!
# F004. Budget-constrained hypothetical summary distances

Keep the common population and one-way margins fixed. The nonnegative
caps and weights describe a mathematical distance constraint on hypothetical
compatible aggregate summaries. They are not permission, advice, or a
procedure to change any observed source record; no authenticity or intent
inference follows.

The exact discrepancy from CrossTableDistance is attained by every
nonnegative allocation of its magnitude in the correcting directions.
This module turns that theorem into precise per-coordinate caps, minimax
and weighted-distance certificates. None of these statements assert which
actual source measurement is correct or incorrect.
-/

set_option autoImplicit false

namespace FraudLib

/-- A budget caps each of the three absolute pair-overlap deviations. -/
def CrossTable.WithinCaps (m k : CrossTable) (a b c : Int) : Prop :=
  pairDeviation m.ab k.ab ≤ a ∧
  pairDeviation m.ac k.ac ≤ b ∧
  pairDeviation m.bc k.bc ≤ c

theorem pairDeviation_nonneg (x y : Int) : 0 ≤ pairDeviation x y := by
  unfold pairDeviation
  omega

theorem pairDeviation_eq_zero_iff (x y : Int) : pairDeviation x y = 0 ↔ x = y := by
  unfold pairDeviation
  omega

/-- The three directional changes attain their individual absolute deviations. -/
theorem CrossTable.correctingAllocation_coordinates (m : CrossTable)
    (u v w : Int) (hu : 0 ≤ u) (hv : 0 ≤ v) (hw : 0 ≤ w) :
    let k := m.correctingAllocation u v w
    pairDeviation m.ab k.ab = u ∧ pairDeviation m.ac k.ac = v ∧
      pairDeviation m.bc k.bc = w := by
  change pairDeviation m.ab (m.correctingAllocation u v w).ab = u ∧
    pairDeviation m.ac (m.correctingAllocation u v w).ac = v ∧
    pairDeviation m.bc (m.correctingAllocation u v w).bc = w
  unfold correctingAllocation
  split
  · simp only [pairDeviation]
    omega
  · split
    · simp only [pairDeviation]
      omega
    · split <;> simp only [pairDeviation] <;> omega

/-- Fill a nonnegative total from three nonnegative integer capacities. -/
theorem exists_capped_allocation (g a b c : Int) (hg : 0 ≤ g)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hc : 0 ≤ c) (h : g ≤ a + b + c) :
    ∃ u v w : Int, 0 ≤ u ∧ u ≤ a ∧ 0 ≤ v ∧ v ≤ b ∧ 0 ≤ w ∧ w ≤ c ∧ u + v + w = g := by
  refine ⟨min g a, min (g - min g a) b, g - min g a - min (g - min g a) b, ?_⟩
  omega

/-- Exact feasibility for arbitrary fixed nonnegative per-coordinate caps.
A zero cap fixes that coordinate exactly. -/
theorem CrossTable.possible_with_caps_iff (m : CrossTable) (hv : m.LocallyValid)
    (a b c : Int) (ha : 0 ≤ a) (hb : 0 ≤ b) (hc : 0 ≤ c) :
    (∃ k : CrossTable, m.SameMargins k ∧ k.Possible ∧ m.WithinCaps k a b c) ↔
      m.discrepancy ≤ a + b + c := by
  constructor
  · rintro ⟨k, hs, hk, hcap⟩
    have h := m.discrepancy_le_distance k hs hk
    simp only [pairDistance] at h
    simp only [WithinCaps] at hcap
    omega
  · intro h
    obtain ⟨u, v, w, hu, hua, hv0, hvb, hw, hwc, hsum⟩ :=
      exists_capped_allocation m.discrepancy a b c m.discrepancy_nonneg ha hb hc h
    let k := m.correctingAllocation u v w
    have hatt := m.correctingAllocation_attains hv u v w hu hv0 hw hsum
    have hcoord := m.correctingAllocation_coordinates u v w hu hv0 hw
    change pairDeviation m.ab k.ab = u ∧ pairDeviation m.ac k.ac = v ∧
      pairDeviation m.bc k.bc = w at hcoord
    refine ⟨k, hatt.1, hatt.2.1, ?_⟩
    simp only [WithinCaps, hcoord.1, hcoord.2.1, hcoord.2.2]
    exact ⟨hua, hvb, hwc⟩

/-- Select which overlap fields may differ in a hypothetical comparison.
A false field represents a zero deviation budget, not an instruction on data. -/
structure EditablePairs where
  ab : Bool
  ac : Bool
  bc : Bool
  deriving Repr, DecidableEq

def EditablePairs.count (e : EditablePairs) : Nat :=
  (if e.ab then 1 else 0) + (if e.ac then 1 else 0) + (if e.bc then 1 else 0)

/-- A radius bounds every allowed coordinate and fixes all others. -/
def CrossTable.RadiusFeasible (m : CrossTable) (e : EditablePairs) (r : Nat) : Prop :=
  ∃ k : CrossTable, m.SameMargins k ∧ k.Possible ∧
    m.WithinCaps k (if e.ab then (r : Int) else 0)
      (if e.ac then (r : Int) else 0) (if e.bc then (r : Int) else 0)

theorem EditablePairs.radius_caps_sum (e : EditablePairs) (r : Nat) :
    (if e.ab then (r : Int) else 0) +
    (if e.ac then (r : Int) else 0) +
    (if e.bc then (r : Int) else 0) = (r : Int) * (e.count : Int) := by
  cases e with
  | mk ab ac bc =>
    cases ab <;> cases ac <;> cases bc <;> simp [count] <;> omega

/-- Feasible common integer radius iff the aggregate radius capacity
covers the exact discrepancy. -/
theorem CrossTable.radiusFeasible_iff_product (m : CrossTable) (hv : m.LocallyValid)
    (e : EditablePairs) (r : Nat) :
    m.RadiusFeasible e r ↔ m.discrepancy.toNat ≤ r * e.count := by
  unfold RadiusFeasible
  have ha : 0 ≤ (if e.ab then (r : Int) else 0) := by split <;> omega
  have hb : 0 ≤ (if e.ac then (r : Int) else 0) := by split <;> omega
  have hc : 0 ≤ (if e.bc then (r : Int) else 0) := by split <;> omega
  rw [m.possible_with_caps_iff hv _ _ _ ha hb hc, e.radius_caps_sum r]
  rw [← Int.natCast_mul, ← Int.toNat_of_nonneg m.discrepancy_nonneg, Int.ofNat_le]
  omega

/-- The minimum integer maximum-deviation radius, for a nonempty allowed set. -/
def CrossTable.minimumRadius (m : CrossTable) (e : EditablePairs) : Nat :=
  ceilDiv m.discrepancy.toNat e.count

theorem CrossTable.radiusFeasible_iff_minimum (m : CrossTable) (hv : m.LocallyValid)
    (e : EditablePairs) (he : 0 < e.count) (r : Nat) :
    m.RadiusFeasible e r ↔ m.minimumRadius e ≤ r := by
  rw [m.radiusFeasible_iff_product hv e r, minimumRadius]
  exact (ceilDiv_le_iff _ _ _ he).symm

theorem CrossTable.minimumRadius_attained (m : CrossTable) (hv : m.LocallyValid)
    (e : EditablePairs) (he : 0 < e.count) :
    m.RadiusFeasible e (m.minimumRadius e) ∧
      ∀ r : Nat, m.RadiusFeasible e r → m.minimumRadius e ≤ r :=
  ⟨(m.radiusFeasible_iff_minimum hv e he _).mpr (by omega),
    fun r hr => (m.radiusFeasible_iff_minimum hv e he r).mp hr⟩

/-- With no mutable pair coordinate, there is a compatible hypothetical
summary iff the original discrepancy is zero. -/
theorem CrossTable.radiusFeasible_no_edit_iff (m : CrossTable) (hv : m.LocallyValid)
    (e : EditablePairs) (he : e.count = 0) (r : Nat) :
    m.RadiusFeasible e r ↔ m.discrepancy = 0 := by
  rw [m.radiusFeasible_iff_product hv e r, he, Nat.mul_zero]
  have h := m.discrepancy_nonneg
  omega

/-- Coordinates outside the editable set have zero absolute deviation. -/
def CrossTable.RespectsMask (m k : CrossTable) (e : EditablePairs) : Prop :=
  (e.ab = false → pairDeviation m.ab k.ab = 0) ∧
  (e.ac = false → pairDeviation m.ac k.ac = 0) ∧
  (e.bc = false → pairDeviation m.bc k.bc = 0)

/-- Weighted distance of two hypothetical aggregate summaries. -/
def CrossTable.weightedDistance (m k : CrossTable) (a b c : Int) : Int :=
  a * pairDeviation m.ab k.ab + b * pairDeviation m.ac k.ac + c * pairDeviation m.bc k.bc

/-- Minimum among the allowed weights; the empty-mask sentinel is zero
and is not used as an attainment price for nonzero discrepancies. -/
def EditablePairs.minWeight (e : EditablePairs) (a b c : Int) : Int :=
  if e.ab then
    if e.ac then if e.bc then min a (min b c) else min a b
    else if e.bc then min a c else a
  else if e.ac then if e.bc then min b c else b
  else if e.bc then c else 0

theorem EditablePairs.minWeight_spec (e : EditablePairs) (he : 0 < e.count)
    (a b c : Int) (ha : 0 ≤ a) (hb : 0 ≤ b) (hc : 0 ≤ c) :
    let w := e.minWeight a b c
    0 ≤ w ∧ (e.ab = true → w ≤ a) ∧ (e.ac = true → w ≤ b) ∧ (e.bc = true → w ≤ c) ∧
      ((e.ab = true ∧ w = a) ∨ (e.ac = true ∧ w = b) ∨ (e.bc = true ∧ w = c)) := by
  cases e with
  | mk ab ac bc =>
    cases ab <;> cases ac <;> cases bc <;>
      simp [count] at he <;> simp [minWeight] <;> omega

private theorem weighted_coordinate_le (w c d : Int) (hd : 0 ≤ d) (editable : Bool)
    (hweight : editable = true → w ≤ c) (hfix : editable = false → d = 0) :
    w * d ≤ c * d := by
  cases editable with
  | false => simp [hfix rfl]
  | true => exact Int.mul_le_mul_of_nonneg_right (hweight rfl) hd

/-- Lower bound for any fixed-margin compatible hypothetical comparison
with the declared immutable coordinates. -/
theorem CrossTable.weightedDistance_lower (m k : CrossTable) (e : EditablePairs)
    (he : 0 < e.count) (a b c : Int) (ha : 0 ≤ a) (hb : 0 ≤ b) (hc : 0 ≤ c)
    (hs : m.SameMargins k) (hk : k.Possible) (hm : m.RespectsMask k e) :
    e.minWeight a b c * m.discrepancy ≤ m.weightedDistance k a b c := by
  let w := e.minWeight a b c
  have hmin : 0 ≤ w ∧ (e.ab = true → w ≤ a) ∧ (e.ac = true → w ≤ b) ∧
      (e.bc = true → w ≤ c) ∧
      ((e.ab = true ∧ w = a) ∨ (e.ac = true ∧ w = b) ∨ (e.bc = true ∧ w = c)) :=
    e.minWeight_spec he a b c ha hb hc
  have h₁ := weighted_coordinate_le w a (pairDeviation m.ab k.ab)
    (pairDeviation_nonneg m.ab k.ab) e.ab hmin.2.1 hm.1
  have h₂ := weighted_coordinate_le w b (pairDeviation m.ac k.ac)
    (pairDeviation_nonneg m.ac k.ac) e.ac hmin.2.2.1 hm.2.1
  have h₃ := weighted_coordinate_le w c (pairDeviation m.bc k.bc)
    (pairDeviation_nonneg m.bc k.bc) e.bc hmin.2.2.2.1 hm.2.2
  calc
    w * m.discrepancy ≤ w * m.pairDistance k :=
      Int.mul_le_mul_of_nonneg_left (m.discrepancy_le_distance k hs hk) hmin.1
    _ = w * pairDeviation m.ab k.ab + w * pairDeviation m.ac k.ac +
        w * pairDeviation m.bc k.bc := by simp only [pairDistance, Int.mul_add]
    _ ≤ m.weightedDistance k a b c := Int.add_le_add (Int.add_le_add h₁ h₂) h₃

/-- For every nonempty allowed set and nonnegative weights, the exact
weighted minimum is discrepancy times the cheapest allowed weight. -/
theorem CrossTable.weightedMinimum_attained (m : CrossTable) (hv : m.LocallyValid)
    (e : EditablePairs) (he : 0 < e.count)
    (a b c : Int) (ha : 0 ≤ a) (hb : 0 ≤ b) (hc : 0 ≤ c) :
    ∃ k : CrossTable, m.SameMargins k ∧ k.Possible ∧ m.RespectsMask k e ∧
      m.weightedDistance k a b c = e.minWeight a b c * m.discrepancy := by
  have hmin := e.minWeight_spec he a b c ha hb hc
  have hpos := m.discrepancy_nonneg
  rcases hmin.2.2.2.2 with hA | hB | hC
  · let k := m.correctingAllocation m.discrepancy 0 0
    have h := m.correctingAllocation_attains hv m.discrepancy 0 0 hpos (by omega) (by omega) (by omega)
    have hcoord := m.correctingAllocation_coordinates m.discrepancy 0 0 hpos (by omega) (by omega)
    change pairDeviation m.ab k.ab = m.discrepancy ∧ pairDeviation m.ac k.ac = 0 ∧
      pairDeviation m.bc k.bc = 0 at hcoord
    refine ⟨k, h.1, h.2.1, ?_, ?_⟩
    · refine ⟨?_, fun _ => hcoord.2.1, fun _ => hcoord.2.2⟩
      intro hf
      rw [hA.1] at hf
      contradiction
    · simp [weightedDistance, hcoord.1, hcoord.2.1, hcoord.2.2, hA.2]
  · let k := m.correctingAllocation 0 m.discrepancy 0
    have h := m.correctingAllocation_attains hv 0 m.discrepancy 0 (by omega) hpos (by omega) (by omega)
    have hcoord := m.correctingAllocation_coordinates 0 m.discrepancy 0 (by omega) hpos (by omega)
    change pairDeviation m.ab k.ab = 0 ∧ pairDeviation m.ac k.ac = m.discrepancy ∧
      pairDeviation m.bc k.bc = 0 at hcoord
    refine ⟨k, h.1, h.2.1, ?_, ?_⟩
    · refine ⟨fun _ => hcoord.1, ?_, fun _ => hcoord.2.2⟩
      intro hf
      rw [hB.1] at hf
      contradiction
    · simp [weightedDistance, hcoord.1, hcoord.2.1, hcoord.2.2, hB.2]
  · let k := m.correctingAllocation 0 0 m.discrepancy
    have h := m.correctingAllocation_attains hv 0 0 m.discrepancy (by omega) (by omega) hpos (by omega)
    have hcoord := m.correctingAllocation_coordinates 0 0 m.discrepancy (by omega) (by omega) hpos
    change pairDeviation m.ab k.ab = 0 ∧ pairDeviation m.ac k.ac = 0 ∧
      pairDeviation m.bc k.bc = m.discrepancy at hcoord
    refine ⟨k, h.1, h.2.1, ?_, ?_⟩
    · refine ⟨fun _ => hcoord.1, fun _ => hcoord.2.1, ?_⟩
      intro hf
      rw [hC.1] at hf
      contradiction
    · simp [weightedDistance, hcoord.1, hcoord.2.1, hcoord.2.2, hC.2]

theorem CrossTable.weightedMinimum (m : CrossTable) (hv : m.LocallyValid)
    (e : EditablePairs) (he : 0 < e.count)
    (a b c : Int) (ha : 0 ≤ a) (hb : 0 ≤ b) (hc : 0 ≤ c) :
    (∃ k : CrossTable, m.SameMargins k ∧ k.Possible ∧ m.RespectsMask k e ∧
      m.weightedDistance k a b c = e.minWeight a b c * m.discrepancy) ∧
    ∀ k : CrossTable, m.SameMargins k → k.Possible → m.RespectsMask k e →
      e.minWeight a b c * m.discrepancy ≤ m.weightedDistance k a b c :=
  ⟨m.weightedMinimum_attained hv e he a b c ha hb hc,
    fun k hs hk hm => m.weightedDistance_lower k e he a b c ha hb hc hs hk hm⟩

end FraudLib
