import Init

set_option autoImplicit false
namespace FraudLib.Average

/- Use any common decimal scale. For instance, at scale 100 the entry
   76.0 has center 7600 and step 10, while 76.03 has center 7603 and
   step 1. All endpoints below are doubled to keep half-steps exact.
   Both endpoints are included, so no tie-breaking rule is presumed. -/
structure Cell where
  center : Int
  step : Nat

def lo (c : Cell) : Int := 2 * c.center - c.step
def hi (c : Cell) : Int := 2 * c.center + c.step

def lower (xs : List Cell) : Int := (xs.map lo).sum
def upper (xs : List Cell) : Int := (xs.map hi).sum

/-- Each hidden entry is x / (2*d) in scaled units. The total numerator
is t. A common denominator d accommodates arbitrary rational entries. -/
def Total (d : Int) : List Cell → Int → Prop
  | [], t => t = 0
  | c :: cs, t => ∃ x : Int, d * lo c ≤ x ∧ x ≤ d * hi c ∧ Total d cs (t - x)

theorem ordered (xs : List Cell) : lower xs ≤ upper xs := by
  induction xs with
  | nil => exact Int.le_refl 0
  | cons c cs ih =>
    change lo c + lower cs ≤ hi c + upper cs
    unfold lo hi
    omega

/-- Every integer between the scaled endpoint sums has a decomposition. -/
theorem total_iff {d : Int} (hd : 0 < d) (xs : List Cell) (t : Int) :
    Total d xs t ↔ d * lower xs ≤ t ∧ t ≤ d * upper xs := by
  induction xs generalizing t with
  | nil =>
    simp [Total, lower, upper]
    omega
  | cons c cs ih =>
    change (∃ x : Int, d * lo c ≤ x ∧ x ≤ d * hi c ∧ Total d cs (t - x)) ↔
      d * (lo c + lower cs) ≤ t ∧ t ≤ d * (hi c + upper cs)
    rw [Int.mul_add, Int.mul_add]
    constructor
    · rintro ⟨x, hx, hx', h⟩
      have := (ih _).mp h
      omega
    · rintro ⟨hl, hu⟩
      have h₁ := Int.mul_le_mul_of_nonneg_left (ordered cs) (Int.le_of_lt hd)
      have h₂ := Int.mul_le_mul_of_nonneg_left
        (show lo c ≤ hi c by unfold lo hi; omega) (Int.le_of_lt hd)
      refine ⟨max (d * lo c) (t - d * upper cs), ?_, ?_, (ih _).mpr ?_⟩ <;> omega

/-- An equal-weight arithmetic mean on a nonempty row. Printed dispersion
columns, if any, are separate statistics and are outside this model. -/
def Compatible (xs : List Cell) (avg : Cell) : Prop :=
  xs ≠ [] ∧ ∃ d t : Int, 0 < d ∧ Total d xs t ∧
    d * (xs.length * lo avg) ≤ t ∧ t ≤ d * (xs.length * hi avg)

/-- Exact closed-interval criterion, including mixed display precisions.
If the intervals overlap, denominator one in doubled units suffices. -/
theorem compatible_iff (xs : List Cell) (avg : Cell) :
    Compatible xs avg ↔ xs ≠ [] ∧
      lower xs ≤ xs.length * hi avg ∧ xs.length * lo avg ≤ upper xs := by
  constructor
  · rintro ⟨hne, d, t, hd, h, hl, hu⟩
    obtain ⟨h₁, h₂⟩ := (total_iff hd xs t).mp h
    exact ⟨hne, Int.le_of_mul_le_mul_left (Int.le_trans h₁ hu) hd,
      Int.le_of_mul_le_mul_left (Int.le_trans hl h₂) hd⟩
  · rintro ⟨hne, hl, hu⟩
    have h₁ := ordered xs
    have h₂ := Int.mul_le_mul_of_nonneg_left
      (show lo avg ≤ hi avg by unfold lo hi; omega) (Int.natCast_nonneg xs.length)
    refine ⟨hne, 1, max (lower xs) (xs.length * lo avg), by decide, ?_⟩
    rw [total_iff (by decide : (0 : Int) < 1)]
    simp only [Int.one_mul]
    omega

/-- OFFICE columns A→W, D→W, W→D, A→D, D→A, W→A. Only D→W varies.
All central accuracies and the average are in tenths of a percentage point. -/
def ddc (dw : Int) : List Cell :=
  [⟨756, 1⟩, ⟨dw, 1⟩, ⟨982, 1⟩, ⟨765, 1⟩, ⟨622, 1⟩, ⟨615, 1⟩]

/-- Generate To Adapt, CVPR 2018, Table 2, DDC. -/
theorem gta_ddc : ¬ Compatible (ddc 760) ⟨783, 1⟩ := by
  rw [compatible_iff]
  decide

/-- Joint Adaptation Networks, ICML 2017, Table 1, DDC in the ResNet block. -/
theorem jan_ddc : Compatible (ddc 960) ⟨783, 1⟩ := by
  rw [compatible_iff]
  decide

