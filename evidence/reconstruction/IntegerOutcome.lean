import Init

/-! An additional conditional test. Both regressions use the same 861
integer outcomes. Subtract a common integer from every outcome so the
nine mask-reference observations sum to r in [0,8]. This leaves contrasts
and residuals unchanged. Group sums can be negative. -/
namespace FraudLib.IntegerOutcome
set_option autoImplicit false
set_option maxHeartbeats 4000000

/-- k is the printed signed coefficient in hundredths. -/
def coef (n g r k : Int) : Prop :=
  (2*k-1)*9*n ≤ 200*(9*g-n*r) ∧ 200*(9*g-n*r) ≤ (2*k+1)*9*n

/-- Product of group sizes times the within-group sum of squares. -/
def rss (i j k l a b c x r q : Int) : Int :=
  i*j*k*l*9*q - j*k*l*9*(a*a) - i*k*l*9*(b*b) -
  i*j*l*9*(c*c) - i*j*k*9*(x*x) - i*j*k*l*(r*r)

/-- v is the absolute printed t in hundredths. With D the product
of the group sizes and W = D·RSS, this clears the denominators in
t² = 856·(9g−nr)² / (9n(n+9)·RSS). -/
def ratio (D W n g r v : Int) : Prop :=
  (2*v-1)*(2*v-1)*9*n*(n+9)*W ≤ 40000*856*D*((9*g-n*r)*(9*g-n*r)) ∧
  40000*856*D*((9*g-n*r)*(9*g-n*r)) ≤ (2*v+1)*(2*v+1)*9*n*(n+9)*W

theorem squareEven (x : Int) : (x*x)%2 = x%2 := by
  rw [Int.mul_emod]
  have h : x%2 = 0 ∨ x%2 = 1 := by omega
  rcases h with h | h <;> rw [h] <;> decide

theorem parity (xs : List Int) : (xs.map (fun x => x*x)).sum % 2 = xs.sum % 2 := by
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    simp only [List.map_cons, List.sum_cons]
    have := squareEven a
    omega

/-- Only three of the four t ratios are needed in the mask fit. -/
theorem mask {a b c x r q : Int} (norm : 0 ≤ r ∧ r < 9)
    (ha : coef 630 a r (-105)) (hb : coef 161 b r (-85))
    (hc : coef 45 c r (-91)) (hx : coef 16 x r (-93))
    (pa : q%2 = (a+b+c+x+r)%2)
    (ta : ratio (630*161*45*16*9) (rss 630 161 45 16 a b c x r q) 630 a r 325)
    (tb : ratio (630*161*45*16*9) (rss 630 161 45 16 a b c x r q) 161 b r 258)
    (tc : ratio (630*161*45*16*9) (rss 630 161 45 16 a b c x r q) 45 c r 258) :
    a+b+c+x+r = -379 ∧ q = 981 := by
  unfold coef at ha hb hc hx
  have hr : r = 5 := by
    have : r = 0 ∨ r = 1 ∨ r = 2 ∨ r = 3 ∨ r = 4 ∨ r = 5 ∨ r = 6 ∨ r = 7 ∨ r = 8 := by omega
    rcases this with h|h|h|h|h|h|h|h|h <;> omega
  subst r
  have ec : c = -16 := by omega
  have ex : x = -6 := by omega
  subst c x
  have ea : a = -314 ∨ a = -313 ∨ a = -312 ∨ a = -311 ∨ a = -310 ∨ a = -309 := by omega
  have eb : b = -48 ∨ b = -47 := by omega
  unfold ratio rss at ta tb tc
  rcases ea with h|h|h|h|h|h <;> subst a <;> rcases eb with h|h <;> subst b <;> omega

/-- After normalizing via the mask partition the same two moments
cannot hold for the other set of four coefficients and two t ratios. -/
theorem wash {a b c x r q : Int} (total : a+b+c+x+r = -379) (sq : q = 981)
    (ha : coef 636 a r (-117)) (hb : coef 177 b r (-99))
    (hc : coef 28 c r (-95)) (hx : coef 11 x r (-67))
    (ta : ratio (636*177*28*11*9) (rss 636 177 28 11 a b c x r q) 636 a r 361)
    (tb : ratio (636*177*28*11*9) (rss 636 177 28 11 a b c x r q) 177 b r 300) :
    False := by
  unfold coef at ha hb hc hx
  have hr : r = 6 := by omega
  subst r q
  have ec : c = -8 := by omega
  have ex : x = 0 := by omega
  subst c x
  have eb : b = -58 ∨ b = -57 := by omega
  unfold ratio rss at ta tb
  rcases eb with h|h <;> subst b
  · have ea : a = -319 := by omega
    subst a
    omega
  · have ea : a = -320 := by omega
    subst a
    omega

theorem conflict {xs : List Int} {a b c x r A B C X R q : Int}
    (norm : 0 ≤ r ∧ r < 9) (sq : (xs.map (fun z => z*z)).sum = q)
    (tot : xs.sum = a+b+c+x+r) (other : xs.sum = A+B+C+X+R)
    (ha : coef 630 a r (-105)) (hb : coef 161 b r (-85))
    (hc : coef 45 c r (-91)) (hx : coef 16 x r (-93))
    (ta : ratio (630*161*45*16*9) (rss 630 161 45 16 a b c x r q) 630 a r 325)
    (tb : ratio (630*161*45*16*9) (rss 630 161 45 16 a b c x r q) 161 b r 258)
    (tc : ratio (630*161*45*16*9) (rss 630 161 45 16 a b c x r q) 45 c r 258)
    (hA : coef 636 A R (-117)) (hB : coef 177 B R (-99))
    (hC : coef 28 C R (-95)) (hX : coef 11 X R (-67))
    (tA : ratio (636*177*28*11*9) (rss 636 177 28 11 A B C X R q) 636 A R 361)
    (tB : ratio (636*177*28*11*9) (rss 636 177 28 11 A B C X R q) 177 B R 300) :
    False := by
  have p := parity xs
  rw [sq, tot] at p
  obtain ⟨s,t⟩ := mask norm ha hb hc hx p ta tb tc
  exact wash (other.symm.trans (tot.trans s)) t hA hB hC hX tA tB

end FraudLib.IntegerOutcome
