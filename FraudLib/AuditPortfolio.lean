import Std

/-!
# F012 · Exact allocation of a finite review budget

A review reveals a binary signal before a binary follow-up decision. We use
nonnegative integer joint masses, so all expected losses are scaled by total
mass. Compare items only on a common scale. Outcomes and loss weights are
inputs to the model. They do not establish any real-world claim.

For an additive objective and indivisible items, the dynamic program stores
a score and its witness for every budget. Each input position is available
once. Interacting reviews, shared costs and adaptive choices between reviews
are outside this model.
-/

set_option autoImplicit false

namespace FraudLib.AuditPortfolio

/-- Masses for (positive target, positive signal), (negative target, positive
signal), (positive target, negative signal), (negative target, negative signal).
The penalties are for missing a target or ordering unnecessary follow-up. -/
structure Review where
  tp : Nat
  fp : Nat
  fn : Nat
  tn : Nat
  miss : Nat
  extra : Nat

def beforeLoss (r : Review) : Nat :=
  min ((r.tp + r.fn) * r.miss) ((r.fp + r.tn) * r.extra)

def afterLoss (r : Review) : Nat :=
  min (r.tp * r.miss) (r.fp * r.extra) + min (r.fn * r.miss) (r.tn * r.extra)

def benefit (r : Review) : Nat := beforeLoss r - afterLoss r

/-- Optimal use of the signal includes the option to ignore it. -/
theorem after_le_before (r : Review) : afterLoss r ≤ beforeLoss r := by
  unfold afterLoss beforeLoss
  rw [Nat.add_mul, Nat.add_mul]
  omega

/-- The subtraction defining benefit never clips a loss increase. -/
theorem benefit_exact (r : Review) : afterLoss r + benefit r = beforeLoss r := by
  have h := after_le_before r
  unfold benefit
  omega

/-- Strict value requires a strict reversal of the preferred action. -/
theorem benefit_pos_iff (r : Review) :
    0 < benefit r ↔
      (r.tp * r.miss < r.fp * r.extra ∧ r.tn * r.extra < r.fn * r.miss) ∨
      (r.fp * r.extra < r.tp * r.miss ∧ r.fn * r.miss < r.tn * r.extra) := by
  unfold benefit beforeLoss afterLoss
  rw [Nat.add_mul, Nat.add_mul]
  omega

structure Audit where
  cost : Nat
  gain : Nat
  deriving DecidableEq, Repr

def fromReview (cost : Nat) (r : Review) : Audit := ⟨cost, benefit r⟩

def spend : List Audit → Nat
  | [] => 0
  | a :: xs => a.cost + spend xs

def value : List Audit → Nat
  | [] => 0
  | a :: xs => a.gain + value xs

structure Plan where
  score : Nat
  picked : List Audit
  deriving DecidableEq, Repr

/-- Selection is by input position. Equal items may represent different audits. -/
structure Optimal (xs : List Audit) (b : Nat) (p : Plan) : Prop where
  sub : List.Sublist p.picked xs
  fits : spend p.picked ≤ b
  exactScore : value p.picked = p.score
  upper : ∀ ys, List.Sublist ys xs → spend ys ≤ b → value ys ≤ p.score

/-- Ties omit the current item. Even a zero-cost item uses the previous row. -/
def step (a : Audit) (b : Nat) (skip tail : Plan) : Plan :=
  if a.cost ≤ b ∧ skip.score < a.gain + tail.score then
    ⟨a.gain + tail.score, a :: tail.picked⟩
  else skip

theorem step_optimal (a : Audit) (xs : List Audit) (b : Nat) (skip tail : Plan)
    (hs : Optimal xs b skip) (ht : Optimal xs (b - a.cost) tail) :
    Optimal (a :: xs) b (step a b skip tail) := by
  have hskip : skip.score ≤ (step a b skip tail).score := by
    unfold step
    split
    · change skip.score ≤ a.gain + tail.score
      omega
    · exact Nat.le_refl _
  have htake (h : a.cost ≤ b) : a.gain + tail.score ≤ (step a b skip tail).score := by
    unfold step
    split
    · exact Nat.le_refl _
    · change a.gain + tail.score ≤ skip.score
      omega
  have bound : ∀ ys, List.Sublist ys (a :: xs) → spend ys ≤ b →
      value ys ≤ (step a b skip tail).score := by
    intro ys hsub hcost
    cases hsub with
    | cons _ h => exact Nat.le_trans (hs.upper _ h hcost) hskip
    | cons_cons _ h =>
      rw [spend] at hcost
      rw [value]
      have h₁ := ht.upper _ h (by omega)
      have h₂ := htake (by omega)
      omega
  refine ⟨?_, ?_, ?_, bound⟩
  · unfold step
    split
    · exact List.Sublist.cons_cons a ht.sub
    · exact List.Sublist.cons a hs.sub
  · unfold step
    split
    · change spend (a :: tail.picked) ≤ b
      rw [spend]
      have h := ht.fits
      omega
    · exact hs.fits
  · unfold step
    split
    · change value (a :: tail.picked) = a.gain + tail.score
      rw [value, ht.exactScore]
    · exact hs.exactScore

