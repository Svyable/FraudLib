import Std

/-!
# Exact bounded-sample and rounded-mean consistency

This module checks only arithmetic compatibility. It assumes a nonempty
sample of integer observations in an explicitly supplied nonnegative
range and an explicitly supplied half-up rounding convention. It makes
no claim about the observations' provenance, the reason for an error,
the appropriateness of the range, or anyone's intent.

If the displayed value is `k / d`, the unrounded mean is `s / n`, and
`n,d > 0`, half-up rounding to increments of `1 / d` is exactly
the half-open interval

  (2k - 1)n ≤ 2ds < (2k + 1)n.

For nonnegative integers, the lower inequality is equivalently
`2kn ≤ 2ds+n`, avoiding signed arithmetic and floating-point tolerances.

The checker finds the smallest integer total satisfying the lower bound.
It uses a constant number of arithmetic operations regardless of sample
size, rather than enumerating possible datasets. A constructive witness
has exactly the requested sample length. A compatible witness demonstrates
possibility only; it is not evidence that those observations actually occurred.

Arithmetic consistency screening for integer sample means is classically
used in the GRIM test: Brown and Heathers (2017), Social Psychological and
Personality Science 8(4), 363–369, DOI 10.1177/1948550616673876. The bounded
interval proof here is independently implemented, with no copied software
or claim of novelty.
-/

set_option autoImplicit false

namespace FraudLib

/-- A finite nonnegative integer sample with specified size and bounds. -/
def BoundedSample (n lo hi : Nat) (xs : List Nat) : Prop :=
  xs.length = n ∧ ∀ x ∈ xs, lo ≤ x ∧ x ≤ hi

/-- Half-up rounding to increments of `1 / scale`. Invalid sample size
and scale are rejected. The upper midpoint is excluded. -/
abbrev HalfUpMatches (n scale k total : Nat) : Prop :=
  0 < n ∧ 0 < scale ∧
    2 * k * n ≤ 2 * scale * total + n ∧
    2 * scale * total < (2 * k + 1) * n

/-- Existence of a hypothetical sample compatible with the report. -/
def ReportPossible (n scale k lo hi : Nat) : Prop :=
  ∃ xs : List Nat, BoundedSample n lo hi xs ∧ HalfUpMatches n scale k xs.sum

/-- Every bounded sample has its total between the two endpoint totals. -/
theorem sum_bounds (lo hi : Nat) (xs : List Nat)
    (h : ∀ x ∈ xs, lo ≤ x ∧ x ≤ hi) :
    xs.length * lo ≤ xs.sum ∧ xs.sum ≤ xs.length * hi := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
      have hx := h x (by simp)
      have ht := ih (fun v hv => h v (by simp [hv]))
      simp only [List.length_cons, Nat.succ_mul, List.sum_cons]
      omega

/-- Construct a sample with a specified total. At each step, preserve
enough mass to put the remaining observations at their lower bound.
Correctness is asserted only for a total between the two endpoint totals. -/
def sampleFor (lo hi : Nat) : Nat → Nat → List Nat
  | 0, _ => []
  | n + 1, s =>
    let a := min hi (s - n * lo)
    a :: sampleFor lo hi n (s - a)