/-- Holding the other five central values and the average fixed, all
possible displayed D→W entries under the closed rounding convention. -/
theorem ddc_range (dw : Int) :
    Compatible (ddc dw) ⟨783, 1⟩ ↔ 952 ≤ dw ∧ dw ≤ 964 := by
  rw [compatible_iff]
  simp [ddc, lower, upper, lo, hi]
  omega

/- Sensitivity to a common weighted mean across OFFICE transfer tasks.
   Integer masses represent arbitrary rational weights after normalization.
   The six fields follow the order of the published columns. -/
structure Weights where
  aw : Int
  dw : Int
  wd : Int
  ad : Int
  da : Int
  wa : Int

def mass (w : Weights) : Int := w.aw + w.dw + w.wd + w.ad + w.da + w.wa

def Valid (w : Weights) : Prop :=
  0 ≤ w.aw ∧ 0 ≤ w.dw ∧ 0 ≤ w.wd ∧ 0 ≤ w.ad ∧ 0 ≤ w.da ∧ 0 ≤ w.wa ∧ 0 < mass w

/-- Printed average minus weighted mean, multiplied by total mass.
All displayed values are integer tenths of one percentage point. -/
def residual (w : Weights) (a b c d e f avg : Int) : Int :=
  (avg-a)*w.aw + (avg-b)*w.dw + (avg-c)*w.wd +
  (avg-d)*w.ad + (avg-e)*w.da + (avg-f)*w.wa

/-- Each cell and the average can move by half a display unit. Their
weighted intervals overlap exactly when the centers differ by at most
one unit. In particular, if r is the residual, moving every cell by
r/(2*mass w) and the average by its negative realizes a common value. -/
def Fits (w : Weights) (a b c d e f avg : Int) : Prop :=
  -mass w ≤ residual w a b c d e f avg ∧ residual w a b c d e f avg ≤ mass w

/-- Three rows already rule out equal weights and weighting by the
source or target image counts. Use 3 DDC upper bounds, 2 TCA lower
bounds and 1 JAN lower bound. -/
theorem three_weight_cap (w : Weights) (hv : Valid w)
    (hd : Fits w 756 760 982 765 622 615 783)
    (ht : Fits w 727 967 996 741 617 609 776)
    (hj : Fits w 854 974 998 847 686 700 843) :
    33 * w.dw ≤ mass w := by
  have cert := Int.add_le_add (Int.mul_le_mul_of_nonneg_left hd.2 (by decide : (0:Int) ≤ 3))
    (Int.add_le_add (Int.mul_le_mul_of_nonneg_left (Int.neg_le_neg ht.1)
      (by decide : (0:Int) ≤ 2)) (Int.neg_le_neg hj.1))
  unfold Valid at hv
  simp [residual, mass] at cert ⊢
  omega

/-- Table 2 from top to bottom, retaining the printed 76.0. -/
def Office (w : Weights) : Prop :=
  Fits w 684 967 993 689 625 607 761 ∧
  Fits w 727 967 996 741 617 609 776 ∧
  Fits w 728 950 982 745 634 610 775 ∧
  Fits w 756 760 982 765 622 615 783 ∧
  Fits w 805 971 996 786 636 628 804 ∧
  Fits w 845 968 994 775 662 648 816 ∧
  Fits w 820 969 991 794 682 674 822 ∧
  Fits w 854 974 998 847 686 700 843 ∧
  Fits w 895 979 998 877 728 714 865

/-- Five binding constraints certify the exact maximum D→W weight
across all nine rows. All multipliers below are nonnegative. -/
theorem office_weight_cap (w : Weights) (h : Office w) :
    251569478 * w.dw ≤ 1339629 * mass w := by
  obtain ⟨_,ht,hg,hd,_,hr,_,hj,_⟩ := h
  have cert := Int.add_le_add
    (Int.add_le_add
      (Int.mul_le_mul_of_nonneg_left hd.2 (by decide : (0:Int) ≤ 28897258))
      (Int.mul_le_mul_of_nonneg_left hr.2 (by decide : (0:Int) ≤ 673782)))
    (Int.add_le_add
      (Int.mul_le_mul_of_nonneg_left (Int.neg_le_neg ht.1) (by decide : (0:Int) ≤ 2944092))
      (Int.add_le_add
        (Int.mul_le_mul_of_nonneg_left (Int.neg_le_neg hg.1) (by decide : (0:Int) ≤ 15522557))
        (Int.mul_le_mul_of_nonneg_left (Int.neg_le_neg hj.1) (by decide : (0:Int) ≤ 13170025))))
  simp [residual, mass] at cert ⊢
  omega

def extremal : Weights :=
  ⟨39130904, 1339629, 80473454, 43366848, 37373477, 49885166⟩

/-- Attainment uses both closed endpoints. It does not identify a
tie-breaking rule or establish what the experimenters actually did. -/
theorem office_weight_attained :
    Valid extremal ∧ Office extremal ∧ mass extremal = 251569478 ∧
    251569478 * extremal.dw = 1339629 * mass extremal := by
  unfold Valid Office Fits
  decide

end FraudLib.Average
