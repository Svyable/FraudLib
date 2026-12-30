import Init

set_option autoImplicit false

namespace FraudLib.Scores

/-- One unweighted integer per observation. -/
def squares (xs : List Int) : Int := (xs.map (fun x => x * x)).sum

/-- n times the sum of squared deviations from the unrounded mean.
For n > 1 divide by n(n−1) for sample variance or n² for population variance. -/
def dispersion (xs : List Int) : Int :=
  (xs.length : Int) * squares xs - xs.sum * xs.sum

/-- Integer scores avoid the open interval between consecutive integers. -/
theorem adjacent (x k : Int) : 0 ≤ (x - k) * (x - k - 1) := by
  by_cases h : x ≤ k
  · exact Int.mul_nonneg_of_nonpos_of_nonpos (by omega) (by omega)
  · exact Int.mul_nonneg (by omega) (by omega)

/-- The secant of the square function over [k,k+1] bounds every
integer square from below, even for scores outside that interval. -/
theorem squareSum (xs : List Int) (k : Int) :
    (2*k+1) * xs.sum - (xs.length : Int) * k * (k+1) ≤ squares xs := by
  induction xs with
  | nil => simp [squares]
  | cons x xs ih =>
    have hx := adjacent x k
    have step : squares (x :: xs) = x*x + squares xs := by
      simp [squares]
    rw [step, List.sum_cons, List.length_cons, Int.natCast_succ]
    grind

/-- Sharp variance numerator bound. Choose k at the floor of the
mean. A sample supported on k and k+1 attains the lower bound. -/
theorem integerBound (xs : List Int) (k : Int) :
    (xs.sum - (xs.length : Int) * k) * ((xs.length : Int) * (k+1) - xs.sum)
      ≤ dispersion xs := by
  have h := Int.mul_le_mul_of_nonneg_left (squareSum xs k) (Int.natCast_nonneg xs.length)
  unfold dispersion
  grind

/-- Inclusive nearest-tenth interval for a reported mean of m/10.
The tie convention is deliberately left unrestricted. -/
def MeanFits (xs : List Int) (m : Int) : Prop :=
  (2*m-1) * (xs.length : Int) ≤ 20 * xs.sum ∧
  20 * xs.sum ≤ (2*m+1) * (xs.length : Int)

/-- Inclusive nearest-tenth interval for a reported SD of d/10, after
squaring and clearing denominators. Assumes d ≥ 1 and a positive variance
divisor v. Use v = n−1 for the sample SD or v = n for the population SD. -/
def SDFits (xs : List Int) (d v : Int) : Prop :=
  1 ≤ d ∧ 0 < v ∧
  (2*d-1) * (2*d-1) * (xs.length : Int) * v ≤ 400 * dispersion xs ∧
  400 * dispersion xs ≤ (2*d+1) * (2*d+1) * (xs.length : Int) * v

/-- At n = 30 the printed mean 27.6 leaves only totals 827, 828, 829. -/
theorem numeratorFloor {xs : List Int} (hn : xs.length = 30) (hm : MeanFits xs 276) :
    209 ≤ dispersion xs := by
  unfold MeanFits at hm
  have bound := integerBound xs 27
  rw [hn] at bound hm
  have hs : xs.sum = 827 ∨ xs.sum = 828 ∨ xs.sum = 829 := by omega
  rcases hs with h | h | h <;> rw [h] at bound <;> omega

/-- The floor holds with equality for eleven scores of 27 and nineteen of 28. -/
theorem floorAttained :
    ∃ xs : List Int, xs.length = 30 ∧ MeanFits xs 276 ∧ dispersion xs = 209 := by
  refine ⟨List.replicate 11 27 ++ List.replicate 19 28, ?_⟩
  unfold MeanFits
  decide +kernel

/-- No list of 30 integer scores has the given rounded mean and sample SD. -/
theorem sampleConflict {xs : List Int} (hn : xs.length = 30) (hm : MeanFits xs 276) :
    ¬ SDFits xs 4 ((xs.length : Int) - 1) := by
  have bound := numeratorFloor hn hm
  unfold SDFits
  rw [hn]
  omega

/-- Changing the variance divisor from n−1 to n cannot restore compatibility. -/
theorem populationConflict {xs : List Int} (hn : xs.length = 30) (hm : MeanFits xs 276) :
    ¬ SDFits xs 4 (xs.length : Int) := by
  have bound := numeratorFloor hn hm
  unfold SDFits
  rw [hn]
  omega


/-- With a specified range, a secant gives an upper bound. -/
theorem rangeSquares {xs : List Int} {a b : Int}
    (hr : ∀ x ∈ xs, a ≤ x ∧ x ≤ b) :
    squares xs ≤ (a+b)*xs.sum - (xs.length : Int)*a*b := by
  induction xs with
  | nil => simp [squares]
  | cons x xs ih =>
    have hrx := hr x (by simp)
    have hx := Int.mul_nonneg (Int.sub_nonneg.mpr hrx.1) (Int.sub_nonneg.mpr hrx.2)
    have ht := ih (fun y hy => hr y (by simp [hy]))
    have step : squares (x :: xs) = x*x + squares xs := by
      simp [squares]
    rw [step, List.sum_cons, List.length_cons, Int.natCast_succ]
    grind

/-- A range of width b−a bounds the variance numerator by n²(b−a)²/4.
This implication needs actual bounds on the reported measurement itself. -/
theorem rangeBound {xs : List Int} {a b : Int}
    (hr : ∀ x ∈ xs, a ≤ x ∧ x ≤ b) :
    4 * dispersion xs ≤ ((xs.length : Int)*(b-a)) * ((xs.length : Int)*(b-a)) := by
  have h := Int.mul_le_mul_of_nonneg_left (rangeSquares hr) (Int.natCast_nonneg xs.length)
  let t := 2*xs.sum - (xs.length : Int)*(a+b)
  have ht : 0 ≤ t*t := by
    by_cases hs : 0 ≤ t
    · exact Int.mul_nonneg hs hs
    · exact Int.mul_nonneg_of_nonpos_of_nonpos (by omega) (by omega)
  unfold t at ht
  unfold dispersion
  grind

/-- The 24–30 range implies a sample SD strictly below 3.15.
If eligibility was determined at another time, the range premise
for the baseline measurement needs separate verification. -/
theorem belowThreshold {xs : List Int} (hn : xs.length = 30)
    (hr : ∀ x ∈ xs, 24 ≤ x ∧ x ≤ 30) :
    400 * dispersion xs < 63 * 63 * 30 * 29 := by
  have bound := rangeBound hr
  rw [hn] at bound
  omega

/-- Therefore no sample SD rounding to 3.2 is attainable in this range. -/
theorem rangeConflict {xs : List Int} (hn : xs.length = 30)
    (hr : ∀ x ∈ xs, 24 ≤ x ∧ x ≤ 30) :
    ¬ SDFits xs 32 ((xs.length : Int) - 1) := by
  have h := belowThreshold hn hr
  unfold SDFits
  rw [hn]
  omega

/-- Half at each endpoint attains the upper numerator 8100. -/
theorem ceilingAttained :
    ∃ xs : List Int, xs.length = 30 ∧ (∀ x ∈ xs, 24 ≤ x ∧ x ≤ 30) ∧
      dispersion xs = 8100 := by
  refine ⟨List.replicate 15 24 ++ List.replicate 15 30, ?_⟩
  decide +kernel

end FraudLib.Scores
