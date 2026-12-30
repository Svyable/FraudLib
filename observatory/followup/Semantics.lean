import Batch

/-! Evidence-supported routing for the integer floor test.

A cell is eligible only with positive evidence that its mean and SD
summarise integer observations in the displayed unit. An extractor must
establish this premise using the source, including any aggregation.
The theorems certify the routing decision given these labels. -/
set_option autoImplicit false

namespace FraudLib.Semantics
open FraudLib.IntegerFloor

inductive Quantity where
  | count | proportion | timeAverage | continuous | unknown
  deriving DecidableEq

inductive Spread where
  | sd | sem | other | unknown
  deriving DecidableEq

structure Evidence where
  quantity : Quantity
  spread : Spread
  unitVerified : Bool
  conflict : Bool

def route (e : Evidence) : Bool :=
  decide (e.quantity = .count ∧ e.spread = .sd ∧
          e.unitVerified = true ∧ e.conflict = false)

theorem route_iff (e : Evidence) : route e = true ↔
    e.quantity = .count ∧ e.spread = .sd ∧
    e.unitVerified = true ∧ e.conflict = false := by
  simp only [route, decide_eq_true_eq]

/-- Only a routed pair with valid display scales may be flagged. -/
def flag (e : Evidence) (m b r c : Int) : Bool :=
  route e && decide (0 < b ∧ 0 < c ∧ 0 ≤ r) && flagCell m b r c

theorem flag_iff (e : Evidence) (m b r c : Int) :
    flag e m b r c = true ↔
    (route e = true ∧ (0 < b ∧ 0 < c ∧ 0 ≤ r)) ∧ flagCell m b r c = true := by
  simp only [flag, Bool.and_eq_true, decide_eq_true_eq]

theorem withhold (e : Evidence) (m b r c : Int)
    (h : e.quantity ≠ .count ∨ e.spread ≠ .sd ∨
      e.unitVerified = false ∨ e.conflict = true) :
    flag e m b r c = false := by
  cases hh : flag e m b r c with
  | false => rfl
  | true =>
    obtain ⟨hq, hs, hu, hc⟩ := (route_iff e).mp ((flag_iff e m b r c).mp hh).1.1
    rcases h with h | h | h | h
    · exact False.elim (h hq)
    · exact False.elim (h hs)
    · exact hu.symm.trans h
    · exact h.symm.trans hc

/-- For any integer-valued observations, a flagged cell has no joint
realisation under the rounding intervals used by soundCell from Batch.
The SD inequality bounds population variance and is also necessary
for the ordinary sample SD. SEM does not supply this premise. -/
theorem sound (e : Evidence) (xs : List Int) (n m b r c : Int)
    (size : (xs.length : Int) = n) (hn : 0 < n)
    (hit : flag e m b r c = true)
    (lo : (2*m-1)*n ≤ 2*b*xs.sum) (hi : 2*b*xs.sum ≤ (2*m+1)*n)
    (sd : 4*c*c*(n*ss xs-xs.sum*xs.sum) ≤ (2*r+1)*(2*r+1)*n*n) : False :=
  soundCell xs n m b r c size hn ((flag_iff e m b r c).mp hit).2 lo hi sd

/-- Hold the arithmetic fixed and change only the evidence. -/
theorem controls :
    flag ⟨.count, .sd, true, false⟩ 3940 100 45 100 = true ∧
    flag ⟨.count, .sem, true, false⟩ 3940 100 45 100 = false ∧
    flag ⟨.proportion, .sd, true, false⟩ 3940 100 45 100 = false ∧
    flag ⟨.timeAverage, .sd, true, false⟩ 3940 100 45 100 = false ∧
    flag ⟨.unknown, .sd, true, false⟩ 3940 100 45 100 = false ∧
    flag ⟨.count, .unknown, true, false⟩ 3940 100 45 100 = false ∧
    flag ⟨.count, .sd, false, false⟩ 3940 100 45 100 = false ∧
    flag ⟨.count, .sd, true, true⟩ 3940 100 45 100 = false := by decide

-- Portable truth table for cross-checking the implementation.
#eval show IO Unit from do
  let qs : List (String × Quantity) :=
    [("count", .count), ("proportion", .proportion), ("timeAverage", .timeAverage),
     ("continuous", .continuous), ("unknown", .unknown)]
  let ssLabels : List (String × Spread) :=
    [("sd", .sd), ("sem", .sem), ("other", .other), ("unknown", .unknown)]
  for (name, q) in qs do
    for (label, s) in ssLabels do
      for unitVerified in [true, false] do
        for conflict in [true, false] do
          let ok := route ⟨q, s, unitVerified, conflict⟩
          IO.println s!"ROUTE {name} {label} {unitVerified} {conflict} {ok}"

end FraudLib.Semantics
