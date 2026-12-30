import Std
set_option autoImplicit false

namespace FraudLib.ReportCover

/-- DPP/DPPOS erratum, Table 3. Lifestyle vs placebo at 3% discount.
For a common gain n/d, require the printed two-decimal QALY cell
and three pairs of nearest-dollar cost and cost-per-QALY cells.
The intervals are closed to allow either rule for exact ties.
For displayed cost c and ratio r, interval overlap gives
(2c-1)d ≤ (2r+1)n and (2r-1)n ≤ (2c+1)d. -/
def costCells (n d : Nat) : Prop :=
  27 * d ≤ 200 * n ∧ 200 * n ≤ 29 * d ∧
  3495 * d ≤ 25757 * n ∧ 25755 * n ≤ 3497 * d ∧
  6403 * d ≤ 47195 * n ∧ 47193 * n ≤ 6405 * d ∧
  5375 * d ≤ 39625 * n ∧ 39623 * n ≤ 5377 * d

/-- Only the health system lower edge and societal upper edge bind. -/
theorem costEnvelope (n d : Nat) (_hd : 0 < d) :
    costCells n d ↔ 3495 * d ≤ 25757 * n ∧ 39623 * n ≤ 5377 * d := by
  unfold costCells
  omega

/-- Both endpoints attain the closed envelope. -/
theorem costSharp :
    costCells 3495 25757 ∧ costCells 5377 39623 := by
  unfold costCells
  decide +kernel

/-- A strict interior example even if each displayed ratio is taken
exactly. Scale the gain by 10000 and dollar costs by 20000. -/
theorem costWitness :
    costCells 1357 10000 ∧
    1350 < (1357 : Nat) ∧ 1357 < (1450 : Nat) ∧
    3495 * 10000 < (2 * 12878 * 1357 : Nat) ∧ 2 * 12878 * 1357 < (3497 * 10000 : Nat) ∧
    6403 * 10000 < (2 * 23597 * 1357 : Nat) ∧ 2 * 23597 * 1357 < (6405 * 10000 : Nat) ∧
    5375 * 10000 < (2 * 19812 * 1357 : Nat) ∧ 2 * 19812 * 1357 < (5377 * 10000 : Nat) := by
  unfold costCells
  decide +kernel

end FraudLib.ReportCover
