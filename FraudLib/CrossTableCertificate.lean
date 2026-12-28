import FraudLib.ExactDiscrepancy
import FraudLib.CrossTableDistance

set_option autoImplicit false

namespace FraudLib

/-- The existing sharp F004 distance is an exact certificate over
hypothetical compatible comparisons with unchanged one-way margins.
This concerns no actual record alteration or authenticity judgment. -/
theorem CrossTable.exactDiscrepancy (m : CrossTable) (hv : m.LocallyValid) :
    ExactDiscrepancy (fun k => m.SameMargins k ∧ k.Possible)
      m.pairDistance m.discrepancy := by
  obtain ⟨ha, hl⟩ := m.minimum_distance hv
  refine ⟨m.discrepancy_nonneg, fun k hk => hl k hk.1 hk.2, ?_⟩
  obtain ⟨k, hs, hp, he⟩ := ha
  exact ⟨k, ⟨hs,hp⟩, he⟩

end FraudLib
