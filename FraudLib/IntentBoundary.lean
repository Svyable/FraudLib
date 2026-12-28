import FraudLib.CountConsistency

/-!
# Evidence and intent are different questions

Arithmetic consistency concerns observations and the model used to interpret
them. Intent is latent. The following theorem is an identifiability statement:
if two permitted worlds have the same observation and different intent labels,
no deterministic rule on that observation alone is correct in both worlds.

The premise is necessary. The theorem does not assert that any particular
real-world record has an innocent explanation, that misconduct never occurs,
or that direct evidence cannot establish intent. Actual investigations require
provenance, protocols, version history, context and independent review.
-/

set_option autoImplicit false

namespace FraudLib

/-- An observation-only rule cannot identify a latent label when two
observationally identical permitted cases have different labels. -/
theorem no_observation_only_classifier {World Obs Label : Type}
    (observe : World → Obs) (label : World → Label) {a b : World}
    (hsame : observe a = observe b) (hdifferent : label a ≠ label b) :
    ¬ ∃ classifier : Obs → Label, ∀ w : World, classifier (observe w) = label w := by
  rintro ⟨classifier, h⟩
  apply hdifferent
  calc
    label a = classifier (observe a) := (h a).symm
    _ = classifier (observe b) := congrArg classifier hsame
    _ = label b := h b

/-- A report carries only the supplied arithmetic parameters. -/
structure Report where
  sampleSize : Nat
  scale : Nat
  reported : Nat
  lower : Nat
  upper : Nat
  deriving Repr, DecidableEq

def Report.compatible (r : Report) : Bool :=
  checkReport r.sampleSize r.scale r.reported r.lower r.upper

/-- Artificial teaching model: a latent label is not embedded in the report.
The two Boolean labels are illustrative, not labels on any real person or
dataset. -/
structure SyntheticWorld where
  observed : Report
  latentLabel : Bool

/-- Synthetic incompatible rounded report. There is no possible integer
total for n=3 and reported value 1.1 with one-decimal half-up rounding. -/
def syntheticReport : Report := ⟨3, 10, 11, 0, 5⟩

theorem syntheticReport_rejected : syntheticReport.compatible = false := by
  decide

/-- The synthetic observation is incompatible in both teaching worlds
yet the observation-only classifier cannot determine the latent label. -/
theorem synthetic_label_not_identified :
    ¬ ∃ classify : Report → Bool,
      ∀ w : SyntheticWorld, classify w.observed = w.latentLabel := by
  let a : SyntheticWorld := ⟨syntheticReport, false⟩
  let b : SyntheticWorld := ⟨syntheticReport, true⟩
  exact no_observation_only_classifier SyntheticWorld.observed SyntheticWorld.latentLabel
    (a := a) (b := b) rfl (by decide)

end FraudLib
