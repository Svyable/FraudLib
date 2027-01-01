-- SPDX-License-Identifier: 0BSD
import Std

/-!
# Two-stage aggregate design audit

A finite, integer-weight model inspired by T. S. Orden's MIT-licensed audit,
https://github.com/Tyorden/trial-design-tables-lean/tree/aef2b2e59811218eeae72012dcd6ee9e400bcad8
and the two primary published tables cited in the instrument. This is an
independent implementation: successive weighted Bernoulli convolution,
followed by joint count enumeration. No donor proof code is imported.

Integer denominators v^n are meaningful for v > 0 and u ≤ v, and when
1 ≤ n1 < n. All concrete comparisons below use those premises. The model
evaluates only the declared aggregate response probabilities. It does not
assert clinical suitability or global optimality under an unspecified cap.
-/

set_option autoImplicit false

namespace FraudLib.TrialDesignAudit

structure Design where
  first : Nat
  futility : Nat
  efficacy : Nat
  total : Nat
  final : Nat
  deriving DecidableEq

abbrev Valid (d : Design) : Prop :=
  1 ≤ d.first ∧ d.first < d.total ∧
    d.futility < d.efficacy ∧ d.efficacy ≤ d.first + 1

/-- Translate strict count boundaries into inclusive equivalents. -/
def shiftStrict (d : Design) : Design :=
  { d with efficacy := d.efficacy + 1, final := d.final + 1 }

def rejectAt (d : Design) (x y : Nat) : Bool :=
  if d.efficacy ≤ x then true else if x ≤ d.futility then false else decide (d.final ≤ x+y)

def strictRejectAt (d : Design) (x y : Nat) : Bool :=
  if d.efficacy < x then true else if x ≤ d.futility then false else decide (d.final < x+y)

def earlyAt (d : Design) (x : Nat) : Bool :=
  decide (x ≤ d.futility ∨ d.efficacy ≤ x)

def strictEarlyAt (d : Design) (x : Nat) : Bool :=
  decide (x ≤ d.futility ∨ d.efficacy < x)

theorem rejection_boundary_shift (d : Design) (x y : Nat) :
    strictRejectAt d x y = rejectAt (shiftStrict d) x y := by
  have h₁ : d.efficacy < x ↔ d.efficacy + 1 ≤ x := by omega
  have h₂ : d.final < x+y ↔ d.final + 1 ≤ x+y := by omega
  simp only [strictRejectAt, rejectAt, shiftStrict, h₁, h₂]
  rfl

theorem early_boundary_shift (d : Design) (x : Nat) :
    strictEarlyAt d x = earlyAt (shiftStrict d) x := by
  have h : d.efficacy < x ↔ d.efficacy + 1 ≤ x := by omega
  simp only [strictEarlyAt, earlyAt, shiftStrict, h]
  rfl

/-- A supplied cap is a separate eligibility predicate, not an objective. -/
abbrev Eligible (N : Nat) (d : Design) : Prop := d.total ≤ N

theorem eligible_mono {N M : Nat} (d : Design) (h : N ≤ M) :
    Eligible N d → Eligible M d := fun hd => Nat.le_trans hd h

theorem shift_preserves_cap (d : Design) (N : Nat) :
    Eligible N (shiftStrict d) ↔ Eligible N d := Iff.rfl

/-- Integer coefficients from repeated Bernoulli convolution.
Weights correspond to denominator v^m; no binary floating point. -/
def countWeights (u v : Nat) : Nat → List Nat
  | 0 => [1]
  | n+1 =>
      let w := countWeights u v n
      List.zipWith (· + ·) (w.map (· * (v-u)) ++ [0]) (0 :: w.map (· * u))

def jointNumerator (d : Design) (u v : Nat) (f : Nat → Nat → Nat) : Nat :=
  let a := countWeights u v d.first
  let b := countWeights u v (d.total-d.first)
  ((List.range (d.first+1)).map fun x =>
    ((List.range (d.total-d.first+1)).map fun y =>
      a.getD x 0 * b.getD y 0 * f x y).sum).sum

def rejectNumerator (d : Design) (u v : Nat) : Nat :=
  jointNumerator d u v (fun x y => if rejectAt d x y then 1 else 0)

def enrollmentNumerator (d : Design) (u v : Nat) : Nat :=
  jointNumerator d u v (fun x _ => if earlyAt d x then d.first else d.total)

/-- For the published settings p0=3/10, p1=1/2 and alpha=1/20.
The final inputs are an exact power threshold numerator and denominator.
These are checks at those two supplied response probabilities only. -/
abbrev Meets (d : Design) (powerNumer powerDenom : Nat) : Prop :=
  Valid d ∧ 0 < powerDenom ∧ powerNumer ≤ powerDenom ∧
  20 * rejectNumerator d 3 10 ≤ 10 ^ d.total ∧
  powerNumer * 2 ^ d.total ≤ powerDenom * rejectNumerator d 1 2

abbrev LowerEN (candidate printed : Design) : Prop :=
  enrollmentNumerator candidate 3 10 * 10 ^ printed.total <
    enrollmentNumerator printed 3 10 * 10 ^ candidate.total

/-- A single lower-EN witness contradicts optimality only in a cap which
includes both designs and under the same feasibility model. -/
theorem cannot_be_optimal_under_same_cap (candidate printed : Design)
    (N powerNumer powerDenom : Nat) (hp : Eligible N printed)
    (hc : Eligible N candidate) (hm : Meets candidate powerNumer powerDenom)
    (hl : LowerEN candidate printed) :
    Eligible N printed ∧
    ¬ (∀ d : Design, Eligible N d → Meets d powerNumer powerDenom →
      enrollmentNumerator printed 3 10 * 10 ^ d.total ≤
        enrollmentNumerator d 3 10 * 10 ^ printed.total) := by
  refine ⟨hp, ?_⟩
  intro h
  exact Nat.not_le_of_lt hl (h candidate hc hm)

end FraudLib.TrialDesignAudit
