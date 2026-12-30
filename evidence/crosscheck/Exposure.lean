import Init

/-!
ASPREE, NEJMoa1803955, Tables 1 and 2 and Supplement Table S5.
The statements concern the displayed aggregates. They assume crude rates
and do not identify how the publication was prepared.
-/

set_option autoImplicit false

namespace FraudLib.Exposure

/-- A value printed as t tenths, allowing either choice at a tie. -/
def Fits (x t : Rat) : Prop :=
  (2 * t - 1) / 20 ≤ x ∧ x ≤ (2 * t + 1) / 20

/-- A necessary condition for two rates to share one positive exposure.
The numerators include any conversion factor, such as 1000. -/
theorem shared_bound {a b exposure upper lower : Rat}
    (ht : 0 < exposure) (hu : 0 ≤ upper) (hl : 0 ≤ lower)
    (ha : a / exposure ≤ upper) (hb : lower ≤ b / exposure) :
    lower * a ≤ upper * b := by
  have ha' := Rat.mul_le_mul_of_nonneg_right ha (Rat.lt_iff_le_and_not_ge.mp ht).1
  have hb' := Rat.mul_le_mul_of_nonneg_right hb (Rat.lt_iff_le_and_not_ge.mp ht).1
  rw [Rat.div_mul_cancel (Rat.ne_of_gt ht)] at ha' hb'
  have h := Rat.mul_le_mul_of_nonneg_left ha' hl
  rw [← Rat.mul_assoc, Rat.mul_comm lower upper, Rat.mul_assoc] at h
  exact Rat.le_trans h (Rat.mul_le_mul_of_nonneg_left hb' hu)

/-- Aspirin, Table 2. No positive rational person-time reconciles
295 at 6.7 and 24 at 0.6 by direct nearest-tenth rounding. -/
theorem no_shared_exposure :
    ¬ ∃ t : Rat, 0 < t ∧ Fits (1000 * 295 / t) 67 ∧ Fits (1000 * 24 / t) 6 := by
  rintro ⟨t, ht, h₁, h₂⟩
  have h := shared_bound ht (by decide +kernel) (by decide +kernel) h₁.2 h₂.1
  exact (by decide +kernel : ¬ ((2 * 6 - 1) / 20 : Rat) * (1000 * 295) ≤
    ((2 * 67 + 1) / 20) * (1000 * 24)) h

/-- Half-up rounding for nonnegative quantities. The output is in tenths. -/
def direct (x : Rat) : Int := (10 * x + 1 / 2).floor

/-- An alternative calculation rounds to hundredths before tenths. -/
def staged (x : Rat) : Int := direct ((100 * x + 1 / 2).floor / (100 : Rat))

theorem lung_aspirin :
    direct (1000 * 55 / 44007) = 12 ∧ staged (1000 * 55 / 44007) = 13 := by
  decide +kernel

theorem lung_placebo :
    direct (1000 * 51 / 44382) = 11 ∧ staged (1000 * 51 / 44382) = 12 := by
  decide +kernel

theorem hematologic_aspirin :
    direct (1000 * 24 / 44007) = 5 ∧ staged (1000 * 24 / 44007) = 6 := by
  decide +kernel

/-- Table 1 includes five placebo deaths excluded in Table S5. -/
theorem placebo_percentages :
    direct (100 * 227 / 9589) = 24 ∧ direct (100 * 222 / 9589) = 23 ∧
    staged (100 * 227 / 9589) = 24 := by
  decide +kernel

end FraudLib.Exposure
