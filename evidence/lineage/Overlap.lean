import Init

set_option autoImplicit false

namespace FraudLib.Overlap

/-- Two sets of distinct eligible reports have sizes A and B and intersection
size K. For one endpoint, x and y reports contribute to the two reviews.
Nothing else constrains which reports contribute. All counts are reports.
A single trial can have several reports.

The private pools supply a and b contributions. Among the K shared reports,
z contribute to both, l to the first alone, r to the second alone, and u to
neither. Each solution represents a partition of the K shared identities. -/
def Possible (A B K x y z : Nat) : Prop :=
  ∃ a b l r u : Nat,
    a + K ≤ A ∧ b + K ≤ B ∧
    a + l + z = x ∧ b + r + z = y ∧ z + l + r + u = K

/-- Natural subtraction clips the lower endpoint at zero. -/
def lower (A B K x y : Nat) : Nat := x + y - (A + B - K)

def upper (K x y : Nat) : Nat := min K (min x y)

/-- Exact contributor overlap. To realize any z in range, set aside z shared
reports, fill each private pool first and allocate the two remaining demands
to disjoint parts of the shared pool. -/
theorem overlap_iff {A B K x y z : Nat}
    (hA : K ≤ A) (hB : K ≤ B) (hx : x ≤ A) (hy : y ≤ B) :
    Possible A B K x y z ↔ lower A B K x y ≤ z ∧ z ≤ upper K x y := by
  unfold lower upper
  constructor
  · rintro ⟨a,b,l,r,u,ha,hb,hx',hy',hk⟩
    omega
  · intro h
    let l := x - z - (A - K)
    let r := y - z - (B - K)
    have room : z + l + r ≤ K := by
      unfold l r
      omega
    refine ⟨x - z - l, y - z - r, l, r, K - (z + l + r), ?_, ?_, ?_, ?_, ?_⟩
    · unfold l
      omega
    · unfold r
      omega
    · unfold l
      omega
    · unfold r
      omega
    · omega

/-- Both endpoints are attained, including if an eligible pool is empty. -/
theorem attained {A B K x y : Nat}
    (hA : K ≤ A) (hB : K ≤ B) (hx : x ≤ A) (hy : y ≤ B) :
    Possible A B K x y (lower A B K x y) ∧ Possible A B K x y (upper K x y) := by
  have h : lower A B K x y ≤ upper K x y := by
    unfold lower upper
    omega
  exact ⟨(overlap_iff hA hB hx hy).mpr ⟨Nat.le_refl _, h⟩,
         (overlap_iff hA hB hx hy).mpr ⟨h, Nat.le_refl _⟩⟩

/-- Exactly when the margins force at least one shared contributor. -/
theorem forced_iff {A B K x y : Nat}
    (hA : K ≤ A) (hB : K ≤ B) (hx : x ≤ A) (hy : y ≤ B) :
    (¬ Possible A B K x y 0) ↔ A + B - K < x + y := by
  rw [overlap_iff hA hB hx hy]
  unfold lower
  omega

/-- d counts distinct contributing reports across both reviews. -/
def Distinct (A B K x y d : Nat) : Prop :=
  ∃ z : Nat, Possible A B K x y z ∧ d + z = x + y

/-- The union cardinality also has no gaps. -/
theorem distinct_iff {A B K x y d : Nat}
    (hA : K ≤ A) (hB : K ≤ B) (hx : x ≤ A) (hy : y ≤ B) :
    Distinct A B K x y d ↔
    x + y - upper K x y ≤ d ∧ d ≤ min (x + y) (A + B - K) := by
  constructor
  · rintro ⟨z,hz,hd⟩
    have bounds := (overlap_iff hA hB hx hy).mp hz
    unfold lower at bounds
    omega
  · intro h
    refine ⟨x + y - d, (overlap_iff hA hB hx hy).mpr ?_, by omega⟩
    unfold lower
    omega

/-- Synthetic example. Six shared eligible reports force only three shared
contributors at these margins. All four integer overlaps are attainable. -/
theorem exampleRange (z d : Nat) :
    (Possible 10 12 6 9 10 z ↔ 3 ≤ z ∧ z ≤ 6) ∧
    (Distinct 10 12 6 9 10 d ↔ 13 ≤ d ∧ d ≤ 16) := by
  constructor
  · exact overlap_iff (by decide) (by decide) (by decide) (by decide)
  · exact distinct_iff (by decide) (by decide) (by decide) (by decide)

end FraudLib.Overlap
