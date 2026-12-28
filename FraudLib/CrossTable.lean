import Std

/-!
# F004. Exact compatibility of three binary cross-tables

Only a stipulated common population size and integer aggregate counts are
modeled. No records are reconstructed, attributed, altered or adjudicated.
A nonnegative hypothetical histogram certifies mathematical possibility, not
authenticity; contradictory bounds refute compatibility under the assumptions.

The classical binary marginal-polytope triangle feasibility inequalities are
presented in Wainwright and Jordan (2008), *Graphical Models, Exponential
Families, and Variational Inference*, Example 42, (8.38a–d), author report
https://statistics.berkeley.edu/tech-reports/649.

The general local-to-global gluing problem and its limitations are discussed
in Atserias and Kolaitis, ICDT 2026, DOI 10.4230/LIPIcs.ICDT.2026.16, and the
Svyable/500 finite-measure gluing developments
https://github.com/Svyable/500/pull/544 and https://github.com/Svyable/500/pull/547. This independent
three-binary-variable specialization uses only exact integer arithmetic;
it neither duplicates the general gluing theorem nor claims mathematical
priority.
-/

set_option autoImplicit false

namespace FraudLib

/-- Counts on a declared common population. Signed integers prevent
silent truncation in inconsistent input arithmetic. -/
structure CrossTable where
  population : Int
  a : Int
  b : Int
  c : Int
  ab : Int
  ac : Int
  bc : Int
  deriving Repr, DecidableEq

/-- Eight mutually exclusive aggregate cells in 111, 110, 101, 011,
100, 010, 001, 000 order. Not a list of individual records. -/
structure BinaryHistogram where
  abc : Int
  abOnly : Int
  acOnly : Int
  bcOnly : Int
  aOnly : Int
  bOnly : Int
  cOnly : Int
  none : Int
  deriving Repr, DecidableEq

def BinaryHistogram.Nonnegative (h : BinaryHistogram) : Prop :=
  0 ≤ h.abc ∧ 0 ≤ h.abOnly ∧ 0 ≤ h.acOnly ∧ 0 ≤ h.bcOnly ∧
  0 ≤ h.aOnly ∧ 0 ≤ h.bOnly ∧ 0 ≤ h.cOnly ∧ 0 ≤ h.none

def CrossTable.Matches (m : CrossTable) (h : BinaryHistogram) : Prop :=
  h.abc + h.abOnly + h.acOnly + h.bcOnly + h.aOnly + h.bOnly + h.cOnly + h.none =
    m.population ∧
  h.abc + h.abOnly + h.acOnly + h.aOnly = m.a ∧
  h.abc + h.abOnly + h.bcOnly + h.bOnly = m.b ∧
  h.abc + h.acOnly + h.bcOnly + h.cOnly = m.c ∧
  h.abc + h.abOnly = m.ab ∧ h.abc + h.acOnly = m.ac ∧ h.abc + h.bcOnly = m.bc

def CrossTable.Possible (m : CrossTable) : Prop :=
  ∃ h : BinaryHistogram, h.Nonnegative ∧ m.Matches h

/-- The exact lower bound on the common three-way intersection. -/
def CrossTable.lower (m : CrossTable) : Int :=
  max 0 (max (m.ab + m.ac - m.a) (max (m.ab + m.bc - m.b) (m.ac + m.bc - m.c)))

/-- The exact upper bound on the common three-way intersection. -/
def CrossTable.upper (m : CrossTable) : Int :=
  min m.ab (min m.ac (min m.bc (m.population - m.a - m.b - m.c + m.ab + m.ac + m.bc)))

/-- The signed candidate histogram supplied by a proposed triple count.
Negative cells are contradictions, never silently saturated to zero. -/
def CrossTable.histogramFor (m : CrossTable) (t : Int) : BinaryHistogram :=
  ⟨t, m.ab - t, m.ac - t, m.bc - t,
    m.a - m.ab - m.ac + t, m.b - m.ab - m.bc + t,
    m.c - m.ac - m.bc + t, m.population - m.a - m.b - m.c + m.ab + m.ac + m.bc - t⟩

/-- The constructed cells always match the signed aggregate equations. -/
theorem CrossTable.histogramFor_matches (m : CrossTable) (t : Int) :
    m.Matches (m.histogramFor t) := by
  simp only [Matches, histogramFor]
  omega

/-- Nonnegativity is exactly the closed integer interval for the triple. -/
theorem CrossTable.histogramFor_nonnegative_iff (m : CrossTable) (t : Int) :
    (m.histogramFor t).Nonnegative ↔ m.lower ≤ t ∧ t ≤ m.upper := by
  simp only [BinaryHistogram.Nonnegative, histogramFor, lower, upper, Int.max_le, Int.le_min]
  omega

