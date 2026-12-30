import FraudLib.AuditPortfolio

/-!
# Checks that are worth nothing one at a time and everything together

`n` binary checks are run on one paper. Each result is a fair coin and all
`2 ^ n` result patterns are equally likely. What matters for the decision is
their parity: whether an odd number of them came back positive. For `n = 2`,
think of a sealed allocation key and the unlabelled group results. Either alone
is uninformative about which arm did better, and the two together settle it.

A plan may read checks one by one, in any order, choosing the next from the
answers so far, and stop at any time. For every action set and every payoff, the
gain over deciding at once is at most the gain from full information times the
share of patterns in which the plan reads all `n` checks. So with a price per
check the best plan reads everything or nothing. Any rule that prices checks one
at a time, or in groups of fewer than `n`, sees only zeros.

Ingredients: parity as a one-time pad is classical, the zero value of a small
amount of information is in the spirit of Radner and Stiglitz (1984), and
complementary signals are studied by Börgers, Hernando-Veciana and Krähmer (2013).
This is a limit on additive audit portfolios. It is not a claim that real checks
behave like parity bits.
-/

set_option autoImplicit false
namespace FraudLib.JointChecks

/-- An adaptive plan with `n` unread checks. After reading the check in
position `i`, the others keep their order. -/
inductive Plan (A : Type) : Nat → Type where
  | stop {n : Nat} (a : A) : Plan A n
  | read {n : Nat} (i : Fin (n + 1)) (next : Bool → Plan A n) : Plan A (n + 1)

/-- Sum over all `2 ^ n` result patterns. -/
def over : (n : Nat) → (List Bool → Int) → Int
  | 0, f => f []
  | n + 1, f => over n (fun x => f (false :: x)) + over n (fun x => f (true :: x))

/-- True when an odd number of checks is positive. -/
def parity : List Bool → Bool
  | [] => false
  | b :: x => b ^^ parity x

variable {A : Type}

/-- The final action when the results are `x`. -/
def act : {n : Nat} → Plan A n → List Bool → A
  | _, .stop a, _ => a
  | _, .read i next, x => act (next (x.getD i false)) (x.eraseIdx i)

/-- How many checks are read when the results are `x`. -/
def reads : {n : Nat} → Plan A n → List Bool → Int
  | _, .stop _, _ => 0
  | _, .read i next, x => 1 + reads (next (x.getD i false)) (x.eraseIdx i)

/-- One if every check is read when the results are `x`, and zero otherwise. -/
def full : {n : Nat} → Plan A n → List Bool → Int
  | 0, .stop _, _ => 1
  | _ + 1, .stop _, _ => 0
  | _, .read i next, x => full (next (x.getD i false)) (x.eraseIdx i)

theorem over_congr {n : Nat} {f g : List Bool → Int}
    (h : ∀ x, x.length = n → f x = g x) : over n f = over n g := by
  induction n generalizing f g with
  | zero => exact h [] rfl
  | succ n ih =>
    unfold over
    rw [ih fun x hx => h (false :: x) (by simp [hx]),
      ih fun x hx => h (true :: x) (by simp [hx])]

theorem over_add (n : Nat) (f g : List Bool → Int) :
    over n (fun x => f x + g x) = over n f + over n g := by
  induction n generalizing f g with
  | zero => rfl
  | succ n ih => simp only [over, ih]; omega

theorem over_const (n : Nat) (c : Int) : over n (fun _ => c) = 2 ^ n * c := by
  induction n with
  | zero => simp [over]
  | succ n ih => simp only [over, ih, Int.pow_succ]; grind

theorem over_mono (n : Nat) {f g : List Bool → Int} (h : ∀ x, f x ≤ g x) :
    over n f ≤ over n g := by
  induction n generalizing f g with
  | zero => exact h []
  | succ n ih => exact Int.add_le_add (ih fun x => h _) (ih fun x => h _)

/-- Any position can be summed first. -/
theorem over_insert (n i : Nat) (hi : i ≤ n) (f : List Bool → Int) :
    over (n + 1) f =
      over n (fun x => f (x.insertIdx i false)) +
      over n (fun x => f (x.insertIdx i true)) := by
  induction n generalizing i f with
  | zero =>
    have : i = 0 := by omega
    subst this; simp [over]
  | succ n ih =>
    cases i with
    | zero => simp [over]
    | succ i =>
      rw [over, ih i (by omega), ih i (by omega)]
      simp only [over, List.insertIdx_succ_cons]
      omega

