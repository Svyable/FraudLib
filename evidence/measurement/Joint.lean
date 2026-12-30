import Std
set_option autoImplicit false
namespace FraudLib.Measurement

def squares : List Nat → Nat
  | [] => 0
  | x :: xs => x * x + squares xs

private theorem twice (a b : Nat) : 2 * a * b ≤ a * a + b * b := by
  rcases Nat.le_total a b with h|h
  · obtain ⟨c, rfl⟩ := Nat.exists_eq_add_of_le h
    grind
  · obtain ⟨c, rfl⟩ := Nat.exists_eq_add_of_le h
    grind

private theorem weighted (xs : List Nat) (k s : Nat) :
    2*k*xs.sum*s ≤ k*k*squares xs + xs.length*(s*s) := by
  induction xs with
  | nil => simp [squares]
  | cons a xs ih =>
    have h := twice (k*a) s
    simp only [List.sum_cons, List.length_cons, squares]
    calc
      _ = 2*(k*a)*s + 2*k*xs.sum*s := by grind
      _ ≤ (k*a*(k*a) + s*s) + (k*k*squares xs + xs.length*(s*s)) :=
        Nat.add_le_add h ih
      _ = _ := by grind

/-- Nonnegative rational loadings after clearing a common denominator. -/
theorem cauchy (xs : List Nat) :
    xs.sum * xs.sum ≤ xs.length * squares xs := by
  cases xs with
  | nil => simp
  | cons x tail =>
    let ys := x :: tail
    have hp : 0 < ys.length := by simp [ys]
    apply Nat.le_of_mul_le_mul_left _ hp
    have h := weighted ys ys.length ys.sum
    change ys.length * (ys.sum * ys.sum) ≤ ys.length * (ys.length * squares ys)
    rw [show 2*ys.length*ys.sum*ys.sum = 2*(ys.length*(ys.sum*ys.sum)) by grind,
        Nat.mul_assoc ys.length ys.length] at h
    omega

/-- Upper AVE odds a/b and lower reliability odds l/r.
Q is the sum of squared loadings, S their sum, E positive residual mass.
The assumptions encode Q/E ≤ a/b and l/r ≤ S²/E by cross multiplication. -/
theorem joint (xs : List Nat) (e a b l r : Nat) (he : 0 < e)
    (ha : squares xs * b ≤ a * e)
    (hc : l * e ≤ r * (xs.sum * xs.sum)) :
    l * b ≤ r * xs.length * a := by
  apply Nat.le_of_mul_le_mul_right _ he
  calc
    _ = (l*e)*b := by grind
    _ ≤ (r*(xs.sum*xs.sum))*b := Nat.mul_le_mul_right b hc
    _ ≤ (r*(xs.length*squares xs))*b :=
      Nat.mul_le_mul_right b (Nat.mul_le_mul_left r (cauchy xs))
    _ = r*xs.length*(squares xs*b) := by grind
    _ ≤ r*xs.length*(a*e) := Nat.mul_le_mul_left _ ha
    _ = _ := by grind

/-- Three items, AVE printed .50 and reliability .79. -/
theorem planted (xs : List Nat) (e : Nat) (he : 0 < e)
    (hn : xs.length = 3) (ha : squares xs * 495 ≤ 505 * e)
    (hc : 785 * e ≤ 215 * (xs.sum * xs.sum)) : False := by
  have h := joint xs e 505 495 785 215 he ha hc
  rw [hn] at h
  omega

/-- Five items, AVE .43 and CR .80, both printed to two decimal places. -/
theorem fiveItems (xs : List Nat) (e : Nat) (he : 0 < e)
    (hn : xs.length = 5) (ha : squares xs * 565 ≤ 435 * e)
    (hc : 795 * e ≤ 205 * (xs.sum * xs.sum)) : False := by
  have h := joint xs e 435 565 795 205 he ha hc
  rw [hn] at h
  omega

end FraudLib.Measurement
