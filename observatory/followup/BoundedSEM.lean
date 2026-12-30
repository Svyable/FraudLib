import Init

/-! Conventional sample SEM for an unweighted mean of bounded observations.
Write each observation as x/D with a common positive denominator, S = sum x,
Q = sum x², and U = nD. Then SEM² = (nQ − S²)/(U²(n−1)). The check only
uses a lower rounding bound on SEM and both rounding bounds on the mean. -/
set_option autoImplicit false

namespace FraudLib.BoundedSEM

def squares (xs : List Nat) := (xs.map fun x => x*x).sum

theorem bounds (xs : List Nat) (D : Nat) (h : ∀ x ∈ xs, x ≤ D) :
    xs.sum ≤ xs.length*D ∧ squares xs ≤ D*xs.sum := by
  induction xs with
  | nil => simp [squares]
  | cons x xs ih =>
    have hx := h x (by simp)
    obtain ⟨hs,hq⟩ := ih (fun y hy => h y (by simp [hy]))
    have hxx := Nat.mul_le_mul_right x hx
    have he : squares (x :: xs) = x*x + squares xs := by simp [squares]
    rw [he, List.sum_cons, List.length_cons, Nat.add_mul, Nat.one_mul, Nat.mul_add]
    omega

/-- The finite-sample variance bound in integer coordinates. -/
theorem upper (xs : List Nat) (n D : Nat)
    (unit : ∀ x ∈ xs, x ≤ D) :
    n*squares xs - xs.sum*xs.sum ≤ xs.sum*(n*D-xs.sum) := by
  have h := Nat.mul_le_mul_left n (bounds xs D unit).2
  rw [← Nat.mul_assoc, Nat.mul_comm (n*D)] at h
  rw [Nat.mul_sub]
  omega

/-- A relaxed report. M/B is the displayed mean and R/C is the displayed
SEM, rounded to the nearest unit at the given scales with both ties retained.
Even this relaxation must pass. -/
structure Report (n M B R C D : Nat) (xs : List Nat) : Prop where
  size : xs.length = n
  runs : 2 ≤ n
  denominator : 0 < D
  meanScale : 0 < B
  semScale : 0 < C
  unit : ∀ x ∈ xs, x ≤ D
  meanLo : (2*M-1)*(n*D) ≤ (2*B)*xs.sum
  meanHi : (2*B)*xs.sum ≤ (2*M+1)*(n*D)
  semLo : (2*R-1)*(2*R-1)*(n-1)*((n*D)*(n*D)) ≤
          (2*C)*(2*C)*(n*squares xs-xs.sum*xs.sum)

/-- A false result excludes a bounded mean with the stated SEM. A true
result leaves feasibility open. -/
def passes (n M B R C : Nat) : Bool :=
  decide ((2*R-1)*(2*R-1)*(n-1)*((2*B)*(2*B)) ≤
          (2*C)*(2*C)*(2*M+1)*(2*B-(2*M-1)))

theorem necessary {n M B R C D : Nat} {xs : List Nat}
    (h : Report n M B R C D xs) : passes n M B R C = true := by
  have hn : 0 < n := Nat.lt_of_lt_of_le (by decide : 0 < 2) h.runs
  have hu := Nat.mul_pos hn h.denominator
  have hc : (2*B)*(n*D-xs.sum) ≤ (2*B-(2*M-1))*(n*D) := by
    rw [Nat.mul_sub, Nat.sub_mul]
    have := h.meanLo
    omega
  have hprod := Nat.mul_le_mul h.meanHi hc
  have hv := upper xs n D h.unit
  unfold passes
  apply decide_eq_true
  apply Nat.le_of_mul_le_mul_right _ (Nat.mul_pos hu hu)
  calc
    _ = (2*B)*(2*B)*((2*R-1)*(2*R-1)*(n-1)*((n*D)*(n*D))) := by ac_rfl
    _ ≤ (2*B)*(2*B)*((2*C)*(2*C)*(n*squares xs-xs.sum*xs.sum)) :=
      Nat.mul_le_mul_left _ h.semLo
    _ ≤ (2*B)*(2*B)*((2*C)*(2*C)*(xs.sum*(n*D-xs.sum))) :=
      Nat.mul_le_mul_left _ (Nat.mul_le_mul_left _ hv)
    _ = (2*C)*(2*C)*((2*B)*xs.sum*((2*B)*(n*D-xs.sum))) := by ac_rfl
    _ ≤ (2*C)*(2*C)*((2*M+1)*(n*D)*((2*B-(2*M-1))*(n*D))) :=
      Nat.mul_le_mul_left _ hprod
    _ = _ := by ac_rfl

theorem reject {n M B R C : Nat} (miss : passes n M B R C = false)
    (D : Nat) (xs : List Nat) : ¬ Report n M B R C D xs := by
  intro h
  have := necessary h
  rw [miss] at this
  contradiction

theorem example977 (D : Nat) (xs : List Nat) :
    ¬ Report 100 977 1000 49 1000 D xs :=
  reject (by decide) D xs

theorem controls :
    passes 100 977 1000 49 1000 = false ∧
    passes 100 977 1000 15 1000 = true ∧
    passes 100 50 100 49 1000 = true ∧
    passes 100 0 1000 0 1000 = true ∧
    passes 100 1000 1000 0 1000 = true := by decide

end FraudLib.BoundedSEM
