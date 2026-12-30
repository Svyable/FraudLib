import FraudLib.Simultaneous

/-!
# What credit rules do to who checks what

`k` reviewers each pick one of `n` cases. Case `j` has value `v j`, and one
completed check collects all of it, so extra reviewers on the same case add
nothing. A rule pays each reviewer. An assignment is *settled* when no reviewer
gains by moving alone to another case.

* Splitting the credit for a case equally among its reviewers can leave almost
  half the value unchecked. Every settled assignment keeps at least the share
  `k / (2k - 1)` of the best one, and for every `k` some settled assignment keeps
  exactly that share.
* Paying only the reviewer who comes first in a priority order fixed in advance
  makes every settled assignment as good as the best one.

The equal-split value is known. Vetta's utility games (2002) give the limit 1/2,
Kleinberg and Oren (2011) give the matching factor `2 - 1/k` for scientific credit,
and Marden and Wierman (2013) give `k / (2k - 1)` for distributed welfare games and
study ordered and marginal-contribution rules. Values are common knowledge here, checks never fail, effort is free and each
reviewer takes one case. A second independent check of a case has no value in
this model, so it should not be used to remove intended double reading.
-/

set_option autoImplicit false
namespace FraudLib.ReviewCredit
open FraudLib.Simultaneous (total total_mono)

/-- Reviewers among the first `k` who picked case `j`. -/
def load (k : Nat) (a : Nat → Nat) (j : Nat) : Nat :=
  total (fun i => if a i = j then 1 else 0) k

/-- Total value of the cases that at least one reviewer picked. -/
def covered (k n : Nat) (v a : Nat → Nat) : Nat :=
  total (fun j => if load k a j = 0 then 0 else v j) n

/-- Reviewer `i` moves to case `j`. -/
def move (a : Nat → Nat) (i j : Nat) : Nat → Nat :=
  fun i' => if i' = i then j else a i'

/-- Equal split: the value of the case over the number of its reviewers. -/
def split (k : Nat) (v a : Nat → Nat) (i : Nat) : Rat :=
  (v (a i) : Rat) / (load k a (a i) : Rat)

/-- Fixed priority: reviewer `i` is paid when nobody before `i` has the case.
Moving to another case does not change anyone's place in the order. -/
def first (v a : Nat → Nat) (i : Nat) : Rat :=
  if load i a (a i) = 0 then (v (a i) : Rat) else 0

/-- Everyone picks a real case. -/
def Picks (k n : Nat) (a : Nat → Nat) : Prop := ∀ i < k, a i < n

/-- No reviewer gains by moving alone. -/
def Settled (k n : Nat) (pay : (Nat → Nat) → Nat → Rat) (a : Nat → Nat) : Prop :=
  Picks k n a ∧ ∀ i < k, ∀ j < n, pay (move a i j) i ≤ pay a i

theorem load_succ (k : Nat) (a : Nat → Nat) (j : Nat) :
    load (k + 1) a j = load k a j + if a k = j then 1 else 0 := rfl

theorem load_pos {k : Nat} {a : Nat → Nat} {i : Nat} (hi : i < k) :
    0 < load k a (a i) := by
  induction k with
  | zero => omega
  | succ k ih =>
    rw [load_succ]
    by_cases h : i = k
    · subst h; simp
    · have := ih (by omega); omega

theorem load_exists {k : Nat} {a : Nat → Nat} {j : Nat} (h : load k a j ≠ 0) :
    ∃ i < k, a i = j := by
  induction k with
  | zero => exact absurd rfl h
  | succ k ih =>
    rw [load_succ] at h
    by_cases e : a k = j
    · exact ⟨k, by omega, e⟩
    · obtain ⟨i, hi, e⟩ := ih (by simpa [e] using h)
      exact ⟨i, by omega, e⟩

theorem total_congr {f g : Nat → Nat} {n : Nat} (h : ∀ i < n, f i = g i) :
    total f n = total g n := by
  induction n with
  | zero => rfl
  | succ n ih => rw [total, total, ih fun i hi => h i (by omega), h n (by omega)]

theorem total_le {f g : Nat → Nat} {n : Nat} (h : ∀ i < n, f i ≤ g i) :
    total f n ≤ total g n := by
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    rw [total, total]
    exact Nat.add_le_add (ih fun i hi => h i (by omega)) (h n (by omega))

