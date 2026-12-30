import BlindSign

/-! Closed rounding checks. Mapping the printed cells to a model
is an external premise. -/
set_option autoImplicit false
namespace FraudLib.Reconstruction

/-- Events n among k subjects, reported as r tenths of one percent. -/
def percent (n k r : Int) : Prop :=
  (2*r-1)*k ≤ 2000*n ∧ 2000*n ≤ (2*r+1)*k

theorem noNumerator (n : Int) : ¬ percent n 399 16 := by
  unfold percent
  omega

theorem twoRoutes (n k : Int)
    (events : n + 19 = 50) (size : k + 1191 = 1590) :
    n = 17 + 14 ∧ k = 269 + 130 ∧
    ∀ r : Int, percent n k r ↔ r = 78 := by
  have hn : n = 31 := by omega
  have hk : k = 399 := by omega
  subst n
  subst k
  refine ⟨rfl, rfl, fun r => ?_⟩
  unfold percent
  omega

theorem secondCount (n : Int) (h : n + 1460 = 1590) :
    percent n 1590 82 ∧ ¬ percent 30 1590 82 := by
  unfold percent
  omega

/-- R² and adjusted R² in units of 1/(2000*d). Given four slopes, an
intercept and 1210 observations, adjusted R² ≤ .0195 rules out R² ≥ .215. -/
theorem adjusted {R A d : Int} (hd : 0 < d)
    (model : 1205*(2000*d-A) = 1209*(2000*d-R))
    (hi : A ≤ 39*d) : R < 430*d := by
  omega

/-- Coefficient and t-statistic in arbitrary integer coordinates, with
positive rescaling of the zero-null relation estimate = t * standard error. -/
theorem opposite {b t s d : Int} (hb : 0 < b) (ht : t < 0) (hs : 0 < s)
    (hd : 0 < d) : b*d ≠ t*s := by
  have hp := Int.mul_pos hb hd
  have hn := Int.mul_neg_of_neg_of_pos ht hs
  omega

/-- Each pair is (printed tenths, unrounded score in units of 1/(20*d)). -/
def agrees (d : Int) (p : Int × Int) : Prop :=
  (2*p.1-1)*d ≤ p.2 ∧ p.2 ≤ (2*p.1+1)*d

def centers (ps : List (Int × Int)) := (ps.map Prod.fst).sum
def total (ps : List (Int × Int)) := (ps.map Prod.snd).sum

theorem aggregate (d : Int) (ps : List (Int × Int))
    (h : ∀ p ∈ ps, agrees d p) :
    (2*centers ps - ps.length)*d ≤ total ps ∧
    total ps ≤ (2*centers ps + ps.length)*d := by
  induction ps with
  | nil => simp [centers, total]
  | cons p ps ih =>
    have hp := h p (by simp)
    have hs := ih (fun q hq => h q (by simp [hq]))
    unfold agrees at hp
    simp only [centers, total, List.map_cons, List.sum_cons, List.length_cons,
      Int.natCast_succ, Int.mul_add, Int.sub_mul, Int.add_mul, Int.one_mul] at hs hp ⊢
    omega

def meanBox (d v m : Int) : Prop :=
  19*(2*m-1)*d ≤ v ∧ v ≤ 19*(2*m+1)*d

/-- Component rounding alone restricts the change to [-4,72]/380 points.
Both reported aggregate cells are individually disjoint from the row bounds. -/
theorem contrast {d : Int} (hd : 0 < d) (ps qs : List (Int × Int))
    (h : ∀ p ∈ ps, agrees d p) (k : ∀ q ∈ qs, agrees d q)
    (n : ps.length = 19) (m : qs.length = 19)
    (s : centers ps = 8920) (t : centers qs = 8937) :
    ¬ meanBox d (total ps) 468 ∧ ¬ meanBox d (total qs) 472 ∧
    -4*d ≤ total qs - total ps ∧ total qs - total ps ≤ 72*d := by
  have a := aggregate d ps h
  have b := aggregate d qs k
  rw [n,s] at a
  rw [m,t] at b
  change 17821*d ≤ total ps ∧ total ps ≤ 17859*d at a
  change 17855*d ≤ total qs ∧ total qs ≤ 17893*d at b
  change ¬ (17765*d ≤ total ps ∧ total ps ≤ 17803*d) ∧
    ¬ (17917*d ≤ total qs ∧ total qs ≤ 17955*d) ∧ _
  omega

end FraudLib.Reconstruction
