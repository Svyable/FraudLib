import Std

/-!
# Nested totals: every contradiction has a one-line explanation

Reports often nest: patients inside sites, sites inside arms, arms inside a
trial. Each published figure limits an unknown integer count to an interval,
for example through rounding. This module decides exactly whether all the
figures can hold at once.

**Main result** (`infeasible_iff_clash`). Nested reports are incompatible
exactly when one reported total disagrees with one set of disjoint reports that
together make up that total. This holds at any depth and for any number of
groups. `findClash` returns that total and those parts.

Two limits show why the test has to look this widely.

* `adjacent_levels_insufficient`: every total can agree with the level just
  below it while the system as a whole is impossible.
* `every_part_needed`: for every number of groups there is a contradiction that
  disappears when any single figure moves by one.

The interval systems used here are laminar. Their integrality and obstruction
theory is classical; see A. J. Hoffman, *Some recent applications of the theory
of linear inequalities to extremal combinatorial analysis* (1960). This is an
independent elementary proof for nested totals, with no claim of mathematical
priority. A contradiction concerns the encoded figures and assumptions. It does
not identify a cause, and it says nothing about intent.
-/

set_option autoImplicit false

namespace FraudLib.NestedTotals

/-- A reported figure, read as limits on an integer count. -/
structure Report where
  name : String
  lo : Int
  hi : Int
  deriving Repr, DecidableEq

/-- Nested reports. `cons r parts rest` is a report `r` that is the total of
`parts`, followed by its siblings `rest`. A report with no parts is a leaf. -/
inductive Forest where
  | nil : Forest
  | cons : Report → Forest → Forest → Forest
  deriving Repr, DecidableEq

/-- Proposed true counts, arranged in the same way as the reports. -/
inductive Counts where
  | nil : Counts
  | cons : Int → Counts → Counts → Counts
  deriving Repr, DecidableEq

/-- Sum over the top level. -/
def Counts.total : Counts → Int
  | .nil => 0
  | .cons v _ rest => v + rest.total

/-- The counts have the reported shape, respect every interval, and every
subdivided count equals the sum of its parts. -/
def Fits : Forest → Counts → Prop
  | .nil, .nil => True
  | .cons r parts rest, .cons v below after =>
      r.lo ≤ v ∧ v ≤ r.hi ∧ (parts ≠ .nil → v = below.total) ∧
        Fits parts below ∧ Fits rest after
  | _, _ => False

/-- Some integer counts explain every report. -/
def Feasible (f : Forest) : Prop := ∃ x, Fits f x

/-! ## Exact range of a total -/

/-- Greatest lower bound on the top-level total implied by all reports. -/
def low : Forest → Int
  | .nil => 0
  | .cons r parts rest =>
      (if parts = .nil then r.lo else max r.lo (low parts)) + low rest

/-- Least upper bound on the top-level total implied by all reports. -/
def high : Forest → Int
  | .nil => 0
  | .cons r parts rest =>
      (if parts = .nil then r.hi else min r.hi (high parts)) + high rest

/-- No report is left with an empty range. -/
def Sound : Forest → Prop
  | .nil => True
  | .cons r parts rest =>
      (if parts = .nil then r.lo else max r.lo (low parts)) ≤
        (if parts = .nil then r.hi else min r.hi (high parts)) ∧
      Sound parts ∧ Sound rest

theorem Sound.low_le_high : ∀ {f : Forest}, Sound f → low f ≤ high f
  | .nil, _ => by simp [low, high]
  | .cons r parts rest, h => by
      have hr := Sound.low_le_high h.2.2
      have hn := h.1
      simp only [low, high]
      omega

theorem bounds_of_fits : ∀ {f : Forest} {x : Counts}, Fits f x →
    Sound f ∧ low f ≤ x.total ∧ x.total ≤ high f
  | .nil, .nil, _ => by simp [Sound, low, high, Counts.total]
  | .nil, .cons _ _ _, h => by simp [Fits] at h
  | .cons _ _ _, .nil, h => by simp [Fits] at h
  | .cons r parts rest, .cons v below after, h => by
      obtain ⟨hl, hu, hs, hp, hr⟩ := h
      obtain ⟨sp, lp, up⟩ := bounds_of_fits hp
      obtain ⟨sr, lr, ur⟩ := bounds_of_fits hr
      by_cases hn : parts = .nil
      · simp only [Sound, low, high, Counts.total, hn, ite_true]
        exact ⟨⟨by omega, by simp, sr⟩, by omega, by omega⟩
      · have hv := hs hn
        simp only [Sound, low, high, Counts.total, hn, ite_false]
        exact ⟨⟨by omega, sp, sr⟩, by omega, by omega⟩

