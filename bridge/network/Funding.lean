import LibLib.Registry

/-!
A project can be visible via many authors, papers, affiliations and exports.
Count its key once. Fix a currency and a reporting basis for each query.
Each key has one reconciled budget and at least one possible destination.
No exposure estimate here is evidence of payment or inappropriate conduct.
-/
set_option autoImplicit false
namespace FraudLib.Funding
open LibLib.Ledger

structure Key where
  agency : String
  reference : String
  currency : String
  deriving DecidableEq

/-- Links are witnesses for visibility. They carry no amounts. -/
structure Incidence where
  award : Key
  vertex : String
  deriving DecidableEq

def visible (unit : String) (accept : String → Bool) (links : List Incidence) : List Key :=
  dedup ((links.filter fun e => e.award.currency == unit && accept e.vertex).map Incidence.award)

theorem visible_nodup (u : String) (s : String → Bool) (xs : List Incidence) :
    (visible u s xs).Nodup := dedup_nodup _

theorem mem_visible (u : String) (s : String → Bool) (xs : List Incidence) (k : Key) :
    k ∈ visible u s xs ↔ k.currency = u ∧ ∃ e ∈ xs, e.award = k ∧ s e.vertex = true := by
  simp only [visible, mem_dedup, List.mem_map, List.mem_filter, Bool.and_eq_true, beq_iff_eq]
  constructor
  · rintro ⟨e, ⟨he, hu, hs⟩, rfl⟩
    exact ⟨hu,e,he,rfl,hs⟩
  · rintro ⟨hu,e,he,rfl,hs⟩
    exact ⟨e,⟨he,hu,hs⟩,rfl⟩

/-- Unobserved or non-publication uses can be represented as an outside destination. -/
structure Budget where
  amount : Nat
  inside : Bool
  outside : Bool
  available : inside = true ∨ outside = true

def low (b : Budget) : Nat := if b.outside then 0 else b.amount
def high (b : Budget) : Nat := if b.inside then b.amount else 0

/-- Realized amounts must be conserved and routed only to available destinations. -/
def Split (b : Budget) (x y : Nat) : Prop :=
  x + y = b.amount ∧ (0 < x → b.inside = true) ∧ (0 < y → b.outside = true)

theorem low_le_high (b : Budget) : low b ≤ high b := by
  rcases b.available with h|h
  · cases ho : b.outside <;> simp [low, high, h, ho]
  · simp [low, h]

theorem split_iff (b : Budget) (x : Nat) :
    (∃ y, Split b x y) ↔ low b ≤ x ∧ x ≤ high b := by
  constructor
  · rintro ⟨y, sum, i, o⟩
    unfold low high
    constructor
    · split
      · omega
      · rename_i he
        have : ¬0 < y := fun h => he (o h)
        omega
    · split
      · omega
      · rename_i he
        have : ¬0 < x := fun h => he (i h)
        omega
  · rintro ⟨hl,hh⟩
    unfold low at hl
    unfold high at hh
    refine ⟨b.amount - x, ?_, ?_, ?_⟩
    · split at hh <;> omega
    · intro hp
      split at hh <;> first | assumption | omega
    · intro hp
      split at hl <;> first | assumption | omega

/-- A witness is a list of actual splits, one per unique award, in input order. -/
inductive Realizes : List Budget → Nat → Prop where
  | empty : Realizes [] 0
  | next {b : Budget} {bs : List Budget} {x y z : Nat} :
      Split b x y → Realizes bs z → Realizes (b :: bs) (x + z)

def lower (bs : List Budget) := (bs.map low).sum
def upper (bs : List Budget) := (bs.map high).sum

theorem lower_le_upper (bs : List Budget) : lower bs ≤ upper bs := by
  induction bs with
  | nil => exact Nat.le_refl _
  | cons b bs ih =>
    simp only [lower, upper, List.map_cons, List.sum_cons] at *
    exact Nat.add_le_add (low_le_high b) ih

