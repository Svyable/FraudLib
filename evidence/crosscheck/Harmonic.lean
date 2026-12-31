import Init

/-!
# Rounding certificates for one precision–recall pair

All values are rational and share the same units. Bounds may be supplied in
percentages, tenths of a percentage point, or any common precision. These
certificates apply when H is the harmonic mean of the very same P and R.
Averaging separate per-image F scores is a different calculation.
-/

set_option autoImplicit false

namespace FraudLib.Harmonic

def mean (p r : Rat) : Rat := 2 * p * r / (p + r)

/-- Closed boxes include both choices at a rounding tie. -/
def compatible (p r h radius : Rat) : Prop :=
  ∃ x y : Rat, 0 < x + y ∧
    p - radius ≤ x ∧ x ≤ p + radius ∧
    r - radius ≤ y ∧ y ≤ r + radius ∧
    h - radius ≤ mean x y ∧ mean x y ≤ h + radius

/-- Increasing either input increases the harmonic mean weakly, whenever
the smaller pair has positive sum. -/
theorem mean_mono {a b x y : Rat} (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hs : 0 < a + b) (hx : a ≤ x) (hy : b ≤ y) :
    mean a b ≤ mean x y := by
  have ht : 0 < x + y := by grind
  unfold mean
  apply Rat.le_of_mul_le_mul_right _ ht
  rw [Rat.div_mul_cancel (Rat.ne_of_gt ht)]
  apply Rat.le_of_mul_le_mul_left _ hs
  rw [← Rat.mul_assoc, Rat.mul_comm (a + b), Rat.div_mul_cancel (Rat.ne_of_gt hs)]
  have h₁ := Rat.mul_le_mul_of_nonneg_left hy (Rat.mul_nonneg ha (Rat.le_trans ha hx))
  have h₂ := Rat.mul_le_mul_of_nonneg_left hx (Rat.mul_nonneg hb (Rat.le_trans hb hy))
  grind

/-- Cross-products certify separation of either pair of endpoints.
No midpoint approximation is needed. -/
theorem reject {p r h d : Rat} (hp : 0 ≤ p - d) (hr : 0 ≤ r - d)
    (hs : 0 < (p - d) + (r - d))
    (gap : (h + d) * ((p - d) + (r - d)) < 2 * (p - d) * (r - d) ∨
        2 * (p + d) * (r + d) < (h - d) * ((p + d) + (r + d))) :
    ¬ compatible p r h d := by
  rintro ⟨x, y, ht, hpx, hxp, hry, hyr, hl, hu⟩
  rcases gap with low | high
  · have hh : h + d < mean (p - d) (r - d) := (Rat.lt_div_iff hs).mpr low
    exact (Rat.lt_iff_le_and_not_ge.mp hh).2 (Rat.le_trans (mean_mono hp hr hs hpx hry) hu)
  · have hs' : 0 < (p + d) + (r + d) := by grind
    have hh : mean (p + d) (r + d) < h - d := (Rat.div_lt_iff hs').mpr high
    exact (Rat.lt_iff_le_and_not_ge.mp hh).2 (Rat.le_trans hl
      (mean_mono (Rat.le_trans hp hpx) (Rat.le_trans hr hry) ht hxp hyr))

/-- CTW1500 preprint, Table 2. Even allowing a full tenth of a percentage
point of independent movement in each of P, R and H cannot reconcile this row. -/
theorem seglink : ¬ compatible 423 400 408 1 := by
  apply reject <;> decide +kernel

/-- Same table, CTD + TLOC, entire set. The displayed inputs themselves
witness compatibility within half a tenth of a percentage point. -/
theorem control : compatible 774 698 734 (1 / 2) := by
  refine ⟨774, 698, ?_⟩
  decide +kernel

end FraudLib.Harmonic
