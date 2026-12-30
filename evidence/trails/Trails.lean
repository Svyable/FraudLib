import Init

/-! Closed intervals allow either tie convention. Source interpretation
and confidence interval methods are external to the arithmetic. -/
set_option autoImplicit false
namespace FraudLib.Trails

/-- Nonnegative x/n printed as k/scale, to the nearest unit. -/
abbrev Fits (x n k scale : Nat) : Prop :=
  0 < n ∧ 0 < scale ∧ 2*k*n ≤ 2*scale*x+n ∧ 2*scale*x ≤ (2*k+1)*n

/-- Two nonempty arms with positive control risk, crude ratio in hundredths. -/
abbrev RR (a n b m k : Nat) : Prop :=
  a ≤ n ∧ b ≤ m ∧ 0 < m ∧ Fits (a*m) (n*b) k 100

theorem rr_bounds {a n b m k : Nat} (h : RR a n b m k) :
    2*k*(n*b) ≤ 200*(a*m) + n*b ∧ 200*(a*m) ≤ (2*k+1)*(n*b) :=
  h.2.2.2.2.2

/-- No smaller population can rescue this percentage. -/
theorem exclude_subsets {x cap k scale : Nat}
    (h : (2*k+1)*cap < 2*scale*x) {n : Nat} (hn : n ≤ cap) :
    ¬ Fits x n k scale := by
  intro f
  exact (Nat.not_lt_of_ge (Nat.le_trans f.2.2.2 (Nat.mul_le_mul_left _ hn))) h

theorem advance_bp : RR 211 5569 257 5571 82 ∧ ¬ RR 211 5569 257 5571 33 := by decide
theorem hot_diabetes : RR 7 499 42 1002 33 ∧ ¬ RR 7 499 42 1002 82 := by decide

theorem accord_sensitivity (n m : Nat) (hn : 2362 ≤ n) (hm : m ≤ 2372) :
    ¬ RR 150 n 144 m 111 := by
  intro h
  have := (rr_bounds h).1
  omega

theorem accord_mortality : RR 150 2363 144 2371 105 := by decide
theorem accord_symptom : Fits 217 501 433 1000 ∧ ¬ Fits 217 501 443 1000 := by decide
theorem appendix_b10 : ¬ Fits 521 2363 2 100 ∧ ¬ Fits 551 2371 2 100 := by decide

theorem advance_glucose (n : Nat) :
    Fits 80 n 16 1000 ↔ 4849 ≤ n ∧ n ≤ 5161 := by
  unfold Fits
  omega

theorem visit_cap {n : Nat} (hn : n ≤ 4741) : ¬ Fits 80 n 16 1000 :=
  exclude_subsets (by decide) hn

theorem larger_population : Fits 80 5026 16 1000 := by decide

theorem overlap_split (x : Nat) : ¬ Fits x 558 734 1000 ∧ ¬ Fits x 395 753 1000 := by
  unfold Fits
  omega

theorem three_evaluations :
    Fits 1229 (3*558) 734 1000 ∧ Fits 892 (3*395) 753 1000 ∧
    Fits (1229+892) (3*953) 742 1000 := by decide

/-- Printed tenths v, hidden score x/(20*d). One rounding radius is d. -/
def Cells (d : Nat) : List Nat → List Nat → Prop
  | [], [] => True
  | v::vs, x::xs => 2*d*v ≤ x+d ∧ x ≤ 2*d*v+d ∧ Cells d vs xs
  | _, _ => False

theorem envelope {d : Nat} {vs xs : List Nat} (h : Cells d vs xs) :
    xs.length = vs.length ∧ 2*d*vs.sum ≤ xs.sum + vs.length*d ∧
    xs.sum ≤ 2*d*vs.sum + vs.length*d := by
  induction vs generalizing xs with
  | nil => cases xs <;> simp_all [Cells]
  | cons v vs ih =>
    cases xs with
    | nil => simp [Cells] at h
    | cons x xs =>
      simp only [Cells] at h
      obtain ⟨len,lo,hi⟩ := ih h.2.2
      simp only [List.length_cons, List.sum_cons, Nat.mul_add]
      rw [Nat.succ_mul vs.length]
      omega

/-- For any common positive resolution d, the 19 hidden class scores
of GtA average at least 13/190 points more than those of UA. The hypotheses
describe cell arithmetic, with no claim about a particular checkpoint. -/
theorem class_order {d : Nat} {a b xs ys : List Nat}
    (hx : Cells d a xs) (hy : Cells d b ys)
    (la : a.length = 19) (lb : b.length = 19)
    (sa : a.sum = 10239) (sb : b.sum = 10207) :
    ys.sum + 26*d ≤ xs.sum := by
  have l := (envelope hx).2.1
  have u := (envelope hy).2.2
  rw [la, sa] at l
  rw [lb, sb] at u
  omega

end FraudLib.Trails
