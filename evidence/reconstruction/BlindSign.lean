import Init

/-! Recover the sign of a withheld coefficient from other OLS summaries.
Use integer coordinates with common coefficient denominator 200*d.
W and E denote 1210*(200*d)^2 times the between-group sum of squares
and the residual mean square, respectively. We assume the common scaling
has been chosen to clear the denominators. The OLS interpretation and
the source data are external premises. -/
set_option autoImplicit false
namespace FraudLib.BlindSign

theorem squareFloor (z k d : Int) (hk : 0 ≤ k) (hd : 0 < d)
    (hz : z ≤ -(k*d)) : k*k*(d*d) ≤ z*z := by
  have hp := Int.mul_nonneg hk (Int.le_of_lt hd)
  have h : k*d ≤ -z := by omega
  calc
    k*k*(d*d) = k*d*(k*d) := by ac_rfl
    _ ≤ k*d*(-z) := Int.mul_le_mul_of_nonneg_left h hp
    _ ≤ (-z)*(-z) := Int.mul_le_mul_of_nonneg_right h (by omega)
    _ = z*z := Int.neg_mul_neg z z

/-- The five pairwise terms involving Always or Most and either one
another, Occasionally or Never. The remaining terms can only add to W. -/
def partialSS (A B X : Int) : Int :=
  806*283*((A-B)*(A-B)) + 806*37*((A-X)*(A-X)) + 806*18*(A*A) +
  283*37*((B-X)*(B-X)) + 283*18*(B*B)

theorem lower {A B X d : Int} (hd : 0 < d)
    (ha : A ≤ -(105*d)) (hbLo : -(83*d) ≤ B) (hbHi : B ≤ -(81*d))
    (hx : 0 ≤ X) : 701259647*(d*d) ≤ partialSS A B X := by
  have hab := squareFloor (A-B) 22 d (by decide) hd (by omega)
  have hax := squareFloor (A-X) 105 d (by decide) hd (by omega)
  have har := squareFloor A 105 d (by decide) hd ha
  have hbx := squareFloor (B-X) 81 d (by decide) hd (by omega)
  have hbr := squareFloor B 81 d (by decide) hd hbHi
  unfold partialSS
  omega

/-- The R² endpoint 1/80 and 1205 residual degrees of freedom yield
79*W ≤ 1205*E. A half-width at most 0.435 with critical value at least
1.95 gives the second inequality after clearing the scales. -/
theorem upper {W E d : Int}
    (hr : 79*W ≤ 1205*E)
    (hci : 39*39*824*E ≤ 1210*1740*1740*806*18*(d*d)) :
    105781*W ≤ 68423078790000*(d*d) := by
  omega

/-- No estimate or interval for X and no bound on the third group
coefficient enter this implication. -/
theorem recover {A B X d W E : Int} (hd : 0 < d)
    (ha : A ≤ -(105*d)) (hbLo : -(83*d) ≤ B) (hbHi : B ≤ -(81*d))
    (hw : partialSS A B X ≤ W)
    (hr : 79*W ≤ 1205*E)
    (hci : 39*39*824*E ≤ 1210*1740*1740*806*18*(d*d)) : X < 0 := by
  have h := upper hr hci
  have hp := Int.mul_pos hd hd
  by_cases hx : 0 ≤ X
  · have hl := lower hd ha hbLo hbHi hx
    omega
  · omega

/-- All ten unordered pairs in the five-group between-group identity.
C is the coefficient for the 66-person group. -/
def pairSS (A B C X : Int) : Int :=
  partialSS A B X + 806*66*((A-C)*(A-C)) + 283*66*((B-C)*(B-C)) +
  66*37*((C-X)*(C-X)) + 66*18*(C*C) + 37*18*(X*X)

theorem partial_le (A B C X : Int) : partialSS A B X ≤ pairSS A B C X := by
  have nn : ∀ z : Int, 0 ≤ z*z := by
    intro z
    by_cases hz : 0 ≤ z
    · exact Int.mul_nonneg hz hz
    · exact squareFloor z 0 1 (by decide) (by decide) (by omega)
  have h₁ := nn (A-C)
  have h₂ := nn (B-C)
  have h₃ := nn (C-X)
  have h₄ := nn C
  have h₅ := nn X
  unfold pairSS
  omega

/-- Direct version using the full pairwise sum in the R² constraint. -/
theorem recoverFull {A B C X d E : Int} (hd : 0 < d)
    (ha : A ≤ -(105*d)) (hbLo : -(83*d) ≤ B) (hbHi : B ≤ -(81*d))
    (hr : 79 * pairSS A B C X ≤ 1205*E)
    (hci : 39*39*824*E ≤ 1210*1740*1740*806*18*(d*d)) : X < 0 :=
  recover hd ha hbLo hbHi (partial_le A B C X) hr hci

end FraudLib.BlindSign
