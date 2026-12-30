import FraudLib.CountConsistency

/-!
# Positive predictive value for a specified review outcome (F008)

Let p/n be prevalence of the target, s/r sensitivity and f/r the false
positive rate, with n,r positive, p ≤ n and s,f ≤ r. The common rate
scale r cancels. All masses use denominator n*r. The target can be an
independently verified discrepancy under a chosen protocol. These are
model inputs, with no implication about provenance or intent.

A target a/b uses b > 0 and a ≤ b. A zero mass of flags gives no PPV,
including when a = 0. The algebra below often works under weaker
conditions than the probability interpretation.
-/

set_option autoImplicit false

namespace FraudLib.PredictiveValue

def flags (n p s f : Nat) : Nat := p * s + (n - p) * f

/-- Comparison by exact cross multiplication, guarded against a zero denominator. -/
abbrev Meets (n p s f a b : Nat) : Prop :=
  0 < b ∧ a ≤ b ∧ 0 < flags n p s f ∧ a * flags n p s f ≤ b * (p * s)

theorem flags_zero_iff (n p s f : Nat) :
    flags n p s f = 0 ↔ (p = 0 ∨ s = 0) ∧ (n ≤ p ∨ f = 0) := by
  rw [flags, Nat.add_eq_zero_iff, Nat.mul_eq_zero, Nat.mul_eq_zero, Nat.sub_eq_zero_iff_le]

theorem undefined_fails {n p s f : Nat} (h : flags n p s f = 0) (a b : Nat) :
    ¬ Meets n p s f a b := by
  intro hm
  exact (Nat.ne_of_gt hm.2.2.1) h

/-- Equal conditional flag rates leave prevalence unchanged when flags exist. -/
theorem no_skill {n p : Nat} (hp : p ≤ n) (s : Nat) :
    n * (p * s) = p * flags n p s s := by
  unfold flags
  rw [← Nat.add_mul, Nat.add_sub_of_le hp, Nat.mul_left_comm n p s]

/-- The exact tradeoff between false positives and true positives. -/
theorem tradeoff {n p s f a b : Nat} (hab : a ≤ b) :
    a * flags n p s f ≤ b * (p * s) ↔
      (n - p) * (a * f) ≤ p * ((b - a) * s) := by
  have he : b * (p * s) = a * (p * s) + (b - a) * (p * s) := by
    rw [← Nat.add_mul, Nat.add_sub_of_le hab]
  unfold flags
  rw [he, Nat.mul_add, Nat.mul_left_comm a (n - p) f,
    Nat.mul_left_comm (b - a) p s]
  omega

def weight (s f a b : Nat) : Nat := (b - a) * s + a * f

/-- This form works even when the inverse problem has a zero coefficient. -/
theorem linear_iff {n p s f a b : Nat} (hp : p ≤ n) (hab : a ≤ b) :
    a * flags n p s f ≤ b * (p * s) ↔
      n * (a * f) ≤ p * weight s f a b := by
  have he : n * (a * f) = p * (a * f) + (n - p) * (a * f) := by
    rw [← Nat.add_mul, Nat.add_sub_of_le hp]
  rw [tradeoff hab, he, weight, Nat.mul_add p]
  omega

theorem zero_weight {n p s f a b : Nat} (hp : p ≤ n) (hb : 0 < b)
    (hab : a ≤ b) (hz : weight s f a b = 0) :
    Meets n p s f a b ↔ 0 < flags n p s f := by
  have hf : a * f = 0 := by unfold weight at hz; omega
  refine ⟨fun h => h.2.2.1, fun h => ⟨hb, hab, h, (linear_iff hp hab).2 ?_⟩⟩
  rw [hf, Nat.mul_zero]
  exact Nat.zero_le _

/-- Invoke with positive weight. The result is a number of prevalence units. -/
def cutoff (n s f a b : Nat) : Nat :=
  ceilDiv (n * (a * f)) (weight s f a b)

theorem cutoff_iff {n p s f a b : Nat} (hp : p ≤ n) (hb : 0 < b)
    (hab : a ≤ b) (hw : 0 < weight s f a b) :
    Meets n p s f a b ↔ 0 < flags n p s f ∧ cutoff n s f a b ≤ p := by
  unfold Meets cutoff
  rw [linear_iff hp hab, ceilDiv_le_iff _ _ _ hw]
  exact ⟨fun h => h.2.2, fun h => ⟨hb, hab, h⟩⟩

