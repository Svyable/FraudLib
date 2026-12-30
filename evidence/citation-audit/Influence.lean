import Std
set_option autoImplicit false

namespace FraudLib.Influence

/-- One integer per removable unit, sorted by signed contribution. Common positive
rescaling is allowed. A sublist removes occurrences, so ties keep their multiplicity. -/
def Desc : List Int → Prop
  | [] => True
  | x :: xs => (∀ y ∈ xs, y ≤ x) ∧ Desc xs

/-- Sum of the positive contributions in the first k positions. -/
def best : List Int → Nat → Int
  | [], _ => 0
  | _ :: _, 0 => 0
  | x :: xs, k + 1 => max x 0 + best xs k

private theorem atZero (xs : List Int) : best xs 0 = 0 := by
  cases xs <;> rfl

private theorem step (xs : List Int) (k : Nat) (b : Int)
    (hb : 0 ≤ b) (h : ∀ y ∈ xs, y ≤ b) :
    best xs (k+1) ≤ b + best xs k := by
  induction xs generalizing k with
  | nil => simp only [best]; omega
  | cons x xs ih =>
    have hx := h x (by simp)
    have ht : ∀ y ∈ xs, y ≤ b := fun y hy => h y (by simp [hy])
    cases k with
    | zero => simp only [best, atZero]; omega
    | succ k =>
      have hh := ih k ht
      simp only [best]
      omega

/-- No selection of at most k rows can remove more score than the positive prefix. -/
theorem upper {ys xs : List Int} (sub : ys.Sublist xs) (hd : Desc xs)
    (k : Nat) (hk : ys.length ≤ k) : ys.sum ≤ best xs k := by
  induction sub generalizing k with
  | slnil => simp [best]
  | cons x _ ih =>
    obtain ⟨hx, ht⟩ := hd
    have h := ih ht k hk
    cases k with
    | zero => rw [atZero] at h ⊢; exact h
    | succ k =>
      have hs := step _ k (max x 0) (by omega)
        (fun y hy => show y ≤ max x 0 from by have := hx y hy; omega)
      simp only [best]
      omega
  | cons_cons x _ ih =>
    obtain ⟨_, ht⟩ := hd
    simp only [List.length_cons] at hk
    cases k with
    | zero => omega
    | succ k =>
      have h := ih ht k (by omega)
      simp only [best, List.sum_cons]
      omega

/-- Construct the witness by taking only strictly positive rows in the prefix. -/
theorem attained (xs : List Int) (k : Nat) :
    ∃ ys : List Int, ys.Sublist xs ∧ ys.length ≤ k ∧ ys.sum = best xs k := by
  induction xs generalizing k with
  | nil => exact ⟨[], .slnil, Nat.zero_le _, rfl⟩
  | cons x xs ih =>
    cases k with
    | zero =>
      obtain ⟨ys, hs, hl, he⟩ := ih 0
      rw [atZero] at he
      exact ⟨ys, .cons x hs, hl, he⟩
    | succ k =>
      obtain ⟨ys, hs, hl, he⟩ := ih k
      by_cases hp : 0 < x
      · refine ⟨x :: ys, .cons_cons x hs, Nat.succ_le_succ hl, ?_⟩
        simp only [List.sum_cons, best]
        omega
      · refine ⟨ys, .cons x hs, by omega, ?_⟩
        simp only [best]
        omega

/-- Reaching zero allows a tie, even if every row has been removed. -/
theorem crossing (xs : List Int) (k : Nat) (hd : Desc xs) :
    (∃ ys : List Int, ys.Sublist xs ∧ ys.length ≤ k ∧ xs.sum - ys.sum ≤ 0) ↔
    xs.sum ≤ best xs k := by
  constructor
  · rintro ⟨ys, hs, hl, he⟩
    have := upper hs hd k hl
    omega
  · intro h
    obtain ⟨ys, hs, hl, he⟩ := attained xs k
    exact ⟨ys, hs, hl, by omega⟩

/-- Orient the original score to be positive before interpreting this as reversal.
A strictly negative residual necessarily leaves at least one row. -/
def Reverses (xs : List Int) (k : Nat) : Prop :=
  ∃ ys : List Int, ys.Sublist xs ∧ ys.length ≤ k ∧ xs.sum - ys.sum < 0

theorem reversal (xs : List Int) (k : Nat) (hd : Desc xs) :
    Reverses xs k ↔ xs.sum < best xs k := by
  constructor
  · rintro ⟨ys, hs, hl, he⟩
    have := upper hs hd k hl
    omega
  · intro h
    obtain ⟨ys, hs, hl, he⟩ := attained xs k
    exact ⟨ys, hs, hl, by omega⟩

/-- Two adjacent prefix sums certify the least positive budget for a strict reversal. -/
theorem minimum (xs : List Int) (k : Nat) (hd : Desc xs) :
    (Reverses xs (k+1) ∧ ∀ n ≤ k, ¬ Reverses xs n) ↔
    best xs k ≤ xs.sum ∧ xs.sum < best xs (k+1) := by
  constructor
  · rintro ⟨yes, no⟩
    have h : ¬ xs.sum < best xs k := fun h => no k (Nat.le_refl k) ((reversal xs k hd).mpr h)
    exact ⟨by omega, (reversal xs (k+1) hd).mp yes⟩
  · rintro ⟨lo, hi⟩
    refine ⟨(reversal xs (k+1) hd).mpr hi, ?_⟩
    rintro n hn ⟨ys, hs, hl, he⟩
    have := upper hs hd k (Nat.le_trans hl hn)
    omega

