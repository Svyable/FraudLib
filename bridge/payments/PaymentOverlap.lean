import Init

/-!
# Money is counted by payment key, not by investigator link

Every panel contains unique record keys. Both panels use the same frozen
key-to-amount function, in integer cents of one currency and one source
release. Disagreeing rows for the same key must be resolved or quarantined
before applying this model. Identity, amounts, roles and source coverage
remain external inputs. In particular an investigator link does not imply
that the investigator was the recipient.
-/
set_option autoImplicit false
namespace FraudLib.PaymentOverlap

structure Panel (K : Type) where
  keys : List K
  unique : keys.Nodup

namespace Panel
variable {K : Type} [DecidableEq K]

/-- Add only right-hand keys not already in the left panel. -/
def merge (a b : Panel K) : Panel K where
  keys := a.keys ++ b.keys.filter (fun k => !decide (k ∈ a.keys))
  unique := by
    apply List.pairwise_append.mpr
    refine ⟨a.unique, List.Pairwise.filter _ b.unique, ?_⟩
    intro x hx y hy e
    subst y
    simp [hx] at hy

/-- Preserve the shared keys as a separate audit trail. -/
def shared (a b : Panel K) : Panel K where
  keys := b.keys.filter (fun k => decide (k ∈ a.keys))
  unique := List.Pairwise.filter _ b.unique

theorem mem_merge (a b : Panel K) (k : K) :
    k ∈ (a.merge b).keys ↔ k ∈ a.keys ∨ k ∈ b.keys := by
  by_cases h : k ∈ a.keys <;> simp [merge, h]

theorem mem_shared (a b : Panel K) (k : K) :
    k ∈ (a.shared b).keys ↔ k ∈ a.keys ∧ k ∈ b.keys := by
  simp [shared, and_comm]

/-- A single valuation prevents either source from silently overriding the other. -/
def total (a : Panel K) (cents : K → Nat) : Nat := (a.keys.map cents).sum

omit [DecidableEq K] in
private theorem sum_perm {xs ys : List K} (h : xs.Perm ys) (cents : K → Nat) :
    (xs.map cents).sum = (ys.map cents).sum := by
  induction h with
  | nil => rfl
  | cons _ _ ih => simp [ih]
  | swap => simp only [List.map_cons, List.sum_cons]; omega
  | trans _ _ ih₁ ih₂ => exact ih₁.trans ih₂

theorem merge_comm (a b : Panel K) (cents : K → Nat) :
    (a.merge b).total cents = (b.merge a).total cents := by
  apply sum_perm _ cents
  apply (List.perm_ext_iff_of_nodup (a.merge b).unique (b.merge a).unique).mpr
  simp only [mem_merge, or_comm, implies_true]

/-- Exact weighted inclusion–exclusion. All amounts are natural numbers. -/
theorem total_merge (a b : Panel K) (cents : K → Nat) :
    (a.merge b).total cents + (a.shared b).total cents = a.total cents + b.total cents := by
  have h := sum_perm (List.filter_append_perm (fun k => decide (k ∈ a.keys)) b.keys) cents
  simp only [List.map_append, List.sum_append] at h
  simp only [total, merge, shared, List.map_append, List.sum_append]
  omega

theorem count_merge (a b : Panel K) :
    (a.merge b).keys.length + (a.shared b).keys.length = a.keys.length + b.keys.length := by
  have h := (List.filter_append_perm (fun k => decide (k ∈ a.keys)) b.keys).length_eq
  rw [List.length_append] at h
  simp only [merge, shared, List.length_append]
  omega

/-- Reimporting a panel cannot increase the merged total. -/
theorem replay (a b : Panel K) (cents : K → Nat) :
    ((a.merge b).merge b).total cents = (a.merge b).total cents := by
  apply sum_perm _ cents
  apply (List.perm_ext_iff_of_nodup ((a.merge b).merge b).unique (a.merge b).unique).mpr
  intro k
  simp only [mem_merge, or_assoc, or_self]

omit [DecidableEq K] in
private theorem sum_pos (xs : List K) (cents : K → Nat) :
    0 < (xs.map cents).sum ↔ ∃ k ∈ xs, 0 < cents k := by
  induction xs with
  | nil => simp
  | cons k ks ih =>
    rw [List.map_cons, List.sum_cons, Nat.add_pos_iff_pos_or_pos, ih]
    simp

/-- Zero-cent shared rows make the positive-amount qualification necessary. -/
theorem overstates_iff (a b : Panel K) (cents : K → Nat) :
    (a.merge b).total cents < a.total cents + b.total cents ↔
      ∃ k ∈ a.keys, k ∈ b.keys ∧ 0 < cents k := by
  rw [← total_merge, Nat.lt_add_right_iff_pos]
  change 0 < ((a.shared b).keys.map cents).sum ↔ _
  rw [sum_pos]
  simp only [mem_shared, and_assoc]

end Panel

/-- CMS keys within a frozen snapshot use annual dataset identifier and record ID. -/
structure RecordKey where
  dataset : String
  recordId : Nat
  deriving DecidableEq

namespace CMS

/-- The only two shared payment keys in the screened panel and the separate trial
extract. The external data check must establish this premise for the snapshot. -/
def overlap : Panel RecordKey :=
  ⟨[⟨"fdc3c773-018a-412c-8a81-d7b8a13a037b", 933760271⟩,
    ⟨"ec9521bf-9d97-4603-814c-f4132d34bc4f", 1014037305⟩], by decide⟩

/-- Applying the overlap correction to the supplied primary panel and trial totals. -/
theorem trial_union (a b : Panel RecordKey) (cents : RecordKey → Nat)
    (ha : a.keys.length = 1029) (hb : b.keys.length = 966)
    (hs : (a.shared b).keys.Perm overlap.keys)
    (pa : a.total cents = 61994270 + 5218141 + 851918945)
    (pb : b.total cents = 993437444)
    (first : cents ⟨"fdc3c773-018a-412c-8a81-d7b8a13a037b", 933760271⟩ = 1198500)
    (second : cents ⟨"ec9521bf-9d97-4603-814c-f4132d34bc4f", 1014037305⟩ = 118200) :
    (a.merge b).keys.length = 1993 ∧ (a.merge b).total cents = 1911252100 ∧
    (a.shared b).total cents = 1316700 := by
  have h₁ := hs.length_eq
  have h₂ := Panel.sum_perm hs cents
  change (a.shared b).total cents = _ at h₂
  simp only [overlap, List.length_cons, List.length_nil, List.map_cons, List.map_nil,
    List.sum_cons, List.sum_nil, first, second] at h₁ h₂
  have h₃ := a.count_merge b
  have h₄ := a.total_merge b cents
  omega

/-- Two other payments have two investigator links each within the primary panel.
Their link overcount is distinct from the trial overlap correction. -/
theorem duplicated_links :
    1031 - 2 = (1029 : Nat) ∧ 51888040 + 31525735 = (83413775 : Nat) ∧
    851918945 + 83413775 = (935332720 : Nat) := by decide

end CMS
end FraudLib.PaymentOverlap
