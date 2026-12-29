import FindingLedger

/-!
# Partial identification with coauthored papers

For two fixed paper cohorts, count binary outcomes from one frozen review
criterion. Private unknowns can vary freely. An unresolved paper in both
cohorts must receive the same outcome in both. Other structural restrictions
(such as an indivisible group of papers) are outside this model.

The tests use cross-products only. They compare fractions for nonempty
denominators, without rounding or any missing-at-random hypothesis.
-/
set_option autoImplicit false
namespace FraudLib.SharedCoverage

structure Pair where
  nA : Nat
  nB : Nat
  yesA : Nat
  yesB : Nat
  privateA : Nat
  privateB : Nat
  shared : Nat
  posA : 0 < nA
  posB : 0 < nB
  fitA : yesA + privateA + shared ≤ nA
  fitB : yesB + privateB + shared ≤ nB

namespace Pair

/-- Strict A-over-B rate comparison for assigned unresolved counts. -/
def higher (c : Pair) (x y z : Nat) : Prop :=
  (c.yesB + y + z) * c.nA < (c.yesA + x + z) * c.nB

def robust (c : Pair) : Prop :=
  ∀ x y z, x ≤ c.privateA → y ≤ c.privateB → z ≤ c.shared → c.higher x y z

def possible (c : Pair) : Prop :=
  ∃ x y z, x ≤ c.privateA ∧ y ≤ c.privateB ∧ z ≤ c.shared ∧ c.higher x y z

theorem private_mono (c : Pair) {x y z u v : Nat}
    (h : c.higher x y z) (hx : x ≤ u) (hy : v ≤ y) : c.higher u v z := by
  unfold higher at *
  exact Nat.lt_of_le_of_lt (Nat.mul_le_mul_right _ (by omega : c.yesB + v + z ≤ c.yesB + y + z))
    (Nat.lt_of_lt_of_le h (Nat.mul_le_mul_right _ (by omega)))

theorem shared_increase (c : Pair) {x y z w : Nat}
    (h : c.higher x y z) (hn : c.nA ≤ c.nB) (hz : z ≤ w) : c.higher x y w := by
  obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le hz
  unfold higher at *
  rw [← Nat.add_assoc, ← Nat.add_assoc, Nat.add_mul (_ + _ + z) k,
    Nat.add_mul (_ + _ + z) k]
  exact Nat.add_lt_add_of_lt_of_le h (Nat.mul_le_mul_left k hn)

theorem shared_decrease (c : Pair) {x y z w : Nat}
    (h : c.higher x y w) (hn : c.nB ≤ c.nA) (hz : z ≤ w) : c.higher x y z := by
  obtain ⟨k, rfl⟩ := Nat.exists_eq_add_of_le hz
  unfold higher at *
  rw [← Nat.add_assoc, ← Nat.add_assoc, Nat.add_mul (_ + _ + z) k,
    Nat.add_mul (_ + _ + z) k] at h
  have := Nat.mul_le_mul_left k hn
  omega

/-- A strictly higher share is guaranteed exactly when both adverse corners pass.
Both are feasible assignments, so a failed test supplies a counterexample. -/
theorem robust_iff (c : Pair) :
    c.robust ↔ c.higher 0 c.privateB 0 ∧ c.higher 0 c.privateB c.shared := by
  constructor
  · intro h
    exact ⟨h _ _ _ (Nat.zero_le _) (Nat.le_refl _) (Nat.zero_le _),
      h _ _ _ (Nat.zero_le _) (Nat.le_refl _) (Nat.le_refl _)⟩
  · rintro ⟨lo, hi⟩ x y z _ hy hz
    apply c.private_mono (x := 0) (y := c.privateB) _ (Nat.zero_le x) hy
    rcases Nat.le_total c.nA c.nB with hn | hn
    · exact c.shared_increase lo hn (Nat.zero_le _)
    · exact c.shared_decrease hi hn hz

/-- A strictly higher share is attainable exactly when one favorable corner passes. -/
theorem possible_iff (c : Pair) :
    c.possible ↔ c.higher c.privateA 0 0 ∨ c.higher c.privateA 0 c.shared := by
  constructor
  · rintro ⟨x, y, z, hx, _, hz, h⟩
    have h' := c.private_mono h hx (Nat.zero_le y)
    rcases Nat.le_total c.nA c.nB with hn | hn
    · exact Or.inr (c.shared_increase h' hn hz)
    · exact Or.inl (c.shared_decrease h' hn (Nat.zero_le _))
  · rintro (h | h)
    · exact ⟨_, _, _, Nat.le_refl _, Nat.zero_le _, Nat.zero_le _, h⟩
    · exact ⟨_, _, _, Nat.le_refl _, Nat.zero_le _, Nat.le_refl _, h⟩

/-- Equal denominators cancel shared unknowns, even if the marginal intervals overlap. -/
theorem equal_sizes_iff (c : Pair) (h : c.nA = c.nB) :
    c.robust ↔ c.yesB + c.privateB < c.yesA := by
  rw [robust_iff]
  simp only [higher, h, Nat.mul_lt_mul_right c.posB, Nat.add_zero, Nat.add_lt_add_iff_right,
    and_self]

end Pair

/-- Synthetic data. Treating the shared unresolved papers independently
would miss a strict ordering which actually holds for every assignment. -/
def overlap : Pair := ⟨100, 100, 5, 4, 0, 0, 20, by decide, by decide, by decide, by decide⟩

theorem overlap_control :
    overlap.robust ∧ overlap.yesA < overlap.yesB + overlap.shared := by
  rw [Pair.robust_iff]
  unfold Pair.higher
  decide

/-- With unequal denominators, the *same* unresolved papers can reverse
the ranking. Both endpoint assignments here are feasible. -/
def reversal : Pair := ⟨200, 100, 6, 2, 0, 0, 10, by decide, by decide, by decide, by decide⟩

theorem reversal_control :
    reversal.higher 0 0 0 ∧
    (reversal.yesA + reversal.shared) * reversal.nB <
      (reversal.yesB + reversal.shared) * reversal.nA ∧
    reversal.possible ∧ ¬ reversal.robust := by
  rw [Pair.robust_iff, Pair.possible_iff]
  unfold Pair.higher
  decide

end FraudLib.SharedCoverage