theorem total_mul (c : Nat) (f : Nat → Nat) (n : Nat) :
    total (fun i => c * f i) n = c * total f n := by
  induction n with
  | zero => rfl
  | succ n ih => rw [total, total, ih, Nat.mul_add]

/-- The value at a single index. -/
theorem total_single (n j : Nat) (hj : j < n) (f : Nat → Nat) :
    total (fun i => if j = i then f i else 0) n = f j := by
  induction n with
  | zero => omega
  | succ n ih =>
    rw [total]
    by_cases h : j = n
    · subst h
      have : total (fun i => if j = i then f i else 0) j = 0 := by
        rw [total_congr (g := fun _ => 0) fun i hi => by simp; omega]
        exact FraudLib.Simultaneous.total_zero _
      simp [this]
    · rw [ih (by omega)]; simp [h]

/-- Count reviewers by case. -/
theorem by_case (k n : Nat) (a f : Nat → Nat) (h : Picks k n a) :
    total (fun j => load k a j * f j) n = total (fun i => f (a i)) k := by
  induction k with
  | zero =>
    rw [total_congr (g := fun _ => 0) fun i _ => by simp [load, total]]
    exact FraudLib.Simultaneous.total_zero _
  | succ k ih =>
    rw [total, ← ih fun i hi => h i (by omega), ← total_single n (a k) (h k (by omega)) f,
      ← FraudLib.Simultaneous.total_add]
    refine total_congr fun j _ => ?_
    rw [load_succ]; split <;> grind

theorem load_move_new {k i : Nat} (hi : i < k) (a : Nat → Nat) (j : Nat)
    (h : a i ≠ j) : load k (move a i j) j = load k a j + 1 := by
  induction k with
  | zero => omega
  | succ k ih =>
    rw [load_succ, load_succ]
    by_cases e : i = k
    · subst e
      have : load i (move a i j) j = load i a j :=
        total_congr fun i' hi' => by
          have : i' ≠ i := by omega
          simp [move, this]
      simp [this, move, h]
    · rw [ih (by omega)]
      have : k ≠ i := by omega
      simp [move, this]; omega