theorem fits_of_bounds : ∀ {f : Forest} (s : Int), Sound f → low f ≤ s →
    s ≤ high f → ∃ x, Fits f x ∧ x.total = s
  | .nil, s, _, hl, hu => by
      refine ⟨.nil, by simp [Fits], ?_⟩
      simp only [low, high] at hl hu
      simp only [Counts.total]
      omega
  | .cons r parts rest, s, h, hl, hu => by
      obtain ⟨hn, hp, hr⟩ := h
      have hrr := hr.low_le_high
      simp only [low, high] at hl hu
      -- Choose this report's count so that the siblings can absorb the rest.
      by_cases hc : parts = .nil
      · simp only [hc, ite_true] at hn hl hu
        obtain ⟨after, ha, hat⟩ := fits_of_bounds (s - max r.lo (s - high rest)) hr
          (by omega) (by omega)
        refine ⟨.cons (max r.lo (s - high rest)) .nil after, ?_, ?_⟩
        · subst hc
          exact ⟨by omega, by omega, fun h => absurd rfl h, by simp [Fits], ha⟩
        · simp only [Counts.total]; omega
      · simp only [hc, ite_false] at hn hl hu
        obtain ⟨after, ha, hat⟩ :=
          fits_of_bounds (s - max (max r.lo (low parts)) (s - high rest)) hr
            (by omega) (by omega)
        obtain ⟨below, hb, hbt⟩ :=
          fits_of_bounds (max (max r.lo (low parts)) (s - high rest)) hp
            (by omega) (by omega)
        refine ⟨.cons (max (max r.lo (low parts)) (s - high rest)) below after, ?_, ?_⟩
        · exact ⟨by omega, by omega, fun _ => hbt.symm, hb, ha⟩
        · simp only [Counts.total]; omega

/-- **Exact range.** An overall total is possible exactly when no report is
left empty and the total lies between the propagated limits. -/
theorem total_possible_iff (f : Forest) (s : Int) :
    (∃ x, Fits f x ∧ x.total = s) ↔ Sound f ∧ low f ≤ s ∧ s ≤ high f := by
  constructor
  · rintro ⟨x, hx, rfl⟩
    exact bounds_of_fits hx
  · rintro ⟨h, hl, hu⟩
    exact fits_of_bounds s h hl hu

theorem feasible_iff_sound (f : Forest) : Feasible f ↔ Sound f := by
  constructor
  · rintro ⟨x, hx⟩
    exact (bounds_of_fits hx).1
  · intro h
    obtain ⟨x, hx, _⟩ := fits_of_bounds (low f) h (Int.le_refl _) h.low_le_high
    exact ⟨x, hx⟩

/-! ## One total against one set of disjoint parts -/

def sumLo : List Report → Int
  | [] => 0
  | r :: rs => r.lo + sumLo rs

def sumHi : List Report → Int
  | [] => 0
  | r :: rs => r.hi + sumHi rs

theorem sumLo_append (xs ys : List Report) : sumLo (xs ++ ys) = sumLo xs + sumLo ys := by
  induction xs with
  | nil => simp [sumLo]
  | cons x xs ih => simp only [List.cons_append, sumLo, ih]; omega

theorem sumHi_append (xs ys : List Report) : sumHi (xs ++ ys) = sumHi xs + sumHi ys := by
  induction xs with
  | nil => simp [sumHi]
  | cons x xs ih => simp only [List.cons_append, sumHi, ih]; omega

/-- `Partition f ps`: the reports `ps` are disjoint and together cover `f`.
Each one is used whole or replaced by a partition of its own parts. -/
inductive Partition : Forest → List Report → Prop where
  | nil : Partition .nil []
  | whole {r : Report} {parts rest : Forest} {ps : List Report} :
      Partition rest ps → Partition (.cons r parts rest) (r :: ps)
  | split {r : Report} {parts rest : Forest} {qs ps : List Report} :
      parts ≠ .nil → Partition parts qs → Partition rest ps →
        Partition (.cons r parts rest) (qs ++ ps)

