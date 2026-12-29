import Std

namespace FraudLib.Recovery

/-- Every unresolved record can independently fall on either side of a
fixed correction deadline. Counts are unweighted, with no sampling model. -/
theorem completion (known missing n : Nat) :
    (∃ k ≤ missing, known + k = n) ↔ known ≤ n ∧ n ≤ known + missing := by
  constructor
  · rintro ⟨k, hk, he⟩
    omega
  · intro h
    exact ⟨n - known, by omega, by omega⟩

/-- Two lists have a shared pool and two exclusive pools. Each verification
costs one slot and resolves a status for every list containing that item.
Maximize the reduction in the sum of the two completion interval widths. -/
def feasible (s a b budget x y z : Nat) : Prop :=
  x ≤ s ∧ y ≤ a ∧ z ≤ b ∧ x + y + z ≤ budget

def value (s a b budget : Nat) : Nat :=
  min s budget + min (s + a + b) budget

theorem upper {s a b budget x y z : Nat} (h : feasible s a b budget x y z) :
    x + x + y + z ≤ value s a b budget := by
  unfold feasible at h
  unfold value
  omega

theorem attain (s a b budget : Nat) :
    ∃ x y z, feasible s a b budget x y z ∧ x + x + y + z = value s a b budget := by
  refine ⟨min s budget, min a (budget - s), min b (budget - s - a), ?_⟩
  unfold feasible value
  omega

theorem width {s a b budget x y z : Nat} (h : feasible s a b budget x y z) :
    (s + a - (x + y)) + (s + b - (x + z)) + (x + x + y + z) = s + a + (s + b) := by
  unfold feasible at h
  omega

theorem marginal (s a b k : Nat) :
    value s a b (k + 1) - value s a b k =
    (if k < s then 1 else 0) + (if k < s + a + b then 1 else 0) := by
  unfold value
  split <;> split <;> omega

/-- For a shared application, intersecting award exposure is counted twice
in the two lists. With only the totals, both union bounds are attainable
if arbitrary nonnegative integer amounts can be shared. -/
theorem exposure (a b unionAmount : Nat) :
    (∃ shared ≤ min a b, unionAmount + shared = a + b) ↔
      max a b ≤ unionAmount ∧ unionAmount ≤ a + b := by
  constructor
  · rintro ⟨shared, hs, he⟩
    omega
  · intro h
    exact ⟨a + b - unionAmount, by omega, by omega⟩

theorem exclusiveFirstLoss (n : Nat) :
    feasible n n 0 n 0 n 0 ∧ value n n 0 n - n = n := by
  unfold feasible value
  omega

end FraudLib.Recovery
