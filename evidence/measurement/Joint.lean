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

/-- Table 4 pairs from the three-item survey. These are printed thousandths.
Only odds endpoints enter this test. No EFA loadings are used. -/
def six (a c : Nat) : Prop :=
  (a = 612 ∧ c = 940) ∨ (a = 634 ∧ c = 945) ∨ (a = 660 ∧ c = 950) ∨
  (a = 647 ∧ c = 948) ∨ (a = 644 ∧ c = 947) ∨ (a = 667 ∧ c = 952)

theorem tenNeeded (xs : List Nat) (e a c : Nat) (he : 0 < e) (h : six a c)
    (ha : squares xs * (1999-2*a) ≤ (2*a+1)*e)
    (hc : (2*c-1)*e ≤ (2001-2*c)*(xs.sum*xs.sum)) :
    10 ≤ xs.length := by
  have hbound := joint xs e (2*a+1) (1999-2*a) (2*c-1) (2001-2*c) he ha hc
  rcases h with ⟨rfl,rfl⟩ | ⟨rfl,rfl⟩ | ⟨rfl,rfl⟩ | ⟨rfl,rfl⟩ | ⟨rfl,rfl⟩ | ⟨rfl,rfl⟩ <;>
    omega

/-- After reversing the PR axis all four coefficients and six off-diagonal
correlations are positive. Inputs are scaled by 2000, result by 2000³. -/
def explained (a b c d u v w x y z : Nat) : Nat :=
  2000*(a*a + b*b + c*c + d*d) +
  2*(a*b*u + a*c*v + a*d*w + b*c*x + b*d*y + c*d*z)

theorem varianceFloor (a b c d u v w x y z : Nat)
    (ha : 1205 ≤ a) (hb : 519 ≤ b) (hc : 745 ≤ c) (hd : 323 ≤ d)
    (hu : 1277 ≤ u) (hv : 615 ≤ v) (hw : 539 ≤ w)
    (hx : 485 ≤ x) (hy : 657 ≤ y) (hz : 603 ≤ z) :
    8768050528 ≤ explained a b c d u v w x y z := by
  change explained 1205 519 745 323 1277 615 539 485 657 603 ≤ _
  unfold explained
  exact Nat.add_le_add
    (Nat.mul_le_mul_left 2000
      (Nat.add_le_add (Nat.add_le_add (Nat.add_le_add (Nat.mul_le_mul ha ha)
        (Nat.mul_le_mul hb hb)) (Nat.mul_le_mul hc hc)) (Nat.mul_le_mul hd hd)))
    (Nat.mul_le_mul_left 2
      (Nat.add_le_add (Nat.add_le_add (Nat.add_le_add (Nat.add_le_add (Nat.add_le_add
        (Nat.mul_le_mul (Nat.mul_le_mul ha hb) hu)
        (Nat.mul_le_mul (Nat.mul_le_mul ha hc) hv))
        (Nat.mul_le_mul (Nat.mul_le_mul ha hd) hw))
        (Nat.mul_le_mul (Nat.mul_le_mul hb hc) hx))
        (Nat.mul_le_mul (Nat.mul_le_mul hb hd) hy))
        (Nat.mul_le_mul (Nat.mul_le_mul hc hd) hz)))

/-- An orthogonal disturbance with nonnegative variance cannot fill this gap. -/
theorem varianceConflict (variance noise : Nat) (h : 8768050528 ≤ variance)
    (hunit : variance + noise = 8000000000) : False := by
  omega

/-- Four IT service items. Overlap of two marginal intervals does not
overcome the .575 upper endpoint against the .845 lower endpoint. -/
theorem fourItems (xs : List Nat) (e : Nat) (he : 0 < e)
    (hn : xs.length = 4) (ha : squares xs * 425 ≤ 575 * e)
    (hc : 845 * e ≤ 155 * (xs.sum * xs.sum)) : False := by
  have h := joint xs e 575 425 845 155 he ha hc
  rw [hn] at h
  omega

end FraudLib.Measurement
