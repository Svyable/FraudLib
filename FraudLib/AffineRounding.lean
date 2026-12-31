import Std
import FraudLib.Simultaneous

/-!
# Exact affine compatibility with closed rounding intervals

An original finite rational certificate, motivated by the ordered affine
least-squares verification in The-Metascience-Observatory/
metascience-observatory-rng-detector revision
ad37d5738fd808af2409326741f5bb43f1b09da0 (Apache-2.0),
`rngdetect/match/affine.py` and `rngdetect/match/ordered.py`.
No donor code is reproduced.

An observation specifies x and a conservative closed interval [lo, hi] for
a transformed value. This check concerns only geometric compatibility
with one candidate sequence and a common affine map, not authenticity,
provenance, independence, intent, or the significance of searching many
candidates. Closed endpoints deliberately include ties. A separate
calibration is needed before using matches as a statistical alarm.

An independent exact-integer exploratory comparison with polygon-vertex
feasibility on 14,425 synthetic inputs (length 0–3, x in {-1,0,1}, centre
in {-1,0,1,2}, tolerance 0 or 1) found 8,209 feasible inputs, 10,944 repeated-abscissa
instances across the entire cohort, and zero
classification mismatches. This cross-check is not a Lean proof.
-/

set_option autoImplicit false

namespace FraudLib.AffineRounding

structure Observation where
  x : Rat
  lo : Rat
  hi : Rat
  deriving DecidableEq

def Fits (rs : List Observation) (a b : Rat) : Prop :=
  ∀ r ∈ rs, r.lo ≤ a + b*r.x ∧ a + b*r.x ≤ r.hi

private theorem greatest (a : Rat) (xs : List Rat) :
    ∃ m ∈ a :: xs, ∀ x ∈ a :: xs, x ≤ m := by
  induction xs generalizing a with
  | nil =>
    refine ⟨a, by simp, ?_⟩
    intro x hx
    simp at hx
    rw [hx]
    exact Rat.le_refl
  | cons x xs ih =>
    obtain ⟨m, hm, hmax⟩ := ih x
    by_cases h : a ≤ m
    · refine ⟨m, List.mem_cons_of_mem a hm, ?_⟩
      intro y hy
      rcases List.mem_cons.mp hy with rfl|hy
      · exact h
      · exact hmax y hy
    · refine ⟨a, by simp, ?_⟩
      intro y hy
      rcases List.mem_cons.mp hy with rfl|hy
      · exact Rat.le_refl
      · exact Rat.le_trans (hmax y hy) (Rat.le_of_lt (Rat.not_le.mp h))

private theorem least (a : Rat) (xs : List Rat) :
    ∃ m ∈ a :: xs, ∀ x ∈ a :: xs, m ≤ x := by
  induction xs generalizing a with
  | nil =>
    refine ⟨a, by simp, ?_⟩
    intro x hx
    simp at hx
    rw [hx]
    exact Rat.le_refl
  | cons x xs ih =>
    obtain ⟨m, hm, hmin⟩ := ih x
    by_cases h : m ≤ a
    · refine ⟨m, List.mem_cons_of_mem a hm, ?_⟩
      intro y hy
      rcases List.mem_cons.mp hy with rfl|hy
      · exact h
      · exact hmin y hy
    · refine ⟨a, by simp, ?_⟩
      intro y hy
      rcases List.mem_cons.mp hy with rfl|hy
      · exact Rat.le_refl
      · exact Rat.le_trans (Rat.le_of_lt (Rat.not_le.mp h)) (hmin y hy)

/-- Intersection of any finite lists of lower and upper rational cuts.
Either list may be empty, including the unconstrained case. -/
theorem between_iff (L U : List Rat) :
    (∃ t : Rat, (∀ l ∈ L, l ≤ t) ∧ (∀ u ∈ U, t ≤ u)) ↔
      ∀ l ∈ L, ∀ u ∈ U, l ≤ u := by
  constructor
  · rintro ⟨t, hl, hu⟩ l hL u hU
    exact Rat.le_trans (hl l hL) (hu u hU)
  · intro h
    cases L with
    | nil =>
      cases U with
      | nil => exact ⟨0, by simp, by simp⟩
      | cons u us =>
        obtain ⟨m, _, hm⟩ := least u us
        exact ⟨m, by simp, hm⟩
    | cons l ls =>
      obtain ⟨m, hm, hmax⟩ := greatest l ls
      exact ⟨m, hmax, fun u hu => h m hm u hu⟩

