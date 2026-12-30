import Std

set_option autoImplicit false
namespace FraudLib.Recovery

/- At a common landmark, a = living at last contact, d = deaths,
e = first PFS events, o = OS at risk, r = PFS at risk,
k = subsequent first events, l = living with follow-up beyond the landmark.
u, v, w count people with follow-up beyond it, respectively censored
event-free, alive after progression, and dead by end of follow-up.
x, y split subsequent first events among the latter two groups. -/
def Feasible (a d e o r k l : Nat) : Prop :=
  d ≤ e ∧ e ≤ a+d ∧ ∃ u v w x y : Nat,
    u+e ≤ a+d ∧ v+d ≤ e ∧ w ≤ d ∧ u+v = l ∧ l+w = o ∧
    u+k = r ∧ x ≤ v ∧ y ≤ w ∧ x+y = k

def lower (o d r k : Nat) := max (o-d) (r-k)
def upper (a d e o r k : Nat) := min o (min a (r-k+(e-d)))

variable {a d e o r k l : Nat}

/-- Sharp identified interval for an aligned two-column aggregate table. -/
theorem feasible_iff :
    Feasible a d e o r k l ↔
    d ≤ e ∧ e ≤ a+d ∧ k ≤ r ∧ r ≤ o ∧ r-k+e ≤ a+d ∧
    lower o d r k ≤ l ∧ l ≤ upper a d e o r k := by
  unfold Feasible lower upper
  constructor
  · rintro ⟨hd, he, u, v, w, x, y, h1, h2, h3, h4, h5, h6, h7, h8, h9⟩
    omega
  · rintro ⟨hd, he, hk, hr, hc, hlo, hhi⟩
    refine ⟨hd, he, r-k, l-(r-k), o-l, min k (l-(r-k)), k-(l-(r-k)), ?_⟩
    omega

/-- The inferred late cells are unique, even when the event split is ambiguous. -/
theorem recoverCells {u v w : Nat} (hu : u+k = r) (hv : u+v = l) (hw : l+w = o) :
    u = r-k ∧ v = l-(r-k) ∧ w = o-l := by omega

/-- Only inclusion in the risk set is needed for this upper bound.
Extra cases at the exact landmark are allowed in r. -/
theorem cap {u v : Nat} (alive : l = u+v) (risk : u+k ≤ r)
    (events : v+d ≤ e) : l+k+d ≤ r+e := by omega

/-- Conservative nearest-integer rounding allowing ties in either direction. -/
def Rounded (x n pct : Nat) : Prop :=
  0 < n ∧ x ≤ n ∧ 2*pct*n ≤ 200*x+n ∧ 200*x ≤ 2*pct*n+n

theorem tenYearGap {u v : Nat} (alive : l = u+v) (risk : u+54 ≤ 243)
    (events : v+171 ≤ 316) {reported : Nat} (h : Rounded reported 360 99) :
    l ≤ 334 ∧ l+21 ≤ reported := by
  have := cap alive risk events
  unfold Rounded at h
  omega

theorem s0016Range : Feasible 360 171 316 382 243 54 l ↔ 211 ≤ l ∧ l ≤ 334 := by
  rw [feasible_iff]
  unfold lower upper
  omega

theorem s0016Fifteen : Feasible 360 171 316 239 139 13 l ↔ 126 ≤ l ∧ l ≤ 239 := by
  rw [feasible_iff]
  unfold lower upper
  omega

theorem direction :
    Rounded 322 360 89 ∧ ¬ Rounded 322 360 99 ∧
    Rounded 215 360 60 ∧ ¬ Rounded 215 360 50 := by
  unfold Rounded
  decide

theorem shareConflict : ¬ ∃ n, Rounded 262 n 83 ∧ Rounded 41 n 8 ∧ Rounded 13 n 2 := by
  rintro ⟨n, h1, h2, h3⟩
  unfold Rounded at h1 h2 h3
  omega

end FraudLib.Recovery
