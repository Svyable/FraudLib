import Std

/-!
# F007 · Sharp simultaneous false alarms with unrestricted dependence

A finite null experiment has N equally weighted outcomes. Each column is a
binary check with a cap on its number of positives. Rows can be ordered with
any proposed set of r simultaneous alarms first. There is no independence
assumption. In particular, two copies of a check need not add information.

For at least k positives on each of the first r rows, column j can supply
at most min(r, cap j) units. This necessary count is sufficient on the same
integer grid. Fill cyclically, processing columns from the end of the list.
The proof constructs the columns and does not relax integrality.
-/

set_option autoImplicit false
namespace FraudLib.Simultaneous

/-- Sum the first n entries of a row-indexed quantity. -/
def total (f : Nat → Nat) : Nat → Nat
  | 0 => 0
  | n + 1 => total f n + f n

theorem total_add (f g : Nat → Nat) (n : Nat) :
    total (fun i => f i + g i) n = total f n + total g n := by
  induction n with
  | zero => rfl
  | succ n ih => simp only [total, ih]; omega

theorem total_mono (f : Nat → Nat) {r n : Nat} (h : r ≤ n) :
    total f r ≤ total f n := by
  induction n with
  | zero =>
    have : r = 0 := by omega
    subst r
    exact Nat.le_refl _
  | succ n ih =>
    by_cases he : r = n + 1
    · subst r; exact Nat.le_refl _
    · have := ih (by omega)
      rw [total]
      omega

theorem total_bound (f : Nat → Nat) (r k : Nat) (h : ∀ i < r, k ≤ f i) :
    r * k ≤ total f r := by
  induction r with
  | zero => simp [total]
  | succ r ih =>
    rw [total, Nat.succ_mul]
    exact Nat.add_le_add (ih (fun i hi => h i (by omega))) (h r (by omega))

theorem total_binary (f : Nat → Nat) (r : Nat) (h : ∀ i < r, f i ≤ 1) :
    total f r ≤ r := by
  induction r with
  | zero => exact Nat.le_refl _
  | succ r ih =>
    rw [total]
    exact Nat.add_le_add (ih (fun i hi => h i (by omega))) (h r (by omega))

/-- Each constructor adds a binary column within its marginal cap.
Only indices below N are outcomes. The final index is the row load. -/
inductive Panel (N : Nat) : List Nat → (Nat → Nat) → Prop where
  | empty : Panel N [] (fun _ => 0)
  | add {b : Nat} {bs : List Nat} {f : Nat → Nat}
      (g : Nat → Nat) (binary : ∀ i < N, g i ≤ 1) (budget : total g N ≤ b)
      (tail : Panel N bs f) : Panel N (b :: bs) (fun i => f i + g i)

def capacity (r : Nat) : List Nat → Nat
  | [] => 0
  | b :: bs => capacity r bs + min b r

def Possible (N k r : Nat) (bs : List Nat) : Prop :=
  r ≤ N ∧ ∃ f, Panel N bs f ∧ ∀ i < r, k ≤ f i

theorem total_zero (r : Nat) : total (fun _ => 0) r = 0 := by
  induction r <;> simp_all [total]

theorem capacity_bound {N r : Nat} {bs : List Nat} {f : Nat → Nat}
    (p : Panel N bs f) (hr : r ≤ N) : total f r ≤ capacity r bs := by
  induction p with
  | empty => simp [total_zero, capacity]
  | @add b bs f g binary budget _ ih =>
    rw [total_add, capacity]
    apply Nat.add_le_add ih
    exact Nat.le_min.mpr ⟨Nat.le_trans (total_mono g hr) budget,
      total_binary g r fun i hi => binary i (by omega)⟩

/-- Row i after t consecutive placements round-robin over the first r rows. -/
def level (r t i : Nat) : Nat :=
  if i < r then t / r + (if i < t % r then 1 else 0) else 0

theorem level_mono {a b : Nat} (h : a ≤ b) (r i : Nat) :
    level r a i ≤ level r b i := by
  have hd : a / r ≤ b / r := Nat.div_le_div_right h
  have hm : a / r = b / r → a % r ≤ b % r := by
    intro e
    have ha := Nat.mod_add_div a r
    rw [e] at ha
    have hb := Nat.mod_add_div b r
    omega
  unfold level
  split
  · split <;> split <;> omega
  · exact Nat.le_refl _

theorem level_step (r t d i : Nat) (hr : 0 < r) (hd : d ≤ r) :
    level r (t + d) i ≤ level r t i + 1 := by
  apply Nat.le_trans (level_mono (show t + d ≤ t + r by omega) r i)
  unfold level
  rw [Nat.add_div_right _ hr, Nat.add_mod_right]
  split <;> omega

theorem placed_prefix (r t m : Nat) (hm : m ≤ r) :
    total (level r t) m = m * (t / r) + min m (t % r) := by
  induction m with
  | zero => simp [total]
  | succ m ih =>
    rw [total, ih (by omega), Nat.succ_mul, level, ite_eq_left (by omega)]
    split <;> omega