theorem parity_insert (x : List Bool) (i : Nat) (hi : i ≤ x.length) (b : Bool) :
    parity (x.insertIdx i b) = (b ^^ parity x) := by
  induction x generalizing i with
  | nil =>
    have : i = 0 := by simpa using hi
    subst this; rfl
  | cons a x ih =>
    cases i with
    | zero => rfl
    | succ i =>
      rw [List.insertIdx_succ_cons, parity, ih i (by simpa using hi), parity]
      cases a <;> cases b <;> simp

theorem getD_insert (x : List Bool) (i : Nat) (hi : i ≤ x.length) (b : Bool) :
    (x.insertIdx i b).getD i false = b := by
  rw [List.getD_eq_getElem?_getD, List.getElem?_insertIdx_self]
  simp [hi]

/-- Reading position `i` splits the patterns in two halves. -/
theorem over_read {n : Nat} (i : Fin (n + 1)) (F : Bool → List Bool → Bool → Int) :
    over (n + 1) (fun x => F (x.getD i false) (x.eraseIdx i) (parity x)) =
      over n (fun x => F false x (parity x)) +
      over n (fun x => F true x (!parity x)) := by
  rw [over_insert n i (by omega)]
  congr 1 <;>
  · refine over_congr fun x hx => ?_
    rw [getD_insert x i (by omega), parity_insert x i (by omega),
      List.eraseIdx_insertIdx_self]
    simp

/-- An unread check leaves the two parities equally likely. -/
theorem balanced (n : Nat) (s : Bool) (g : Bool → Int) :
    over (n + 1) (fun x => g (s ^^ parity x)) = 2 ^ n * (g false + g true) := by
  induction n generalizing s with
  | zero => cases s <;> simp [over, parity] <;> omega
  | succ n ih =>
    rw [over]
    have e : ∀ b, over (n + 1) (fun x => g (s ^^ parity (b :: x))) =
        2 ^ n * (g false + g true) := by
      intro b
      rw [← ih (s ^^ b)]
      congr 1; funext x; simp [parity]
    rw [e, e, Int.pow_succ]; grind

theorem full_nonneg {n : Nat} (p : Plan A n) (x : List Bool) :
    0 ≤ full p x ∧ full p x ≤ 1 := by
  induction p generalizing x with
  | @stop n a => cases n <;> simp [full]
  | read i next ih => exact ih _ _

theorem reads_full {n : Nat} (p : Plan A n) (x : List Bool) :
    (n : Int) * full p x ≤ reads p x := by
  induction p generalizing x with
  | @stop n a => cases n <;> simp [full, reads]
  | @read n i next ih =>
    have h := ih (x.getD i false) (x.eraseIdx i)
    have f := (full_nonneg (next (x.getD i false)) (x.eraseIdx i)).2
    simp only [full, reads]
    push_cast
    grind

/-- **Completion bound.** `m₀` and `m₁` cap the payoff when the parity is even
or odd, and `b` caps the sum of the two for a single action. Summed over all
patterns, twice the payoff is at most `m₀ + m₁` for every pattern read to the
end and `b` for every other one. -/
theorem completion_bound (u : A → Bool → Int) (m₀ m₁ b : Int)
    (h₀ : ∀ a, u a false ≤ m₀) (h₁ : ∀ a, u a true ≤ m₁)
    (hb : ∀ a, u a false + u a true ≤ b) {n : Nat} (p : Plan A (n + 1)) (s : Bool) :
    2 * over (n + 1) (fun x => u (act p x) (s ^^ parity x)) ≤
      over (n + 1) (full p) * (m₀ + m₁) +
      (2 ^ (n + 1) - over (n + 1) (full p)) * b := by
  induction n generalizing s with
  | zero =>
    cases p with
    | stop a =>
      have := hb a
      cases s <;> simp [over, act, full, parity] <;> omega
    | read i next =>
      have hi : i = 0 := by omega
      subst hi
      generalize hf : next false = pf
      generalize ht : next true = pt
      cases pf with | stop af => cases pt with | stop at' =>
      have := h₀ af; have := h₁ af; have := h₀ at'; have := h₁ at'
      cases s <;> simp [over, act, full, parity, hf, ht] <;> omega
  | succ n ih =>
    cases p with
    | stop a =>
      have e := balanced (n + 1) s (u a)
      have z : over (n + 1 + 1) (full (Plan.stop (n := n + 1 + 1) a)) = 0 := by
        have := over_const (n + 1 + 1) 0
        simpa [full] using this
      have w : (0 : Int) ≤ 2 ^ (n + 1) := Int.le_of_lt (Int.pow_pos (by decide))
      have := Int.mul_le_mul_of_nonneg_left (hb a) w
      simp only [act, z, e]
      rw [Int.pow_succ 2 (n + 1)]
      grind
    | read i next =>
      have e1 := over_read i (fun c x q => u (act (next c) x) (s ^^ q))
      have e2 := over_read i (fun c x _ => full (next c) x)
      have a := ih (next false) s
      have c := ih (next true) (!s)
      have flip : (fun x => u (act (next true) x) (s ^^ !parity x)) =
          fun x => u (act (next true) x) (!s ^^ parity x) := by
        funext x; cases s <;> simp
      rw [flip] at e1
      have e2' : over (n + 1 + 1) (full (Plan.read i next)) =
          over (n + 1) (full (next false)) + over (n + 1) (full (next true)) := e2
      have e1' : over (n + 1 + 1)
            (fun x => u (act (Plan.read i next) x) (s ^^ parity x)) = _ := e1
      rw [e1', e2', Int.pow_succ 2 (n + 1)]
      grind

