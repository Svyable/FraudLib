import FraudLib.WithheldFigure

/-! Compare `figureLimits` with direct enumeration at every place of every
hierarchy of up to three invented reports. Run from the repository root after
`lake build`: `lake env lean --run evidence/withheld-figure/Enumerate.lean`.
This tests the definitions, separately from the kernel-checked proofs. -/

open FraudLib.NestedTotals

def range (a b : Int) : List Int :=
  (List.range (b - a + 1).toNat).map (fun (i : Nat) => a + Int.ofNat i)

/-- Every assignment that fits, by enumeration. Uses no computed limits. -/
def fitting : Forest → List Counts
  | .nil => [.nil]
  | .cons r parts rest =>
      let below := fitting parts
      let after := fitting rest
      (range r.lo r.hi).flatMap fun v =>
        let ok := match parts with
          | .nil => below
          | _ => below.filter (fun b => b.total == v)
        ok.flatMap fun b => after.map fun c => .cons v b c

def places : Forest → List Place
  | .nil => []
  | .cons _ parts rest =>
      .here :: ((places parts).map .inside ++ (places rest).map .beside)

def reports : List Report := [⟨"", 0, 0⟩, ⟨"", 0, 2⟩, ⟨"", 1, 1⟩, ⟨"", 2, 3⟩, ⟨"", -1, 1⟩, ⟨"", 0, 4⟩]

partial def hierarchies (n : Nat) : List Forest :=
  if n = 0 then [.nil] else
  (List.range n).flatMap fun k => (hierarchies k).flatMap fun p =>
    (hierarchies (n - 1 - k)).flatMap fun q => reports.map fun r => .cons r p q

def agrees (f : Forest) (xs : List Counts) (p : Place) : Bool :=
  let (a, b) := figureLimits f p
  let seen := (xs.map (fun x => x.at p)).eraseDups
  seen.all (fun v => decide (a ≤ v ∧ v ≤ b)) && Int.ofNat seen.length == b - a + 1

def main : IO Unit := do
  let mut wrong := 0
  for n in [1, 2, 3] do
    let mut compared := 0
    for f in hierarchies n do
      let xs := fitting f
      unless xs.isEmpty do
        for p in places f do
          compared := compared + 1
          unless agrees f xs p do wrong := wrong + 1
    IO.println s!"{n} reports: {compared} figures compared, {wrong} disagreements so far"
  if wrong ≠ 0 then throw (IO.userError "the limits disagree with enumeration")