-- The following vectors are exact conditional inputs. For event counts a/n
-- versus b/m, the contribution to the Mantel–Haenszel numerator minus
-- denominator is (a*m - b*n)/(n+m). Multiply by a positive common D,
-- flip the sign of every term if the total is negative, then sort.
-- Comparing a ratio with one requires a positive denominator in the
-- retained rows. These statements do not concern confidence intervals.

instance instDecidableDesc (xs : List Int) : Decidable (Desc xs) :=
  match xs with
  | [] => isTrue True.intro
  | x :: tail =>
    let _ : Decidable (Desc tail) := instDecidableDesc tail
    inferInstanceAs (Decidable ((∀ y ∈ tail, y ≤ x) ∧ Desc tail))

/-- Figure 4, D = 246, sign reversed, row order 5,4,2,6,1,3,7. -/
def fig4Scores : List Int := [1476, 1353, 984, 902, 369, -123, -462]

/-- Same convention after omitting row 5. -/
def fig4ReducedScores : List Int := [1353, 984, 902, 369, -123, -462]

theorem fig4Four : Reverses fig4Scores 4 ∧ ∀ n ≤ 3, ¬ Reverses fig4Scores n := by
  apply (minimum fig4Scores 3 (by decide +kernel)).mpr
  decide +kernel

theorem fig4ReducedThree :
    Reverses fig4ReducedScores 3 ∧ ∀ n ≤ 2, ¬ Reverses fig4ReducedScores n := by
  apply (minimum fig4ReducedScores 2 (by decide +kernel)).mpr
  decide +kernel

/-- Historical Figure 2, all rows, D = 1771051466631720, sign unchanged. -/
def allScores : List Int :=
  [27451297732791660, 25680246266159940, 14168411733053760, 5783025197164800,
   5174550372071808, 4877649940887360, 4006463988538830, 3099340066605510,
   2403569847571620, 2191602149343600, 1992432899960685, 1771051466631720,
   1771051466631720, 610707402286800, 0, 0,
   0, 0, 0, -172785508939680,
   -186426470171760, -625076988222960, -885525733315860, -1078031327514960,
   -1138533085691820, -1276804545711240, -1566699374328060, -1771051466631720,
   -1771051466631720, -1771051466631720, -2656577199947580, -2951752444386200,
   -3187892639937096, -5313154399895160, -7084205866526880]

/-- Historical Figure 2, retained rows, D = 1771051466631720, sign unchanged. -/
def retainedScores : List Int :=
  [27451297732791660, 25680246266159940, 14168411733053760, 5783025197164800,
   5174550372071808, 4877649940887360, 4006463988538830, 3099340066605510,
   2403569847571620, 2191602149343600, 1992432899960685, 1771051466631720,
   1771051466631720, 610707402286800, 0, 0,
   0, -172785508939680, -186426470171760, -625076988222960,
   -1078031327514960, -1138533085691820, -1276804545711240, -1566699374328060,
   -1771051466631720, -2951752444386200, -3187892639937096, -5313154399895160]

/-- Historical Figure 2, excluded rows, D = 2, sign reversed. -/
def excludedScores : List Int :=
  [8, 3, 2, 2, 1, 0, 0]

theorem allFour : Reverses allScores 4 ∧ ∀ n ≤ 3, ¬ Reverses allScores n := by
  apply (minimum allScores 3 (by decide +kernel)).mpr
  decide +kernel

theorem retainedSix : Reverses retainedScores 6 ∧ ∀ n ≤ 5, ¬ Reverses retainedScores n := by
  apply (minimum retainedScores 5 (by decide +kernel)).mpr
  decide +kernel

theorem excludedNoReversal (k : Nat) : ¬ Reverses excludedScores k := by
  rintro ⟨ys, hs, _, he⟩
  have h := upper hs (by decide +kernel) excludedScores.length hs.length_le
  have bound : best excludedScores excludedScores.length ≤ excludedScores.sum := by decide +kernel
  omega

end FraudLib.Influence

namespace FraudLib.Influence

/-- A joint binary table with given marginals and a specified union count. -/
def Joint (n a b u : Nat) : Prop :=
  ∃ both leftOnly rightOnly neither : Nat,
    both + leftOnly = a ∧ both + rightOnly = b ∧
    both + leftOnly + rightOnly = u ∧ u + neither = n

/-- Every integer in the bounds is attained. No independence hypothesis. -/
theorem attainableUnion (n a b u : Nat) :
    Joint n a b u ↔ max a b ≤ u ∧ u ≤ min n (a+b) := by
  constructor
  · rintro ⟨both, l, r, outside, ha, hb, hu, hn⟩
    omega
  · intro h
    exact ⟨a+b-u, u-b, u-a, n-u, by omega, by omega, by omega, by omega⟩

/-- Reference 17. The two arms are separate. Every point in this rectangle
corresponds to at least one pair of joint tables for the two assessments. -/
theorem pairedRange (x y : Nat) :
    (Joint 25 2 6 x ∧ Joint 25 10 5 y) ↔
    (6 ≤ x ∧ x ≤ 8 ∧ 10 ≤ y ∧ y ≤ 15) := by
  rw [attainableUnion, attainableUnion]
  omega

end FraudLib.Influence
