import Std

/-!
# Source-observation editorial status

The key is (source, source-record identifier), never author, institution or
publication alone. The observation ordinal is assigned by a trusted ingestion
ledger to versions of that source; it is not an editorial date or a publisher
timestamp. A content digest identifies the archived observation, but does not
decide precedence. A later observation of the same key supersedes earlier
assertions. Distinct source records remain separate.

Only metadata assertions are resolved. No missing record means clearance; no
editorial status by itself determines misconduct, error, intent or safety.
This model is separate from event/role deduplication across records.
-/

set_option autoImplicit false

namespace FraudLib.EditorialStatus

structure Key where
  source : String
  recordId : String
  deriving Repr, DecidableEq

inductive Status where
  | correction
  | retraction
  | concern
  | removal
  | reinstatement
  | noAssertion
  | other
  deriving Repr, DecidableEq

structure Observation where
  key : Key
  ordinal : Nat
  digest : String
  status : Status
  deriving Repr, DecidableEq

/-- No record of the same key has a strictly later observation ordinal. -/
def isCurrent (xs : List Observation) (o : Observation) : Bool :=
  xs.all fun q => decide (q.key ≠ o.key ∨ q.ordinal ≤ o.ordinal)

/-- An assertion is current only at a highest observed ordinal for its own key. -/
def currentHas (xs : List Observation) (k : Key) (s : Status) : Bool :=
  xs.any fun o => decide (o.key = k ∧ o.status = s) && isCurrent xs o

theorem currentHas_spec (xs : List Observation) (k : Key) (s : Status) :
    currentHas xs k s = true ↔
      ∃ o ∈ xs, (o.key = k ∧ o.status = s) ∧
        ∀ q ∈ xs, q.key ≠ o.key ∨ q.ordinal ≤ o.ordinal := by
  simp [currentHas, isCurrent, List.any_eq_true, List.all_eq_true]

theorem stale_not_current (xs : List Observation) (o q : Observation)
    (hq : q ∈ xs) (hk : q.key = o.key) (hn : o.ordinal < q.ordinal) :
    isCurrent xs o = false := by
  cases h : isCurrent xs o with
  | false => rfl
  | true =>
    have hAll : ∀ r ∈ xs, r.key ≠ o.key ∨ r.ordinal ≤ o.ordinal := by
      simpa [isCurrent, List.all_eq_true] using h
    rcases hAll q hq with he | he
    · exact (he hk).elim
    · omega

/-- With a latest observation, its status is retained even if other
observations at that same ordinal disagree. -/
theorem currentHas_of_latest (xs : List Observation) (o : Observation)
    (ho : o ∈ xs)
    (h : ∀ q ∈ xs, q.key ≠ o.key ∨ q.ordinal ≤ o.ordinal) :
    currentHas xs o.key o.status = true :=
  (currentHas_spec xs o.key o.status).mpr ⟨o, ho, ⟨rfl, rfl⟩, h⟩

/-- All observations are immutable input; appending retains the full history. -/
theorem history_append (xs extra : List Observation) (o : Observation)
    (h : o ∈ xs) : o ∈ xs ++ extra := by
  simp [h]

/-- The current status indicators depend only on membership in the history,
not fetch order or duplicate copies of the same observation. -/
theorem currentHas_congr (xs ys : List Observation) (k : Key) (s : Status)
    (h : ∀ o, o ∈ xs ↔ o ∈ ys) :
    currentHas xs k s = currentHas ys k s := by
  have hh : currentHas xs k s = true ↔ currentHas ys k s = true := by
    rw [currentHas_spec, currentHas_spec]
    constructor
    · rintro ⟨o, ho, hs, hmax⟩
      exact ⟨o, (h o).mp ho, hs, fun q hq => hmax q ((h q).mpr hq)⟩
    · rintro ⟨o, ho, hs, hmax⟩
      exact ⟨o, (h o).mpr ho, hs, fun q hq => hmax q ((h q).mp hq)⟩
  cases hx : currentHas xs k s <;> cases hy : currentHas ys k s <;> simp_all

/-- A fixed order of distinct canonical status tags. -/
def allStatuses : List Status :=
  [.correction, .retraction, .concern, .removal, .reinstatement, .noAssertion, .other]

def currentStatuses (xs : List Observation) (k : Key) : List Status :=
  allStatuses.filter (currentHas xs k)

inductive View where
  | unknown
  | single (status : Status)
  | conflict (statuses : List Status)
  deriving Repr, DecidableEq

/-- Unknown, one source assertion, or a conflict at the latest cut.
No status is given precedence on a tie. -/
def resolve (xs : List Observation) (k : Key) : View :=
  match currentStatuses xs k with
  | [] => .unknown
  | [s] => .single s
  | s :: t :: tail => .conflict (s :: t :: tail)

