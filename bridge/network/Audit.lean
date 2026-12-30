import Funding
import Journals
#print axioms FraudLib.Funding.visible
#print axioms FraudLib.Funding.visible_nodup
#print axioms FraudLib.Funding.mem_visible
#print axioms FraudLib.Funding.Budget
#print axioms FraudLib.Funding.low
#print axioms FraudLib.Funding.high
#print axioms FraudLib.Funding.Split
#print axioms FraudLib.Funding.low_le_high
#print axioms FraudLib.Funding.split_iff
#print axioms FraudLib.Funding.Realizes
#print axioms FraudLib.Funding.lower
#print axioms FraudLib.Funding.upper
#print axioms FraudLib.Funding.lower_le_upper
#print axioms FraudLib.Funding.attainable_iff
#print axioms FraudLib.Funding.identifiable_iff
#print axioms FraudLib.Funding.same_answers
#print axioms FraudLib.Funding.daily_replay
#print axioms FraudLib.Funding.ambiguous_iff

open FraudLib.Funding
private def sample : List Budget :=
  [⟨110, true, false, by decide⟩, ⟨25, true, true, by decide⟩,
   ⟨40, false, true, by decide⟩]
example : Realizes sample 122 := (attainable_iff _ _).mpr (by decide)
example : ¬Realizes sample 136 := by rw [attainable_iff]; decide
example : ¬Realizes sample 109 := by rw [attainable_iff]; decide

private def uk : Key := ⟨"A","1","GBP"⟩
private def ca : Key := ⟨"B","1","CAD"⟩
example : visible "CAD" (fun _ => true)
    [⟨ca,"paper"⟩,⟨ca,"lab"⟩,⟨uk,"paper"⟩] = [ca] := by decide

#print axioms FraudLib.Journals.disaggregate
#print axioms FraudLib.Journals.route
#print axioms FraudLib.Journals.feasible_iff
#print axioms FraudLib.Journals.conditional_iff
#print axioms FraudLib.Journals.endpoints
#print axioms FraudLib.Journals.maxima_iff

open FraudLib.Journals
private def shared : Portfolio := ⟨[],[],[],[3,7],[],[],[]⟩
example : Feasible shared 4 6 := (feasible_iff _ _ _).mpr (by unfold Bounds; decide)
example : ¬Feasible shared 10 10 := by rw [feasible_iff]; unfold Bounds; decide
example : ceilingB shared 4 = 6 := by decide