/-- For fixed slope, the intercept can be eliminated exactly. -/
theorem fixed_slope_iff (rs : List Observation) (b : Rat) :
    (∃ a, Fits rs a b) ↔ ∀ r ∈ rs, ∀ s ∈ rs, r.lo - b*r.x ≤ s.hi - b*s.x := by
  constructor
  · rintro ⟨a, h⟩ r hr s hs
    exact Rat.le_trans (Rat.le_add_iff_sub_le.mp (h r hr).1)
      (Rat.add_le_iff_le_sub.mp (h s hs).2)
  · intro h
    let L := rs.map (fun r => r.lo - b*r.x)
    let U := rs.map (fun r => r.hi - b*r.x)
    have hLU : ∀ l ∈ L, ∀ u ∈ U, l ≤ u := by
      intro l hl u hu
      obtain ⟨r, hr, rfl⟩ := List.mem_map.mp hl
      obtain ⟨s, hs, rfl⟩ := List.mem_map.mp hu
      exact h r hr s hs
    obtain ⟨a, hl, hu⟩ := (between_iff L U).mpr hLU
    refine ⟨a, fun r hr => ⟨?_, ?_⟩⟩
    · exact Rat.le_add_iff_sub_le.mpr (hl _ (List.mem_map_of_mem hr))
    · exact Rat.add_le_iff_le_sub.mpr (hu _ (List.mem_map_of_mem hr))

/-- Each ordered pair contributes d = x_i - x_j and c = lo_i - hi_j,
encoding c ≤ b*d. Both orientations, and the diagonal, are retained. -/
def constraints (rs : List Observation) : List (Rat × Rat) :=
  rs.flatMap (fun r => rs.map (fun s => (r.x-s.x, r.lo-s.hi)))

private theorem pair_iff (r s : Observation) (b : Rat) :
    r.lo - b*r.x ≤ s.hi - b*s.x ↔ r.lo - s.hi ≤ b*(r.x-s.x) := by
  have hm : b*(r.x-s.x) = b*r.x - b*s.x := by
    rw [Rat.sub_eq_add_neg, Rat.mul_add, Rat.mul_neg, ← Rat.sub_eq_add_neg]
  rw [hm, Rat.sub_right_le_iff_le_add, Rat.sub_right_le_iff_le_add]
  have e : s.hi - b*s.x + b*r.x = b*r.x - b*s.x + s.hi := by
    simp only [Rat.sub_eq_add_neg]
    rw [Rat.add_comm s.hi (-(b*s.x)), Rat.add_assoc (-(b*s.x)) s.hi (b*r.x),
      Rat.add_comm s.hi (b*r.x), ← Rat.add_assoc (-(b*s.x)) (b*r.x) s.hi,
      Rat.add_comm (-(b*s.x)) (b*r.x)]
  rw [e]

theorem slope_constraints_iff (rs : List Observation) (b : Rat) :
    (∃ a, Fits rs a b) ↔ ∀ p ∈ constraints rs, p.2 ≤ b*p.1 := by
  rw [fixed_slope_iff]
  constructor
  · intro h p hp
    obtain ⟨r, hr, hp'⟩ := List.mem_flatMap.mp hp
    obtain ⟨s, hs, rfl⟩ := List.mem_map.mp hp'
    exact (pair_iff r s b).mp (h r hr s hs)
  · intro h r hr s hs
    apply (pair_iff r s b).mpr
    exact h _ (List.mem_flatMap.mpr ⟨r, hr, List.mem_map_of_mem hs⟩)

private theorem ratio_le_iff {c d b : Rat} (hd : 0 < d) : c/d ≤ b ↔ c ≤ b*d := by
  have nz : d ≠ 0 := by
    intro e
    rw [e] at hd
    exact (by decide : ¬ (0 : Rat) < 0) hd
  constructor
  · intro h
    have e := Rat.mul_le_mul_of_nonneg_right h (Rat.le_of_lt hd)
    rwa [Rat.div_mul_cancel nz] at e
  · intro h
    apply Rat.le_of_mul_le_mul_right (c := d) _ hd
    rw [Rat.div_mul_cancel nz]
    exact h

private theorem le_ratio_iff {c d b : Rat} (hd : 0 < d) : b ≤ c/d ↔ b*d ≤ c := by
  have nz : d ≠ 0 := by
    intro e
    rw [e] at hd
    exact (by decide : ¬ (0 : Rat) < 0) hd
  constructor
  · intro h
    have e := Rat.mul_le_mul_of_nonneg_right h (Rat.le_of_lt hd)
    rwa [Rat.div_mul_cancel nz] at e
  · intro h
    apply Rat.le_of_mul_le_mul_right (c := d) _ hd
    rw [Rat.div_mul_cancel nz]
    exact h