/-- Every nonnegative matching histogram has its triple in the interval. -/
theorem CrossTable.bounds_of_histogram (m : CrossTable) (h : BinaryHistogram)
    (hn : h.Nonnegative) (hm : m.Matches h) :
    m.lower ≤ h.abc ∧ h.abc ≤ m.upper := by
  simp only [BinaryHistogram.Nonnegative] at hn
  simp only [Matches] at hm
  simp only [lower, upper, Int.max_le, Int.le_min]
  omega

/-- Exact possible triple counts, including an explicit witness for every
integer in the interval. -/
theorem CrossTable.triple_iff (m : CrossTable) (t : Int) :
    (∃ h : BinaryHistogram, h.Nonnegative ∧ m.Matches h ∧ h.abc = t) ↔
      m.lower ≤ t ∧ t ≤ m.upper := by
  constructor
  · rintro ⟨h, hn, hm, ht⟩
    have hb := m.bounds_of_histogram h hn hm
    rw [ht] at hb
    exact hb
  · intro ht
    exact ⟨m.histogramFor t, (m.histogramFor_nonnegative_iff t).mpr ht,
      m.histogramFor_matches t, rfl⟩

/-- A common nonnegative integer histogram exists iff the interval is nonempty. -/
theorem CrossTable.possible_iff (m : CrossTable) :
    m.Possible ↔ m.lower ≤ m.upper := by
  constructor
  · rintro ⟨h, hn, hm⟩
    have hb := m.bounds_of_histogram h hn hm
    omega
  · intro h
    exact ⟨m.histogramFor m.lower, (m.histogramFor_nonnegative_iff m.lower).mpr ⟨by omega, h⟩,
      m.histogramFor_matches m.lower⟩

/-- Constant-size exact checker, using no enumeration of individual records. -/
def CrossTable.check (m : CrossTable) : Bool := decide (m.lower ≤ m.upper)

/-- A hypothetical aggregate witness when accepted, or no witness when rejected. -/
def CrossTable.witness (m : CrossTable) : Option BinaryHistogram :=
  if m.check then some (m.histogramFor m.lower) else none

theorem CrossTable.check_eq_true_iff (m : CrossTable) :
    m.check = true ↔ m.Possible := by
  rw [m.possible_iff]
  simp [check]

theorem CrossTable.accepted_witness (m : CrossTable) (hc : m.check = true) :
    m.witness = some (m.histogramFor m.lower) ∧
      (m.histogramFor m.lower).Nonnegative ∧ m.Matches (m.histogramFor m.lower) := by
  have h := m.possible_iff.mp (m.check_eq_true_iff.mp hc)
  exact ⟨by simp [witness, hc], (m.histogramFor_nonnegative_iff m.lower).mpr ⟨by omega, h⟩,
    m.histogramFor_matches m.lower⟩

theorem CrossTable.rejected_impossible (m : CrossTable) (hc : m.check = false) :
    m.witness = none ∧ ¬ m.Possible := by
  refine ⟨by simp [witness, hc], ?_⟩
  intro hp
  have ht := m.check_eq_true_iff.mpr hp
  rw [hc] at ht
  contradiction

/-- Local validity of all three binary two-way tables. This does not imply
common-population compatibility. -/
def CrossTable.LocallyValid (m : CrossTable) : Prop :=
  0 ≤ m.a ∧ m.a ≤ m.population ∧
  0 ≤ m.b ∧ m.b ≤ m.population ∧
  0 ≤ m.c ∧ m.c ≤ m.population ∧
  0 ≤ m.ab ∧ m.ab ≤ m.a ∧ m.ab ≤ m.b ∧ m.a + m.b - m.population ≤ m.ab ∧
  0 ≤ m.ac ∧ m.ac ≤ m.a ∧ m.ac ≤ m.c ∧ m.a + m.c - m.population ≤ m.ac ∧
  0 ≤ m.bc ∧ m.bc ≤ m.b ∧ m.bc ≤ m.c ∧ m.b + m.c - m.population ≤ m.bc

/-- The four additional triangle-type conditions not supplied by pairwise local validity. -/
def CrossTable.Triangles (m : CrossTable) : Prop :=
  m.ab + m.ac - m.bc ≤ m.a ∧ m.ab + m.bc - m.ac ≤ m.b ∧
  m.ac + m.bc - m.ab ≤ m.c ∧ m.a + m.b + m.c - m.population ≤ m.ab + m.ac + m.bc

theorem CrossTable.possible_iff_triangles (m : CrossTable) (hv : m.LocallyValid) :
    m.Possible ↔ m.Triangles := by
  rw [m.possible_iff]
  simp only [LocallyValid] at hv
  simp only [lower, upper, Int.max_le, Int.le_min, Triangles]
  omega

end FraudLib
