import FraudLib.CrossTable

/-!
# Exact distance to a compatible cross-table

A diagnosis about hypothetical aggregate summaries only. We never edit or
recommend editing source records. Fix the population and one-way margins.
For locally valid pair overlaps, the largest strict triangle violation
measures the least total absolute change among mathematically compatible
pair-overlap summaries. The construction provides hypothetical comparisons,
not evidence about which source value, if any, should be corrected.
-/

set_option autoImplicit false

namespace FraudLib

def CrossTable.excessA (m : CrossTable) : Int := m.ab + m.ac - m.bc - m.a
def CrossTable.excessB (m : CrossTable) : Int := m.ab + m.bc - m.ac - m.b
def CrossTable.excessC (m : CrossTable) : Int := m.ac + m.bc - m.ab - m.c
def CrossTable.excessN (m : CrossTable) : Int :=
  m.a + m.b + m.c - m.population - m.ab - m.ac - m.bc

/-- Nonnegative magnitude of the largest triangle-type violation. -/
def CrossTable.discrepancy (m : CrossTable) : Int :=
  max 0 (max m.excessA (max m.excessB (max m.excessC m.excessN)))

theorem CrossTable.discrepancy_nonneg (m : CrossTable) : 0 ≤ m.discrepancy := by
  unfold discrepancy
  omega

/-- Under local validity no two distinct global triangle inequalities
are strictly violated simultaneously. -/
theorem CrossTable.at_most_one_violation (m : CrossTable) (hv : m.LocallyValid) :
    ¬ (0 < m.excessA ∧ 0 < m.excessB) ∧
    ¬ (0 < m.excessA ∧ 0 < m.excessC) ∧
    ¬ (0 < m.excessA ∧ 0 < m.excessN) ∧
    ¬ (0 < m.excessB ∧ 0 < m.excessC) ∧
    ¬ (0 < m.excessB ∧ 0 < m.excessN) ∧
    ¬ (0 < m.excessC ∧ 0 < m.excessN) := by
  simp only [LocallyValid] at hv
  simp only [excessA, excessB, excessC, excessN]
  omega

theorem CrossTable.discrepancy_zero_iff (m : CrossTable) (hv : m.LocallyValid) :
    m.discrepancy = 0 ↔ m.Possible := by
  rw [m.possible_iff_triangles hv]
  simp only [discrepancy, excessA, excessB, excessC, excessN, Triangles]
  omega

set_option maxHeartbeats 1000000 in
/-- On locally valid input, the discrepancy is also the distance between
the lower and upper endpoints of the impossible triple-count interval. -/
theorem CrossTable.discrepancy_eq_interval_gap (m : CrossTable) (hv : m.LocallyValid) :
    m.discrepancy = max 0 (m.lower - m.upper) := by
  simp only [LocallyValid] at hv
  simp only [discrepancy, excessA, excessB, excessC, excessN, lower, upper]
  omega

/-- The four nonnegative-margin fields remain fixed in a comparison. -/
def CrossTable.SameMargins (m k : CrossTable) : Prop :=
  m.population = k.population ∧ m.a = k.a ∧ m.b = k.b ∧ m.c = k.c

/-- Absolute integer deviation, represented without saturating subtraction. -/
def pairDeviation (x y : Int) : Int := max (x - y) (y - x)

def CrossTable.pairDistance (m k : CrossTable) : Int :=
  pairDeviation m.ab k.ab + pairDeviation m.ac k.ac + pairDeviation m.bc k.bc

theorem CrossTable.triangles_of_possible (m : CrossTable) (hp : m.Possible) :
    m.Triangles := by
  have h := m.possible_iff.mp hp
  simp only [lower, upper, Int.max_le, Int.le_min] at h
  simp only [Triangles]
  omega

/-- Any compatible hypothetical comparison with fixed margins must pay
at least the original largest triangle violation in total pair deviation. -/
theorem CrossTable.discrepancy_le_distance (m k : CrossTable)
    (hs : m.SameMargins k) (hk : k.Possible) :
    m.discrepancy ≤ m.pairDistance k := by
  have ht := k.triangles_of_possible hk
  simp only [SameMargins] at hs
  simp only [Triangles] at ht
  simp only [discrepancy, excessA, excessB, excessC, excessN, pairDistance, pairDeviation]
  omega

/-- Allocate nonnegative directional changes to the three pair overlaps.
If a triangle violation is present, change each pair in its correcting
direction; the chosen magnitudes are supplied separately. -/
def CrossTable.correctingAllocation (m : CrossTable) (u v w : Int) : CrossTable :=
  if 0 < m.excessA then {m with ab := m.ab - u, ac := m.ac - v, bc := m.bc + w}
  else if 0 < m.excessB then {m with ab := m.ab - u, ac := m.ac + v, bc := m.bc - w}
  else if 0 < m.excessC then {m with ab := m.ab + u, ac := m.ac - v, bc := m.bc - w}
  else {m with ab := m.ab + u, ac := m.ac + v, bc := m.bc + w}