private theorem negative_cut {c d b : Rat} (hd : d < 0) :
    b ≤ (-c)/(-d) ↔ c ≤ b*d := by
  have hn : 0 < -d := by simpa using Rat.neg_lt_neg hd
  rw [le_ratio_iff hn, Rat.mul_neg, Rat.neg_le_neg_iff]

def lowerCuts (C : List (Rat × Rat)) : List Rat :=
  C.filterMap (fun p => if 0 < p.1 then some (p.2/p.1) else none)

def upperCuts (C : List (Rat × Rat)) : List Rat :=
  C.filterMap (fun p => if p.1 < 0 then some ((-p.2)/(-p.1)) else none)

def ZeroOK (C : List (Rat × Rat)) : Prop :=
  ∀ p ∈ C, p.1 = 0 → p.2 ≤ 0

/-- Exact slope interval: equal abscissas provide separate compatibility
constraints; positive and negative differences bound opposite sides. -/
theorem cuts_iff (C : List (Rat × Rat)) (b : Rat) :
    (∀ p ∈ C, p.2 ≤ b*p.1) ↔
      ZeroOK C ∧ (∀ l ∈ lowerCuts C, l ≤ b) ∧ (∀ u ∈ upperCuts C, b ≤ u) := by
  constructor
  · intro h
    refine ⟨?_, ?_, ?_⟩
    · intro p hp hz
      have e := h p hp
      simpa only [hz, Rat.mul_zero] using e
    · intro l hl
      obtain ⟨p, hp, e⟩ := List.mem_filterMap.mp hl
      change (if 0 < p.1 then some (p.2/p.1) else none) = some l at e
      split at e
      · rename_i hd
        have eq : p.2/p.1 = l := Option.some.inj e
        rw [← eq]
        exact (ratio_le_iff hd).mpr (h p hp)
      · contradiction
    · intro u hu
      obtain ⟨p, hp, e⟩ := List.mem_filterMap.mp hu
      change (if p.1 < 0 then some ((-p.2)/(-p.1)) else none) = some u at e
      split at e
      · rename_i hd
        have eq : (-p.2)/(-p.1) = u := Option.some.inj e
        rw [← eq]
        exact (negative_cut hd).mpr (h p hp)
      · contradiction
  · rintro ⟨hz, hl, hu⟩ p hp
    by_cases pos : 0 < p.1
    · apply (ratio_le_iff pos).mp
      apply hl
      exact List.mem_filterMap.mpr ⟨p, hp, by simp [pos]⟩
    · by_cases neg : p.1 < 0
      · apply (negative_cut neg).mp
        apply hu
        exact List.mem_filterMap.mpr ⟨p, hp, by simp [neg]⟩
      · have z : p.1 = 0 := Rat.le_antisymm (Rat.not_lt.mp pos) (Rat.not_lt.mp neg)
        have hz' := hz p hp z
        simpa only [z, Rat.mul_zero] using hz'

/-- The finite cut test is sufficient as well as necessary. -/
theorem feasible_iff (rs : List Observation) :
    (∃ a b, Fits rs a b) ↔
      ZeroOK (constraints rs) ∧
        ∀ l ∈ lowerCuts (constraints rs), ∀ u ∈ upperCuts (constraints rs), l ≤ u := by
  constructor
  · rintro ⟨a,b,h⟩
    obtain ⟨hz,hl,hu⟩ := (cuts_iff _ b).mp ((slope_constraints_iff rs b).mp ⟨a,h⟩)
    exact ⟨hz, fun l hL u hU => Rat.le_trans (hl l hL) (hu u hU)⟩
  · rintro ⟨hz,h⟩
    obtain ⟨b,hl,hu⟩ := (between_iff _ _).mpr h
    obtain ⟨a,ha⟩ := (slope_constraints_iff rs b).mpr ((cuts_iff _ b).mpr ⟨hz,hl,hu⟩)
    exact ⟨a,b,ha⟩

/-- Lower-endpoint attainment whenever a lower cut exists. -/
theorem attain_lower (rs : List Observation) (h : ∃ a b, Fits rs a b)
    (hne : lowerCuts (constraints rs) ≠ []) :
    ∃ b ∈ lowerCuts (constraints rs), (∀ l ∈ lowerCuts (constraints rs), l ≤ b) ∧
      ∃ a, Fits rs a b := by
  have hf := (feasible_iff rs).mp h
  obtain ⟨l,ls,he⟩ := List.exists_cons_of_ne_nil hne
  obtain ⟨b,hb,hm⟩ := greatest l ls
  have hb' : b ∈ lowerCuts (constraints rs) := by rw [he]; exact hb
  have hm' : ∀ l ∈ lowerCuts (constraints rs), l ≤ b := by rw [he]; exact hm
  exact ⟨b,hb',hm',(slope_constraints_iff rs b).mpr
    ((cuts_iff _ b).mpr ⟨hf.1,hm',fun u hu => hf.2 b hb' u hu⟩)⟩