theorem resolve_congr (xs ys : List Observation) (k : Key)
    (h : ∀ o, o ∈ xs ↔ o ∈ ys) : resolve xs k = resolve ys k := by
  have he : currentHas xs k = currentHas ys k := by
    funext s
    exact currentHas_congr xs ys k s h
  simp [resolve, currentStatuses, he]

theorem resolve_no_record (xs : List Observation) (k : Key)
    (h : ∀ o ∈ xs, o.key ≠ k) : resolve xs k = .unknown := by
  have he (s : Status) : currentHas xs k s = false := by
    cases hs : currentHas xs k s with
    | false => rfl
    | true =>
      obtain ⟨o, ho, hk, _⟩ := (currentHas_spec xs k s).mp hs
      exact (h o ho hk.1).elim
  simp [resolve, currentStatuses, allStatuses, he]

/-- Extra observations of other keys, or strictly stale observations for this
key, cannot escalate or otherwise alter its present status. -/
theorem currentHas_append_stale (xs extra : List Observation) (k : Key) (s : Status)
    (h : ∀ o ∈ extra, o.key = k →
      ∃ q ∈ xs, q.key = k ∧ o.ordinal < q.ordinal) :
    currentHas (xs ++ extra) k s = currentHas xs k s := by
  have hh : currentHas (xs ++ extra) k s = true ↔ currentHas xs k s = true := by
    rw [currentHas_spec, currentHas_spec]
    constructor
    · rintro ⟨o, ho, hos, hm⟩
      have hold : o ∈ xs := by
        rcases List.mem_append.mp ho with ho | ho
        · exact ho
        · obtain ⟨q, hq, hk, hn⟩ := h o ho hos.1
          rcases hm q (List.mem_append.mpr (Or.inl hq)) with he | he
          · exact (he (hk.trans hos.1.symm)).elim
          · omega
      exact ⟨o, hold, hos, fun q hq => hm q (List.mem_append.mpr (Or.inl hq))⟩
    · rintro ⟨o, ho, hos, hm⟩
      refine ⟨o, List.mem_append.mpr (Or.inl ho), hos, ?_⟩
      intro q hq
      rcases List.mem_append.mp hq with hq | hq
      · exact hm q hq
      by_cases he : q.key = o.key
      · right
        obtain ⟨r, hr, hk, hn⟩ := h q hq (he.trans hos.1)
        rcases hm r hr with he' | he'
        · exact (he' (hk.trans hos.1.symm)).elim
        · omega
      · exact Or.inl he
  cases hx : currentHas (xs ++ extra) k s <;> cases hy : currentHas xs k s <;> simp_all

theorem resolve_append_stale (xs extra : List Observation) (k : Key)
    (h : ∀ o ∈ extra, o.key = k →
      ∃ q ∈ xs, q.key = k ∧ o.ordinal < q.ordinal) :
    resolve (xs ++ extra) k = resolve xs k := by
  have he : currentHas (xs ++ extra) k = currentHas xs k := by
    funext s
    exact currentHas_append_stale xs extra k s h
  simp [resolve, currentStatuses, he]

/-! Synthetic controls: an updated assertion is not a finding of intent,
two separate notices remain separate, and same-cut conflicts are not resolved
by preferring a more serious label. These are not records of actual papers. -/

def k₁ : Key := ⟨"example-index", "example-1"⟩
def k₂ : Key := ⟨"example-publisher", "notice-2"⟩
def old : Observation := ⟨k₁, 1, "synthetic-a", .retraction⟩
def new : Observation := ⟨k₁, 2, "synthetic-b", .concern⟩
def tied : Observation := ⟨k₁, 2, "synthetic-c", .retraction⟩
def separate : Observation := ⟨k₂, 4, "synthetic-d", .correction⟩
def noAssert : Observation := ⟨k₁, 3, "synthetic-e", .noAssertion⟩

theorem synthetic_supersedes :
    resolve [old,new] k₁ = .single .concern ∧
      resolve [new,old] k₁ = .single .concern := by decide

theorem synthetic_conflict :
    resolve [old,new,tied] k₁ = .conflict [.retraction,.concern] ∧
      resolve [tied,new,old] k₁ = .conflict [.retraction,.concern] := by decide

theorem synthetic_distinct :
    resolve [old,new,separate] k₁ = .single .concern ∧
      resolve [old,new,separate] k₂ = .single .correction := by decide

theorem synthetic_missing :
    resolve [separate] k₁ = .unknown ∧
      resolve [old,new,noAssert] k₁ = .single .noAssertion := by decide

end FraudLib.EditorialStatus