/-- Twice the payoff net of a price `κ` per check, summed over patterns. -/
def net {n : Nat} (u : A → Bool → Int) (κ : Int) (p : Plan A n) : Int :=
  over n (fun x => 2 * (u (act p x) (parity x) - κ * reads p x))

/-- Read every check in order, then use `best` for the parity found. -/
def readAll (best : Bool → A) : (n : Nat) → Bool → Plan A n
  | 0, s => .stop (best s)
  | n + 1, s => .read 0 (fun b => readAll best n (s ^^ b))

theorem over_mul (n : Nat) (c : Int) (f : List Bool → Int) :
    over n (fun x => c * f x) = c * over n f := by
  induction n generalizing f with
  | zero => rfl
  | succ n ih => simp only [over, ih, Int.mul_add]

theorem net_eq {n : Nat} (u : A → Bool → Int) (κ : Int) (p : Plan A n) :
    net u κ p = 2 * over n (fun x => u (act p x) (parity x)) -
      2 * κ * over n (reads p) := by
  unfold net
  rw [over_mul]
  have : (fun x => u (act p x) (parity x) - κ * reads p x) =
      fun x => u (act p x) (parity x) + (-κ) * reads p x := by funext x; grind
  rw [this, over_add, over_mul]; grind

theorem net_stop (u : A → Bool → Int) (κ : Int) (n : Nat) (a : A) :
    net u κ (.stop (n := n + 1) a) = 2 ^ (n + 1) * (u a false + u a true) := by
  have e := balanced n false (u a)
  have z : over (n + 1) (reads (Plan.stop (n := n + 1) a)) = 0 := by
    have := over_const (n + 1) 0
    simpa [reads] using this
  simp only [Bool.false_xor] at e
  rw [net_eq, z]
  simp only [act, e, Int.pow_succ]
  grind

theorem readAll_run (best : Bool → A) (n : Nat) (s : Bool) (x : List Bool)
    (hx : x.length = n) :
    act (readAll best n s) x = best (s ^^ parity x) ∧
      reads (readAll best n s) x = n := by
  induction n generalizing s x with
  | zero =>
    have : x = [] := List.length_eq_zero_iff.mp hx
    subst this; simp [readAll, act, reads, parity]
  | succ n ih =>
    cases x with
    | nil => simp at hx
    | cons b x =>
      have := ih (s ^^ b) x (by simpa using hx)
      simp [readAll, act, reads, parity, this]; omega

theorem net_readAll (u : A → Bool → Int) (κ : Int) (best : Bool → A) (n : Nat) :
    net u κ (readAll best (n + 1) false) =
      2 ^ (n + 1) * (u (best false) false + u (best true) true -
        2 * κ * (n + 1 : Nat)) := by
  have e := balanced n false (fun s => u (best s) s)
  simp only [Bool.false_xor] at e
  rw [net_eq, over_congr (g := fun x => u (best (parity x)) (parity x))
    (fun x hx => by rw [(readAll_run best _ false x hx).1, Bool.false_xor]), e,
    over_congr (g := fun _ => ((n + 1 : Nat) : Int))
    (fun x hx => (readAll_run best _ false x hx).2), over_const, Int.pow_succ]
  grind