/-- Upper-endpoint attainment whenever an upper cut exists. -/
theorem attain_upper (rs : List Observation) (h : ∃ a b, Fits rs a b)
    (hne : upperCuts (constraints rs) ≠ []) :
    ∃ b ∈ upperCuts (constraints rs), (∀ u ∈ upperCuts (constraints rs), b ≤ u) ∧
      ∃ a, Fits rs a b := by
  have hf := (feasible_iff rs).mp h
  obtain ⟨u,us,he⟩ := List.exists_cons_of_ne_nil hne
  obtain ⟨b,hb,hm⟩ := least u us
  have hb' : b ∈ upperCuts (constraints rs) := by rw [he]; exact hb
  have hm' : ∀ u ∈ upperCuts (constraints rs), b ≤ u := by rw [he]; exact hm
  exact ⟨b,hb',hm',(slope_constraints_iff rs b).mpr
    ((cuts_iff _ b).mpr ⟨hf.1,fun l hl => hf.2 l hl b hb',hm'⟩)⟩

/-- An executable exact match bit; dependent statistical screening is a
separate layer, and no statistical false-alarm cap follows from this bit. -/
def compatible (rs : List Observation) : Bool :=
  decide ((∀ p ∈ constraints rs, p.1 = 0 → p.2 ≤ 0) ∧
    ∀ l ∈ lowerCuts (constraints rs), ∀ u ∈ upperCuts (constraints rs), l ≤ u)

theorem compatible_iff (rs : List Observation) :
    compatible rs = true ↔ ∃ a b, Fits rs a b := by
  simp only [compatible, decide_eq_true_eq]
  exact (feasible_iff rs).symm

theorem empty_fit : ∃ a b, Fits [] a b := ⟨0,0,by simp [Fits]⟩

theorem singleton_fit_iff (r : Observation) :
    (∃ a b, Fits [r] a b) ↔ r.lo ≤ r.hi := by
  constructor
  · rintro ⟨a,b,h⟩
    exact Rat.le_trans (h r (by simp)).1 (h r (by simp)).2
  · intro h
    refine ⟨r.lo,0,?_⟩
    intro s hs
    have e : s = r := by simpa using hs
    subst s
    rw [Rat.zero_mul, Rat.add_zero]
    exact ⟨Rat.le_refl,h⟩

/-- Synthetic observed values 0,0,20 with closed tolerance-six intervals. -/
def toy : List Observation := [⟨0,-6,6⟩,⟨1,-6,6⟩,⟨2,14,26⟩]

theorem toy_exact_fit : Fits toy (-5) 10 := by
  unfold Fits
  decide +kernel

/-- The ordinary least-squares slope 10 and intercept -10/3 fail the
maximum residual test on this toy. This is not a measured error rate. -/
theorem toy_ls_failure : ¬ Fits toy ((-10 : Rat)/3) 10 := by
  unfold Fits
  decide +kernel

theorem toy_ls_normal_equations :
    ((-10 : Rat)/3 - 0) + ((-10 : Rat)/3 + 10 - 0) +
      ((-10 : Rat)/3 + 20 - 20) = 0 ∧
    0*((-10 : Rat)/3 - 0) + ((-10 : Rat)/3 + 10 - 0) +
      2*((-10 : Rat)/3 + 20 - 20) = 0 := by decide +kernel

theorem incompatible_exact : compatible [⟨0,0,0⟩,⟨1,0,0⟩,⟨2,20,20⟩] = false := by decide +kernel

theorem repeated_x_failure : compatible [⟨1,1,2⟩,⟨1,3,4⟩] = false := by decide +kernel

/-- A match flag can enter the existing #75 simultaneous-alarm budget,
but the supplied null cap is a hypothesis, not inferred from geometry. -/
def matchFlag (rows : Nat → List Observation) (i : Nat) : Nat :=
  if compatible (rows i) then 1 else 0

theorem calibrated_add (N cap : Nat) (rows : Nat → List Observation)
    {bs : List Nat} {f : Nat → Nat}
    (budget : Simultaneous.total (matchFlag rows) N ≤ cap)
    (tail : Simultaneous.Panel N bs f) :
    Simultaneous.Panel N (cap :: bs) (fun i => f i + matchFlag rows i) := by
  exact Simultaneous.Panel.add _ (fun i _ => by unfold matchFlag; split <;> decide)
    budget tail

end FraudLib.AffineRounding