theorem cutoff_le {n s f a b : Nat} (hw : 0 < weight s f a b) :
    cutoff n s f a b ≤ n := by
  apply (ceilDiv_le_iff _ _ _ hw).2
  exact Nat.mul_le_mul_left n (Nat.le_add_left _ _)

/-- Positive conditional rates give a genuinely attained minimum, including
when the requested precision is zero or one. -/
theorem minimum {n s f a b : Nat} (hn : 0 < n) (hs : 0 < s) (hf : 0 < f)
    (hb : 0 < b) (hab : a ≤ b) :
    cutoff n s f a b ≤ n ∧ Meets n (cutoff n s f a b) s f a b ∧
    ∀ p ≤ n, Meets n p s f a b → cutoff n s f a b ≤ p := by
  have hw : 0 < weight s f a b := by
    unfold weight
    by_cases ha : a = 0
    · have h := Nat.mul_pos (show 0 < b - a by omega) hs
      omega
    · have h := Nat.mul_pos (show 0 < a by omega) hf
      omega
  have hc : cutoff n s f a b ≤ n := cutoff_le hw
  have hpos (p : Nat) : 0 < flags n p s f := by
    apply Nat.pos_of_ne_zero
    simp only [Ne, flags_zero_iff]
    omega
  exact ⟨hc, (cutoff_iff hc hb hab hw).2 ⟨hpos _, Nat.le_refl _⟩,
    fun _ hp hm => ((cutoff_iff hp hb hab hw).1 hm).2⟩

/-- On a closed integer box all models must have positive flag mass and
meet the target. Three corners suffice. The first two rule out undefined
precision. The third maximizes the adverse tradeoff, including equality. -/
theorem box_iff {n pl pu sl su fl fu a b : Nat}
    (hp : pl ≤ pu) (hs : sl ≤ su) (hf : fl ≤ fu) :
    (∀ p s f, pl ≤ p → p ≤ pu → sl ≤ s → s ≤ su → fl ≤ f → f ≤ fu →
      Meets n p s f a b) ↔
      0 < flags n pl sl fl ∧ 0 < flags n pu sl fl ∧ Meets n pl sl fu a b := by
  constructor
  · intro h
    exact ⟨(h pl sl fl (Nat.le_refl _) hp (Nat.le_refl _) hs (Nat.le_refl _) hf).2.2.1,
      (h pu sl fl hp (Nat.le_refl _) (Nat.le_refl _) hs (Nat.le_refl _) hf).2.2.1,
      h pl sl fu (Nat.le_refl _) hp (Nat.le_refl _) hs hf (Nat.le_refl _)⟩
  · rintro ⟨hl, hu, hb, hab, _, hm⟩ p s f hlp hpu hls _ hlf hfu
    have hpos : 0 < flags n p s f := by
      have h1 := Nat.ne_of_gt hl
      have h2 := Nat.ne_of_gt hu
      apply Nat.pos_of_ne_zero
      simp only [Ne, flags_zero_iff] at h1 h2 ⊢
      omega
    refine ⟨hb, hab, hpos, (tradeoff hab).2 ?_⟩
    have hleft := Nat.mul_le_mul (show n - p ≤ n - pl by omega)
      (Nat.mul_le_mul_left a hfu)
    have hright := Nat.mul_le_mul hlp (Nat.mul_le_mul_left (b - a) hls)
    exact Nat.le_trans hleft (Nat.le_trans ((tradeoff hab).1 hm) hright)

-- Synthetic controls, each using a common conditional rate scale of 100.
theorem rare_target :
    flags 1000 1 99 1 = 1098 ∧ ¬ Meets 1000 1 99 1 1 2 := by decide

theorem half_precision_boundary :
    cutoff 1000 99 1 1 2 = 10 ∧ Meets 1000 10 99 1 1 2 ∧
    ¬ Meets 1000 9 99 1 1 2 := by decide

theorem empty_flags_control :
    ¬ Meets 1000 0 99 0 0 1 ∧ Meets 1000 1 99 0 1 1 := by decide

theorem adverse_corner_alone_insufficient :
    Meets 1000 0 99 1 0 1 ∧ ¬ Meets 1000 0 99 0 0 1 := by decide

end FraudLib.PredictiveValue
