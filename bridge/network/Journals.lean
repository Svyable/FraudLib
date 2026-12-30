import Funding
set_option autoImplicit false
namespace FraudLib.Journals

/-- One conserving split for each award in source order. -/
inductive Pays : List Nat → Nat → Nat → Nat → Prop where
  | empty : Pays [] 0 0 0
  | step {b x y z u v w : Nat} {bs : List Nat} :
      x + y + z = b → Pays bs u v w → Pays (b :: bs) (x+u) (y+v) (z+w)

/-- Every pool can be disaggregated at integer minor-unit precision. -/
theorem disaggregate (bs : List Nat) (a b c : Nat) :
    Pays bs a b c ↔ a + b + c = bs.sum := by
  induction bs generalizing a b c with
  | nil =>
    constructor
    · intro h; cases h; rfl
    · simp only [List.sum_nil]
      intro h
      have h₁ : a = 0 := by omega
      have h₂ : b = 0 := by omega
      have h₃ : c = 0 := by omega
      subst a; subst b; subst c; exact .empty
  | cons n ns ih =>
    rw [List.sum_cons]
    constructor
    · intro h
      cases h with
      | step h t => have := (ih _ _ _).mp t; omega
    · intro h
      let x := min n a
      let y := min (n - x) b
      let z := n - x - y
      have ok : x + y + z = n ∧ x ≤ a ∧ y ≤ b ∧ z ≤ c := by
        unfold z y x; omega
      have t : Pays ns (a-x) (b-y) (c-z) := (ih _ _ _).mpr (by omega)
      have r := Pays.step ok.1 t
      rw [Nat.add_sub_of_le ok.2.1, Nat.add_sub_of_le ok.2.2.1, Nat.add_sub_of_le ok.2.2.2] at r
      exact r

structure Portfolio where
  a : List Nat
  b : List Nat
  other : List Nat
  ab : List Nat
  ao : List Nat
  bo : List Nat
  any : List Nat

def Feasible (p : Portfolio) (x y : Nat) : Prop :=
  ∃ u v i j k l r s t : Nat,
    Pays p.ab u v 0 ∧ Pays p.ao i 0 j ∧ Pays p.bo 0 k l ∧ Pays p.any r s t ∧
    x = p.a.sum + u + i + r ∧ y = p.b.sum + v + k + s

def Bounds (p : Portfolio) (x y : Nat) : Prop :=
  p.a.sum ≤ x ∧ x ≤ p.a.sum + p.ab.sum + p.ao.sum + p.any.sum ∧
  p.b.sum ≤ y ∧ y ≤ p.b.sum + p.ab.sum + p.bo.sum + p.any.sum ∧
  p.a.sum + p.b.sum + p.ab.sum ≤ x + y ∧
  x + y ≤ p.a.sum + p.b.sum + p.ab.sum + p.ao.sum + p.bo.sum + p.any.sum

theorem route (x y m a b f : Nat)
    (hx : x ≤ m+a+f) (hy : y ≤ m+b+f) (hl : m ≤ x+y) (hu : x+y ≤ m+a+b+f) :
    ∃ u v i k r s : Nat, u+v=m ∧ i≤a ∧ k≤b ∧ r+s≤f ∧ x=u+i+r ∧ y=v+k+s := by
  let u := min x (m - (y-b))
  let v := m-u
  have huv : u ≤ x ∧ v ≤ y ∧ u+v=m ∧ x-u ≤ a+f ∧ y-v ≤ b+f := by
    unfold v u; omega
  refine ⟨u,v,min (x-u) a,min (y-v) b,x-u-a,y-v-b,huv.2.2.1,
    Nat.min_le_right _ _,Nat.min_le_right _ _, ?_, ?_, ?_⟩ <;> omega

theorem feasible_iff (p : Portfolio) (x y : Nat) : Feasible p x y ↔ Bounds p x y := by
  simp only [Feasible, disaggregate, Bounds]
  constructor
  · rintro ⟨u,v,i,j,k,l,r,s,t,h₁,h₂,h₃,h₄,ha,hb⟩
    omega
  · rintro ⟨h₁,h₂,h₃,h₄,h₅,h₆⟩
    obtain ⟨u,v,i,k,r,s,hab,hi,hk,hrs,ha,hb⟩ :=
      route (x-p.a.sum) (y-p.b.sum) p.ab.sum p.ao.sum p.bo.sum p.any.sum
        (by omega) (by omega) (by omega) (by omega)
    exact ⟨u,v,i,p.ao.sum-i,k,p.bo.sum-k,r,s,p.any.sum-(r+s),
      by omega,by omega,by omega,by omega,by omega,by omega⟩

def floorB (p : Portfolio) (x : Nat) :=
  max p.b.sum (p.a.sum+p.b.sum+p.ab.sum-x)
def ceilingB (p : Portfolio) (x : Nat) :=
  min (p.b.sum+p.ab.sum+p.bo.sum+p.any.sum)
      (p.a.sum+p.b.sum+p.ab.sum+p.ao.sum+p.bo.sum+p.any.sum-x)

theorem conditional_iff (p : Portfolio) (x y : Nat) (hl : p.a.sum ≤ x)
    (hu : x ≤ p.a.sum + p.ab.sum + p.ao.sum + p.any.sum) :
    Feasible p x y ↔ floorB p x ≤ y ∧ y ≤ ceilingB p x := by
  rw [feasible_iff]
  unfold floorB ceilingB Bounds
  omega

theorem endpoints (p : Portfolio) (x : Nat) (hl : p.a.sum ≤ x)
    (hu : x ≤ p.a.sum + p.ab.sum + p.ao.sum + p.any.sum) :
    Feasible p x (floorB p x) ∧ Feasible p x (ceilingB p x) := by
  rw [conditional_iff p x _ hl hu, conditional_iff p x _ hl hu]
  unfold floorB ceilingB
  omega

theorem maxima_iff (p : Portfolio) :
    Feasible p (p.a.sum+p.ab.sum+p.ao.sum+p.any.sum)
      (p.b.sum+p.ab.sum+p.bo.sum+p.any.sum) ↔ p.ab.sum + p.any.sum = 0 := by
  rw [feasible_iff]
  unfold Bounds
  omega

end FraudLib.Journals
