import FraudLib.NestedTotals

/-! Compare `findClash` with direct enumeration on every hierarchy of up to four
invented reports. Run from the repository root after `lake build`:
`lake env lean --run evidence/nested-totals/Enumerate.lean`.
This is a test of the definitions, separate from the kernel-checked proofs. -/

open FraudLib.NestedTotals
-- All feasible totals by direct enumeration; does not use low, high or findClash.
def rng (a b : Int) : List Int := (List.range (b - a + 1).toNat).map (fun (i : Nat) => a + Int.ofNat i)
def attain : Forest → List Int
  | .nil => [0]
  | .cons r p rest =>
    let below := attain p
    let after := attain rest
    let own := rng r.lo r.hi
    let own := match p with | .nil => own | _ => own.filter (fun v => below.contains v)
    (own.flatMap fun v => after.map (fun w => v + w)).eraseDups
def reports : List Report := [⟨"",0,0⟩, ⟨"",0,2⟩, ⟨"",1,1⟩, ⟨"",2,3⟩, ⟨"",2,1⟩, ⟨"",-1,1⟩]
-- every forest with exactly n reports drawn from `reports`
partial def all (n : Nat) : List Forest :=
  if n = 0 then [.nil] else
  (List.range n).flatMap fun k => (all k).flatMap fun p => (all (n-1-k)).flatMap fun q =>
    reports.map fun r => .cons r p q
def good (f : Forest) : Bool :=
  let a := attain f
  (a.isEmpty == (findClash f).isSome) &&
  (a.isEmpty || (a.all (fun v => decide (low f ≤ v ∧ v ≤ high f)) && Int.ofNat a.length == high f - low f + 1))
def main : IO Unit := do
  let mut wrong := 0
  for n in [0,1,2,3,4] do
    let fs := all n
    wrong := wrong + (fs.filter (fun f => !good f)).length
    IO.println s!"{n} reports: {fs.length} hierarchies, {(fs.filter (fun f => (attain f).isEmpty)).length} impossible, {(fs.filter (fun f => !good f)).length} disagreements"
  if wrong ≠ 0 then throw (IO.userError "the checker disagrees with enumeration")
