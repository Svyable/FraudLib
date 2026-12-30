import Std
set_option autoImplicit false
namespace FraudLib.ReportCover

def Covers (needs : List (List Nat)) (plan : List Nat) : Prop :=
  ∀ g ∈ needs, ∃ x ∈ g, x ∈ plan

/-- Each of the first m requirements can use only reports with its
own residue. This gives a lower bound even for a plan with repeats. -/
def packed (k : Nat) : Nat → List (List Nat) → Bool
  | 0, _ => true
  | _+1, [] => false
  | i+1, g :: gs => g.all (fun x => x % k == i) && packed k i gs

theorem labelCoverage {k m : Nat} {needs : List (List Nat)} {plan : List Nat}
    (h : packed k m needs = true) (hc : Covers needs plan) :
    ∀ i < m, i ∈ plan.map (fun x => x % k) := by
  induction m generalizing needs with
  | zero => intro i hi; omega
  | succ m ih =>
    cases needs with
    | nil => simp [packed] at h
    | cons g gs =>
      simp only [packed, Bool.and_eq_true, List.all_eq_true, beq_iff_eq] at h
      intro i hi
      by_cases he : i = m
      · obtain ⟨x,hg,hp⟩ := hc g (by simp)
        exact List.mem_map.mpr ⟨x,hp,(h.1 x hg).trans he.symm⟩
      · exact ih h.2 (fun r hr => hc r (List.mem_cons_of_mem _ hr)) i (by omega)

theorem labelBound {m : Nat} {xs : List Nat} (h : ∀ i < m, i ∈ xs) :
    m ≤ xs.length := by
  induction m generalizing xs with
  | zero => exact Nat.zero_le _
  | succ m ih =>
    have hm := h m (by omega)
    have hl := ih (xs := xs.erase m) (by
      intro i hi
      exact (List.mem_erase_of_ne (by omega : i ≠ m)).mpr (h i (by omega)))
    rw [List.length_erase_of_mem hm] at hl
    have hn : 0 < xs.length := List.length_pos_of_mem hm
    omega

def verify (k : Nat) (needs : List (List Nat)) : Bool :=
  packed k k needs && needs.all (fun g => g.any (fun x => decide (x < k)))

theorem optimal {k : Nat} {needs : List (List Nat)}
    (h : verify k needs = true) :
    Covers needs (List.range k) ∧ (List.range k).length = k ∧
      ∀ plan, Covers needs plan → k ≤ plan.length := by
  simp only [verify, Bool.and_eq_true, List.all_eq_true, List.any_eq_true,
    decide_eq_true_eq] at h
  refine ⟨?_, List.length_range, ?_⟩
  · intro g hg
    obtain ⟨x,hx,lt⟩ := h.2 g hg
    exact ⟨x,hx,List.mem_range.mpr lt⟩
  · intro plan hp
    have bound := labelBound (labelCoverage h.1 hp)
    simpa using bound

end FraudLib.ReportCover