/-- Every integer total in the full bounded-sample interval is attained
by the explicit witness. This also covers singleton ranges and n=0. -/
theorem sampleFor_correct (lo hi n s : Nat) (hlu : lo ≤ hi)
    (hb : n * lo ≤ s ∧ s ≤ n * hi) :
    BoundedSample n lo hi (sampleFor lo hi n s) ∧ (sampleFor lo hi n s).sum = s := by
  induction n generalizing s with
  | zero =>
      have hs : s = 0 := by simpa using hb.2
      simp [sampleFor, BoundedSample, hs]
  | succ n ih =>
      have hL : n * lo + lo ≤ s := by simpa only [Nat.succ_mul] using hb.1
      have hU : s ≤ n * hi + hi := by simpa only [Nat.succ_mul] using hb.2
      have hmul : n * lo ≤ n * hi := Nat.mul_le_mul_left n hlu
      let a := min hi (s - n * lo)
      have haLo : lo ≤ a := Nat.le_min.mpr ⟨hlu, by omega⟩
      have haHi : a ≤ hi := Nat.min_le_left _ _
      have haR : a ≤ s - n * lo := Nat.min_le_right _ _
      have haS : a ≤ s := Nat.le_trans haR (Nat.sub_le _ _)
      have htLo : n * lo ≤ s - a := by omega
      have htHi : s - a ≤ n * hi := by
        by_cases h : hi ≤ s - n * lo
        · simp only [a, Nat.min_eq_left h]
          omega
        · have h' : s - n * lo ≤ hi := by omega
          simp only [a, Nat.min_eq_right h']
          omega
      have ht := ih (s - a) ⟨htLo, htHi⟩
      change BoundedSample (n + 1) lo hi (a :: sampleFor lo hi n (s - a)) ∧
        (a :: sampleFor lo hi n (s - a)).sum = s
      refine ⟨⟨?_, ?_⟩, ?_⟩
      · simp [ht.1.1]
      · intro x hx
        rcases List.mem_cons.mp hx with h | h
        · subst x
          exact ⟨haLo, haHi⟩
        · exact ht.1.2 x h
      · rw [List.sum_cons, ht.2]
        omega

/-- A rounded report is possible exactly when a single integer total
is in the bounded-sample interval and satisfies the rounding inequalities. -/
theorem reportPossible_iff_total (n scale k lo hi : Nat) :
    ReportPossible n scale k lo hi ↔
      ∃ s : Nat, lo ≤ hi ∧ n * lo ≤ s ∧ s ≤ n * hi ∧ HalfUpMatches n scale k s := by
  constructor
  · rintro ⟨xs, hv, hr⟩
    have hlu : lo ≤ hi := by
      cases xs with
      | nil =>
          have hn : n = 0 := by simpa using hv.1.symm
          omega
      | cons x xs =>
          have hx := hv.2 x (by simp)
          exact Nat.le_trans hx.1 hx.2
    have hb := sum_bounds lo hi xs hv.2
    rw [hv.1] at hb
    exact ⟨xs.sum, hlu, hb.1, hb.2, hr⟩
  · rintro ⟨s, hlu, hl, hu, hr⟩
    have hw := sampleFor_correct lo hi n s hlu ⟨hl, hu⟩
    refine ⟨sampleFor lo hi n s, hw.1, ?_⟩
    rw [hw.2]
    exact hr

/-- Ceiling of the natural quotient for a positive divisor. This convention
also returns a natural value at zero divisor, but no checker accepts it. -/
def ceilDiv : Nat → Nat → Nat
  | 0, _ => 0
  | a + 1, b => a / b + 1

/-- Exact ceiling lower-bound equivalence, without real-number division. -/
theorem ceilDiv_le_iff (a b s : Nat) (hb : 0 < b) :
    ceilDiv a b ≤ s ↔ a ≤ s * b := by
  cases a with
  | zero => simp [ceilDiv]
  | succ a =>
      change a / b + 1 ≤ s ↔ a + 1 ≤ s * b
      rw [show a / b + 1 ≤ s ↔ a / b < s by omega, Nat.div_lt_iff_lt_mul hb]
      omega

/-- The smallest total passing the sample lower bound and rounding
lower midpoint. Subtraction on Nat saturates at zero, as required. -/
def minimumTotal (n scale k lo : Nat) : Nat :=
  max (n * lo) (ceilDiv (2 * k * n - n) (2 * scale))

theorem minimumTotal_le_iff (n scale k lo s : Nat) (hd : 0 < scale) :
    minimumTotal n scale k lo ≤ s ↔
      n * lo ≤ s ∧ 2 * k * n ≤ 2 * scale * s + n := by
  unfold minimumTotal
  rw [Nat.max_le, ceilDiv_le_iff _ _ _ (by omega : 0 < 2 * scale),
    Nat.sub_le_iff_le_add, Nat.mul_comm s (2 * scale)]

/-- A fast, exact arithmetic compatibility test. A false result means no
sample satisfies all the supplied assumptions; it is not a fraud verdict. -/
def checkReport (n scale k lo hi : Nat) : Bool :=
  decide (lo ≤ hi ∧ 0 < n ∧ 0 < scale ∧
    minimumTotal n scale k lo ≤ n * hi ∧
    2 * scale * minimumTotal n scale k lo < (2 * k + 1) * n)

/-- Soundness and completeness of the executable checker. -/
theorem checkReport_eq_true_iff (n scale k lo hi : Nat) :
    checkReport n scale k lo hi = true ↔ ReportPossible n scale k lo hi := by
  rw [checkReport, decide_eq_true_eq, reportPossible_iff_total]
  constructor
  · rintro ⟨hlu, hn, hd, hu, hr⟩
    have hm := (minimumTotal_le_iff n scale k lo _ hd).mp (Nat.le_refl _)
    exact ⟨minimumTotal n scale k lo, hlu, hm.1, hu, hn, hd, hm.2, hr⟩
  · rintro ⟨s, hlu, hl, hu, hn, hd, hrl, hru⟩
    have hm := (minimumTotal_le_iff n scale k lo s hd).mpr ⟨hl, hrl⟩
    exact ⟨hlu, hn, hd, Nat.le_trans hm hu,
      Nat.lt_of_le_of_lt (Nat.mul_le_mul_left (2 * scale) hm) hru⟩

/-- An accepted report has a constructive canonical witness. The witness
is hypothetical, not a reconstruction of the actual observations. -/
theorem accepted_report_witness (n scale k lo hi : Nat)
    (h : checkReport n scale k lo hi = true) :
    BoundedSample n lo hi (sampleFor lo hi n (minimumTotal n scale k lo)) ∧
      HalfUpMatches n scale k (sampleFor lo hi n (minimumTotal n scale k lo)).sum := by
  simp only [checkReport, decide_eq_true_eq] at h
  obtain ⟨hlu, hn, hd, hu, hr⟩ := h
  have hm := (minimumTotal_le_iff n scale k lo _ hd).mp (Nat.le_refl _)
  have hw := sampleFor_correct lo hi n _ hlu ⟨hm.1, hu⟩
  refine ⟨hw.1, ?_⟩
  rw [hw.2]
  exact ⟨hn, hd, hm.2, hr⟩

/-- Arithmetic rejection rules out all witnesses under the declared model. -/
theorem rejected_report_impossible (n scale k lo hi : Nat)
    (h : checkReport n scale k lo hi = false) :
    ¬ ReportPossible n scale k lo hi := by
  intro hp
  have hc := (checkReport_eq_true_iff n scale k lo hi).mpr hp
  rw [h] at hc
  cases hc

end FraudLib