/-- **All or nothing.** At any price per check, no adaptive plan beats the
better of reading all `n + 1` checks and reading none. -/
theorem all_or_nothing (u : A → Bool → Int) (κ : Int) (hκ : 0 ≤ κ)
    (best : Bool → A) (now : A) (hbest : ∀ a s, u a s ≤ u (best s) s)
    (hnow : ∀ a, u a false + u a true ≤ u now false + u now true)
    {n : Nat} (p : Plan A (n + 1)) :
    net u κ p ≤ max (net u κ (readAll best (n + 1) false))
      (net u κ (.stop (n := n + 1) now)) := by
  rw [net_readAll u κ best, net_stop, net_eq]
  have bound := completion_bound u _ _ _ (fun a => hbest a false)
    (fun a => hbest a true) hnow p false
  simp only [Bool.false_xor] at bound
  have cost : (n + 1 : Nat) * over (n + 1) (full p) ≤ over (n + 1) (reads p) := by
    rw [← over_mul]; exact over_mono _ fun x => reads_full p x
  have lo : 0 ≤ over (n + 1) (full p) := by
    have := over_mono (n + 1) (f := fun _ => 0) fun x => (full_nonneg p x).1
    rw [over_const] at this; simpa using this
  have hi : over (n + 1) (full p) ≤ 2 ^ (n + 1) := by
    have := over_mono (n + 1) (g := fun _ => 1) fun x => (full_nonneg p x).2
    rw [over_const] at this; simpa using this
  have paid := Int.mul_le_mul_of_nonneg_left cost (show 0 ≤ 2 * κ by omega)
  generalize over (n + 1) (full p) = c at *
  generalize over (n + 1) (reads p) = d at *
  generalize (2 : Int) ^ (n + 1) = w at *
  generalize u (best false) false + u (best true) true = m at *
  generalize u now false + u now true = b at *
  generalize ((n + 1 : Nat) : Int) = k at *
  generalize hv : m - 2 * κ * k = v
  have e1 : c * v ≤ c * max v b := Int.mul_le_mul_of_nonneg_left (by omega) lo
  have e2 : (w - c) * b ≤ (w - c) * max v b :=
    Int.mul_le_mul_of_nonneg_left (by omega) (by omega)
  have e3 : w * max v b = max (w * v) (w * b) := by
    have hw : 0 ≤ w := by omega
    have := Int.mul_le_mul_of_nonneg_left (Int.le_max_left v b) hw
    have := Int.mul_le_mul_of_nonneg_left (Int.le_max_right v b) hw
    rcases Int.le_total v b with q | q
    · rw [Int.max_eq_right q] at *; omega
    · rw [Int.max_eq_left q] at *; omega
  rw [← e3]
  subst hv
  grind

/-- **Unfinished checking is worth nothing.** A plan that never reads all the
checks pays no more than deciding at once, even when the checks are free. -/
theorem unfinished_worthless (u : A → Bool → Int) (now : A)
    (hnow : ∀ a, u a false + u a true ≤ u now false + u now true)
    (best : Bool → A) (hbest : ∀ a s, u a s ≤ u (best s) s)
    {n : Nat} (p : Plan A (n + 1)) (h : ∀ x, full p x = 0) :
    net u 0 p ≤ net u 0 (.stop (n := n + 1) now) := by
  have bound := completion_bound u _ _ _ (fun a => hbest a false)
    (fun a => hbest a true) hnow p false
  have z : over (n + 1) (full p) = 0 := by
    have := over_const (n + 1) 0
    rw [show full p = fun _ => 0 from funext h]; simpa using this
  rw [net_stop, net_eq]
  simp only [Bool.false_xor, z] at bound
  grind

/-- Act (`true`) gains 1 on an odd pattern and loses 1 on an even one.
Leaving it (`false`) pays zero. -/
def stake (a s : Bool) : Int := if a then (if s then 1 else -1) else 0

/-- **Counterexample to pricing checks one at a time.** For every number of
checks, plans that stop short earn nothing, and the full set earns half the
stake on average, which is what perfect knowledge of the parity earns. -/
theorem one_at_a_time_fails (n : Nat) :
    (∀ p : Plan Bool (n + 1), (∀ x, full p x = 0) → net stake 0 p ≤ 0) ∧
      net stake 0 (readAll id (n + 1) false) = 2 ^ (n + 1) := by
  have hb : ∀ a s, stake a s ≤ stake (id s) s := by decide
  have hn : ∀ a, stake a false + stake a true ≤ stake false false + stake false true := by
    decide
  refine ⟨fun p h => ?_, ?_⟩
  · have := unfinished_worthless stake false hn id hb p h
    rw [net_stop] at this
    simpa [stake] using this
  · rw [net_readAll]; simp [stake]

/-- The additive portfolio of `FraudLib.AuditPortfolio` meets this case. With two
checks, each one alone has the four masses 1, 1, 1, 1, so each benefit is zero and
the portfolio buys neither at any budget. Read together they are worth half the stake. -/
theorem portfolio_blind :
    AuditPortfolio.benefit ⟨1, 1, 1, 1, 1, 1⟩ = 0 := by decide

end FraudLib.JointChecks
