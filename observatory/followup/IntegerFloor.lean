import Init

/-! A denominator-independent exclusion test. Work in integers so that
scores below zero, mixed decimal precisions and both half ties are allowed. -/
set_option autoImplicit false
set_option maxHeartbeats 1600000
namespace FraudLib.IntegerFloor

def ss (xs : List Int) : Int := (xs.map fun x => x*x).sum

theorem adjacent (x k : Int) : (2*k+1)*x ≤ x*x+k*(k+1) := by
  by_cases hx : x ≤ k
  · have := Int.mul_nonneg (by omega : 0 ≤ k-x) (by omega : 0 ≤ k+1-x)
    grind
  · have := Int.mul_nonneg (by omega : 0 ≤ x-k) (by omega : 0 ≤ x-k-1)
    grind

theorem lower (xs : List Int) (k : Int) :
    (2*k+1)*xs.sum ≤ ss xs + k*(k+1)*(xs.length : Int) := by
  induction xs with
  | nil => simp [ss]
  | cons x xs ih =>
    have hx := adjacent x k
    have he : ss (x :: xs) = x*x + ss xs := by simp [ss]
    rw [he, List.sum_cons, List.length_cons, Int.natCast_add_one]
    grind

theorem box (a b : Int) (lo : -b ≤ a) (hi : a ≤ b) : a*a ≤ b*b := by
  have := Int.mul_nonneg (by omega : 0 ≤ b-a) (by omega : 0 ≤ b+a)
  grind

/-- Mean m/b, SD r/c. h bounds the distance of the rounded mean cell
from the midpoint k+1/2 in units of 1/(2b). The SD bound is the
population upper envelope, also necessary for the sample convention. -/
theorem exclude (xs : List Int) (n k m b r c h : Int)
    (size : (xs.length : Int) = n) (hn : 0 < n)
    (left : -h ≤ 2*m-1-b*(2*k+1)) (right : 2*m+1-b*(2*k+1) ≤ h)
    (flag : c*c*h*h + b*b*(2*r+1)*(2*r+1) < b*b*c*c)
    (lo : (2*m-1)*n ≤ 2*b*xs.sum) (hi : 2*b*xs.sum ≤ (2*m+1)*n)
    (sd : 4*c*c*(n*ss xs-xs.sum*xs.sum) ≤ (2*r+1)*(2*r+1)*n*n) : False := by
  have l := Int.mul_le_mul_of_nonneg_right left (Int.le_of_lt hn)
  have u := Int.mul_le_mul_of_nonneg_right right (Int.le_of_lt hn)
  have ha := box (2*b*xs.sum-b*(2*k+1)*n) (h*n) (by grind) (by grind)
  have hb : 0 ≤ b*b := by
    rcases Int.le_total 0 b with h₁ | h₁
    · exact Int.mul_nonneg h₁ h₁
    · have := Int.mul_nonneg (by omega : 0 ≤ -b) (by omega : 0 ≤ -b)
      grind
  have hc : 0 ≤ c*c := by
    rcases Int.le_total 0 c with h₁ | h₁
    · exact Int.mul_nonneg h₁ h₁
    · have := Int.mul_nonneg (by omega : 0 ≤ -c) (by omega : 0 ≤ -c)
      grind
  have hm := lower xs k
  rw [size] at hm
  have h₁ := Int.mul_le_mul_of_nonneg_left ha hc
  have h₂ := Int.mul_le_mul_of_nonneg_left sd hb
  have h₃ := Int.mul_le_mul_of_nonneg_left hm
    (Int.mul_nonneg (Int.mul_nonneg hb hc) (Int.le_of_lt hn))
  have h₄ := Int.mul_lt_mul_of_pos_right flag (Int.mul_pos hn hn)
  grind

end FraudLib.IntegerFloor
