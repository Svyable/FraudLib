import IntegerFloor
open FraudLib.IntegerFloor
set_option autoImplicit false

def radius (m b k : Int) := max (b*(2*k+1)-2*m+1) (2*m+1-b*(2*k+1))

def flagCell (m b r c : Int) : Bool :=
  let h := radius m b (m/b)
  decide (c*c*h*h + b*b*(2*r+1)*(2*r+1) < b*b*c*c)

theorem soundCell (xs : List Int) (n m b r c : Int)
    (size : (xs.length : Int) = n) (hn : 0 < n)
    (flag : flagCell m b r c = true)
    (lo : (2*m-1)*n ≤ 2*b*xs.sum) (hi : 2*b*xs.sum ≤ (2*m+1)*n)
    (sd : 4*c*c*(n*ss xs-xs.sum*xs.sum) ≤ (2*r+1)*(2*r+1)*n*n) : False := by
  simp only [flagCell, decide_eq_true_eq] at flag
  refine exclude xs n (m/b) m b r c (radius m b (m/b)) size hn ?_ ?_ flag lo hi sd
  · unfold radius
    omega
  · unfold radius
    omega

theorem lateCount (xs : List Int) (n : Int)
    (size : (xs.length : Int) = n) (hn : 0 < n)
    (lo : 7879*n ≤ 200*xs.sum) (hi : 200*xs.sum ≤ 7881*n)
    (sd : 40000*(n*ss xs-xs.sum*xs.sum) ≤ 8281*n*n) : False := by
  exact soundCell xs n 3940 100 45 100 size hn (by decide) lo hi sd

def main (args : List String) : IO Unit := do
  let input ← IO.FS.readFile (args.headD "cells.txt")
  let mut total := 0
  let mut hits := 0
  for row in input.trimAscii.toString.splitOn "\n" do
    match (row.splitOn " ").map String.toInt? with
    | [some m, some b, some r, some c] =>
      let result := flagCell m b r c
      if result then hits := hits + 1
      total := total + 1
      IO.println (if result then "1" else "0")
    | _ => throw (IO.userError "invalid cell")
  IO.eprintln s!"Lean checked {total} conditional pairs, {hits} below floor"
