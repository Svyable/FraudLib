import Censoring

set_option autoImplicit false
namespace FraudLib.Censoring
variable {n r c p q : Nat}

theorem unitProduct (h : History n r c p q) : p ≤ q := by
  induction h with
  | start => exact Nat.le_refl _
  | event _ ih => exact Nat.mul_le_mul ih (Nat.le_succ _)
  | censor _ ih => exact ih

/-- Reverse KM envelope. The lowest product places censorings first. -/
theorem reverseEnvelope (h : History n r c p q) : r*q + c*p ≤ n*p := by
  induction h with
  | start => simp
  | @event r c p q _ ih =>
    calc
      r*(q*(r+1)) + c*(p*r) = ((r+1)*q+c*p)*r := by rw [Nat.add_mul]; ac_rfl
      _ ≤ n*p*r := Nat.mul_le_mul_right r ih
      _ = n*(p*r) := Nat.mul_assoc _ _ _
  | @censor r c p q prev ih =>
    have hp := unitProduct prev
    rw [Nat.succ_mul] at ih
    rw [Nat.succ_mul]
    omega

/-- Any completion counts between r and r+c event-free people. A strict
gap in the cross products certifies the ordering for equal arm sizes. -/
theorem completionOrder {a b left right floor : Nat}
    (h : History n r c p q) (upper : b*p ≤ a*q)
    (gap : (n+r-floor)*a < r*b)
    (ha : floor ≤ left) (hb : right ≤ r+c) : right < left := by
  have hq := positive h
  have e := reverseEnvelope h
  apply Classical.byContradiction
  intro hbad
  have le : n ≤ n+r-floor+c := by omega
  have mult := Nat.mul_le_mul_right p le
  rw [Nat.add_mul] at mult
  have bound : r*q ≤ (n+r-floor)*p := by omega
  have impossible : r*b*q < r*b*q := by
    calc
      r*b*q = r*q*b := by ac_rfl
      _ ≤ (n+r-floor)*p*b := Nat.mul_le_mul_right _ bound
      _ = (n+r-floor)*(b*p) := by ac_rfl
      _ ≤ (n+r-floor)*(a*q) := Nat.mul_le_mul_left _ upper
      _ = (n+r-floor)*a*q := by ac_rfl
      _ < r*b*q := Nat.mul_lt_mul_of_pos_right gap hq
  exact (Nat.lt_irrefl _) impossible

theorem morphoRFS {left right : Nat}
    (h : History 178 116 c p q) (rounded : 2000*p ≤ 1399*q)
    (hl : 129 ≤ left) (hr : right ≤ 116+c) : right < left :=
  completionOrder (floor := 129) h rounded (by decide) hl hr

end FraudLib.Censoring
