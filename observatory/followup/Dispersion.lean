import Init

/-! Common participants, one observation per participant, in a common unit.
The total is the concatenation of all arms in some order. Rational values
allow arbitrary precision. Each SD may use its own n or n−1 convention. -/
set_option autoImplicit false
namespace FraudLib.Dispersion

def residual (xs : List Rat) (a : Rat) := (xs.map fun x => x-a).sum
def loss (xs : List Rat) (a : Rat) := (xs.map fun x => (x-a)*(x-a)).sum

theorem shift (xs : List Rat) (a b : Rat) :
    loss xs b = loss xs a + 2*(a-b)*residual xs a + (xs.length : Rat)*((a-b)*(a-b)) := by
  induction xs with
  | nil => simp [loss, residual]; grind
  | cons x xs ih =>
    unfold loss residual at *
    simp only [List.map_cons, List.sum_cons, List.length_cons, Rat.natCast_add]
    grind

theorem combine (xs ys : List Rat) (a : Rat) :
    loss (xs ++ ys) a = loss xs a + loss ys a := by
  induction xs with
  | nil => simp [loss]; grind
  | cons x xs ih =>
    unfold loss at *
    simp only [List.cons_append, List.map_cons, List.sum_cons]
    grind

structure Row where
  n : Nat
  l : Rat
  h : Rat
  s : Rat
  t : Rat

def Row.fits (r : Row) (xs : List Rat) (a : Rat) : Prop :=
  xs.length = r.n ∧ residual xs a = 0 ∧ r.l ≤ a ∧ a ≤ r.h ∧
  ∃ d v : Rat, (d = (r.n : Rat)-1 ∨ d = r.n) ∧ 0 ≤ d ∧
    0 ≤ r.s ∧ r.s ≤ v ∧ v ≤ r.t ∧ loss xs a = d*(v*v)

def low (r : Row) : Rat := ((r.n : Rat)-1)*(r.s*r.s)
def high (r : Row) : Rat := (r.n : Rat)*(r.t*r.t)
def gap (r u : Row) : Rat :=
  if u.h ≤ r.l then r.l-u.h else if r.h ≤ u.l then u.l-r.h else 0
def far (r u : Row) : Rat :=
  if r.h-u.l ≤ u.h-r.l then u.h-r.l else r.h-u.l
def base (r u : Row) : Rat := low r + (r.n : Rat)*(gap r u * gap r u)
def cap (r u : Row) : Rat := high r + (r.n : Rat)*(far r u * far r u)

theorem square_mono {x y : Rat} (hx : 0 ≤ x) (h : x ≤ y) : x*x ≤ y*y := by
  have hy : 0 ≤ y := by grind
  have := Rat.mul_le_mul_of_nonneg_left h hx
  have := Rat.mul_le_mul_of_nonneg_right h hy
  grind

theorem within {r : Row} {xs : List Rat} {a : Rat} (h : r.fits xs a) :
    low r ≤ loss xs a ∧ loss xs a ≤ high r := by
  obtain ⟨_,_,_,_,d,v,hd,hd0,hs,hl,hh,he⟩ := h
  have hv : 0 ≤ v := by grind
  have h₁ : (r.n : Rat)-1 ≤ d := by grind
  have h₂ : d ≤ (r.n : Rat) := by grind
  have := Rat.mul_le_mul_of_nonneg_right h₁ (Rat.mul_nonneg hs hs)
  have := Rat.mul_le_mul_of_nonneg_left (square_mono hs hl) hd0
  have := Rat.mul_le_mul_of_nonneg_left (square_mono hv hh) hd0
  have := Rat.mul_le_mul_of_nonneg_right h₂ (Rat.mul_nonneg (by grind : 0 ≤ r.t) (by grind : 0 ≤ r.t))
  unfold low high
  grind

