import Std

/-!
# F007 · Adaptive screening on finite null trees

Encode null probabilities by integer leaf weights with a common denominator.
Labels may carry the full history. At each node, `capital` is the local score
times the mass below that node, in fixed units. A valid strategy can discard
capital but cannot increase it in aggregate when branching. This is a finite
integer version of the supermartingale condition behind Ville's inequality.
No independence between successive looks or between strategies is required.

For a positive root mass N and initial capital ≤ N, the probability of
ever reaching score t > 0 is at most floor(N/t)/N. Arbitrary finite depth,
uneven branch lengths and early stopping are allowed. The attainable bound
also covers non-unit starting capital, so rational thresholds can be encoded
by scaling capital and the threshold by the same integer.

The model requires a justified null law and strategy. A large numerical
similarity, a p-value or a count of flags alone does not supply either.
-/

set_option autoImplicit false

namespace FraudLib.Anytime

inductive Tree (α : Type) where
  | leaf (label : α) (weight : Nat)
  | fork (label : α) (left right : Tree α)

variable {α : Type}

def root : Tree α → α
  | .leaf x _ => x
  | .fork x _ _ => x

def mass : Tree α → Nat
  | .leaf _ n => n
  | .fork _ l r => mass l + mass r

/-- Local budget check at every history, including histories not reached
after the chosen stopping time. -/
def Valid (c : α → Nat) : Tree α → Prop
  | .leaf _ _ => True
  | .fork x l r =>
    c (root l) + c (root r) ≤ c x ∧ Valid c l ∧ Valid c r

/-- A rule can inspect the observed label and the node's null mass. -/
abbrev Rule (α : Type) := α → Nat → Bool

def firstHit (p : Rule α) : Tree α → Nat
  | .leaf x n => if p x n then n else 0
  | .fork x l r =>
    if p x (mass l + mass r) then mass l + mass r else firstHit p l + firstHit p r

/-- Charge the entire capital on first stopping, with no payment for
arriving at an unselected terminal node. -/
def stopped (p : Rule α) (c : α → Nat) : Tree α → Nat
  | .leaf x n => if p x n then c x else 0
  | .fork x l r =>
    if p x (mass l + mass r) then c x else stopped p c l + stopped p c r

theorem firstHit_le_mass (p : Rule α) (s : Tree α) : firstHit p s ≤ mass s := by
  induction s with
  | leaf x n =>
    simp only [firstHit, mass]
    split <;> omega
  | fork x l r ihl ihr =>
    simp only [firstHit, mass]
    split <;> omega

theorem optional_stopping (p : Rule α) (c : α → Nat) (s : Tree α)
    (h : Valid c s) : stopped p c s ≤ c (root s) := by
  induction s with
  | leaf x n =>
    simp only [stopped, root]
    split <;> omega
  | fork x l r ihl ihr =>
    simp only [Valid] at h
    simp only [stopped, root]
    split
    · exact Nat.le_refl _
    · exact Nat.le_trans (Nat.add_le_add (ihl h.2.1) (ihr h.2.2)) h.1

/-- Every selected node covers its full null mass at the stated price. -/
theorem covered_stops (p : Rule α) (c : α → Nat) (t : Nat) (s : Tree α)
    (cover : ∀ x n, p x n = true → n * t ≤ c x) :
    firstHit p s * t ≤ stopped p c s := by
  induction s with
  | leaf x n =>
    by_cases h : p x n = true
    · simpa only [firstHit, stopped, ite_eq_left h] using cover x n h
    · simp [firstHit, stopped, h]
  | fork x l r ihl ihr =>
    by_cases h : p x (mass l + mass r) = true
    · simpa only [firstHit, stopped, ite_eq_left h] using cover x _ h
    · simpa only [firstHit, stopped, ite_eq_right h, Nat.add_mul] using Nat.add_le_add ihl ihr

def reaches (c : α → Nat) (t : Nat) : Rule α :=
  fun x n => decide (n * t ≤ c x)

/-- Finite crossing inequality at any horizon, in unnormalized null units. -/
theorem ville (c : α → Nat) (t : Nat) (s : Tree α) (h : Valid c s) :
    firstHit (reaches c t) s * t ≤ c (root s) := by
  apply Nat.le_trans _ (optional_stopping (reaches c t) c s h)
  apply covered_stops
  intro x n hx
  exact of_decide_eq_true hx

theorem crossing_bound (c : α → Nat) {t : Nat} (ht : 0 < t) (s : Tree α)
    (h : Valid c s) :
    firstHit (reaches c t) s ≤ min (mass s) (c (root s) / t) := by
  exact Nat.le_min.mpr ⟨firstHit_le_mass _ _, (Nat.le_div_iff_mul_le ht).mpr (ville c t s h)⟩

