import Init

/-!
A band gives the center and rounding allowance for one weighted contribution,
for example nᵢ times an arm's mean and half-unit radius. The overall band
uses N times the displayed overall mean and its radius. Independent rational
errors model rounding only. The model says nothing about individual ages,
reported denominators, identities of participants or intent.
-/
set_option autoImplicit false
namespace FraudLib.Pooling

structure Band where
  center : Rat
  radius : Rat
  nonneg : 0 ≤ radius

def center : List Band → Rat
  | [] => 0
  | h :: t => h.center + center t

def radius : List Band → Rat
  | [] => 0
  | h :: t => h.radius + radius t

def attainable : List Band → Rat → Prop
  | [], x => x = 0
  | h :: t, x => ∃ y, h.center - h.radius ≤ y ∧ y ≤ h.center + h.radius ∧
      attainable t (x - y)

theorem radius_nonneg (bs : List Band) : 0 ≤ radius bs := by
  induction bs with
  | nil => exact Rat.le_refl
  | cons h t ih =>
    rw [radius]
    have := h.nonneg
    grind

/-- Every point in the interval sum is realizable, including both endpoints. -/
theorem attainable_iff (bs : List Band) (x : Rat) :
    attainable bs x ↔ center bs - radius bs ≤ x ∧ x ≤ center bs + radius bs := by
  induction bs generalizing x with
  | nil => simp only [center, radius, attainable]; grind
  | cons h t ih =>
    rw [attainable, center, radius]
    have hr := h.nonneg
    have tr := radius_nonneg t
    constructor
    · rintro ⟨y, hl, hu, hy⟩
      have := (ih _).mp hy
      grind
    · intro hx
      rcases (Rat.le_total : h.center - h.radius ≤ x - (center t + radius t) ∨
          x - (center t + radius t) ≤ h.center - h.radius) with h₁ | h₁
      · refine ⟨x - (center t + radius t), h₁, ?_, (ih _).mpr ?_⟩ <;> grind
      · refine ⟨h.center - h.radius, Rat.le_refl, ?_, (ih _).mpr ?_⟩ <;> grind

def agrees (bs : List Band) (total : Band) : Prop :=
  ∃ x, attainable bs x ∧ total.center - total.radius ≤ x ∧ x ≤ total.center + total.radius

/-- Two signed comparisons express the absolute residual test. -/
theorem agrees_iff (bs : List Band) (total : Band) :
    agrees bs total ↔
      center bs - total.center ≤ radius bs + total.radius ∧
      total.center - center bs ≤ radius bs + total.radius := by
  have ht := total.nonneg
  have hb := radius_nonneg bs
  constructor
  · rintro ⟨x, hx, h₁, h₂⟩
    have := (attainable_iff _ _).mp hx
    grind
  · intro h
    rcases (Rat.le_total : center bs - radius bs ≤ total.center - total.radius ∨
        total.center - total.radius ≤ center bs - radius bs) with hl | hl
    · refine ⟨total.center - total.radius, (attainable_iff _ _).mpr ?_, Rat.le_refl, ?_⟩ <;> grind
    · refine ⟨center bs - radius bs, (attainable_iff _ _).mpr ?_, hl, ?_⟩ <;> grind

/-- Count outcomes defined by a baseline and an endpoint score. -/
def events (p : Nat → Nat → Prop) [DecidableRel p] : List (Nat × Nat) → Nat
  | [] => 0
  | (b,e) :: xs => (if p b e then 1 else 0) + events p xs

theorem nested (xs : List (Nat × Nat)) (minBase cutoff : Nat)
    (h : 2 * cutoff ≤ minBase) (valid : ∀ v ∈ xs, minBase ≤ v.1) :
    events (fun _ e => e ≤ cutoff) xs ≤ events (fun b e => 2 * e ≤ b) xs := by
  induction xs with
  | nil => exact Nat.le_refl 0
  | cons pair xs ih =>
    rcases pair with ⟨b,e⟩
    have hb : minBase ≤ b := valid (b,e) (by simp)
    have ht := ih (fun v hv => valid v (by simp [hv]))
    simp only [events]
    split <;> split <;> omega

/-- Total absolute change in both printed counts. -/
def cost (m r a b : Nat) : Nat := (m-a)+(a-m)+(r-b)+(b-r)

theorem minimum (m r n : Nat) (hr : r ≤ n) (budget : Nat) :
    (∃ a b, a ≤ b ∧ b ≤ n ∧ cost m r a b ≤ budget) ↔ m - r ≤ budget := by
  unfold cost
  constructor
  · rintro ⟨a,b,_,_,_⟩
    omega
  · intro h
    exact ⟨min m r,r,by omega,hr,by omega⟩

/-- Month-eight pairs 17 (10%) and 124 (79%), allowing both ties. -/
theorem no_common_denominator (n : Nat)
    (a : 200 * 17 ≤ 21 * n) (b : 157 * n ≤ 200 * 124) : False := by omega

theorem two_arm_cost (a b c d : Nat) (hab : a ≤ b) (hcd : c ≤ d) :
    101 ≤ cost 267 222 a b + cost 232 176 c d := by
  unfold cost
  omega

end FraudLib.Pooling
