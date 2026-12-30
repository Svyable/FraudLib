import BlindSign

/-! Solve for three unknown signs in the second survey. Both partitions
use the same 861 outcomes and 856 residual df. Coefficients have scale
200*d. All sums of squares and mean squares have scale 861*(200*d)^2.
Only two undisturbed t ratios enter the premises. -/
namespace FraudLib.SameOutcome
open FraudLib.BlindSign
set_option autoImplicit false
set_option maxHeartbeats 2000000

theorem ceiling (z k d : Int) (hk : 0 ≤ k) (hd : 0 < d)
    (lo : -(k*d) ≤ z) (hi : z ≤ k*d) : z*z ≤ k*k*(d*d) := by
  have hp := Int.mul_nonneg hk (Int.le_of_lt hd)
  have eq : k*d*(k*d) = k*k*(d*d) := by ac_rfl
  rw [← eq]
  by_cases hz : 0 ≤ z
  · exact Int.mul_le_mul hi hi hz hp
  · rw [← Int.neg_mul_neg z z]
    exact Int.mul_le_mul (by omega) (by omega) (by omega) hp

def explained (p q r s a b c x : Int) : Int :=
  p*q*((a-b)*(a-b)) + p*r*((a-c)*(a-c)) + p*s*((a-x)*(a-x)) + p*9*(a*a) +
  q*r*((b-c)*(b-c)) + q*s*((b-x)*(b-x)) + q*9*(b*b) +
  r*s*((c-x)*(c-x)) + r*9*(c*c) + s*9*(x*x)

/-- An uncontroversial comparison block, washing after touching objects. -/
theorem cap {a b c x d : Int} (hd : 0 < d)
    (ha : -235*d ≤ a ∧ a ≤ -233*d) (hb : -199*d ≤ b ∧ b ≤ -197*d)
    (hc : -191*d ≤ c ∧ c ≤ -189*d) (hx : -135*d ≤ x ∧ x ≤ -133*d) :
    explained 636 177 28 11 a b c x ≤ 20*861*40000*(d*d) := by
  have hp := Int.mul_pos hd hd
  have ab := ceiling (a-b) 38 d (by decide) hd (by omega) (by omega)
  have ac := ceiling (a-c) 46 d (by decide) hd (by omega) (by omega)
  have ax := ceiling (a-x) 102 d (by decide) hd (by omega) (by omega)
  have a0 := ceiling a 235 d (by decide) hd (by omega) (by omega)
  have bc := ceiling (b-c) 10 d (by decide) hd (by omega) (by omega)
  have bx := ceiling (b-x) 66 d (by decide) hd (by omega) (by omega)
  have b0 := ceiling b 199 d (by decide) hd (by omega) (by omega)
  have cx := ceiling (c-x) 58 d (by decide) hd (by omega) (by omega)
  have c0 := ceiling c 191 d (by decide) hd (by omega) (by omega)
  have x0 := ceiling x 135 d (by decide) hd (by omega) (by omega)
  unfold explained
  omega

theorem nn (x : Int) : 0 ≤ x*x := by
  by_cases h : 0 ≤ x
  · exact Int.mul_nonneg h h
  · exact squareFloor x 0 1 (by decide) (by decide) (by omega)

/-- Even a single nonnegative sign would consume more variation than
is available. The other two t statistics and all three signs are hidden. -/
theorem force {A B C X d : Int} (hd : 0 < d)
    (ha : A ≤ -209*d ∨ 209*d ≤ A) (hb : B ≤ -169*d ∨ 169*d ≤ B)
    (hc : C ≤ -181*d ∨ 181*d ≤ C) (hx : X ≤ -185*d)
    (limit : explained 630 161 45 16 A B C X < 36*861*40000*(d*d)) :
    A < 0 ∧ B < 0 ∧ C < 0 := by
  have hp := Int.mul_pos hd hd
  have ab := nn (A-B)
  have ac := nn (A-C)
  have ax := nn (A-X)
  have bc := nn (B-C)
  have bx := nn (B-X)
  have cx := nn (C-X)
  have a0 := nn A
  have b0 := nn B
  have c0 := nn C
  have x0 := nn X
  unfold explained at limit
  have h : A ≤ -209*d := by
    by_cases he : A ≤ -209*d
    · exact he
    · have hh := squareFloor (X-A) 394 d (by decide) hd (by omega)
      rw [show X-A = -(A-X) by omega, Int.neg_mul_neg] at hh
      omega
  have i : B ≤ -169*d := by
    by_cases he : B ≤ -169*d
    · exact he
    · have hh := squareFloor (A-B) 378 d (by decide) hd (by omega)
      omega
  have j : C ≤ -181*d := by
    by_cases he : C ≤ -181*d
    · exact he
    · have hh := squareFloor (A-C) 390 d (by decide) hd (by omega)
      omega
  omega

/-- EM and EW are MSEs. The two variance inequalities are the squared
coefficient/t ratios for mask Occasionally and wash Sometime, respectively.
No t statistic from a disputed mask row is used. -/
theorem recoverThree {A B C X a b c x d EM EW : Int} (hd : 0 < d)
    (mA : A ≤ -209*d ∨ 209*d ≤ A) (mB : B ≤ -169*d ∨ 169*d ≤ B)
    (mC : C ≤ -181*d ∨ 181*d ≤ C) (mX : X ≤ -185*d)
    (ha : -235*d ≤ a ∧ a ≤ -233*d) (hb : -199*d ≤ b ∧ b ≤ -197*d)
    (hc : -191*d ≤ c ∧ c ≤ -189*d) (hx : -135*d ≤ x ∧ x ≤ -133*d)
    (mask : 185*185*144*861*40000*(d*d) ≤ 463*463*25*EM)
    (wash : 515*515*37*EW ≤ 191*191*252*861*40000*(d*d))
    (same : explained 630 161 45 16 A B C X + 856*EM =
            explained 636 177 28 11 a b c x + 856*EW) :
    A < 0 ∧ B < 0 ∧ C < 0 := by
  have hp := Int.mul_pos hd hd
  have hi := cap hd ha hb hc hx
  apply force hd mA mB mC mX
  omega

end FraudLib.SameOutcome