/-- Sharp identified set with indivisible minor units. The proof fills every gap. -/
theorem attainable_iff (bs : List Budget) (n : Nat) :
    Realizes bs n ↔ lower bs ≤ n ∧ n ≤ upper bs := by
  induction bs generalizing n with
  | nil =>
    constructor
    · intro h; cases h; simp [lower, upper]
    · intro h; simp [lower, upper] at h; subst n; exact .empty
  | cons b bs ih =>
    have l : lower (b :: bs) = low b + lower bs := by simp [lower]
    have u : upper (b :: bs) = high b + upper bs := by simp [upper]
    rw [l,u]
    constructor
    · intro h
      cases h with
      | next split tail =>
        have hb := (split_iff _ _).mp ⟨_,split⟩
        have ht := (ih _).mp tail
        omega
    · rintro ⟨hl, hu⟩
      let x := max (low b) (n - upper bs)
      have h0 := low_le_high b
      have ht := lower_le_upper bs
      have hx : low b ≤ x ∧ x ≤ high b := by unfold x; omega
      obtain ⟨y, hy⟩ := (split_iff b x).mpr hx
      have hr : Realizes bs (n-x) := (ih _).mpr (by unfold x; omega)
      have hn : x + (n-x) = n := by unfold x; omega
      exact hn ▸ Realizes.next hy hr

theorem identifiable_iff (bs : List Budget) :
    (∀ i j, Realizes bs i → Realizes bs j → i = j) ↔ lower bs = upper bs := by
  simp only [attainable_iff]
  constructor
  · intro h
    exact h _ _ ⟨Nat.le_refl _,lower_le_upper bs⟩ ⟨lower_le_upper bs,Nat.le_refl _⟩
  · intros; omega

private theorem perm_sum {α : Type} (f : α → Nat) {xs ys : List α} (h : xs.Perm ys) :
    (xs.map f).sum = (ys.map f).sum := by
  induction h with
  | nil => rfl
  | cons _ _ ih => simp [ih]
  | swap => simp only [List.map_cons,List.sum_cons]; omega
  | trans _ _ h₁ h₂ => exact h₁.trans h₂

/-- Changing incidence multiplicities cannot alter even one feasible answer. -/
theorem same_answers (u : String) (s : String → Bool) (budget : Key → Budget)
    (xs ys : List Incidence) (h : ∀ e, e ∈ xs ↔ e ∈ ys) (n : Nat) :
    Realizes ((visible u s xs).map budget) n ↔ Realizes ((visible u s ys).map budget) n := by
  have hp : (visible u s xs).Perm (visible u s ys) := by
    apply (List.perm_ext_iff_of_nodup (visible_nodup _ _ _) (visible_nodup _ _ _)).mpr
    intro k; simp only [mem_visible,h]
  have p := hp.map budget
  simp only [attainable_iff, lower, upper, perm_sum low p, perm_sum high p]

theorem daily_replay (u : String) (s : String → Bool) (budget : Key → Budget)
    (xs ys : List Incidence) (n : Nat) :
    Realizes ((visible u s ((xs ++ ys) ++ ys)).map budget) n ↔
    Realizes ((visible u s (xs ++ ys)).map budget) n :=
  same_answers _ _ _ _ _ (by intro e; simp only [List.mem_append, or_assoc, or_self]) _

/-- A positive budget crossing the cut produces a nontrivial ambiguity interval. -/
theorem ambiguous_iff (bs : List Budget) :
    lower bs < upper bs ↔ ∃ b ∈ bs, 0 < b.amount ∧ b.inside = true ∧ b.outside = true := by
  induction bs with
  | nil => simp [lower,upper]
  | cons b bs ih =>
    have a := lower_le_upper bs
    have h := low_le_high b
    have one : low b < high b ↔ 0 < b.amount ∧ b.inside = true ∧ b.outside = true := by
      cases hi : b.inside <;> cases ho : b.outside <;> simp [low,high,hi,ho]
    have t : lower (b::bs) < upper (b::bs) ↔ low b < high b ∨ lower bs < upper bs := by
      simp only [lower,upper,List.map_cons,List.sum_cons] at *
      omega
    rw [t, one, ih]
    simp

end FraudLib.Funding
