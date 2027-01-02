import FraudLib.CountConsistency

/-!
# Rounded means when the tie rule is unknown

`checkReport` assumes half-up rounding. A report rarely says how it rounded,
and common software rounds an exact half to the even digit. A correct report
can therefore fail `checkReport`.

`checkNearest` accepts a report exactly when some rule that rounds to a nearest
displayed value, with any treatment of ties, could have printed it from a
sample of the stated size and range. A rejection holds for every such rule.
It says nothing about truncation, weights, missing answers or intent.

The question is the GRIM test: Brown and Heathers (2017), Social Psychological
and Personality Science 8(4), 363–369, DOI 10.1177/1948550616673876. Allowing
both ends of the rounding interval is a standard precaution in that literature.
-/

set_option autoImplicit false

namespace FraudLib

/-- `k / scale` is a nearest displayed value to `total / n`. Both midpoints
are included, so a tie may go either way. -/
abbrev NearestMatches (n scale k total : Nat) : Prop :=
  0 < n ∧ 0 < scale ∧
    2 * k * n ≤ 2 * scale * total + n ∧
    2 * scale * total ≤ (2 * k + 1) * n

/-- A half-up match is a nearest match. -/
theorem HalfUpMatches.nearest {n scale k total : Nat}
    (h : HalfUpMatches n scale k total) : NearestMatches n scale k total :=
  ⟨h.1, h.2.1, h.2.2.1, Nat.le_of_lt h.2.2.2⟩

/-- A rule prints a numerator from a sample size, a scale and a total. It is
a nearest rule when the printed value is always a nearest one. -/
def NearestRule (r : Nat → Nat → Nat → Nat) : Prop :=
  ∀ n scale total : Nat, 0 < n → 0 < scale →
    NearestMatches n scale (r n scale total) total

/-- Some sample of the stated size and range prints as `k` under rule `r`. -/
def PossibleUnder (r : Nat → Nat → Nat → Nat) (n scale k lo hi : Nat) : Prop :=
  0 < n ∧ 0 < scale ∧
    ∃ xs : List Nat, BoundedSample n lo hi xs ∧ r n scale xs.sum = k

/-- Round to the nearest displayed value, with an exact half going up. -/
def halfUpRound (n scale total : Nat) : Nat :=
  (2 * scale * total + n) / (2 * n)

/-- Round to the nearest displayed value, with an exact half going to the
even digit. This is the default in R and Python for an exact tie. -/
def halfEvenRound (n scale total : Nat) : Nat :=
  if 2 * n * halfUpRound n scale total = 2 * scale * total + n ∧
      halfUpRound n scale total % 2 = 1 then
    halfUpRound n scale total - 1
  else halfUpRound n scale total

theorem division_bounds (n a q m : Nat) (he : 2 * n * q + m = a + n)
    (hm : m < 2 * n) : 2 * q * n ≤ a + n ∧ a < (2 * q + 1) * n := by
  rw [Nat.add_mul, Nat.one_mul, Nat.mul_right_comm 2 q n]
  omega

theorem tie_below (n a q : Nat) (hq : 0 < q) (he : 2 * n * q = a + n) :
    2 * (q - 1) * n ≤ a + n ∧ a ≤ (2 * (q - 1) + 1) * n := by
  cases q with
  | zero => omega
  | succ p =>
      rw [Nat.mul_add, Nat.mul_one] at he
      rw [Nat.add_sub_cancel, Nat.add_mul, Nat.one_mul, Nat.mul_right_comm 2 p n]
      omega

theorem halfUpRound_matches (n scale total : Nat) (hn : 0 < n) (hd : 0 < scale) :
    HalfUpMatches n scale (halfUpRound n scale total) total := by
  have h := division_bounds n (2 * scale * total) (halfUpRound n scale total)
    ((2 * scale * total + n) % (2 * n))
    (Nat.div_add_mod (2 * scale * total + n) (2 * n))
    (Nat.mod_lt _ (by omega))
  exact ⟨hn, hd, h.1, h.2⟩

theorem halfUpRound_nearest : NearestRule halfUpRound :=
  fun n scale total hn hd => (halfUpRound_matches n scale total hn hd).nearest

theorem halfEvenRound_nearest : NearestRule halfEvenRound := by
  intro n scale total hn hd
  unfold halfEvenRound
  split
  · rename_i ht
    have h := tie_below n (2 * scale * total) (halfUpRound n scale total)
      (by omega) ht.1
    exact ⟨hn, hd, h.1, h.2⟩
  · exact halfUpRound_nearest n scale total hn hd

/-- Arithmetic test that a report is possible under some nearest rule. -/
def checkNearest (n scale k lo hi : Nat) : Bool :=
  decide (lo ≤ hi ∧ 0 < n ∧ 0 < scale ∧
    minimumTotal n scale k lo ≤ n * hi ∧
    2 * scale * minimumTotal n scale k lo ≤ (2 * k + 1) * n)