theorem CrossTable.correctingAllocation_sameMargins (m : CrossTable) (u v w : Int) :
    m.SameMargins (m.correctingAllocation u v w) := by
  unfold correctingAllocation
  split
  · simp [SameMargins]
  · split
    · simp [SameMargins]
    · split <;> simp [SameMargins]

set_option maxHeartbeats 1000000 in
/-- Every nonnegative correcting allocation of exactly the discrepancy
preserves local validity and satisfies the global triangle bounds. -/
theorem CrossTable.correctingAllocation_valid (m : CrossTable) (hv : m.LocallyValid)
    (u v w : Int) (hu : 0 ≤ u) (hw : 0 ≤ v) (hz : 0 ≤ w)
    (hbudget : u + v + w = m.discrepancy) :
    (m.correctingAllocation u v w).LocallyValid ∧
      (m.correctingAllocation u v w).Triangles := by
  simp only [LocallyValid] at hv
  by_cases hA : 0 < m.excessA
  · simp only [correctingAllocation, ite_eq_left hA, LocallyValid, Triangles]
    simp only [discrepancy, excessA, excessB, excessC, excessN] at hbudget hA
    omega
  · by_cases hB : 0 < m.excessB
    · simp only [correctingAllocation, ite_eq_right hA, ite_eq_left hB, LocallyValid, Triangles]
      simp only [discrepancy, excessA, excessB, excessC, excessN] at hbudget hA hB
      omega
    · by_cases hC : 0 < m.excessC
      · simp only [correctingAllocation, ite_eq_right hA, ite_eq_right hB, ite_eq_left hC, LocallyValid, Triangles]
        simp only [discrepancy, excessA, excessB, excessC, excessN] at hbudget hA hB hC
        omega
      · simp only [correctingAllocation, ite_eq_right hA, ite_eq_right hB, ite_eq_right hC, LocallyValid, Triangles]
        simp only [discrepancy, excessA, excessB, excessC, excessN] at hbudget hA hB hC
        omega

theorem CrossTable.correctingAllocation_distance (m : CrossTable)
    (u v w : Int) (hu : 0 ≤ u) (hv : 0 ≤ v) (hw : 0 ≤ w) :
    m.pairDistance (m.correctingAllocation u v w) = u + v + w := by
  unfold correctingAllocation
  split
  · simp only [pairDistance, pairDeviation]
    omega
  · split
    · simp only [pairDistance, pairDeviation]
      omega
    · split
      · simp only [pairDistance, pairDeviation]
        omega
      · simp only [pairDistance, pairDeviation]
        omega

/-- Constructive attainment with any nonnegative split of the exact bound. -/
theorem CrossTable.correctingAllocation_attains (m : CrossTable) (hv : m.LocallyValid)
    (u v w : Int) (hu : 0 ≤ u) (hw : 0 ≤ v) (hz : 0 ≤ w)
    (hbudget : u + v + w = m.discrepancy) :
    let k := m.correctingAllocation u v w
    m.SameMargins k ∧ k.Possible ∧ m.pairDistance k = m.discrepancy := by
  change m.SameMargins (m.correctingAllocation u v w) ∧
    (m.correctingAllocation u v w).Possible ∧
    m.pairDistance (m.correctingAllocation u v w) = m.discrepancy
  have h := m.correctingAllocation_valid hv u v w hu hw hz hbudget
  exact ⟨m.correctingAllocation_sameMargins u v w, ((m.correctingAllocation u v w).possible_iff_triangles h.1).mpr h.2,
    (m.correctingAllocation_distance u v w hu hw hz).trans hbudget⟩

/-- An exact attained least total deviation under fixed margins. -/
theorem CrossTable.minimum_distance (m : CrossTable) (hv : m.LocallyValid) :
    (∃ k : CrossTable, m.SameMargins k ∧ k.Possible ∧ m.pairDistance k = m.discrepancy) ∧
      ∀ k : CrossTable, m.SameMargins k → k.Possible → m.discrepancy ≤ m.pairDistance k := by
  refine ⟨?_, fun k hs hk => m.discrepancy_le_distance k hs hk⟩
  have hn := m.discrepancy_nonneg
  exact ⟨m.correctingAllocation m.discrepancy 0 0,
    m.correctingAllocation_attains hv m.discrepancy 0 0 hn (by omega) (by omega) (by omega)⟩

end FraudLib
