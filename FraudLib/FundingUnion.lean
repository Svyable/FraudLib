import FraudLib.Simultaneous

/-!
# Exact range of deduplicated funding across several award lists

Several lists report totals `bs` in whole currency units. The same unit can
appear on more than one list, but on at most `r` of them. Which units repeat
is unknown. The theorem gives every deduplicated total that agrees with those
facts, for any number of lists.

The lower end is McNaughton's wrap-around argument for preemptive scheduling
(1959), read with lists as jobs and funding units as time slots. Its cyclic
placement is reused from `FraudLib.Simultaneous`. Units may be split between
lists here. If whole awards cannot be split, both ends stay valid bounds but
an interior total need not be attainable.
-/

set_option autoImplicit false
namespace FraudLib.FundingUnion
open FraudLib.Simultaneous

/-- `Lists U bs f`: over `U` distinct funding units, one list for each entry of
`bs`, holding exactly that many units. `f i` counts the lists with unit `i`. -/
inductive Lists (U : Nat) : List Nat → (Nat → Nat) → Prop where
  | empty : Lists U [] (fun _ => 0)
  | add {b : Nat} {bs : List Nat} {f : Nat → Nat}
      (g : Nat → Nat) (binary : ∀ i < U, g i ≤ 1) (size : total g U = b)
      (tail : Lists U bs f) : Lists U (b :: bs) (fun i => f i + g i)

/-- `U` distinct units explain the list totals: every unit is on some list and
no unit is on more than `r` lists. -/
def Explains (r : Nat) (bs : List Nat) (U : Nat) : Prop :=
  ∃ f, Lists U bs f ∧ ∀ i < U, 1 ≤ f i ∧ f i ≤ r

theorem lists_total {U : Nat} {bs : List Nat} {f : Nat → Nat}
    (p : Lists U bs f) : total f U = bs.sum := by
  induction p with
  | empty => simp [total_zero]
  | add g _ size _ ih => rw [total_add, ih, size, List.sum_cons, Nat.add_comm]

theorem lists_size {U : Nat} {bs : List Nat} {f : Nat → Nat}
    (p : Lists U bs f) : ∀ b ∈ bs, b ≤ U := by
  induction p with
  | empty => simp
  | add g binary size _ ih =>
    intro b hb
    rcases List.mem_cons.mp hb with rfl | hb
    · rw [← size]; exact total_binary g U binary
    · exact ih b hb

theorem total_le (f : Nat → Nat) (U r : Nat) (h : ∀ i < U, f i ≤ r) :
    total f U ≤ r * U := by
  induction U with
  | zero => simp [total]
  | succ U ih =>
    rw [total, Nat.mul_succ]
    exact Nat.add_le_add (ih fun i hi => h i (by omega)) (h U (by omega))

theorem wrap (U : Nat) (hU : 0 < U) (bs : List Nat) (h : ∀ b ∈ bs, b ≤ U) :
    Lists U bs (level U bs.sum) := by
  induction bs with
  | nil =>
    have z : level U ([] : List Nat).sum = fun _ => 0 := by
      funext i; simp [level]
    rw [z]; exact Lists.empty
  | cons b bs ih =>
    rw [List.sum_cons, Nat.add_comm, ← step_eq]
    refine Lists.add _ ?_ ?_ (ih fun c hc => h c (List.mem_cons_of_mem _ hc))
    · intro i _
      have := level_step U bs.sum b i hU (h b List.mem_cons_self)
      unfold column; omega
    · exact column_total _ _ _ _ hU (Nat.le_refl _)