/-- `Occurs f r parts`: report `r`, with these parts, appears somewhere in `f`. -/
inductive Occurs : Forest → Report → Forest → Prop where
  | here {r : Report} {parts rest : Forest} : Occurs (.cons r parts rest) r parts
  | inside {r s : Report} {parts rest q : Forest} :
      Occurs parts s q → Occurs (.cons r parts rest) s q
  | beside {r s : Report} {parts rest q : Forest} :
      Occurs rest s q → Occurs (.cons r parts rest) s q

/-- A contradiction that fits on one line: report `r` against `ps`, where `ps`
is `r` itself (an empty interval) or a partition of its parts. -/
def ClashAt (f : Forest) (r : Report) (ps : List Report) : Prop :=
  ∃ parts, Occurs f r parts ∧
    (ps = [r] ∨ (parts ≠ .nil ∧ Partition parts ps)) ∧
    (r.hi < sumLo ps ∨ sumHi ps < r.lo)

theorem Partition.bounds {f : Forest} {ps : List Report} (h : Partition f ps) :
    ∀ {x : Counts}, Fits f x → sumLo ps ≤ x.total ∧ x.total ≤ sumHi ps := by
  induction h with
  | nil =>
      intro x hx
      cases x with
      | nil => simp [sumLo, sumHi, Counts.total]
      | cons _ _ _ => simp [Fits] at hx
  | whole _ ih =>
      intro x hx
      cases x with
      | nil => simp [Fits] at hx
      | cons v below after =>
          have := ih hx.2.2.2.2
          have h1 := hx.1
          have h2 := hx.2.1
          simp only [sumLo, sumHi, Counts.total]
          omega
  | split hne _ _ ihq ihp =>
      intro x hx
      cases x with
      | nil => simp [Fits] at hx
      | cons v below after =>
          have hq := ihq hx.2.2.2.1
          have hp := ihp hx.2.2.2.2
          have hv := hx.2.2.1 hne
          simp only [sumLo_append, sumHi_append, Counts.total]
          omega

theorem Occurs.fits {f : Forest} {r : Report} {parts : Forest} (h : Occurs f r parts) :
    ∀ {x : Counts}, Fits f x → ∃ v below, r.lo ≤ v ∧ v ≤ r.hi ∧
      (parts ≠ .nil → v = below.total) ∧ Fits parts below := by
  induction h with
  | here =>
      intro x hx
      cases x with
      | nil => simp [Fits] at hx
      | cons v below after => exact ⟨v, below, hx.1, hx.2.1, hx.2.2.1, hx.2.2.2.1⟩
  | inside _ ih =>
      intro x hx
      cases x with
      | nil => simp [Fits] at hx
      | cons v below after => exact ih hx.2.2.2.1
  | beside _ ih =>
      intro x hx
      cases x with
      | nil => simp [Fits] at hx
      | cons v below after => exact ih hx.2.2.2.2

/-- A clash rules out every assignment of counts. -/
theorem ClashAt.infeasible {f : Forest} {r : Report} {ps : List Report}
    (h : ClashAt f r ps) : ¬ Feasible f := by
  rintro ⟨x, hx⟩
  obtain ⟨parts, ho, hp, hbad⟩ := h
  obtain ⟨v, below, hl, hu, hs, hb⟩ := ho.fits hx
  rcases hp with rfl | ⟨hne, hp⟩
  · simp only [sumLo, sumHi] at hbad
    omega
  · have := hp.bounds hb
    have := hs hne
    omega

/-! ## Finding the clash -/

/-- A partition with the largest sum of lower limits. -/
def lowParts : Forest → List Report
  | .nil => []
  | .cons r parts rest =>
      (if parts = .nil ∨ low parts ≤ r.lo then [r] else lowParts parts) ++ lowParts rest

/-- A partition with the smallest sum of upper limits. -/
def highParts : Forest → List Report
  | .nil => []
  | .cons r parts rest =>
      (if parts = .nil ∨ r.hi ≤ high parts then [r] else highParts parts) ++ highParts rest

