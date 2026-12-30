import Std

/-!
# When to post an interim notice while an investigation is open

An open question about a paper does harm at rate `h` per unit of time while
readers see no notice, and at a lower rate `r` once an interim notice (such as
an expression of concern) is up. Posting it costs `c` once, in the same harm
units. Nobody knows when the investigation will end.

Posting when the harm the notice would have avoided equals its cost limits the
loss to `2 - r/h` times the hindsight optimum. No fixed waiting time does better,
and every other one, including never posting, does strictly worse.

This is two-option ski rental. The factor 2 is due to Karlin, Manasse, Rudolph
and Sleator (1988). The two-option version with a residual rate is due to Lotker,
Patt-Shamir and Rawitz (2008), and Cui and Dinitz (2025) state the deterministic
ratio `2 - a` for residual rate `a`. The application and the uniqueness statement are spelled out
here. Rates and cost are inputs. The theorem says nothing about guilt, and it
does not cover randomized rules or evidence that arrives during the wait.
-/

set_option autoImplicit false
namespace FraudLib.NoticeTiming

/-- Harm if the investigation closes at time `T`. `some t` posts a notice when
the case is still open at `t`; `none` never posts one. -/
def harm (h r c : Rat) : Option Rat → Rat → Rat
  | none, T => h * T
  | some t, T => if T < t then h * T else h * t + c + r * (T - t)

/-- With hindsight: never post, or post at once. -/
def hindsight (h r c T : Rat) : Rat := min (h * T) (c + r * T)

/-- The policy never does worse than `ρ` times the hindsight harm. -/
def Guarantee (h r c : Rat) (p : Option Rat) (ρ : Rat) : Prop :=
  ∀ T, 0 ≤ T → harm h r c p T ≤ ρ * hindsight h r c T

/-- Break-even waiting time. -/
def breakEven (h r c : Rat) : Rat := c / (h - r)

/-- Hindsight is the cheapest of all the waiting policies. -/
theorem hindsight_le (h r c T : Rat) (hr : r ≤ h) (hT : 0 ≤ T)
    (p : Option Rat) (hp : ∀ t, p = some t → 0 ≤ t) :
    hindsight h r c T ≤ harm h r c p T := by
  cases p with
  | none => unfold hindsight harm; grind
  | some t =>
    have ht := hp t rfl
    have k : 0 ≤ (h - r) * t := Rat.mul_nonneg (by grind) ht
    unfold hindsight harm
    split <;> grind

/-- Both ends of hindsight are attained by a policy: never, or at once. -/
theorem hindsight_attained (h r c T : Rat) (hT : 0 ≤ T) :
    harm h r c none T = hindsight h r c T ∨
      harm h r c (some 0) T = hindsight h r c T := by
  unfold hindsight harm
  have : ¬ T < 0 := by grind
  simp only [this, ite_false]
  grind

theorem share (h r : Rat) (hh : 0 < h) : ∃ a, r / h = a ∧ r = h * a :=
  ⟨r / h, rfl, by grind⟩

/-- **Upper bound.** Waiting until break-even costs at most `2 - r/h` times
the hindsight harm, whatever the closing date. -/
theorem breakEven_guarantee (h r c : Rat) (hr0 : 0 ≤ r) (hr : r < h) :
    Guarantee h r c (some (breakEven h r c)) (2 - r / h) := by
  have hh : 0 < h := by grind
  obtain ⟨a, ha, ra⟩ := share h r hh
  have a1 : a < 1 := by
    rw [← ha]; exact (Rat.div_lt_iff hh).mpr (by grind)
  have hd : 0 < h - r := by grind
  have ht : breakEven h r c * (h - r) = c := by unfold breakEven; grind
  generalize breakEven h r c = t at ht ⊢
  intro T hT
  rw [ha]
  simp only [harm, hindsight]
  split
  · next lt =>
    have k : 0 ≤ (h - r) * (t - T) := Rat.mul_nonneg (by grind) (by grind)
    have m : min (h * T) (c + r * T) = h * T := by grind
    have k2 : 0 ≤ (1 - a) * (h * T) :=
      Rat.mul_nonneg (by grind) (Rat.mul_nonneg (by grind) hT)
    rw [m]; grind
  · next ge =>
    have k : 0 ≤ (h - r) * (T - t) := Rat.mul_nonneg (by grind) (by grind)
    have m : min (h * T) (c + r * T) = c + r * T := by grind
    have k2 : 0 ≤ (1 - a) * (r * (T - t)) :=
      Rat.mul_nonneg (by grind) (Rat.mul_nonneg hr0 (by grind))
    have e : (2 - a) * (c + r * T) - (h * t + c + r * (T - t)) =
        (1 - a) * (r * (T - t)) := by
      rw [← ht, ra]; grind
    rw [m]; clear ra ht; grind

