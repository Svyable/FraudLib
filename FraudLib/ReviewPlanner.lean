import Std

/-!
# The review planner is worst-case optimal

Flagged records fall into `m` groups, group `i` with `n i` records of which an
unknown number are true matches. A plan draws `k i` records from each group by
simple random sampling without replacement, independently between groups, and
estimates the number of matches by `Σ n i * hits i / k i`.

This file proves, from the list of all possible draws and with no probability
library, that

* the mean squared error is the classical sum of hypergeometric variances;
* its maximum over every possible set of matches is an exact closed form;
* giving each next check to the group with the largest drop in that maximum, with
  ties broken in any way, yields a plan that no other plan with at most as
  many checks can beat, at every budget on the way.

It is the rule run by `docs/review-model.js` on the site's review planner.
Stratified allocation goes back to Neyman (1934), and marginal allocation for a
separable convex objective to Gross (1956) and Fox (1966). The comparison is among
fixed plans with this estimator, equal cost per check, at least one check per group
and no reading errors. It is not a confidence interval.
-/

set_option autoImplicit false
namespace FraudLib.ReviewPlanner

/-! ## Finite sums -/

def sum {α : Type} : List α → (α → Rat) → Rat
  | [], _ => 0
  | a :: l, f => f a + sum l f

theorem sum_append {α : Type} (l l' : List α) (f : α → Rat) :
    sum (l ++ l') f = sum l f + sum l' f := by
  induction l with
  | nil => simp [sum]; grind
  | cons a l ih => simp only [List.cons_append, sum, ih]; grind

theorem sum_map {α β : Type} (l : List α) (g : α → β) (f : β → Rat) :
    sum (l.map g) f = sum l (fun a => f (g a)) := by
  induction l with
  | nil => rfl
  | cons a l ih => simp only [List.map_cons, sum, ih]

theorem sum_add {α : Type} (l : List α) (f g : α → Rat) :
    sum l (fun a => f a + g a) = sum l f + sum l g := by
  induction l with
  | nil => simp [sum]; grind
  | cons a l ih => simp only [sum, ih]; grind

theorem sum_mul {α : Type} (l : List α) (c : Rat) (f : α → Rat) :
    sum l (fun a => c * f a) = c * sum l f := by
  induction l with
  | nil => simp [sum]
  | cons a l ih => simp only [sum, ih]; grind

theorem sum_one {α : Type} (l : List α) : sum l (fun _ => 1) = (l.length : Rat) := by
  induction l with
  | nil => simp [sum]
  | cons a l ih => simp only [sum, ih, List.length_cons]; push_cast; grind

/-- Sum over the first `m` groups. -/
def total (f : Nat → Rat) : Nat → Rat
  | 0 => 0
  | m + 1 => total f m + f m

/-! ## One group -/

/-- Number of true matches. -/
def hits : List Bool → Nat
  | [] => 0
  | b :: l => hits l + if b then 1 else 0

/-- Every way to draw `k` records without replacement. -/
def draws : Nat → List Bool → List (List Bool)
  | 0, _ => [[]]
  | _ + 1, [] => []
  | k + 1, b :: l => (draws k l).map (b :: ·) ++ draws (k + 1) l

def choose : Nat → Nat → Nat
  | _, 0 => 1
  | 0, _ + 1 => 0
  | n + 1, k + 1 => choose n k + choose n (k + 1)

theorem draws_length (k : Nat) (l : List Bool) :
    (draws k l).length = choose l.length k := by
  induction l generalizing k with
  | nil => cases k <;> rfl
  | cons b l ih =>
    cases k with
    | zero => rfl
    | succ k => simp [draws, choose, ih]

theorem draws_mem {k : Nat} {l s : List Bool} (h : s ∈ draws k l) : s.length = k := by
  induction l generalizing k s with
  | nil => cases k <;> simp_all [draws]
  | cons b l ih =>
    cases k with
    | zero => simp_all [draws]
    | succ k =>
      simp only [draws, List.mem_append, List.mem_map] at h
      rcases h with ⟨t, ht, rfl⟩ | h
      · simp [ih ht]
      · exact ih h

theorem hits_le (l : List Bool) : hits l ≤ l.length := by
  induction l with
  | nil => simp [hits]
  | cons b l ih => simp only [hits, List.length_cons]; split <;> omega

theorem absorb (n k : Nat) : (k + 1) * choose (n + 1) (k + 1) = (n + 1) * choose n k := by
  induction n generalizing k with
  | zero => cases k <;> simp [choose]
  | succ n ih =>
    cases k with
    | zero =>
      have := ih 0
      simp only [choose] at this ⊢
      omega
    | succ k =>
      have h1 := ih k
      have h2 := ih (k + 1)
      rw [choose, Nat.mul_add, h2]
      rw [show choose (n + 1) (k + 1) = choose n k + choose n (k + 1) from rfl] at h1 ⊢
      grind

/-- First moment of the number of matches drawn. -/
theorem first_moment (k : Nat) (l : List Bool) :
    sum (draws (k + 1) l) (fun s => (hits s : Rat)) =
      (hits l : Rat) * (choose (l.length - 1) k : Rat) := by
  induction l generalizing k with
  | nil => simp [draws, sum, hits]
  | cons b l ih =>
    have shift : sum (draws k l) (fun s => (hits s : Rat)) +
        sum (draws (k + 1) l) (fun s => (hits s : Rat)) =
        (hits l : Rat) * (choose l.length k : Rat) := by
      cases l with
      | nil => cases k <;> simp [draws, sum, hits] <;> grind
      | cons a l =>
        cases k with
        | zero => rw [ih 0]; simp [draws, sum, hits, choose]; grind
        | succ k =>
          rw [ih k, ih (k + 1)]
          simp only [List.length_cons, Nat.add_sub_cancel, choose]
          push_cast; grind
    rw [draws, sum_append, sum_map]
    simp only [hits, List.length_cons, Nat.add_sub_cancel]
    cases b
    · simp only [Bool.false_eq_true, ite_false, Nat.add_zero]; exact shift
    · simp only [ite_true]
      push_cast
      rw [sum_add, sum_one, draws_length]
      grind

/-- Second factorial moment of the number of matches drawn. -/
theorem second_moment (k : Nat) (l : List Bool) :
    sum (draws (k + 2) l) (fun s => (hits s : Rat) * ((hits s : Rat) - 1)) =
      (hits l : Rat) * ((hits l : Rat) - 1) * (choose (l.length - 2) k : Rat) := by
  induction l generalizing k with
  | nil => simp [draws, sum, hits]
  | cons b l ih =>
    have shift : sum (draws (k + 1) l) (fun s => (hits s : Rat) * ((hits s : Rat) - 1)) +
        sum (draws (k + 2) l) (fun s => (hits s : Rat) * ((hits s : Rat) - 1)) =
        (hits l : Rat) * ((hits l : Rat) - 1) * (choose (l.length - 1) k : Rat) := by
      match l with
      | [] => simp [draws, sum, hits]; grind
      | [a] => cases a <;> cases k <;> simp [draws, sum, hits, choose] <;> grind
      | a :: a' :: l =>
        cases k with
        | zero =>
          rw [ih 0]
          have one : ∀ l : List Bool,
              sum (draws 1 l) (fun s => (hits s : Rat) * ((hits s : Rat) - 1)) = 0 := by
            intro l
            induction l with
            | nil => rfl
            | cons b l ih => cases b <;> simp [draws, sum, hits, ih] <;> grind
          rw [one]; simp [choose]; grind
        | succ k =>
          rw [ih k, ih (k + 1)]
          simp only [List.length_cons, Nat.add_sub_cancel, choose]
          have e : l.length + 1 + 1 - 2 = l.length := by omega
          rw [e]; push_cast; grind
    rw [draws, sum_append, sum_map]
    simp only [hits, List.length_cons]
    have e : l.length + 1 - 2 = l.length - 1 := by omega
    rw [e]
    cases b
    · simp only [Bool.false_eq_true, ite_false, Nat.add_zero]; exact shift
    · simp only [ite_true]
      push_cast
      have : (fun s : List Bool => ((hits s : Rat) + 1) * ((hits s : Rat) + 1 - 1)) =
          fun s => (hits s : Rat) * ((hits s : Rat) - 1) + 2 * (hits s : Rat) := by
        funext s; grind
      rw [this, sum_add, sum_mul, first_moment]
      grind

/-- Error of the expanded count when `h` matches are drawn. -/
def miss (l : List Bool) (k : Nat) (s : List Bool) : Rat :=
  (l.length : Rat) * (hits s : Rat) / (k : Rat) - (hits l : Rat)

/-- Classical variance of the expanded count, with `M` matches among `N`. -/
def variance (N M k : Nat) : Rat :=
  ((M * (N - M) : Nat) : Rat) * ((N - k : Nat) : Rat) / (((N - 1) * k : Nat) : Rat)

theorem scaled_first {k : Nat} {l : List Bool} (hk : 1 ≤ k) (hn : 1 ≤ l.length) :
    (l.length : Rat) * sum (draws k l) (fun s => (hits s : Rat)) =
      (k : Rat) * (hits l : Rat) * (choose l.length k : Rat) := by
  obtain ⟨j, rfl⟩ : ∃ j, k = j + 1 := ⟨k - 1, by omega⟩
  rw [first_moment]
  have a := absorb (l.length - 1) j
  rw [show l.length - 1 + 1 = l.length by omega] at a
  have a' : ((j + 1 : Nat) : Rat) * (choose l.length (j + 1) : Rat) =
      (l.length : Rat) * (choose (l.length - 1) j : Rat) := by exact_mod_cast a
  grind

theorem scaled_second {k : Nat} {l : List Bool} (hk : 1 ≤ k) (hn : 2 ≤ l.length) :
    (l.length : Rat) * ((l.length : Rat) - 1) *
        sum (draws k l) (fun s => (hits s : Rat) * ((hits s : Rat) - 1)) =
      (k : Rat) * ((k : Rat) - 1) * ((hits l : Rat) * ((hits l : Rat) - 1)) *
        (choose l.length k : Rat) := by
  by_cases one : k = 1
  · subst one
    have z : ∀ l : List Bool,
        sum (draws 1 l) (fun s => (hits s : Rat) * ((hits s : Rat) - 1)) = 0 := by
      intro l
      induction l with
      | nil => rfl
      | cons b l ih => cases b <;> simp [draws, sum, hits, ih] <;> grind
    rw [z]; simp; grind
  obtain ⟨j, rfl⟩ : ∃ j, k = j + 2 := ⟨k - 2, by omega⟩
  rw [second_moment]
  obtain ⟨n, hl⟩ : ∃ n, l.length = n + 2 := ⟨l.length - 2, by omega⟩
  rw [hl]
  have a : ((j + 2 : Nat) : Rat) * (choose (n + 2) (j + 2) : Rat) =
      ((n + 2 : Nat) : Rat) * (choose (n + 1) (j + 1) : Rat) := by
    exact_mod_cast absorb (n + 1) (j + 1)
  have b : ((j + 1 : Nat) : Rat) * (choose (n + 1) (j + 1) : Rat) =
      ((n + 1 : Nat) : Rat) * (choose n j : Rat) := by exact_mod_cast absorb n j
  rw [show n + 2 - 2 = n by omega]
  push_cast at a b ⊢
  generalize (choose (n + 2) (j + 2) : Rat) = A at *
  generalize (choose (n + 1) (j + 1) : Rat) = B at *
  generalize (choose n j : Rat) = D at *
  generalize (hits l : Rat) * ((hits l : Rat) - 1) = Q
  have e : ((j : Rat) + 1) * ((j : Rat) + 2) * A =
      ((n : Rat) + 1) * ((n : Rat) + 2) * D := by
    have : ((j : Rat) + 1) * (((j : Rat) + 2) * A) =
        ((n : Rat) + 2) * (((j : Rat) + 1) * B) := by rw [a]; grind
    rw [b] at this; grind
  have : (((n : Rat) + 1) * ((n : Rat) + 2) * D) * Q =
      (((j : Rat) + 1) * ((j : Rat) + 2) * A) * Q := by rw [e]
  grind

/-- The expanded count is unbiased. -/
theorem group_mean {k : Nat} {l : List Bool} (hk : 1 ≤ k) (hn : 1 ≤ l.length) :
    sum (draws k l) (miss l k) = 0 := by
  have h := scaled_first hk hn
  have e : miss l k = fun s =>
      ((l.length : Rat) / (k : Rat)) * (hits s : Rat) + (-(hits l : Rat)) * 1 := by
    funext s; unfold miss; grind
  have k0 : (k : Rat) ≠ 0 := by
    intro z; have : k = 0 := by exact_mod_cast z
    omega
  rw [e, sum_add, sum_mul, sum_mul, sum_one, draws_length]
  generalize sum (draws k l) (fun s => (hits s : Rat)) = S at *
  have : (l.length : Rat) / (k : Rat) * S = (hits l : Rat) * (choose l.length k : Rat) := by
    have : (l.length : Rat) / (k : Rat) * S = ((l.length : Rat) * S) / (k : Rat) := by grind
    rw [this, h]; grind
  rw [this]; grind

/-- Its mean squared error is the hypergeometric variance. -/
theorem group_square {k : Nat} {l : List Bool} (hk : 1 ≤ k) (hn : k ≤ l.length) :
    sum (draws k l) (fun s => miss l k s * miss l k s) =
      ((draws k l).length : Rat) * variance l.length (hits l) k := by
  have hM := hits_le l
  by_cases one : l.length = 1
  · have k1 : k = 1 := by omega
    subst k1
    match l, one with
    | [b], _ => cases b <;> simp [draws, sum, miss, hits, variance] <;> grind
  have h1 := scaled_first hk (show 1 ≤ l.length by omega)
  have h2 := scaled_second hk (show 2 ≤ l.length by omega)
  have k0 : (k : Rat) ≠ 0 := by
    intro z; have : k = 0 := by exact_mod_cast z
    omega
  have n0 : (l.length : Rat) ≠ 0 := by
    intro z; have : l.length = 0 := by exact_mod_cast z
    omega
  have n1 : (l.length : Rat) - 1 ≠ 0 := by
    intro z
    have : ((l.length : Nat) : Rat) = ((1 : Nat) : Rat) := by push_cast; grind
    have : l.length = 1 := by exact_mod_cast this
    omega
  have c1 : ((hits l * (l.length - hits l) : Nat) : Rat) =
      (hits l : Rat) * ((l.length : Rat) - (hits l : Rat)) := by
    rw [Rat.natCast_mul]; congr 1
    have : ((l.length - hits l : Nat) : Rat) + (hits l : Rat) = (l.length : Rat) := by
      exact_mod_cast Nat.sub_add_cancel hM
    grind
  have c2 : ((l.length - k : Nat) : Rat) = (l.length : Rat) - (k : Rat) := by
    have : ((l.length - k : Nat) : Rat) + (k : Rat) = (l.length : Rat) := by
      exact_mod_cast Nat.sub_add_cancel hn
    grind
  have c3 : (((l.length - 1) * k : Nat) : Rat) = ((l.length : Rat) - 1) * (k : Rat) := by
    rw [Rat.natCast_mul]; congr 1
    have : ((l.length - 1 : Nat) : Rat) + 1 = (l.length : Rat) := by
      exact_mod_cast Nat.sub_add_cancel (show 1 ≤ l.length by omega)
    grind
  have e : (fun s => miss l k s * miss l k s) = fun s =>
      ((l.length : Rat) / (k : Rat)) * ((l.length : Rat) / (k : Rat)) *
          ((hits s : Rat) * ((hits s : Rat) - 1)) +
        ((((l.length : Rat) / (k : Rat)) * ((l.length : Rat) / (k : Rat)) -
          2 * (hits l : Rat) * ((l.length : Rat) / (k : Rat))) * (hits s : Rat) +
        ((hits l : Rat) * (hits l : Rat)) * 1) := by
    funext s; unfold miss; grind
  rw [e, sum_add, sum_add, sum_mul, sum_mul, sum_mul, sum_one, draws_length,
    variance, c1, c2, c3]
  generalize sum (draws k l) (fun s => (hits s : Rat)) = S at *
  generalize sum (draws k l) (fun s => (hits s : Rat) * ((hits s : Rat) - 1)) = T at *
  generalize (choose l.length k : Rat) = C at *
  generalize (l.length : Rat) = N at *
  generalize (hits l : Rat) = M at *
  generalize (k : Rat) = K at *
  have hS : S = K * M * C / N := by grind
  have nn : N * (N - 1) ≠ 0 := fun z => by
    rcases Rat.mul_eq_zero.mp z with z | z
    · exact n0 z
    · exact n1 z
  have nk : (N - 1) * K ≠ 0 := fun z => by
    rcases Rat.mul_eq_zero.mp z with z | z
    · exact n1 z
    · exact k0 z
  have hT : T = K * (K - 1) * (M * (M - 1)) * C / (N * (N - 1)) := by grind
  rw [hS, hT]
  clear hS hT h1 h2 e c1 c2 c3
  grind

/-! ## Several groups -/

/-- Sum of `f (total error)` over every joint outcome of the first `m` groups. -/
def joint (pop : Nat → List Bool) (k : Nat → Nat) : Nat → (Rat → Rat) → Rat
  | 0, f => f 0
  | m + 1, f => sum (draws (k m) (pop m))
      (fun s => joint pop k m (fun e => f (e + miss (pop m) (k m) s)))

/-- Number of joint outcomes, all equally likely. -/
def outcomes (pop : Nat → List Bool) (k : Nat → Nat) (m : Nat) : Rat :=
  joint pop k m (fun _ => 1)

/-- Mean squared error of the estimated number of matches. -/
def mse (pop : Nat → List Bool) (k : Nat → Nat) (m : Nat) : Rat :=
  joint pop k m (fun e => e * e) / outcomes pop k m

/-- Largest possible variance in a group of `n` records. -/
def worst (n k : Nat) : Rat :=
  ((n * n / 4 : Nat) : Rat) * ((n - k : Nat) : Rat) / (((n - 1) * k : Nat) : Rat)

/-- A plan the planner may use: between one check and a full census per group. -/
def Plan (m : Nat) (n k : Nat → Nat) : Prop := ∀ i < m, 1 ≤ k i ∧ k i ≤ n i

/-- A possible truth: some set of matches in every group. -/
def Truth (m : Nat) (n : Nat → Nat) (pop : Nat → List Bool) : Prop :=
  ∀ i < m, (pop i).length = n i

theorem outcomes_step (pop : Nat → List Bool) (k : Nat → Nat) (m : Nat) :
    outcomes pop k (m + 1) = ((draws (k m) (pop m)).length : Rat) * outcomes pop k m := by
  unfold outcomes
  rw [joint, ← sum_one, ← Rat.mul_comm, ← sum_mul]
  congr 1; funext s; grind

theorem choose_pos {n k : Nat} (h : k ≤ n) : 0 < choose n k := by
  induction n generalizing k with
  | zero => have : k = 0 := by omega
            subst this; decide
  | succ n ih =>
    cases k with
    | zero => exact Nat.one_pos
    | succ k => have := ih (show k ≤ n by omega); rw [choose]; omega

theorem outcomes_pos {pop : Nat → List Bool} {k n : Nat → Nat} {m : Nat}
    (hp : Plan m n k) (ht : Truth m n pop) : 0 < outcomes pop k m := by
  induction m with
  | zero => unfold outcomes joint; decide
  | succ m ih =>
    rw [outcomes_step]
    refine Rat.mul_pos ?_ (ih (fun i hi => hp i (by omega)) (fun i hi => ht i (by omega)))
    rw [draws_length, ht m (by omega)]
    exact_mod_cast choose_pos (hp m (by omega)).2

/-- Squared error around any offset splits into group variances. -/
theorem joint_square {pop : Nat → List Bool} {k n : Nat → Nat} {m : Nat}
    (hp : Plan m n k) (ht : Truth m n pop) (c : Rat) :
    joint pop k m (fun e => (e + c) * (e + c)) = outcomes pop k m *
      (total (fun i => variance (n i) (hits (pop i)) (k i)) m + c * c) := by
  induction m generalizing c with
  | zero => simp only [joint, outcomes, total]; grind
  | succ m ih =>
    have hk := hp m (by omega)
    have hl := ht m (by omega)
    have ih := ih (fun i hi => hp i (by omega)) (fun i hi => ht i (by omega))
    rw [joint, outcomes_step]
    have e : (fun s => joint pop k m
          (fun e => (e + miss (pop m) (k m) s + c) * (e + miss (pop m) (k m) s + c))) =
        fun s => outcomes pop k m * (miss (pop m) (k m) s * miss (pop m) (k m) s) +
          (outcomes pop k m * (2 * c) * miss (pop m) (k m) s +
          outcomes pop k m *
            (total (fun i => variance (n i) (hits (pop i)) (k i)) m + c * c) * 1) := by
      funext s
      rw [show (fun e => (e + miss (pop m) (k m) s + c) * (e + miss (pop m) (k m) s + c)) =
        fun e => (e + (miss (pop m) (k m) s + c)) * (e + (miss (pop m) (k m) s + c)) by
          funext e; grind, ih]
      grind
    rw [e, sum_add, sum_add, sum_mul, sum_mul, sum_mul, sum_one,
      group_mean hk.1 (by omega), group_square hk.1 (by omega), hl, total]
    grind

/-- **Exact error.** Independent group variances add. -/
theorem mse_eq {pop : Nat → List Bool} {k n : Nat → Nat} {m : Nat}
    (hp : Plan m n k) (ht : Truth m n pop) :
    mse pop k m = total (fun i => variance (n i) (hits (pop i)) (k i)) m := by
  have h := joint_square hp ht 0
  have o := outcomes_pos hp ht
  unfold mse
  rw [show (fun e : Rat => e * e) = fun e => (e + 0) * (e + 0) by funext e; grind, h]
  grind

theorem product_le (n M : Nat) (h : M ≤ n) : M * (n - M) ≤ n * n / 4 := by
  rw [Nat.le_div_iff_mul_le (by decide)]
  obtain ⟨d, rfl⟩ : ∃ d, n = M + d := ⟨n - M, by omega⟩
  rw [Nat.add_sub_cancel_left]
  rcases Nat.le_total M d with q | q
  · obtain ⟨e, rfl⟩ : ∃ e, d = M + e := ⟨d - M, by omega⟩
    grind
  · obtain ⟨e, rfl⟩ : ∃ e, M = d + e := ⟨M - d, by omega⟩
    grind

theorem product_half (n : Nat) : n / 2 * (n - n / 2) = n * n / 4 := by
  rcases Nat.mod_two_eq_zero_or_one n with h | h
  · obtain ⟨d, rfl⟩ : ∃ d, n = 2 * d := ⟨n / 2, by omega⟩
    rw [Nat.mul_div_cancel_left d (by decide), show 2 * d - d = d by omega,
      show 2 * d * (2 * d) = 4 * (d * d) by grind, Nat.mul_div_cancel_left _ (by decide)]
  · obtain ⟨d, rfl⟩ : ∃ d, n = 2 * d + 1 := ⟨n / 2, by omega⟩
    rw [show (2 * d + 1) / 2 = d by omega, show 2 * d + 1 - d = d + 1 by omega,
      show (2 * d + 1) * (2 * d + 1) = 4 * (d * (d + 1)) + 1 by grind]
    omega

theorem inv_nonneg {x : Rat} (h : 0 ≤ x) : 0 ≤ x⁻¹ := by
  apply Decidable.byContradiction
  intro neg
  have := Rat.mul_nonneg h (show 0 ≤ -x⁻¹ by grind)
  by_cases z : x = 0
  · subst z; exact neg (by rw [Rat.inv_zero]; exact Rat.le_refl)
  · have : x * x⁻¹ = 1 := Rat.mul_inv_cancel x z
    grind

theorem scale_mono {x y a b : Nat} (h : x ≤ y) :
    (x : Rat) * (a : Rat) / (b : Rat) ≤ (y : Rat) * (a : Rat) / (b : Rat) := by
  have h' : (x : Rat) ≤ (y : Rat) := by exact_mod_cast h
  have a0 : (0 : Rat) ≤ (a : Rat) := by exact_mod_cast Nat.zero_le a
  have b0 : (0 : Rat) ≤ (b : Rat)⁻¹ := inv_nonneg (by exact_mod_cast Nat.zero_le b)
  have := Rat.mul_le_mul_of_nonneg_right (Rat.mul_le_mul_of_nonneg_right h' a0) b0
  rw [Rat.div_def, Rat.div_def]; exact this

theorem variance_le (n M k : Nat) (h : M ≤ n) : variance n M k ≤ worst n k :=
  scale_mono (product_le n M h)

theorem total_le {f g : Nat → Rat} {m : Nat} (h : ∀ i < m, f i ≤ g i) :
    total f m ≤ total g m := by
  induction m with
  | zero => exact Rat.le_refl
  | succ m ih =>
    have := ih fun i hi => h i (by omega)
    have := h m (by omega)
    simp only [total]; grind

theorem total_congr {f g : Nat → Rat} {m : Nat} (h : ∀ i < m, f i = g i) :
    total f m = total g m := by
  induction m with
  | zero => rfl
  | succ m ih => rw [total, total, ih fun i hi => h i (by omega), h m (by omega)]

/-- `M` matches followed by non-matches. -/
def sample (n M : Nat) : List Bool := List.replicate M true ++ List.replicate (n - M) false

theorem sample_length {n M : Nat} (h : M ≤ n) : (sample n M).length = n := by
  simp [sample]; omega

theorem sample_hits (n M : Nat) : hits (sample n M) = M := by
  unfold sample
  induction M with
  | zero =>
    simp only [List.replicate_zero, List.nil_append, Nat.sub_zero]
    induction n with
    | zero => rfl
    | succ n ih => simp [List.replicate_succ, hits, ih]
  | succ M ih =>
    have z : ∀ d e, hits (List.replicate M true ++ List.replicate d false) =
        hits (List.replicate M true ++ List.replicate e false) := by
      clear ih
      intro d e
      induction M with
      | zero =>
        have : ∀ d, hits (List.replicate d false) = 0 := by
          intro d
          induction d with
          | zero => rfl
          | succ d ih => simp [List.replicate_succ, hits, ih]
        simp [this]
      | succ M ih => simp only [List.replicate_succ, List.cons_append, hits, ih]
    simp only [List.replicate_succ, List.cons_append, hits, ite_true]
    rw [z _ (n - M), ih]

/-- **Exact worst case.** Over every possible truth the mean squared error is at
most the sum of `worst`, and half matches in each group (rounded down) attains it. -/
theorem worst_case {k n : Nat → Nat} {m : Nat} (hp : Plan m n k) :
    (∀ pop, Truth m n pop → mse pop k m ≤ total (fun i => worst (n i) (k i)) m) ∧
      Truth m n (fun i => sample (n i) (n i / 2)) ∧
      mse (fun i => sample (n i) (n i / 2)) k m = total (fun i => worst (n i) (k i)) m := by
  have t : Truth m n (fun i => sample (n i) (n i / 2)) := fun i _ =>
    sample_length (Nat.div_le_self _ _)
  refine ⟨fun pop ht => ?_, t, ?_⟩
  · rw [mse_eq hp ht]
    refine total_le fun i hi => variance_le _ _ _ ?_
    rw [← ht i hi]; exact hits_le _
  · rw [mse_eq hp t]
    refine total_congr fun i _ => ?_
    rw [sample_hits, variance, product_half, worst]

/-! ## Greedy allocation -/

/-- Drop in the worst case from one more check. -/
def gain (n k : Nat) : Rat := worst n k - worst n (k + 1)

/-- The fraction that the site's planner compares. -/
theorem gain_eq {n k : Nat} (hk : 1 ≤ k) (hn : k < n) :
    gain n k = ((n * (n * n / 4) : Nat) : Rat) / (((n - 1) * k * (k + 1) : Nat) : Rat) := by
  obtain ⟨d, rfl⟩ : ∃ d, n = k + 1 + d := ⟨n - (k + 1), by omega⟩
  unfold gain worst
  generalize (k + 1 + d) * (k + 1 + d) / 4 = q
  rw [show k + 1 + d - k = d + 1 by omega, show k + 1 + d - (k + 1) = d by omega,
    show k + 1 + d - 1 = k + d by omega]
  have k0 : (k : Rat) ≠ 0 := by
    intro z; have : k = 0 := by exact_mod_cast z
    omega
  have k1 : (k : Rat) + 1 ≠ 0 := by
    intro z; have : ((k + 1 : Nat) : Rat) = ((0 : Nat) : Rat) := by push_cast; exact z
    have : k + 1 = 0 := by exact_mod_cast this
    omega
  have kd : (k : Rat) + (d : Rat) ≠ 0 := by
    intro z; have : ((k + d : Nat) : Rat) = ((0 : Nat) : Rat) := by push_cast; exact z
    have : k + d = 0 := by exact_mod_cast this
    omega
  push_cast
  grind

theorem gain_nonneg {n k : Nat} (hk : 1 ≤ k) (hn : k < n) : 0 ≤ gain n k := by
  rw [gain_eq hk hn, Rat.div_def]
  exact Rat.mul_nonneg (by exact_mod_cast Nat.zero_le _)
    (inv_nonneg (by exact_mod_cast Nat.zero_le _))

/-- Each further check in the same group helps no more than the one before. -/
theorem gain_step {n k : Nat} (hk : 1 ≤ k) (hn : k + 1 < n) :
    gain n (k + 1) ≤ gain n k := by
  rw [gain_eq hk (by omega), gain_eq (by omega) hn]
  have pos : (0 : Rat) < (((n - 1) * k * (k + 1) : Nat) : Rat) := by
    exact_mod_cast Nat.mul_pos (Nat.mul_pos (by omega) (by omega)) (by omega)
  have le : (((n - 1) * k * (k + 1) : Nat) : Rat) ≤
      (((n - 1) * (k + 1) * (k + 1 + 1) : Nat) : Rat) := by
    exact_mod_cast Nat.mul_le_mul (Nat.mul_le_mul_left _ (by omega)) (by omega)
  have a0 : (0 : Rat) ≤ ((n * (n * n / 4) : Nat) : Rat) := by exact_mod_cast Nat.zero_le _
  generalize (((n - 1) * k * (k + 1) : Nat) : Rat) = x at *
  generalize (((n - 1) * (k + 1) * (k + 1 + 1) : Nat) : Rat) = y at *
  generalize ((n * (n * n / 4) : Nat) : Rat) = a at *
  have i1 : 0 ≤ x⁻¹ := inv_nonneg (Rat.le_of_lt pos)
  have i2 : 0 ≤ y⁻¹ := inv_nonneg (by grind)
  have d : 0 ≤ (y - x) * (a * (x⁻¹ * y⁻¹)) :=
    Rat.mul_nonneg (by grind) (Rat.mul_nonneg a0 (Rat.mul_nonneg i1 i2))
  have e : (y - x) * (a * (x⁻¹ * y⁻¹)) = a / x - a / y := by grind
  grind

theorem gain_anti {n k j : Nat} (hk : 1 ≤ k) (hj : k ≤ j) (hn : j < n) :
    gain n j ≤ gain n k := by
  induction j with
  | zero => omega
  | succ j ih =>
    by_cases e : k = j + 1
    · subst e; exact Rat.le_refl
    · exact Rat.le_trans (gain_step (by omega) hn) (ih (by omega) (by omega))

/-- One move of the planner: some group with the largest gain gets one more check. -/
inductive Step (m : Nat) (n : Nat → Nat) : (Nat → Nat) → (Nat → Nat) → Prop where
  | give {k : Nat → Nat} (j : Nat) (hj : j < m) (room : k j < n j)
      (largest : ∀ i < m, k i < n i → gain (n i) (k i) ≤ gain (n j) (k j)) :
      Step m n k (fun i => if i = j then k i + 1 else k i)

/-- Plans the planner can reach, starting from one check per group. -/
inductive Greedy (m : Nat) (n : Nat → Nat) : (Nat → Nat) → Prop where
  | start : Greedy m n (fun _ => 1)
  | next {k k' : Nat → Nat} (h : Greedy m n k) (s : Step m n k k') : Greedy m n k'

theorem greedy_plan {m : Nat} {n k : Nat → Nat} (hn : ∀ i < m, 1 ≤ n i)
    (h : Greedy m n k) : Plan m n k := by
  induction h with
  | start => exact fun i hi => ⟨Nat.le_refl _, hn i hi⟩
  | next _ s ih =>
    cases s with
    | give j hj room _ =>
      intro i hi
      have := ih i hi
      by_cases e : i = j
      · subst e; simp; omega
      · simp [e]; omega

/-- Every check already placed was worth at least any check still open. -/
theorem greedy_order {m : Nat} {n k : Nat → Nat} (hn : ∀ i < m, 1 ≤ n i)
    (h : Greedy m n k) : ∀ i < m, ∀ j < m, 1 < k i → k j < n j →
      gain (n j) (k j) ≤ gain (n i) (k i - 1) := by
  induction h with
  | start => intro i _ j _ h; exact absurd h (Nat.lt_irrefl 1)
  | @next k k' g s ih =>
    have plan := greedy_plan hn g
    cases s with
    | give t ht room largest =>
      intro i hi j hj one open'
      have old : gain (n j) (if j = t then k j + 1 else k j) ≤ gain (n j) (k j) ∧
          k j < n j := by
        by_cases e : j = t
        · subst e
          simp only [ite_true] at open' ⊢
          exact ⟨gain_step (plan j hj).1 open', by omega⟩
        · simp only [e, ite_false] at open' ⊢
          exact ⟨Rat.le_refl, open'⟩
      refine Rat.le_trans old.1 ?_
      by_cases e : i = t
      · subst e
        simp only [ite_true, Nat.add_sub_cancel]
        exact largest j hj old.2
      · simp only [e, ite_false] at one ⊢
        exact ih i hi j hj one old.2

theorem largest_exists (m : Nat) (P : Nat → Prop) (g : Nat → Rat)
    (h : ∃ j < m, P j) : ∃ j < m, P j ∧ ∀ i < m, P i → g i ≤ g j := by
  induction m with
  | zero => obtain ⟨j, hj, _⟩ := h; omega
  | succ m ih =>
    by_cases low : ∃ j < m, P j
    · obtain ⟨j, hj, pj, top⟩ := ih low
      by_cases c : P m ∧ g j ≤ g m
      · refine ⟨m, by omega, c.1, fun i hi pi => ?_⟩
        by_cases e : i = m
        · subst e; exact Rat.le_refl
        · exact Rat.le_trans (top i (by omega) pi) c.2
      · refine ⟨j, by omega, pj, fun i hi pi => ?_⟩
        by_cases e : i = m
        · subst e
          rcases (Rat.le_total : g i ≤ g j ∨ g j ≤ g i) with q | q
          · exact q
          · exact absurd ⟨pi, q⟩ c
        · exact top i (by omega) pi
    · obtain ⟨j, hj, pj⟩ := h
      have : j = m := Decidable.byContradiction fun e => low ⟨j, by omega, pj⟩
      subst this
      refine ⟨j, by omega, pj, fun i hi pi => ?_⟩
      have : i = j := Decidable.byContradiction fun e => low ⟨i, by omega, pi⟩
      subst this; exact Rat.le_refl

theorem total_bump (k : Nat → Nat) (m j : Nat) (hj : j < m) :
    total (fun i => ((if i = j then k i + 1 else k i : Nat) : Rat)) m =
      total (fun i => (k i : Rat)) m + 1 := by
  induction m with
  | zero => omega
  | succ m ih =>
    rw [total, total]
    by_cases e : j = m
    · subst e
      rw [total_congr (g := fun i => (k i : Rat)) fun i hi => by
        have : i ≠ j := by omega
        simp [this]]
      simp only [ite_true]; push_cast; grind
    · rw [ih (by omega)]
      have : m ≠ j := by omega
      simp only [this, ite_false]; grind

/-- The planner has a plan for every budget from one check per group to a census. -/
theorem greedy_reaches {m : Nat} {n : Nat → Nat} (t : Nat)
    (room : total (fun _ => 1) m + (t : Rat) ≤ total (fun i => (n i : Rat)) m) :
    ∃ k, Greedy m n k ∧
      total (fun i => (k i : Rat)) m = total (fun _ => 1) m + (t : Rat) := by
  induction t with
  | zero =>
    refine ⟨_, Greedy.start, ?_⟩
    rw [total_congr (g := fun _ => 1) fun _ _ => by norm_cast]
    push_cast; grind
  | succ t ih =>
    push_cast at room ⊢
    obtain ⟨k, g, e⟩ := ih (by grind)
    have some' : ∃ j < m, k j < n j := by
      apply Decidable.byContradiction
      intro no
      have : total (fun i => (n i : Rat)) m ≤ total (fun i => (k i : Rat)) m :=
        total_le fun i hi => by
          have : n i ≤ k i := Nat.le_of_not_lt fun h => no ⟨i, hi, h⟩
          exact_mod_cast this
      grind
    obtain ⟨j, hj, lt, top⟩ := largest_exists m (fun j => k j < n j)
      (fun j => gain (n j) (k j)) some'
    refine ⟨_, Greedy.next g (Step.give j hj lt top), ?_⟩
    rw [total_bump k m j hj, e]; grind

/-- With a price `c` between the open and the placed gains, moving a group from
`p` to `q` checks saves at most `c` per added check. -/
theorem price {n p q : Nat} {c : Rat} (hp : 1 ≤ p ∧ p ≤ n) (hq : 1 ≤ q ∧ q ≤ n)
    (open' : p < n → gain n p ≤ c) (placed : 1 < p → c ≤ gain n (p - 1)) :
    worst n p + c * (p : Rat) ≤ worst n q + c * (q : Rat) := by
  rcases Nat.le_total p q with h | h
  · induction q with
    | zero => omega
    | succ q ih =>
      by_cases e : p = q + 1
      · subst e; exact Rat.le_refl
      have a := ih (by omega) (by omega)
      have b := gain_anti hp.1 (show p ≤ q by omega) (show q < n by omega)
      have c' := open' (by omega)
      unfold gain at b c'
      push_cast
      grind
  · obtain ⟨d, rfl⟩ : ∃ d, p = q + d := ⟨p - q, by omega⟩
    suffices ∀ d', d' ≤ d → worst n (q + d) + c * ((q + d : Nat) : Rat) ≤
        worst n (q + d - d') + c * ((q + d - d' : Nat) : Rat) by
      have := this d (Nat.le_refl _)
      rwa [Nat.add_sub_cancel] at this
    intro d'
    induction d' with
    | zero => intro _; exact Rat.le_refl
    | succ d' ih =>
      intro hd
      have a := ih (by omega)
      have b := gain_anti (n := n) (k := q + d - (d' + 1)) (j := q + d - 1)
        (by omega) (by omega) (by omega)
      have c' := placed (by omega)
      have e : q + d - d' = q + d - (d' + 1) + 1 := by omega
      rw [e] at a
      generalize q + d - (d' + 1) = r at *
      unfold gain at b c'
      push_cast at a ⊢
      grind

/-- **The planner is optimal at every budget.** No plan with at most as many
checks has a smaller worst-case mean squared error than a greedy plan. -/
theorem greedy_optimal {m : Nat} {n k q : Nat → Nat} (hn : ∀ i < m, 1 ≤ n i)
    (h : Greedy m n k) (hq : Plan m n q)
    (budget : total (fun i => (q i : Rat)) m ≤ total (fun i => (k i : Rat)) m) :
    total (fun i => worst (n i) (k i)) m ≤ total (fun i => worst (n i) (q i)) m := by
  have plan := greedy_plan hn h
  have order := greedy_order hn h
  obtain ⟨c, c0, open', placed⟩ : ∃ c : Rat, 0 ≤ c ∧
      (∀ i < m, k i < n i → gain (n i) (k i) ≤ c) ∧
      (∀ i < m, 1 < k i → c ≤ gain (n i) (k i - 1)) := by
    by_cases any : ∃ j < m, k j < n j
    · obtain ⟨j, hj, room, top⟩ := largest_exists m (fun j => k j < n j)
        (fun j => gain (n j) (k j)) any
      exact ⟨_, gain_nonneg (plan j hj).1 room, top, fun i hi one => order i hi j hj one room⟩
    · refine ⟨0, Rat.le_refl, fun i hi room => absurd ⟨i, hi, room⟩ any, fun i hi one => ?_⟩
      have := plan i hi
      exact gain_nonneg (by omega) (by omega)
  have each : ∀ i < m, worst (n i) (k i) + c * (k i : Rat) ≤
      worst (n i) (q i) + c * (q i : Rat) := fun i hi =>
    price (plan i hi) (hq i hi) (open' i hi) (placed i hi)
  have all := total_le each
  have split : ∀ (f : Nat → Rat) (g : Nat → Nat),
      total (fun i => f i + c * (g i : Rat)) m =
        total f m + c * total (fun i => (g i : Rat)) m := by
    intro f g
    clear all each budget
    induction m with
    | zero => simp only [total]; grind
    | succ m _ =>
      suffices ∀ m, total (fun i => f i + c * (g i : Rat)) m =
          total f m + c * total (fun i => (g i : Rat)) m from this _
      intro m
      induction m with
      | zero => simp only [total]; grind
      | succ m ih => simp only [total, ih]; grind
  rw [split, split] at all
  have := Rat.mul_le_mul_of_nonneg_left budget c0
  grind

/-- The same statement about errors rather than formulas: against any rival
plan there is a truth at least as bad for the rival as every truth is for the
greedy plan. -/
theorem greedy_minimax {m : Nat} {n k q : Nat → Nat} (hn : ∀ i < m, 1 ≤ n i)
    (h : Greedy m n k) (hq : Plan m n q)
    (budget : total (fun i => (q i : Rat)) m ≤ total (fun i => (k i : Rat)) m) :
    ∃ hard, Truth m n hard ∧ ∀ pop, Truth m n pop → mse pop k m ≤ mse hard q m := by
  obtain ⟨_, t, e⟩ := worst_case hq
  refine ⟨_, t, fun pop ht => ?_⟩
  rw [e]
  exact Rat.le_trans ((worst_case (greedy_plan hn h)).1 pop ht) (greedy_optimal hn h hq budget)

/-- Synthetic control. Groups of 3 and 10 records with one check each: the next
check cuts the worst case by 3/2 in the small group and by 125/9 in the large one. -/
theorem small_control :
    worst 3 1 = 2 ∧ worst 10 1 = 25 ∧ gain 3 1 = 3 / 2 ∧ gain 10 1 = 125 / 9 ∧
      worst 10 10 = 0 := by decide +kernel

end FraudLib.ReviewPlanner
