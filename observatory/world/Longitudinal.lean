-- SPDX-License-Identifier: 0BSD
import Std

namespace FraudLib.Longitudinal

/-- A binary role compared on the same universe of distinct record keys. -/
structure Counts where
  before : Nat
  after : Nat
  kept : Nat
  gained : Nat
  lost : Nat
  population : Nat

def Valid (c : Counts) : Prop :=
  c.before = c.kept + c.lost ∧ c.after = c.kept + c.gained ∧
  c.kept + c.gained + c.lost ≤ c.population

def tally : List (Bool × Bool) → Counts
  | [] => ⟨0, 0, 0, 0, 0, 0⟩
  | (b,a) :: xs =>
    let c := tally xs
    ⟨c.before + (if b then 1 else 0), c.after + (if a then 1 else 0),
      c.kept + (if b && a then 1 else 0), c.gained + (if !b && a then 1 else 0),
      c.lost + (if b && !a then 1 else 0), c.population + 1⟩

theorem tally_valid (xs : List (Bool × Bool)) : Valid (tally xs) := by
  induction xs with
  | nil => simp [Valid, tally]
  | cons x xs ih =>
    rcases x with ⟨b,a⟩
    unfold Valid at *
    cases b <;> cases a <;> simp [tally] <;> omega

theorem balance (c : Counts) (h : Valid c) :
    c.before + c.gained = c.after + c.lost := by
  unfold Valid at h
  omega

/-- With marginals alone every integral gain in this interval is attainable. -/
theorem sharp (n b a g : Nat) (hb : b ≤ n) :
    (∃ k l, Valid ⟨b, a, k, g, l, n⟩) ↔ a - b ≤ g ∧ g ≤ min a (n - b) := by
  constructor
  · rintro ⟨k,l,h⟩
    simp only [Valid] at h
    omega
  · intro h
    refine ⟨a - g, b - (a - g), ?_⟩
    simp only [Valid]
    omega

theorem gain_unique (x y : Counts) (hx : Valid x) (hy : Valid y)
    (ha : x.after = y.after) (hk : x.kept = y.kept) : x.gained = y.gained := by
  unfold Valid at hx hy
  omega

/-- Equal totals can hide complete turnover. -/
theorem turnover (n : Nat) :
    Valid ⟨n,n,n,0,0,n+n⟩ ∧ Valid ⟨n,n,0,n,n,n+n⟩ := by
  simp [Valid]

/-- Consecutive comparisons telescope when the middle totals agree. -/
theorem compose (x y : Counts) (hx : Valid x) (hy : Valid y)
    (hm : x.after = y.before) :
    x.before + (x.gained + y.gained) = y.after + (x.lost + y.lost) := by
  have h₁ := balance x hx
  have h₂ := balance y hy
  omega

/-- A source must authenticate the exact submitted iD in the same author slot. -/
def accepts (wanted : String) : List (String × Bool) → Bool
  | [] => false
  | (s,b) :: xs => (wanted == s && b) || accepts wanted xs

theorem accepts_iff (wanted : String) (rows : List (String × Bool)) :
    accepts wanted rows = true ↔ (wanted,true) ∈ rows := by
  induction rows with
  | nil => simp [accepts]
  | cons x xs ih =>
    rcases x with ⟨s,b⟩
    cases b <;> simp [accepts, ih]

theorem different_slot :
    accepts "A" [("A",false),("B",true)] = false := by decide

/-- Pinned 28–29 December comparison. The build checks all six numerical
fields of each witness against verified blocks, in source role order. -/
theorem december :
    Valid ⟨36444,36470,36444,26,0,41613212⟩ ∧
    Valid ⟨35070,35100,35070,30,0,41613212⟩ ∧
    Valid ⟨357914,358066,357914,152,0,41613212⟩ ∧
    Valid ⟨219319,219514,219319,195,0,41613212⟩ ∧
    Valid ⟨4846,4849,4846,3,0,41613212⟩ ∧
    Valid ⟨4268,4274,4268,6,0,41613212⟩ ∧
    Valid ⟨0,0,0,0,0,41613212⟩ ∧
    Valid ⟨1714,1714,1714,0,0,41613212⟩ := by
  unfold Valid
  decide

end FraudLib.Longitudinal