/-- Exact feasibility of at least k units of crossing mass under an initial
capital cap b. A single split suffices to attain the extremal tail. -/
theorem crossing_possible_iff (n b t k : Nat) :
    (∃ s : Tree Nat, mass s = n ∧ Valid id s ∧ root s ≤ b ∧
      k ≤ firstHit (reaches id t) s) ↔ k ≤ n ∧ k * t ≤ b := by
  constructor
  · rintro ⟨s, hs, hv, hb, hk⟩
    constructor
    · exact Nat.le_trans hk (hs ▸ firstHit_le_mass (reaches id t) s)
    · exact Nat.le_trans (Nat.mul_le_mul_right t hk) (Nat.le_trans (ville id t s hv) hb)
  · rintro ⟨hkn, hkt⟩
    refine ⟨.fork (k * t) (.leaf (k * t) k) (.leaf 0 (n - k)), ?_, ?_, hkt, ?_⟩
    · simp only [mass]
      omega
    · simp [Valid, root]
    · -- Split before reducing the child masses, keeping the decision
      -- instance and the displayed condition definitionally aligned.
      rw [firstHit]
      split
      · change k ≤ k + (n - k)
        exact Nat.le_add_right _ _
      · have hit : reaches id t (k * t) k = true := by simp [reaches]
        rw [firstHit, ite_eq_left hit]
        exact Nat.le_add_right _ _

theorem crossing_attained (n b : Nat) {t : Nat} (ht : 0 < t) :
    ∃ s : Tree Nat, mass s = n ∧ Valid id s ∧ root s ≤ b ∧
      firstHit (reaches id t) s = min n (b / t) := by
  obtain ⟨s, hs, hv, hb, hk⟩ := (crossing_possible_iff n b t (min n (b / t))).mpr
    ⟨Nat.min_le_left _ _, (Nat.le_div_iff_mul_le ht).mp (Nat.min_le_right _ _)⟩
  refine ⟨s, hs, hv, hb, Nat.le_antisymm ?_ hk⟩
  apply Nat.le_min.mpr
  constructor
  · exact hs ▸ firstHit_le_mass (reaches id t) s
  · exact (Nat.le_div_iff_mul_le ht).mpr (Nat.le_trans (ville id t s hv) hb)

/-- Nonnegative integer portfolios permit rational weights after a common
rescaling. The weights are chosen before the experiment. -/
def mix (a b : Nat) (c d : α → Nat) (x : α) : Nat := a * c x + b * d x

theorem mix_valid (a b : Nat) (c d : α → Nat) (s : Tree α)
    (hc : Valid c s) (hd : Valid d s) : Valid (mix a b c d) s := by
  induction s with
  | leaf x n => exact True.intro
  | fork x l r ihl ihr =>
    simp only [Valid] at hc hd ⊢
    refine ⟨?_, ihl hc.2.1 hd.2.1, ihr hc.2.2 hd.2.2⟩
    have h := Nat.add_le_add (Nat.mul_le_mul_left a hc.1) (Nat.mul_le_mul_left b hd.1)
    simp only [Nat.mul_add] at h
    simp only [mix]
    omega

/-- Stop on either component, with preallocated integer multipliers. The
two scores may be wholly dependent and may first cross at different times. -/
theorem either_bound (a b : Nat) (c d : α → Nat) (t : Nat) (s : Tree α)
    (hc : Valid c s) (hd : Valid d s) :
    firstHit (fun x n => reaches (fun y => a * c y) t x n ||
      reaches (fun y => b * d y) t x n) s * t ≤ mix a b c d (root s) := by
  refine Nat.le_trans (covered_stops _ (mix a b c d) t s ?_)
    (optional_stopping _ _ _ (mix_valid a b c d s hc hd))
  intro x n hx
  simp only [reaches, Bool.or_eq_true, decide_eq_true_eq] at hx
  simp only [mix]
  omega

/-- A single scheduled look, ignoring branches that have already ended. -/
def atLook (p : Rule α) : Nat → Tree α → Nat
  | 0, s => if p (root s) (mass s) then mass s else 0
  | _ + 1, .leaf _ _ => 0
  | i + 1, .fork _ l r => atLook p i l + atLook p i r

/-- One early alert and one disjoint late alert, each of null mass 1/20.
Labels encode proposed capital, and the zero-weight leaf pads the early
branch to put all terminal observations at the same depth. -/
def twoLooks : Tree Nat :=
  .fork 20 (.fork 20 (.leaf 0 1) (.leaf 0 0)) (.fork 20 (.leaf 20 1) (.leaf 0 18))

theorem repeated_looks_control :
    mass twoLooks = 20 ∧
    atLook (reaches id 20) 0 twoLooks = 0 ∧
    atLook (reaches id 20) 1 twoLooks = 1 ∧
    atLook (reaches id 20) 2 twoLooks = 1 ∧
    firstHit (reaches id 20) twoLooks = 2 ∧
    ¬ Valid id twoLooks := by
  simp only [twoLooks, mass, atLook, reaches, root, firstHit, Valid]
  decide

theorem rounded_bound_control :
    (∃ s : Tree Nat, mass s = 103 ∧ Valid id s ∧ root s ≤ 103 ∧
      firstHit (reaches id 20) s = 5) ∧
    ¬ (∃ s : Tree Nat, mass s = 103 ∧ Valid id s ∧ root s ≤ 103 ∧
      6 ≤ firstHit (reaches id 20) s) := by
  constructor
  · exact crossing_attained 103 103 (t := 20) (by decide)
  · rw [crossing_possible_iff]
    decide

end FraudLib.Anytime
