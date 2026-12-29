import Std
set_option autoImplicit false
set_option maxRecDepth 12000
set_option maxHeartbeats 4000000
namespace FraudLib.Snapshot

def medicine : List (Nat × Nat) := [(185, 641683), (418, 546171), (384, 372457), (650, 348221), (158, 298768), (355, 278695), (157, 213984), (160, 201208), (97, 184918), (104, 163620), (100, 157623), (160, 157594), (59, 152962), (104, 152317), (93, 131427), (80, 119399), (74, 116382), (167, 112306), (136, 110739), (72, 102779), (136, 98790), (183, 97824), (58, 95868), (153, 91568), (186, 77436), (120, 76855), (161, 74966), (50, 69689), (29, 60867), (30, 56881), (44, 51955), (10, 49582), (19, 39027), (8, 34512), (18, 32197), (16, 30305), (12, 29141), (20, 25712), (14, 23693), (5, 13673), (0, 12551), (2, 9918)]
theorem medicineValid : medicine.all (fun p => decide (0 < p.2 ∧ p.1 ≤ p.2)) = true := by decide +kernel
theorem medicineMax : (186, 77436) ∈ medicine ∧ medicine.all (fun p => decide (p.1 * 77436 ≤ 186 * p.2)) = true := by decide +kernel
theorem worldSum : (medicine.map Prod.fst).sum = 4987 ∧ (medicine.map Prod.snd).sum = 5716263 := by decide +kernel
theorem volumeMax : (650,348221) ∈ medicine ∧ medicine.all (fun p => decide (p.1 ≤ 650)) = true := by decide +kernel
def selectedUS : List (Nat × Nat) := [(21, 55450), (11, 32859), (14, 27872), (21, 24010), (13, 23373), (3, 22671), (13, 22515), (13, 20144), (6, 18532), (7, 18501), (1, 18304), (7, 17313), (15, 16680), (10, 16345), (10, 16046), (5, 15281), (13, 14669), (5, 14526), (9, 14204), (3, 13981), (8, 13835), (10, 12656), (6, 12598), (3, 12570), (4, 12514), (4, 12361), (9, 11900), (2, 11192), (3, 11063), (3, 11055), (6, 10481), (6, 10319), (9, 10310), (1, 9884), (7, 8905), (11, 8726), (7, 8638), (2, 8388), (7, 8351), (5, 8246), (3, 7846), (2, 7714), (5, 7435), (4, 7359), (4, 7356), (6, 7059), (4, 6946), (3, 6848), (0, 6816), (1, 6785), (7, 6661), (1, 6638), (4, 6314), (3, 6265), (0, 6122), (3, 6112), (1, 5790), (9, 5785), (2, 5348), (3, 5233), (6, 5153), (3, 5122), (0, 5100), (2, 5044)]
theorem selectedUSValid : selectedUS.all (fun p => decide (0 < p.2 ∧ p.1 ≤ p.2)) = true := by decide +kernel
theorem selectedUSMax : (9, 5785) ∈ selectedUS ∧ selectedUS.all (fun p => decide (p.1 * 5785 ≤ 9 * p.2)) = true := by decide +kernel
def selectedCA : List (Nat × Nat) := [(12, 31957), (10, 15937), (2, 11910), (8, 11347), (4, 10578), (3, 10489), (6, 9109), (2, 8776), (6, 8074), (1, 5555), (1, 5377)]
theorem selectedCAValid : selectedCA.all (fun p => decide (0 < p.2 ∧ p.1 ≤ p.2)) = true := by decide +kernel
theorem selectedCAMax : (6, 8074) ∈ selectedCA ∧ selectedCA.all (fun p => decide (p.1 * 8074 ≤ 6 * p.2)) = true := by decide +kernel
def selectedAU : List (Nat × Nat) := [(6, 19348), (9, 18764), (7, 15348), (7, 13243), (5, 12352), (8, 7662), (1, 6084)]
theorem selectedAUValid : selectedAU.all (fun p => decide (0 < p.2 ∧ p.1 ≤ p.2)) = true := by decide +kernel
theorem selectedAUMax : (8, 7662) ∈ selectedAU ∧ selectedAU.all (fun p => decide (p.1 * 7662 ≤ 8 * p.2)) = true := by decide +kernel
def selectedGB : List (Nat × Nat) := [(11, 23336), (10, 17106), (12, 16937), (13, 15946), (0, 10061), (3, 9473), (0, 9175), (4, 7807), (1, 6945), (2, 6232), (6, 6115), (5, 5949), (3, 5929), (2, 5689), (10, 5563), (2, 5395), (2, 5270)]
theorem selectedGBValid : selectedGB.all (fun p => decide (0 < p.2 ∧ p.1 ≤ p.2)) = true := by decide +kernel
theorem selectedGBMax : (10, 5563) ∈ selectedGB ∧ selectedGB.all (fun p => decide (p.1 * 5563 ≤ 10 * p.2)) = true := by decide +kernel
def marks : List (Bool × Bool) := [(false, false), (true, true), (true, false), (false, false), (false, false), (false, false), (true, false), (true, false), (true, false), (true, false), (false, false), (false, false), (true, true), (true, true), (true, true), (false, false), (true, false), (true, false), (false, false), (true, true), (false, false), (true, false), (true, false), (false, false), (false, false), (true, false), (false, false), (true, false), (false, true), (true, true), (true, true), (true, true), (false, false), (false, false), (false, false), (true, true), (true, true), (false, false), (false, false), (false, false), (false, false), (false, false), (false, false), (false, false), (true, true), (false, false), (true, true), (true, true), (true, true), (false, false), (true, true), (false, false), (false, false), (true, true), (true, true), (false, false), (false, false), (true, true), (false, false), (true, true), (true, true), (false, false), (false, false), (true, true), (true, true), (true, true), (false, false), (true, true), (false, false), (true, true), (true, true), (true, true), (false, true), (true, true)]
theorem noticePartition : marks.length = 74 ∧ (marks.filter (fun p => p.1 && p.2)).length = 28 ∧ (marks.filter (fun p => p.1 && !p.2)).length = 11 ∧ (marks.filter (fun p => !p.1 && p.2)).length = 2 ∧ (marks.filter (fun p => !p.1 && !p.2)).length = 33 := by decide +kernel
theorem settlements : ([112500000, 10000000, 15000000] : List Nat).sum = 137500000 := by decide +kernel
theorem returns : ([20000, 20000, 16500] : List Nat).sum = 56500 := by decide +kernel
theorem funding : ([536796, 263914] : List Nat).sum = 800710 := by decide +kernel
#print axioms medicineValid
#print axioms medicineMax
#print axioms worldSum
#print axioms volumeMax
#print axioms selectedUSValid
#print axioms selectedUSMax
#print axioms selectedCAValid
#print axioms selectedCAMax
#print axioms selectedAUValid
#print axioms selectedAUMax
#print axioms selectedGBValid
#print axioms selectedGBMax
#print axioms noticePartition
#print axioms settlements
#print axioms returns
#print axioms funding
end FraudLib.Snapshot