/-- One row for all capacities from 0 to cap, computed from the suffix row. -/
def row (cap : Nat) : List Audit → Vector Plan (cap + 1)
  | [] => Vector.ofFn fun _ => ⟨0, []⟩
  | a :: xs =>
    let prev := row cap xs
    Vector.ofFn fun i =>
      step a i.val (getElem prev i.val i.isLt)
        (getElem prev (i.val - a.cost) (Nat.lt_of_le_of_lt (Nat.sub_le _ _) i.isLt))

theorem row_optimal (cap : Nat) (xs : List Audit) (b : Nat) (hb : b < cap + 1) :
    Optimal xs b (row cap xs)[b] := by
  induction xs generalizing b with
  | nil =>
    simp only [row, Vector.getElem_ofFn]
    refine ⟨List.Sublist.slnil, Nat.zero_le _, rfl, ?_⟩
    intro ys h _
    cases h
    exact Nat.le_refl _
  | cons a xs ih =>
    simp only [row, Vector.getElem_ofFn]
    exact step_optimal a xs b _ _ (ih b hb) (ih (b - a.cost) (by omega))

def allocate (xs : List Audit) (budget : Nat) : Plan :=
  (row budget xs)[budget]'(Nat.lt_succ_self budget)

theorem allocate_optimal (xs : List Audit) (b : Nat) : Optimal xs b (allocate xs b) :=
  row_optimal b xs b (Nat.lt_succ_self b)

theorem target_iff (xs : List Audit) (b target : Nat) :
    (∃ ys, List.Sublist ys xs ∧ spend ys ≤ b ∧ target ≤ value ys) ↔
      target ≤ (allocate xs b).score := by
  have h := allocate_optimal xs b
  constructor
  · rintro ⟨ys, hs, hc, hv⟩
    exact Nat.le_trans hv (h.upper ys hs hc)
  · intro hv
    exact ⟨_, h.sub, h.fits, by rw [h.exactScore]; exact hv⟩

theorem budget_mono (xs : List Audit) {b c : Nat} (hbc : b ≤ c) :
    (allocate xs b).score ≤ (allocate xs c).score := by
  have h := allocate_optimal xs b
  rw [← h.exactScore]
  exact (allocate_optimal xs c).upper _ h.sub (Nat.le_trans h.fits hbc)

/-- A useful signal with imperfect sensitivity and specificity. -/
theorem imperfect_review : benefit ⟨8, 2, 2, 8, 1, 1⟩ = 6 := by decide

theorem uninformative_review : benefit ⟨5, 5, 5, 5, 1, 1⟩ = 0 := by decide

/-- The highest density 7/4 leaves room for one of the two 8/5 items.
The last two together attain 16. The density-first plan earns 15. -/
theorem density_counterexample :
    7 * 5 > 8 * 4 ∧
    spend [⟨4, 7⟩, ⟨5, 8⟩] ≤ 10 ∧ spend [⟨4, 7⟩, ⟨5, 8⟩, ⟨5, 8⟩] > 10 ∧
    value [⟨4, 7⟩, ⟨5, 8⟩] = 15 ∧
    allocate [⟨4, 7⟩, ⟨5, 8⟩, ⟨5, 8⟩] 10 = ⟨16, [⟨5, 8⟩, ⟨5, 8⟩]⟩ := by
  simp only [allocate, row, Vector.getElem_ofFn]
  decide +kernel

theorem free_item_once :
    allocate [⟨0, 3⟩, ⟨1, 5⟩] 0 = ⟨3, [⟨0, 3⟩]⟩ := by
  simp only [allocate, row, Vector.getElem_ofFn]
  decide +kernel

end FraudLib.AuditPortfolio