/-- **Deduplicated funding range.** The feasible distinct totals are exactly
those no smaller than the largest list, no smaller than the raw sum divided by
the largest possible repetition, and no larger than the raw sum. -/
theorem explains_iff (r : Nat) (bs : List Nat) (U : Nat) :
    Explains r bs U ↔ (∀ b ∈ bs, b ≤ U) ∧ bs.sum ≤ r * U ∧ U ≤ bs.sum := by
  constructor
  · rintro ⟨f, p, h⟩
    refine ⟨lists_size p, ?_, ?_⟩
    · rw [← lists_total p]; exact total_le f U r fun i hi => (h i hi).2
    · rw [← lists_total p]
      simpa using total_bound f U 1 fun i hi => (h i hi).1
  · rintro ⟨size, low, high⟩
    by_cases hz : U = 0
    · subst hz
      suffices ∀ bs : List Nat, bs.sum ≤ 0 → ∃ f, Lists 0 bs f by
        obtain ⟨f, hf⟩ := this bs (by simpa using low)
        exact ⟨f, hf, fun i hi => by omega⟩
      intro bs
      induction bs with
      | nil => intro _; exact ⟨_, Lists.empty⟩
      | cons b bs ih =>
        intro h
        rw [List.sum_cons] at h
        obtain ⟨f, hf⟩ := ih (by omega)
        exact ⟨_, Lists.add (fun _ => 0) (by omega) (by simp [total]; omega) hf⟩
    have hU : 0 < U := by omega
    refine ⟨_, wrap U hU bs size, fun i hi => ?_⟩
    have e := Nat.mod_add_div bs.sum U
    have m := Nat.mod_lt bs.sum hU
    have one : 1 ≤ bs.sum / U := (Nat.le_div_iff_mul_le hU).mpr (by omega)
    unfold level
    rw [ite_eq_left hi]
    refine ⟨by omega, ?_⟩
    have top : bs.sum / U ≤ r := Nat.div_le_of_le_mul (by rw [Nat.mul_comm]; exact low)
    by_cases hr : bs.sum / U = r
    · rw [hr] at e
      have : ¬ i < bs.sum % U := by rw [Nat.mul_comm] at low; omega
      rw [ite_eq_right this]; omega
    · split <;> omega

/-- The smallest deduplicated total, reached whenever `r ≥ 1`. -/
def least (r : Nat) (bs : List Nat) : Nat :=
  max (bs.foldr max 0) ((bs.sum + r - 1) / r)

theorem foldr_max_le (bs : List Nat) (U : Nat) :
    bs.foldr max 0 ≤ U ↔ ∀ b ∈ bs, b ≤ U := by
  induction bs with
  | nil => simp
  | cons b bs ih => simp only [List.foldr_cons, Nat.max_le, ih, List.mem_cons,
      forall_eq_or_imp]

theorem foldr_max_le_sum (bs : List Nat) : bs.foldr max 0 ≤ bs.sum := by
  induction bs with
  | nil => simp
  | cons b bs ih => simp only [List.foldr_cons, List.sum_cons]; omega

/-- Endpoint form for reporting: the whole interval, and nothing else. -/
theorem range (r : Nat) (hr : 0 < r) (bs : List Nat) (U : Nat) :
    Explains r bs U ↔ least r bs ≤ U ∧ U ≤ bs.sum := by
  rw [explains_iff, least, Nat.max_le, foldr_max_le, and_assoc]
  refine and_congr_right fun _ => and_congr_left fun _ => ?_
  rw [Nat.div_le_iff_le_mul hr, Nat.mul_comm U r]
  omega

/-- The least total is really attained. -/
theorem least_attained (r : Nat) (hr : 0 < r) (bs : List Nat) :
    Explains r bs (least r bs) := by
  rw [range r hr]
  refine ⟨Nat.le_refl _, Nat.max_le.mpr ⟨foldr_max_le_sum bs, ?_⟩⟩
  rw [← Nat.lt_succ_iff, Nat.div_lt_iff_lt_mul hr, Nat.succ_mul]
  have := Nat.le_mul_of_pos_right bs.sum hr
  omega

/-- Synthetic control. Three lists of 60, 50 and 40, no unit on all three:
between 75 and 150 distinct units. The largest list alone would suggest 60. -/
theorem three_lists (U : Nat) : Explains 2 [60, 50, 40] U ↔ 75 ≤ U ∧ U ≤ 150 :=
  range 2 (by decide) _ U

end FraudLib.FundingUnion
