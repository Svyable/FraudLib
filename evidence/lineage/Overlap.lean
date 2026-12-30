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

namespace FraudLib.Overlap

/-- Find every selection of whole rows whose sizes sum to the target.
Discarding an oversized row is safe because the sizes are nonnegative. -/
def exactRows : List Nat → Nat → List (List Nat)
  | [], t => if t = 0 then [[]] else []
  | n :: ns, t => exactRows ns t ++
    (if n ≤ t then (exactRows ns (t-n)).map (n :: ·) else [])

/-- Completeness for deletions of any size, retaining multiplicity. -/
theorem complete {ys xs : List Nat} (sub : ys.Sublist xs) :
    ys ∈ exactRows xs ys.sum := by
  induction sub with
  | slnil => simp [exactRows]
  | cons _ _ ih =>
    rw [exactRows, List.mem_append]
    exact Or.inl ih
  | cons_cons n _ ih =>
    rw [exactRows, List.mem_append]
    right
    simp [ih]

/-- Figure 3 row denominators in display order, both arms combined. -/
def sizes : List Nat :=
  [296,366,160,45,152,120,204,619,197,120,675,196,106,732,106,120,240,60,96,60]

set_option maxRecDepth 8000 in
set_option maxHeartbeats 2000000 in
theorem rowCertificate :
    sizes.sum = 4670 ∧ sizes.count 366 = 1 ∧ exactRows sizes 366 = [[366]] := by
  decide +kernel

/-- Conditional only on the printed sizes and whole-row deletion.
This is not a statement about the authors' analysis history. -/
theorem onlyDeletion {removed : List Nat} (sub : removed.Sublist sizes)
    (total : sizes.sum - removed.sum = 4304) : removed = [366] := by
  obtain ⟨full,_,cert⟩ := rowCertificate
  have sum : removed.sum = 366 := by omega
  have h := complete sub
  rw [sum, cert] at h
  simpa using h

end FraudLib.Overlap

namespace FraudLib.Overlap

/-- A distinct-participant count may use at most 'others' people in other
reports plus 'joint' distinct people in the selected pair. This relaxed
capacity model imposes no lower bounds and allows attrition. -/
def Fits (n others joint : Nat) : Prop :=
  ∃ out pair : Nat, out ≤ others ∧ pair ≤ joint ∧ out + pair = n

theorem fits_iff (n others joint : Nat) :
    Fits n others joint ↔ n - others ≤ joint := by
  unfold Fits
  constructor
  · rintro ⟨out, pair, _, _, _⟩
    omega
  · intro h
    exact ⟨min n others, n - others, by omega, h, by omega⟩

/-- Required pair capacity for all five reported counts. Other report
capacities are the corresponding sums of Table 1 with refs 25, 26 removed.
Each endpoint may use different subsets of the participants. -/
theorem jointMinimum (u : Nat) :
    (Fits 2041 1939 u ∧ Fits 1279 1089 u ∧ Fits 950 755 u ∧
     Fits 1110 947 u ∧ Fits 1073 911 u) ↔ 195 ≤ u := by
  simp only [fits_iff]
  omega

theorem sameCohort :
    Fits 2041 1939 120 ∧ ¬ Fits 1279 1089 120 ∧ ¬ Fits 950 755 120 ∧
    ¬ Fits 1110 947 120 ∧ ¬ Fits 1073 911 120 := by
  simp only [fits_iff]
  decide

end FraudLib.Overlap