/-- **Sharpness and uniqueness.** Every other waiting time, and never posting,
has a strictly worse guarantee. The closing date that shows it for a waiting
time `t` is `t` itself: the case closes just after the notice goes up. -/
theorem breakEven_unique (h r c : Rat) (hr0 : 0 ≤ r) (hr : r < h) (hc : 0 < c)
    (p : Option Rat) (hp : ∀ t, p = some t → 0 ≤ t) (ρ : Rat)
    (g : Guarantee h r c p ρ) :
    2 - r / h ≤ ρ ∧ (ρ = 2 - r / h → p = some (breakEven h r c)) := by
  have hh : 0 < h := by grind
  obtain ⟨a, ha, ra⟩ := share h r hh
  have a1 : a < 1 := by
    rw [← ha]; exact (Rat.div_lt_iff hh).mpr (by grind)
  have a0 : 0 ≤ a := by
    apply Decidable.byContradiction
    intro no
    have := Rat.mul_pos hh (show 0 < -a by grind)
    grind
  rw [ha]
  cases p with
  | none =>
    suffices 2 - a < ρ by grind
    apply Decidable.byContradiction
    intro no
    have hρ : ρ ≤ 2 - a := by grind
    have pos : 0 < h * ((1 - a) * (1 - a)) :=
      Rat.mul_pos hh (Rat.mul_pos (by grind) (by grind))
    obtain ⟨T, eT⟩ : ∃ T, T * (h * ((1 - a) * (1 - a))) = (2 - a) * c + 1 :=
      ⟨((2 - a) * c + 1) / (h * ((1 - a) * (1 - a))), by grind⟩
    have q : 0 < (2 - a) * c := Rat.mul_pos (by grind) hc
    have hT : 0 ≤ T := by
      apply Decidable.byContradiction
      intro neg
      have := Rat.mul_pos (show 0 < -T by grind) pos
      grind
    have b := g T hT
    simp only [harm, hindsight] at b
    have n : 0 ≤ min (h * T) (c + r * T) := by
      have := Rat.mul_nonneg (Rat.le_of_lt hh) hT
      have := Rat.mul_nonneg hr0 hT
      grind
    have b1 : ρ * min (h * T) (c + r * T) ≤ (2 - a) * min (h * T) (c + r * T) :=
      Rat.mul_le_mul_of_nonneg_right hρ n
    have b2 : (2 - a) * min (h * T) (c + r * T) ≤ (2 - a) * (c + r * T) :=
      Rat.mul_le_mul_of_nonneg_left (by grind) (by grind)
    have : h * T ≤ (2 - a) * (c + r * T) := by grind
    have e : h * T - (2 - a) * (r * T) = T * (h * ((1 - a) * (1 - a))) := by
      rw [ra]; grind
    clear ra b n b1 b2 pos hT
    grind
  | some t =>
    have ht := hp t rfl
    have b := g t ht
    unfold harm hindsight at b
    have : ¬ t < t := by grind
    simp only [this, ite_false] at b
    have b : h * t + c ≤ ρ * min (h * t) (c + r * t) := by grind
    have rt := Rat.mul_nonneg hr0 ht
    have t0 : 0 < t := by
      apply Decidable.byContradiction
      intro no
      have : t = 0 := by grind
      subst this
      have : min (h * 0) (c + r * 0) = 0 := by grind
      rw [this] at b
      grind
    have h1 := Rat.mul_pos hh t0
    generalize hm : min (h * t) (c + r * t) = m at b
    have m0 : 0 < m := by grind
    have m1 : m ≤ h * t := by grind
    have m2 : m ≤ c + r * t := by grind
    -- weights `1 - a` and `1` on the two hindsight options
    have w : 0 ≤ (1 - a) * (h * t - m) := Rat.mul_nonneg (by grind) (by grind)
    have key : (2 - a) * m ≤ ρ * m := by grind
    refine ⟨Rat.le_of_mul_le_mul_right key m0, fun e => ?_⟩
    subst e
    have z : (1 - a) * (h * t - m) = 0 := by grind
    have e1 : h * t = m := by
      rcases Rat.mul_eq_zero.mp z with z | z <;> grind
    have e2 : c + r * t = m := by grind
    have : t = breakEven h r c := by unfold breakEven; grind
    rw [this]

/-- Synthetic control. Harm 10 a month without a notice, 2 with one, and a
notice that costs 24: post after 3 months and never lose more than 9/5. -/
theorem three_months :
    breakEven 10 2 24 = 3 ∧ (2 - 2 / 10 : Rat) = 9 / 5 ∧
      harm 10 2 24 (some 3) 3 = 54 ∧ hindsight 10 2 24 3 = 30 := by
  decide +kernel

end FraudLib.NoticeTiming