theorem lowParts_spec : ∀ f : Forest, Partition f (lowParts f) ∧ sumLo (lowParts f) = low f
  | .nil => ⟨.nil, rfl⟩
  | .cons r parts rest => by
      obtain ⟨pr, sr⟩ := lowParts_spec rest
      obtain ⟨pp, sp⟩ := lowParts_spec parts
      by_cases hn : parts = .nil
      · simp only [lowParts, low, hn, true_or, ite_true, List.cons_append, List.nil_append]
        exact ⟨.whole pr, by simp only [sumLo, sr]⟩
      · by_cases hl : low parts ≤ r.lo
        · simp only [lowParts, low, hn, hl, false_or, ite_true, ite_false,
            List.cons_append, List.nil_append]
          exact ⟨.whole pr, by simp only [sumLo, sr]; omega⟩
        · simp only [lowParts, low, hn, hl, false_or, ite_false]
          exact ⟨.split hn pp pr, by rw [sumLo_append, sp, sr]; omega⟩

theorem highParts_spec : ∀ f : Forest, Partition f (highParts f) ∧ sumHi (highParts f) = high f
  | .nil => ⟨.nil, rfl⟩
  | .cons r parts rest => by
      obtain ⟨pr, sr⟩ := highParts_spec rest
      obtain ⟨pp, sp⟩ := highParts_spec parts
      by_cases hn : parts = .nil
      · simp only [highParts, high, hn, true_or, ite_true, List.cons_append, List.nil_append]
        exact ⟨.whole pr, by simp only [sumHi, sr]⟩
      · by_cases hl : r.hi ≤ high parts
        · simp only [highParts, high, hn, hl, false_or, ite_true, ite_false,
            List.cons_append, List.nil_append]
          exact ⟨.whole pr, by simp only [sumHi, sr]; omega⟩
        · simp only [highParts, high, hn, hl, false_or, ite_false]
          exact ⟨.split hn pp pr, by rw [sumHi_append, sp, sr]; omega⟩

/-- Return a contradictory total and the disjoint parts that refute it. The
search goes below a report first, so the answer is as deep as possible. -/
def findClash : Forest → Option (Report × List Report)
  | .nil => none
  | .cons r parts rest =>
      match findClash parts with
      | some c => some c
      | none =>
          if r.hi < r.lo then some (r, [r])
          else if parts ≠ .nil ∧ r.hi < low parts then some (r, lowParts parts)
          else if parts ≠ .nil ∧ high parts < r.lo then some (r, highParts parts)
          else findClash rest

/-- Everything `findClash` returns is a real contradiction. -/
theorem findClash_sound : ∀ {f : Forest} {r : Report} {ps : List Report},
    findClash f = some (r, ps) → ClashAt f r ps
  | .nil, _, _, h => by simp [findClash] at h
  | .cons s parts rest, r, ps, h => by
      unfold findClash at h
      split at h
      · rename_i c hc
        cases h
        obtain ⟨q, ho, hp, hb⟩ := findClash_sound hc
        exact ⟨q, .inside ho, hp, hb⟩
      · split at h
        · rename_i hlt
          cases h
          exact ⟨parts, .here, .inl rfl, .inl (by simp only [sumLo]; omega)⟩
        · split at h
          · rename_i hlt
            cases h
            obtain ⟨hp, hs⟩ := lowParts_spec parts
            exact ⟨parts, .here, .inr ⟨hlt.1, hp⟩, .inl (by omega)⟩
          · split at h
            · rename_i hlt
              cases h
              obtain ⟨hp, hs⟩ := highParts_spec parts
              exact ⟨parts, .here, .inr ⟨hlt.1, hp⟩, .inr (by omega)⟩
            · obtain ⟨q, ho, hp, hb⟩ := findClash_sound h
              exact ⟨q, .beside ho, hp, hb⟩

/-- When `findClash` returns nothing, no report is left empty. -/
theorem sound_of_findClash_none : ∀ {f : Forest}, findClash f = none → Sound f
  | .nil, _ => by simp [Sound]
  | .cons s parts rest, h => by
      unfold findClash at h
      split at h
      · cases h
      · rename_i hc
        have hp := sound_of_findClash_none hc
        have hpp := hp.low_le_high
        split at h
        · cases h
        · split at h
          · cases h
          · split at h
            · cases h
            · rename_i h1 h2 h3
              refine ⟨?_, hp, sound_of_findClash_none h⟩
              by_cases hn : parts = .nil
              · simp only [hn, ite_true]; omega
              · simp only [hn, ite_false]
                have h2' : ¬ s.hi < low parts := fun k => h2 ⟨hn, k⟩
                have h3' : ¬ high parts < s.lo := fun k => h3 ⟨hn, k⟩
                omega

