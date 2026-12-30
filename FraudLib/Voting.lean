import FraudLib.Simultaneous
import FraudLib.PredictiveValue
import FraudLib.Anytime

/-!
# Precision of a voting screen under two conditional laws

Within each class we have N equally weighted atoms and only upper bounds on
column counts. The null columns count positives. Target columns count misses.
With m checks the failure of a k-vote rule is at least m-k+1 misses.
The two conditional panels are unrestricted and can be chosen separately.
Neither a cap nor a prevalence interval is estimated from the inspected flags.
-/

set_option autoImplicit false
namespace FraudLib.Voting

open Simultaneous PredictiveValue

/-- A representative after putting all successful rows first. -/
def Exact (n k r : Nat) (caps : List Nat) : Prop :=
  r ≤ n ∧ ∃ f, Panel n caps f ∧ ∀ i < n, (i < r ↔ k ≤ f i)

theorem empty_panel (n : Nat) (bs : List Nat) : Panel n bs (fun _ => 0) := by
  induction bs with
  | nil => exact Panel.empty
  | cons b bs ih =>
    exact Panel.add (fun _ => 0) (by intros; decide)
      (by rw [total_zero]; exact Nat.zero_le _) ih

/-- Marginal upper bounds allow the remaining rows to stay completely blank. -/
theorem exact_iff (n k r : Nat) (caps : List Nat) (hk : 0 < k) :
    Exact n k r caps ↔ Possible n k r caps := by
  constructor
  · rintro ⟨hn, f, p, he⟩
    exact ⟨hn, f, p, fun i hi => (he i (by omega)).mp hi⟩
  · intro h
    obtain ⟨hn, hb⟩ := (possible_iff n k r caps).mp h
    by_cases hz : r = 0
    · subst r
      exact ⟨hn, _, empty_panel n caps, fun i _ => by omega⟩
    have hr : 0 < r := by omega
    refine ⟨hn, _, construct n r caps hr hn, ?_⟩
    intro i _
    have hd : k ≤ capacity r caps / r :=
      (Nat.le_div_iff_mul_le hr).mpr (by rw [Nat.mul_comm]; exact hb)
    rw [level]
    split <;> omega

abbrev Maximum (n k r : Nat) (caps : List Nat) : Prop :=
  Possible n k r caps ∧ ∀ s, Possible n k s caps → s ≤ r

theorem support {n k r : Nat} {caps : List Nat} (hk : 0 < k)
    (h : Maximum n k r caps) (s : Nat) : Exact n k s caps ↔ s ≤ r := by
  rw [exact_iff _ _ _ _ hk]
  exact ⟨h.2 _, downward h.1⟩

theorem complement {m k positives : Nat} (h : positives ≤ m) (hk : k ≤ m) :
    positives < k ↔ m - k + 1 ≤ m - positives := by omega

/-- Every pair of conditional rates in this rectangle is actually attained.
Here s counts true positives and f counts false positives in their own classes. -/
theorem rectangle {n k m u v : Nat} {bad miss : List Nat}
    (hk : 0 < k) (hu : Maximum n k u bad) (hv : Maximum n (m-k+1) v miss)
    (s f : Nat) :
    (s ≤ n ∧ Exact n (m-k+1) (n-s) miss ∧ Exact n k f bad) ↔
      n-v ≤ s ∧ s ≤ n ∧ 0 ≤ f ∧ f ≤ u := by
  rw [support (by omega) hv, support hk hu]
  omega

/-- Reducing a whole family of joint laws and prevalence values to three
corners. The first two guard undefined precision at either endpoint. -/
theorem robust_iff {n k u v pl pu a b : Nat} {bad miss : List Nat}
    (hk : 0 < k) (same : miss.length = bad.length)
    (hp : pl ≤ pu) (hu : Maximum n k u bad)
    (hv : Maximum n (miss.length-k+1) v miss) :
    (∀ p s f, pl ≤ p → p ≤ pu → s ≤ n →
      Exact n (bad.length-k+1) (n-s) miss → Exact n k f bad →
      Meets n p s f a b) ↔
    0 < flags n pl (n-v) 0 ∧ 0 < flags n pu (n-v) 0 ∧
      Meets n pl (n-v) u a b := by
  rw [same] at hv
  have box := box_iff (n := n) (a := a) (b := b) hp
    (Nat.sub_le n v) (Nat.zero_le u)
  rw [← box]
  constructor
  · intro h p s f lo hi l r z w
    obtain ⟨hs, em, ef⟩ := (rectangle hk hu hv s f).mpr ⟨l, r, z, w⟩
    exact h p s f lo hi hs em ef
  · intro h p s f lo hi hs em ef
    obtain ⟨l, r, z, w⟩ := (rectangle hk hu hv s f).mp ⟨hs, em, ef⟩
    exact h p s f lo hi l r z w

/-- A valid sequential check contributes a marginal cap to the panel model.
Equality for arbitrary panels would additionally require a common realization
of the specified strategies. -/
theorem sequential_cap {α : Type} {c : α → Nat} {t : Nat} (ht : 0 < t)
    (s : Anytime.Tree α) (h : Anytime.Valid c s) (b : Nat)
    (hb : c (Anytime.root s) ≤ b) :
    Anytime.firstHit (Anytime.reaches c t) s ≤ min (Anytime.mass s) (b / t) := by
  have hc := Anytime.crossing_bound c ht s h
  have hd : c (Anytime.root s) / t ≤ b / t := Nat.div_le_div_right hb
  omega

theorem voting_control :
    Maximum 1000 2 5 [100,3,2] ∧ Maximum 1000 2 45 [20,30,40] ∧
    Meets 1000 1 955 5 16 100 ∧ ¬ Meets 1000 1 955 5 17 100 := by
  exact ⟨two_of_three, (maximum_iff _ _ _ _).mpr (by decide), by decide, by decide⟩

end FraudLib.Voting
