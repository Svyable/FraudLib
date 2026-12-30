import Init

/-! Nonnegative integer counts. Closed rounding cells deliberately accept both
half ties. m and r are displayed integers in units of 1/b. d is the variance
divisor. Cross multiplication encodes s² = (n Q - S²)/(n d). -/
set_option autoImplicit false
namespace FraudLib.Discrete

def squares (xs : List Nat) : Nat := (xs.map fun x => x*x).sum

theorem one (x : Nat) : x*x % 2 = x % 2 ∧ 3*x ≤ x*x + 2 := by
  induction x with
  | zero => decide
  | succ x ih =>
    rw [Nat.succ_mul, Nat.mul_succ]
    cases x with
    | zero => decide
    | succ y => omega

theorem moments (xs : List Nat) :
    squares xs % 2 = xs.sum % 2 ∧ 3*xs.sum ≤ squares xs + 2*xs.length := by
  induction xs with
  | nil => decide
  | cons x xs ih =>
    have hx := one x
    have he : squares (x :: xs) = x*x + squares xs := by
      simp [squares]
    rw [he, List.sum_cons, List.length_cons]
    omega

def Cell (n b d m r s q : Nat) : Prop :=
  0 < n ∧ 0 < b ∧ 0 < d ∧
  (2*m-1)*n ≤ 2*b*s ∧ 2*b*s ≤ (2*m+1)*n ∧
  (2*r-1)^2*n*d + (2*b)^2*(s*s) ≤ (2*b)^2*(n*q) ∧
  (2*b)^2*(n*q) ≤ (2*r+1)^2*n*d + (2*b)^2*(s*s)

def Possible (n b d m r : Nat) : Prop :=
  ∃ xs : List Nat, xs.length = n ∧ Cell n b d m r xs.sum (squares xs)

def Candidate (n b d m r s q : Nat) : Prop :=
  Cell n b d m r s q ∧ q % 2 = s % 2 ∧ 3*s ≤ q + 2*n

theorem reject {n b d m r : Nat}
    (h : ∀ s q, ¬ Candidate n b d m r s q) : ¬ Possible n b d m r := by
  rintro ⟨xs, e, hc⟩
  subst n
  exact h _ _ ⟨hc, moments xs⟩

theorem shared (d : Nat) (hd : d = 99 ∨ d = 100) :
    ¬ Possible 100 100 d 73 64 := by
  apply reject
  intro s q
  unfold Candidate Cell
  intro h
  have hs : s = 73 := by omega
  subst s
  rcases hd with rfl | rfl <;> omega

theorem firstGroup (d : Nat) (hd : d = 99 ∨ d = 100) :
    ¬ Possible 100 100 d 185 30 := by
  apply reject
  intro s q
  unfold Candidate Cell
  intro h
  have hs : s = 185 := by omega
  subst s
  rcases hd with rfl | rfl <;> omega


/-- Even dropping replicates cannot explain the first-group pair. -/
theorem anySize (n d : Nat) (hd : d ≤ n) :
    ¬ Possible n 100 d 185 30 := by
  apply reject
  intro s q
  rintro ⟨⟨hn, _, _, hlo, hhi, _, hv⟩, _, hq⟩
  change 369*n ≤ 200*s at hlo
  change 200*s ≤ 371*n at hhi
  change 40000*(n*q) ≤ 3721*n*d + 40000*(s*s) at hv
  have a := Nat.mul_le_mul_left n hlo
  have b := Nat.mul_le_mul_left s hhi
  have c := Nat.mul_le_mul_left n hq
  have e := Nat.mul_le_mul_left n hd
  have hp := Nat.mul_pos hn hn
  rw [Nat.mul_left_comm n 369, Nat.mul_left_comm n 200] at a
  rw [Nat.mul_left_comm s 200, Nat.mul_left_comm s 371, Nat.mul_comm s n] at b
  rw [Nat.mul_left_comm n 3, Nat.mul_add, Nat.mul_left_comm n 2] at c
  rw [Nat.mul_assoc 3721] at hv
  omega

end FraudLib.Discrete
