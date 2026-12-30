import Init

/-! A rounded ratio-of-sums check. All observations use the same n replicates.
A and T are hundredths of a count. R is in ten-thousandths of a fraction.
Closed rounding intervals allow either treatment of exact half ties. -/
set_option autoImplicit false
namespace FraudLib.Proportion

structure Report (A T R n a t : Nat) : Prop where
  samples : 0 < n
  total : 0 < t
  subset : a ≤ t
  trueLo : (2*A-1)*n ≤ 200*a
  trueHi : 200*a ≤ (2*A+1)*n
  totalLo : (2*T-1)*n ≤ 200*t
  totalHi : 200*t ≤ (2*T+1)*n
  ratioLo : (2*R-1)*t ≤ 20000*(t-a)
  ratioHi : 20000*(t-a) ≤ (2*R+1)*t

/-- Compare the interval for true discoveries with the product of the
total interval and the complementary proportion interval. Natural subtraction
clips at zero. Passing this relaxation does not witness joint feasibility. -/
def overlap (A T R : Nat) : Bool :=
  decide ((20000-(2*R+1))*(2*T-1) ≤ 20000*(2*A+1) ∧
          20000*(2*A-1) ≤ (20000-(2*R-1))*(2*T+1))

theorem chain {n x y b p q l u : Nat} (hn : 0 < n)
    (lo : l*n ≤ b*x) (link : p*x ≤ q*y) (hi : b*y ≤ u*n) : p*l ≤ q*u := by
  apply Nat.le_of_mul_le_mul_right _ hn
  calc
    p*l*n = p*(l*n) := Nat.mul_assoc _ _ _
    _ ≤ p*(b*x) := Nat.mul_le_mul_left p lo
    _ = b*(p*x) := Nat.mul_left_comm _ _ _
    _ ≤ b*(q*y) := Nat.mul_le_mul_left b link
    _ = q*(b*y) := Nat.mul_left_comm _ _ _
    _ ≤ q*(u*n) := Nat.mul_le_mul_left q hi
    _ = q*u*n := (Nat.mul_assoc _ _ _).symm

theorem necessary {A T R n a t : Nat} (h : Report A T R n a t) :
    overlap A T R = true := by
  have hsub := Nat.mul_le_mul_left 20000 h.subset
  have hl := h.ratioLo
  have hu := h.ratioHi
  rw [Nat.mul_sub] at hl hu
  have low : (20000-(2*R+1))*t ≤ 20000*a := by
    rw [Nat.sub_mul]
    omega
  have high : 20000*a ≤ (20000-(2*R-1))*t := by
    rw [Nat.sub_mul]
    omega
  unfold overlap
  exact decide_eq_true ⟨chain h.samples h.totalLo low h.trueHi,
                        chain h.samples h.trueLo high h.totalHi⟩

theorem reject {A T R : Nat} (miss : overlap A T R = false)
    (n a t : Nat) : ¬ Report A T R n a t := by
  intro h
  have := necessary h
  rw [miss] at this
  contradiction

theorem example961 (n a t : Nat) : ¬ Report 961 1052 744 n a t :=
  reject (by decide) n a t

theorem controls :
    overlap 961 1052 744 = false ∧
    overlap 961 1052 1000 = false ∧
    overlap 961 1052 865 = true ∧
    overlap 0 100 10000 = true ∧
    overlap 100 100 0 = true := by decide

end FraudLib.Proportion