theorem distance {r u : Row} {a b : Rat} (ha : r.l ≤ a) (ha' : a ≤ r.h)
    (hb : u.l ≤ b) (hb' : b ≤ u.h) :
    gap r u * gap r u ≤ (a-b)*(a-b) ∧ (a-b)*(a-b) ≤ far r u * far r u := by
  have hg : 0 ≤ gap r u := by unfold gap; split <;> grind
  rcases (Rat.le_total : b ≤ a ∨ a ≤ b) with h|h
  · have hl : gap r u ≤ a-b := by unfold gap; split <;> grind
    have hu : a-b ≤ far r u := by unfold far; split <;> grind
    exact ⟨square_mono hg hl, square_mono (by grind) hu⟩
  · have hl : gap r u ≤ b-a := by unfold gap; split <;> grind
    have hu : b-a ≤ far r u := by unfold far; split <;> grind
    have := square_mono hg hl
    have := square_mono (by grind) hu
    grind

theorem transport {r u : Row} {xs : List Rat} {a b : Rat}
    (h : r.fits xs a) (hb : u.l ≤ b) (hb' : b ≤ u.h) :
    base r u ≤ loss xs b ∧ loss xs b ≤ cap r u := by
  have hw := within h
  obtain ⟨hn,hz,ha,ha',_⟩ := h
  have ⟨hl,hu⟩ := distance ha ha' hb hb'
  have := Rat.mul_le_mul_of_nonneg_left hl (Rat.natCast_nonneg (a := r.n))
  have := Rat.mul_le_mul_of_nonneg_left hu (Rat.natCast_nonneg (a := r.n))
  rw [shift xs a b, hz, hn]
  unfold base cap
  grind

inductive Groups : List Row → List Rat → Prop
  | nil : Groups [] []
  | cons {r rs xs ys a} : Row.fits r xs a → Groups rs ys → Groups (r :: rs) (xs ++ ys)

def Explains (rs : List Row) (u : Row) : Prop :=
  ∃ xs b, Groups rs xs ∧ u.fits xs b

def lower (rs : List Row) (u : Row) := (rs.map fun r => base r u).sum
def upper (rs : List Row) (u : Row) := (rs.map fun r => cap r u).sum

theorem enclose {rs : List Row} {xs : List Rat} {u : Row} {b : Rat}
    (g : Groups rs xs) (hb : u.l ≤ b) (hb' : b ≤ u.h) :
    lower rs u ≤ loss xs b ∧ loss xs b ≤ upper rs u := by
  induction g with
  | nil => simp [lower, upper, loss]
  | cons fit _ ih =>
    have := transport fit hb hb'
    rw [combine]
    unfold lower upper at *
    simp only [List.map_cons, List.sum_cons]
    grind

theorem necessary {rs : List Row} {u : Row} (h : Explains rs u) :
    lower rs u ≤ high u ∧ low u ≤ upper rs u := by
  obtain ⟨xs,b,g,f⟩ := h
  have := enclose g f.2.2.1 f.2.2.2.1
  have := within f
  grind

theorem impossible {rs : List Row} {u : Row}
    (h : high u < lower rs u ∨ upper rs u < low u) : ¬ Explains rs u := by
  intro e
  have := necessary e
  grind

/-- Inputs in hundredths of a year, with explicit closed half-widths. -/
def reading (n : Nat) (a s da ds : Rat) : Row :=
  ⟨n, (a-da)/100, (a+da)/100, (s-ds)/100, (s+ds)/100⟩

theorem high₁ : ¬ Explains
    [reading 301 5264 1368 50 50, reading 299 5426 1233 50 50]
    (reading 600 5345 130400 50 50) := by
  apply impossible
  right
  decide +kernel

theorem high₂ : ¬ Explains
    [reading 75 5710 930 50 50, reading 80 5550 890 50 50]
    (reading 155 5630 9100 50 50) := by
  apply impossible
  right
  decide +kernel

theorem low₁ : ¬ Explains
    [reading 5 5800 600 50 50, reading 4 5800 600 50 50, reading 13 3100 700 50 50,
     reading 7 5900 600 50 50, reading 14 3500 600 50 50]
    (reading 43 4300 600 50 50) := by
  apply impossible
  left
  decide +kernel

theorem low₂ : ¬ Explains
    [reading 129 5590 19 5 (1/2), reading 122 5710 15 5 (1/2)]
    (reading 251 5645 18 (1/2) (1/2)) := by
  apply impossible
  left
  decide +kernel

theorem nested : ¬ Explains
    [reading 55 5410 1290 50 50, reading 46 4600 5120 50 50]
    (reading 101 5280 1260 50 50) := by
  apply impossible
  left
  decide +kernel

theorem thirdArm : ¬ Explains
    [reading 52 4030 1218 5 (1/2), reading 51 3852 1408 (1/2) (1/2),
     reading 51 3765 216 (1/2) (1/2)] (reading 154 3765 1332 (1/2) (1/2)) := by
  apply impossible
  right
  decide +kernel

end FraudLib.Dispersion