/-- **The checker is exact.** It stays silent exactly when counts exist. -/
theorem findClash_eq_none_iff (f : Forest) : findClash f = none ↔ Feasible f := by
  constructor
  · intro h
    exact (feasible_iff_sound f).2 (sound_of_findClash_none h)
  · intro h
    cases hc : findClash f with
    | none => rfl
    | some c => exact absurd h (findClash_sound (r := c.1) (ps := c.2) hc).infeasible

/-- **One-line explanations suffice.** Nested reports are incompatible exactly
when a single reported total clashes with a single partition of it. -/
theorem infeasible_iff_clash (f : Forest) :
    ¬ Feasible f ↔ ∃ r ps, ClashAt f r ps := by
  constructor
  · intro h
    cases hc : findClash f with
    | none => exact absurd ((findClash_eq_none_iff f).1 hc) h
    | some c => exact ⟨c.1, c.2, findClash_sound hc⟩
  · rintro ⟨r, ps, h⟩
    exact h.infeasible

instance (f : Forest) : Decidable (Feasible f) :=
  decidable_of_iff _ (findClash_eq_none_iff f)

/-! ## Reading a rounded percentage -/

/-- Counts out of `n` that could be reported as `p / scale` after rounding to
the nearest unit. Ties may round either way. -/
def rounded (name : String) (n p scale : Int) : Report where
  name := name
  lo := -((n - 2 * p * n) / (2 * scale))
  hi := (2 * p * n + n) / (2 * scale)

/-- The interval is exact: `k` lies in it precisely when `k / n` is within half
a unit of `p / scale`. -/
theorem mem_rounded_iff (name : String) {n p scale : Int} (hs : 0 < scale) (k : Int) :
    ((rounded name n p scale).lo ≤ k ∧ k ≤ (rounded name n p scale).hi) ↔
      2 * (p * n - k * scale) ≤ n ∧ 2 * (k * scale - p * n) ≤ n := by
  have h2 : (0 : Int) < 2 * scale := by omega
  have hl : -((n - 2 * p * n) / (2 * scale)) ≤ k ↔ -k * (2 * scale) ≤ n - 2 * p * n := by
    rw [← Int.le_ediv_iff_mul_le h2]; omega
  have hu : k ≤ (2 * p * n + n) / (2 * scale) ↔ k * (2 * scale) ≤ 2 * p * n + n :=
    Int.le_ediv_iff_mul_le h2
  have e1 : -k * (2 * scale) = -(2 * (k * scale)) := by
    rw [Int.neg_mul, Int.mul_left_comm]
  have e2 : k * (2 * scale) = 2 * (k * scale) := Int.mul_left_comm _ _ _
  have e3 : 2 * p * n = 2 * (p * n) := Int.mul_assoc _ _ _
  simp only [rounded]
  rw [hl, hu, e1, e2, e3]
  omega

/-! ## Why smaller checks are not enough -/

/-- Each total agrees with the level directly below it. -/
def topLo : Forest → Int
  | .nil => 0
  | .cons r _ rest => r.lo + topLo rest

def topHi : Forest → Int
  | .nil => 0
  | .cons r _ rest => r.hi + topHi rest

def AdjacentOK : Forest → Prop
  | .nil => True
  | .cons r parts rest =>
      (r.lo ≤ r.hi ∧ (parts ≠ .nil → topLo parts ≤ r.hi ∧ r.lo ≤ topHi parts)) ∧
        AdjacentOK parts ∧ AdjacentOK rest

/-- Invented figures: a trial of at most 10 events, two arms with 4 to 6 events
each, and two sites per arm with exactly 3 events each. -/
def skipsALevel : Forest :=
  let site (s : String) (rest : Forest) : Forest := .cons ⟨s, 3, 3⟩ .nil rest
  .cons ⟨"trial", 0, 10⟩
    (.cons ⟨"arm A", 4, 6⟩ (site "A1" (site "A2" .nil))
      (.cons ⟨"arm B", 4, 6⟩ (site "B1" (site "B2" .nil)) .nil)) .nil