/-- The test is exact for samples whose mean has `k / scale` as a nearest
displayed value. -/
theorem checkNearest_eq_true_iff_sample (n scale k lo hi : Nat) :
    checkNearest n scale k lo hi = true ↔
      ∃ xs : List Nat, BoundedSample n lo hi xs ∧ NearestMatches n scale k xs.sum := by
  rw [checkNearest, decide_eq_true_eq]
  constructor
  · rintro ⟨hlu, hn, hd, hu, hr⟩
    have hm := (minimumTotal_le_iff n scale k lo _ hd).mp (Nat.le_refl _)
    have hw := sampleFor_correct lo hi n _ hlu ⟨hm.1, hu⟩
    refine ⟨sampleFor lo hi n (minimumTotal n scale k lo), hw.1, ?_⟩
    rw [hw.2]
    exact ⟨hn, hd, hm.2, hr⟩
  · rintro ⟨xs, hv, hn, hd, hrl, hru⟩
    have hlu : lo ≤ hi := by
      cases xs with
      | nil =>
          have hz : n = 0 := by simpa using hv.1.symm
          omega
      | cons x xs =>
          have hx := hv.2 x (by simp)
          exact Nat.le_trans hx.1 hx.2
    have hb := sum_bounds lo hi xs hv.2
    rw [hv.1] at hb
    have hm := (minimumTotal_le_iff n scale k lo xs.sum hd).mpr ⟨hb.1, hrl⟩
    exact ⟨hlu, hn, hd, Nat.le_trans hm hb.2,
      Nat.le_trans (Nat.mul_le_mul_left (2 * scale) hm) hru⟩

/-- **Tie-independent check.** The test accepts exactly the reports that some
nearest rule could have printed. -/
theorem checkNearest_eq_true_iff (n scale k lo hi : Nat) :
    checkNearest n scale k lo hi = true ↔
      ∃ r : Nat → Nat → Nat → Nat, NearestRule r ∧ PossibleUnder r n scale k lo hi := by
  rw [checkNearest_eq_true_iff_sample]
  constructor
  · rintro ⟨xs, hv, hr⟩
    refine ⟨fun n' d' t => if n' = n ∧ d' = scale ∧ t = xs.sum then k
      else halfUpRound n' d' t, ?_, hr.1, hr.2.1, xs, hv, ?_⟩
    · intro n' d' t hn hd
      show NearestMatches n' d'
        (if n' = n ∧ d' = scale ∧ t = xs.sum then k else halfUpRound n' d' t) t
      by_cases h : n' = n ∧ d' = scale ∧ t = xs.sum
      · rw [ite_eq_left h, h.1, h.2.1, h.2.2]
        exact hr
      · rw [ite_eq_right h]
        exact halfUpRound_nearest n' d' t hn hd
    · exact ite_eq_left ⟨rfl, rfl, rfl⟩
  · rintro ⟨r, hr, hn, hd, xs, hv, hk⟩
    refine ⟨xs, hv, ?_⟩
    rw [← hk]
    exact hr n scale xs.sum hn hd

/-- A rejected report is impossible under every nearest rule. -/
theorem rejected_under_every_nearest_rule (n scale k lo hi : Nat)
    (h : checkNearest n scale k lo hi = false) (r : Nat → Nat → Nat → Nat)
    (hr : NearestRule r) : ¬ PossibleUnder r n scale k lo hi := by
  intro hp
  have hc := (checkNearest_eq_true_iff n scale k lo hi).mpr ⟨r, hr, hp⟩
  rw [h] at hc
  cases hc

/-- Whatever half up accepts, the tie-independent check accepts. -/
theorem checkNearest_of_checkReport (n scale k lo hi : Nat)
    (h : checkReport n scale k lo hi = true) :
    checkNearest n scale k lo hi = true := by
  simp only [checkReport, decide_eq_true_eq] at h
  simp only [checkNearest, decide_eq_true_eq]
  exact ⟨h.1, h.2.1, h.2.2.1, h.2.2.2.1, Nat.le_of_lt h.2.2.2.2⟩

/-- The two checks differ exactly when the smallest total that fits is an
exact tie just above the printed value. -/
theorem rounding_rule_decides_iff (n scale k lo hi : Nat) :
    (checkNearest n scale k lo hi = true ∧ checkReport n scale k lo hi = false) ↔
      lo ≤ hi ∧ 0 < n ∧ 0 < scale ∧ minimumTotal n scale k lo ≤ n * hi ∧
        2 * scale * minimumTotal n scale k lo = (2 * k + 1) * n := by
  simp only [checkNearest, checkReport, decide_eq_true_eq, decide_eq_false_iff_not]
  constructor
  · rintro ⟨⟨hlu, hn, hd, hu, hr⟩, hf⟩
    exact ⟨hlu, hn, hd, hu,
      Nat.le_antisymm hr (Nat.not_lt.mp fun h => hf ⟨hlu, hn, hd, hu, h⟩)⟩
  · rintro ⟨hlu, hn, hd, hu, he⟩
    exact ⟨⟨hlu, hn, hd, hu, Nat.le_of_eq he⟩, fun h => Nat.ne_of_lt h.2.2.2.2 he⟩

end FraudLib