theorem placed (r t N : Nat) (hr : 0 < r) (hn : r ≤ N) :
    total (level r t) N = t := by
  induction N with
  | zero => omega
  | succ n ih =>
    by_cases e : r = n + 1
    · subst r
      rw [placed_prefix _ _ _ (Nat.le_refl _), Nat.min_eq_right
        (Nat.le_of_lt (Nat.mod_lt _ hr)), Nat.add_comm, Nat.mod_add_div]
    · have h : r ≤ n := by omega
      rw [total, ih h, level, ite_eq_right (by omega), Nat.add_zero]

/-- Column difference of two consecutive placements. -/
def column (r t d i : Nat) := level r (t + d) i - level r t i

theorem step_eq (r t d : Nat) :
    (fun i => level r t i + column r t d i) = level r (t + d) := by
  funext i
  exact Nat.add_sub_of_le (level_mono (Nat.le_add_right t d) r i)

theorem column_total (r t d N : Nat) (hr : 0 < r) (hn : r ≤ N) :
    total (column r t d) N = d := by
  have h := total_add (level r t) (column r t d) N
  rw [step_eq, placed r _ N hr hn, placed r _ N hr hn] at h
  omega

theorem construct (N r : Nat) (bs : List Nat) (hr : 0 < r) (hn : r ≤ N) :
    Panel N bs (level r (capacity r bs)) := by
  induction bs with
  | nil =>
    have z : level r (capacity r []) = fun _ => 0 := by
      funext i
      simp [capacity, level]
    rw [z]
    exact Panel.empty
  | cons b bs ih =>
    rw [capacity, ← step_eq]
    refine Panel.add _ ?_ ?_ ih
    · intro i _
      unfold column
      have := level_step r (capacity r bs) (min b r) i hr (Nat.min_le_right _ _)
      omega
    · rw [column_total _ _ _ _ hr hn]
      exact Nat.min_le_left _ _

theorem zero_possible (N k : Nat) (bs : List Nat) : Possible N k 0 bs := by
  refine ⟨Nat.zero_le _, fun _ => 0, ?_, fun i hi => by omega⟩
  induction bs with
  | nil => exact Panel.empty
  | cons b bs ih =>
    exact Panel.add (fun _ => 0) (by intros; decide)
      (by rw [total_zero]; exact Nat.zero_le _) ih

/-- Sharp finite-grid k-of-m tail criterion, including empty populations. -/
theorem possible_iff (N k r : Nat) (bs : List Nat) :
    Possible N k r bs ↔ r ≤ N ∧ r * k ≤ capacity r bs := by
  constructor
  · rintro ⟨hn, f, p, h⟩
    exact ⟨hn, Nat.le_trans (total_bound f r k h) (capacity_bound p hn)⟩
  · rintro ⟨hn, h⟩
    by_cases hz : r = 0
    · subst r; exact zero_possible N k bs
    have hr : 0 < r := by omega
    refine ⟨hn, _, construct N r bs hr hn, ?_⟩
    intro i hi
    rw [level, ite_eq_left hi]
    have hd : k ≤ capacity r bs / r := (Nat.le_div_iff_mul_le hr).mpr
      (by rw [Nat.mul_comm]; exact h)
    omega

theorem downward {N k r s : Nat} {bs : List Nat} (h : Possible N k r bs)
    (hs : s ≤ r) : Possible N k s bs := by
  obtain ⟨hn, f, p, hc⟩ := h
  exact ⟨by omega, f, p, fun i hi => hc i (by omega)⟩

/-- Two capacity evaluations certify the global maximum. -/
theorem maximum_iff (N k r : Nat) (bs : List Nat) :
    (Possible N k r bs ∧ ∀ s, Possible N k s bs → s ≤ r) ↔
      (r ≤ N ∧ r * k ≤ capacity r bs) ∧
        (r = N ∨ capacity (r+1) bs < (r+1) * k) := by
  constructor
  · rintro ⟨h, hu⟩
    have ok := (possible_iff N k r bs).mp h
    refine ⟨ok, ?_⟩
    have hn : ¬ Possible N k (r+1) bs := fun hs => by have := hu _ hs; omega
    rw [possible_iff] at hn
    omega
  · rintro ⟨h, hu⟩
    refine ⟨(possible_iff N k r bs).mpr h, ?_⟩
    intro s hs
    by_cases he : s ≤ r
    · exact he
    have := (possible_iff N k (r+1) bs).mp (downward hs (by omega))
    omega

theorem clipped_sum (r : Nat) (bs : List Nat) :
    min r (capacity r bs) = min r bs.sum := by
  induction bs with
  | nil => rfl
  | cons b bs ih =>
    rw [capacity, List.sum_cons]
    omega

/-- Sharp union bound under arbitrary dependence. -/
theorem union_iff (N r : Nat) (bs : List Nat) :
    Possible N 1 r bs ↔ r ≤ min N bs.sum := by
  rw [possible_iff, Nat.mul_one]
  have := clipped_sum r bs
  omega

theorem two_of_three :
    Possible 1000 2 5 [100, 3, 2] ∧ ∀ s, Possible 1000 2 s [100, 3, 2] → s ≤ 5 :=
  (maximum_iff _ _ _ _).mpr (by decide)

theorem duplicate_alarm :
    Possible 100 2 5 [5, 5] ∧ ∀ s, Possible 100 2 s [5, 5] → s ≤ 5 :=
  (maximum_iff _ _ _ _).mpr (by decide)

end FraudLib.Simultaneous