/-- **Level-by-level checking misses contradictions.** Every total matches the
level below it, but the four sites contradict the trial total directly. -/
theorem adjacent_levels_insufficient :
    AdjacentOK skipsALevel ∧ ¬ Feasible skipsALevel ∧
      findClash skipsALevel = some (⟨"trial", 0, 10⟩,
        [⟨"A1", 3, 3⟩, ⟨"A2", 3, 3⟩, ⟨"B1", 3, 3⟩, ⟨"B2", 3, 3⟩]) := by
  refine ⟨by simp [skipsALevel, AdjacentOK, topLo, topHi], by decide, by decide⟩

/-- `n` groups with exactly one event each, followed by `rest`. -/
def ones : Nat → Forest → Forest
  | 0, rest => rest
  | n + 1, rest => .cons ⟨"group", 1, 1⟩ .nil (ones n rest)

theorem ones_spec (n : Nat) (rest : Forest) :
    low (ones n rest) = n + low rest ∧ high (ones n rest) = n + high rest ∧
      (Sound (ones n rest) ↔ Sound rest) := by
  induction n with
  | zero => simp [ones]
  | succ n ih =>
      obtain ⟨h1, h2, h3⟩ := ih
      refine ⟨?_, ?_, ?_⟩
      · simp only [ones, low, ite_true, h1]; omega
      · simp only [ones, high, ite_true, h2]; omega
      · simp [ones, Sound, h3]

/-- **No fixed number of figures is enough.** With `a + 1 + b` groups of one
event each and a total of at most `a + b`, the reports are impossible. Lower any
one group's minimum by one, or raise the total by one, and they become possible.
So every one of these figures is needed to see the contradiction. -/
theorem every_part_needed (a b : Nat) :
    ¬ Feasible (.cons ⟨"total", 0, a + b⟩ (ones (a + 1 + b) .nil) .nil) ∧
    Feasible (.cons ⟨"total", 0, a + b⟩
      (ones a (.cons ⟨"group", 0, 1⟩ .nil (ones b .nil))) .nil) ∧
    Feasible (.cons ⟨"total", 0, a + b + 1⟩ (ones (a + 1 + b) .nil) .nil) := by
  obtain ⟨l1, h1, s1⟩ := ones_spec (a + 1 + b) .nil
  obtain ⟨l2, h2, s2⟩ := ones_spec b .nil
  obtain ⟨l3, h3, s3⟩ := ones_spec a (.cons ⟨"group", 0, 1⟩ .nil (ones b .nil))
  have n1 : ones (a + 1 + b) .nil ≠ .nil := by
    have : a + 1 + b = (a + b) + 1 := by omega
    rw [this]; simp [ones]
  have n2 : ones a (.cons ⟨"group", 0, 1⟩ .nil (ones b .nil)) ≠ .nil := by
    cases a <;> simp [ones]
  simp only [low, high] at l1 h1 l2 h2
  simp only [low, high, ite_true, l2, h2] at l3 h3
  refine ⟨?_, ?_, ?_⟩
  · rw [feasible_iff_sound]
    intro h
    have := h.1
    simp only [n1, ite_false, l1, h1] at this
    omega
  · rw [feasible_iff_sound]
    refine ⟨?_, s3.2 ⟨by simp, by simp [Sound], s2.2 (by simp [Sound])⟩, by simp [Sound]⟩
    simp only [n2, ite_false, l3, h3]
    omega
  · rw [feasible_iff_sound]
    refine ⟨?_, s1.2 (by simp [Sound]), by simp [Sound]⟩
    simp only [n1, ite_false, l1, h1]
    omega

/-- Invented figures: 37% of 30 participants overall, but 30%, 40% and 50% in
three arms of 10. Each percentage is possible alone; together they are not. -/
def percentages : Forest :=
  .cons (rounded "all 30" 30 37 100)
    (.cons (rounded "arm 1" 10 30 100) .nil
      (.cons (rounded "arm 2" 10 40 100) .nil
        (.cons (rounded "arm 3" 10 50 100) .nil .nil))) .nil

theorem percentages_clash : findClash percentages =
    some (⟨"all 30", 11, 11⟩, [⟨"arm 1", 3, 3⟩, ⟨"arm 2", 4, 4⟩, ⟨"arm 3", 5, 5⟩]) := by
  decide

end FraudLib.NestedTotals