/-- Settled under equal split: an unpicked case is worth no more than anyone's pay. -/
theorem split_unpicked {k n : Nat} {v a : Nat → Nat} (s : Settled k n (split k v) a)
    {i j : Nat} (hi : i < k) (hj : j < n) (h : load k a j = 0) :
    v j * load k a (a i) ≤ v (a i) := by
  have ne : a i ≠ j := by
    intro e; have := load_pos (a := a) hi; rw [e] at this; omega
  have g := s.2 i hi j hj
  have p := load_pos (a := a) hi
  unfold split at g
  have m : move a i j i = j := by simp [move]
  rw [m, load_move_new hi a j ne, h] at g
  have p' : (0 : Rat) < (load k a (a i) : Rat) := by exact_mod_cast p
  have : (v j : Rat) * (load k a (a i) : Rat) ≤ (v (a i) : Rat) := by
    have := Rat.mul_le_mul_of_nonneg_right g (Rat.le_of_lt p')
    grind
  exact_mod_cast this

/-- Hence `k` times an unpicked value is at most everything collected. -/
theorem split_unpicked_total {k n : Nat} {v a : Nat → Nat}
    (s : Settled k n (split k v) a) {j : Nat} (hj : j < n) (h : load k a j = 0) :
    k * v j ≤ covered k n v a := by
  have e := by_case k n a (fun _ => v j) s.1
  have c : total (fun _ => v j) k = k * v j := by
    clear e s
    induction k with
    | zero => simp [total]
    | succ k ih =>
      have : load k a j = 0 := by rw [load_succ] at h; omega
      rw [total, ih this, Nat.succ_mul]
  rw [← c, ← e]
  refine total_le fun j' _ => ?_
  by_cases z : load k a j' = 0
  · simp [z]
  · obtain ⟨i, hi, rfl⟩ := load_exists z
    rw [ite_eq_right z]
    rw [Nat.mul_comm]; exact split_unpicked s hi hj h

theorem total_one (k : Nat) : total (fun _ => 1) k = k := by
  induction k with
  | zero => rfl
  | succ k ih => rw [total, ih]

/-- Number of distinct cases picked, at most one per reviewer. -/
theorem picked_le (k n : Nat) (a : Nat → Nat) (h : Picks k n a) :
    total (fun j => if load k a j = 0 then 0 else 1) n ≤ k := by
  have e := by_case k n a (fun _ => 1) h
  refine Nat.le_trans (total_le fun j _ => ?_) (Nat.le_of_eq (e.trans (total_one k)))
  split <;> omega

/-- **Equal split keeps at least `k / (2k - 1)` of the best coverage.** -/
theorem split_bound {k n : Nat} {v a b : Nat → Nat} (s : Settled k n (split k v) a)
    (hb : Picks k n b) :
    k * covered k n v b ≤ (2 * k - 1) * covered k n v a := by
  let both := fun j => if load k b j = 0 then 0 else if load k a j = 0 then 0 else 1
  let only := fun j => if load k b j = 0 then 0 else if load k a j = 0 then 1 else 0
  let shared := fun j => if load k b j = 0 then 0 else if load k a j = 0 then 0 else v j
  have count : total both n + total only n ≤ k := by
    rw [← FraudLib.Simultaneous.total_add]
    refine Nat.le_trans (total_le fun j _ => ?_) (picked_le k n b hb)
    simp only [both, only]; split <;> (try split) <;> omega
  have keep : total shared n ≤ covered k n v a :=
    total_le fun j _ => by simp only [shared]; split <;> split <;> omega
  have main : k * covered k n v b ≤
      k * total shared n + covered k n v a * total only n := by
    unfold covered
    rw [← total_mul, ← total_mul, ← total_mul, ← FraudLib.Simultaneous.total_add]
    refine total_le fun j hj => ?_
    simp only [shared, only]
    by_cases hb0 : load k b j = 0
    · simp [hb0]
    by_cases ha0 : load k a j = 0
    · have := split_unpicked_total s hj ha0
      unfold covered at this
      simpa [hb0, ha0] using this
    · simp [hb0, ha0]
  have none : total both n = 0 → total shared n = 0 := by
    intro z
    have zero : ∀ m, m ≤ n → total both m = 0 := fun m hm => by
      have := total_mono both hm; omega
    clear main keep count
    suffices ∀ m, m ≤ n → total shared m = 0 from this n (Nat.le_refl _)
    intro m
    induction m with
    | zero => intro _; rfl
    | succ m ih =>
      intro hm
      have h1 := zero (m + 1) hm
      rw [total] at h1 ⊢
      rw [ih (by omega)]
      have : both m = 0 := by omega
      simp only [both, shared] at this ⊢
      split at this <;> simp_all
  generalize covered k n v a = w at *
  generalize total shared n = q at *
  generalize total only n = o at *
  by_cases hk : k = 0
  · subst hk; simp
  obtain ⟨m, rfl⟩ : ∃ m, k = m + 1 := ⟨k - 1, by omega⟩
  have r : 2 * (m + 1) - 1 = (m + 1) + m := by omega
  rw [r, Nat.add_mul (m + 1) m]
  refine Nat.le_trans main ?_
  by_cases z : total both n = 0
  · rw [none z]
    have := Nat.mul_le_mul_left w (show o ≤ m + 1 by omega)
    rw [Nat.mul_comm w (m + 1)] at this
    omega
  · have h1 := Nat.mul_le_mul_left (m + 1) keep
    have h2 := Nat.mul_le_mul_left w (show o ≤ m by omega)
    rw [Nat.mul_comm w m] at h2
    omega

theorem load_const (k j : Nat) : load k (fun _ => 0) j = if j = 0 then k else 0 := by
  induction k with
  | zero => simp [load, total]
  | succ k ih => rw [load_succ, ih]; split <;> split <;> omega

theorem load_id (k j : Nat) : load k (fun i => i) j = if j < k then 1 else 0 := by
  induction k with
  | zero => simp [load, total]
  | succ k ih => rw [load_succ, ih]; split <;> split <;> split <;> omega

/-- One case worth `k`, all others worth 1. -/
def crowd (k j : Nat) : Nat := if j = 0 then k else 1

theorem total_crowd (k n : Nat) : total (crowd k) (n + 1) = k + n := by
  induction n with
  | zero => simp [total, crowd]
  | succ n ih => rw [total, ih]; simp [crowd]; omega

/-- **The equal-split share is exact.** For every number of reviewers `m + 1`,
all of them on the one large case is settled, and it collects `m + 1` where the
best assignment collects `2m + 1`. -/
theorem split_tight (m : Nat) :
    Settled (m + 1) (m + 1) (split (m + 1) (crowd (m + 1))) (fun _ => 0) ∧
      Picks (m + 1) (m + 1) (fun i => i) ∧
      covered (m + 1) (m + 1) (crowd (m + 1)) (fun _ => 0) = m + 1 ∧
      covered (m + 1) (m + 1) (crowd (m + 1)) (fun i => i) = 2 * m + 1 := by
  refine ⟨⟨fun i _ => Nat.succ_pos m, fun i hi j hj => ?_⟩, fun i hi => hi, ?_, ?_⟩
  · have base : split (m + 1) (crowd (m + 1)) (fun _ => 0) i = 1 := by
      unfold split
      rw [load_const]; simp only [crowd, ite_true]
      have : ((m + 1 : Nat) : Rat) ≠ 0 := by
        intro h; have : m + 1 = 0 := by exact_mod_cast h
        omega
      grind
    rw [base]
    by_cases z : j = 0
    · subst z
      have : move (fun _ => 0) i 0 = fun _ => 0 := by funext i'; simp [move]
      rw [this, base]; exact Rat.le_refl
    · unfold split
      have e : move (fun _ => 0) i j i = j := by simp [move]
      rw [e, load_move_new hi _ j (by simpa using Ne.symm z), load_const]
      simp only [crowd, z, ite_false]
      decide +kernel
  · unfold covered
    have : (fun j => if load (m + 1) (fun _ => 0) j = 0 then 0 else crowd (m + 1) j) =
        fun j => if 0 = j then crowd (m + 1) j else 0 := by
      funext j; rw [load_const]; grind
    rw [this, total_single (m + 1) 0 (by omega)]; rfl
  · unfold covered
    rw [total_congr (g := crowd (m + 1)) fun j hj => by rw [load_id]; simp [hj],
      total_crowd]
    omega

/-- Under fixed priority, an unpicked case of positive value means that every
reviewer is the only one on a case worth at least as much. -/
theorem first_unpicked {k n : Nat} {v a : Nat → Nat} (s : Settled k n (first v) a)
    {i j : Nat} (hi : i < k) (hj : j < n) (h : load k a j = 0) (hv : 0 < v j) :
    load i a (a i) = 0 ∧ v j ≤ v (a i) := by
  have g := s.2 i hi j hj
  have before : load i (move a i j) j = 0 := by
    have : load i (move a i j) j = load i a j := total_congr fun i' hi' => by
      have : i' ≠ i := by omega
      simp [move, this]
    have mono : load i a j ≤ load k a j := total_mono _ (by omega)
    omega
  have m : move a i j i = j := by simp [move]
  unfold first at g
  rw [m, before] at g
  simp only [ite_true] at g
  split at g
  · next z => exact ⟨z, by exact_mod_cast g⟩
  · have : v j ≤ 0 := by exact_mod_cast g
    omega

theorem load_one {k : Nat} {a : Nat → Nat} (h : ∀ i < k, load i a (a i) = 0) (j : Nat) :
    load k a j ≤ 1 := by
  induction k with
  | zero => simp [load, total]
  | succ k ih =>
    rw [load_succ]
    have := ih fun i hi => h i (by omega)
    split
    · next e => have := h k (by omega); rw [e] at this; omega
    · omega

theorem smallest (f : Nat → Nat) (k : Nat) (hk : 0 < k) :
    ∃ i < k, ∀ i' < k, f i ≤ f i' := by
  induction k with
  | zero => omega
  | succ k ih =>
    by_cases z : k = 0
    · subst z
      refine ⟨0, by omega, fun i' h => ?_⟩
      have : i' = 0 := by omega
      subst this; exact Nat.le_refl _
    obtain ⟨i, hi, h⟩ := ih (by omega)
    by_cases c : f i ≤ f k
    · refine ⟨i, by omega, fun i' h' => ?_⟩
      by_cases e : i' = k
      · subst e; exact c
      · exact h i' (by omega)
    · refine ⟨k, by omega, fun i' h' => ?_⟩
      by_cases e : i' = k
      · subst e; exact Nat.le_refl _
      · have := h i' (by omega); omega

/-- **Fixed priority loses nothing.** Every settled assignment collects as much
as any assignment can. -/
theorem first_optimal {k n : Nat} {v a b : Nat → Nat} (s : Settled k n (first v) a)
    (hb : Picks k n b) : covered k n v b ≤ covered k n v a := by
  by_cases open' : ∃ j < n, load k a j = 0 ∧ 0 < v j
  · obtain ⟨j₀, hj₀, z₀, pos⟩ := open'
    by_cases hk : k = 0
    · subst hk
      have : covered 0 n v b = 0 := by
        unfold covered
        rw [total_congr (g := fun _ => 0) fun _ _ => by simp [load, total]]
        exact FraudLib.Simultaneous.total_zero _
      omega
    have alone : ∀ i < k, load i a (a i) = 0 := fun i hi =>
      (first_unpicked s hi hj₀ z₀ pos).1
    obtain ⟨i₀, hi₀, low⟩ := smallest (fun i => v (a i)) k (by omega)
    have na : total (fun j => if load k a j = 0 then 0 else 1) n = k := by
      have e := by_case k n a (fun _ => 1) s.1
      refine Eq.trans (total_congr fun j _ => ?_) (e.trans (total_one k))
      have := load_one alone j
      split <;> omega
    have nb := picked_le k n b hb
    have point : covered k n v b +
        v (a i₀) * total (fun j => if load k a j = 0 then 0 else 1) n ≤
        covered k n v a +
        v (a i₀) * total (fun j => if load k b j = 0 then 0 else 1) n := by
      unfold covered
      rw [← total_mul, ← total_mul, ← FraudLib.Simultaneous.total_add,
        ← FraudLib.Simultaneous.total_add]
      refine total_le fun j hj => ?_
      by_cases ha0 : load k a j = 0
      · by_cases hv : v j = 0
        · simp [ha0, hv]
        · have := (first_unpicked s hi₀ hj ha0 (by omega)).2
          by_cases hb0 : load k b j = 0 <;> simp [ha0, hb0, this]
      · obtain ⟨i, hi, e⟩ := load_exists ha0
        have l := low i hi
        rw [e] at l
        by_cases hb0 : load k b j = 0 <;> simp [ha0, hb0]
        exact l
    rw [na] at point
    have := Nat.mul_le_mul_left (v (a i₀)) nb
    omega
  · refine total_le fun j hj => ?_
    by_cases ha0 : load k a j = 0
    · have : v j = 0 := by
        apply Decidable.byContradiction
        intro h; exact open' ⟨j, hj, ha0, by omega⟩
      simp [this]
    · simp [ha0]; split <;> omega

/-- Such an assignment exists: with cases listed from most to least valuable,
reviewer `i` on case `i` is settled under fixed priority. -/
theorem first_exists {k n : Nat} {v : Nat → Nat} (hk : k ≤ n)
    (sorted : ∀ i j, i ≤ j → v j ≤ v i) : Settled k n (first v) (fun i => i) := by
  refine ⟨fun i hi => Nat.lt_of_lt_of_le hi hk, fun i hi j hj => ?_⟩
  have m : move (fun i => i) i j i = j := by simp [move]
  have l : load i (move (fun i => i) i j) j = load i (fun i => i) j :=
    total_congr fun i' hi' => by
      have : i' ≠ i := by omega
      simp [move, this]
  have now : first v (fun i => i) i = (v i : Rat) := by
    unfold first; rw [load_id]; simp
  rw [now]
  unfold first
  rw [m, l, load_id]
  by_cases c : j < i
  · simp only [c, ite_true, Nat.one_ne_zero, ite_false]
    exact_mod_cast Nat.zero_le _
  · simp only [c, ite_false, ite_true]
    exact_mod_cast sorted i j (by omega)

end FraudLib.ReviewCredit
