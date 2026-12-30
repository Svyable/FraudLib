import Init

/- Exact crude proportions. No weighting, imputation or survival model.
   A printed p in units of 1/s percentage point admits either rounding tie. -/
set_option autoImplicit false
namespace FraudLib.Proportion

def Fits (k n p s : Nat) : Prop :=
  0 < s ∧ 0 < n ∧ k ≤ n ∧
  2 * p * n ≤ 200 * s * k + n ∧ 200 * s * k ≤ 2 * p * n + n

instance (k n p s : Nat) : Decidable (Fits k n p s) := by
  unfold Fits
  infer_instance

/-- Direct test and inverse count interval agree even at 0 and 100%. -/
theorem count_iff (k n p s : Nat) (hn : 0 < n) (hs : 0 < s) :
    Fits k n p s ↔
      (2 * p * n - n + (200 * s - 1)) / (200 * s) ≤ k ∧
      k ≤ min n ((2 * p * n + n) / (200 * s)) := by
  have h : 0 < 200 * s := by omega
  rw [Nat.le_min, Nat.le_div_iff_mul_le h, ← Nat.lt_succ_iff,
    Nat.div_lt_iff_lt_mul h, Nat.succ_mul k (200 * s), Nat.mul_comm k (200 * s)]
  unfold Fits
  omega

/-- The numerator is forced if the denominator and reported percentage stay fixed. -/
theorem accord_count (k : Nat) : Fits k 501 443 10 ↔ k = 222 := by
  rw [count_iff k 501 443 10 (by decide) (by decide)]
  simp
  omega

theorem accord_denominator (n : Nat) : Fits 217 n 443 10 ↔ n = 490 := by
  unfold Fits
  omega

theorem accord_percent (p : Nat) : Fits 217 501 p 10 ↔ p = 433 := by
  unfold Fits
  omega

theorem accord : ¬ Fits 217 501 443 10 ∧ Fits 188 467 403 10 := by decide

/-- The two displays of the AURA3 subgroup differ across document versions. -/
theorem aura : ¬ Fits 1 24 2 1 ∧ Fits 1 44 2 1 := by decide

end FraudLib.Proportion
