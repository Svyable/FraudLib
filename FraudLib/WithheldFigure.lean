import FraudLib.NestedTotals

/-!
# Withheld figures: exactly what nested reports reveal

A table may hide a figure, lose it, or print it only as a range. The figures
around it still limit what it can be. For nested reports, this module computes
the exact set of values that any one figure can take, given all the others.

**Main result** (`value_possible_iff`). The possible values of a chosen figure
are exactly the integers between two limits, found by one pass up the hierarchy
and one pass down. Every value between them occurs in a complete set of counts
that fits every report.

**Consequence** (`recoverable_iff`). The other figures reveal a hidden count
exactly when those two limits are equal. This serves two readers. A reviewer can
recover a missing number, and a data custodian can see that hiding one number
did not protect it.

Bounding suppressed cells from published totals is a classical problem in
disclosure control; see L. H. Cox, *Suppression methodology and statistical
disclosure control*, JASA 75 (1980). This is an independent proof for nested
totals, with no claim of mathematical priority. All examples are invented.
-/

set_option autoImplicit false

namespace FraudLib.NestedTotals

/-- Where a report sits: at the front, among its parts, or among its siblings. -/
inductive Place where
  | here : Place
  | inside : Place → Place
  | beside : Place → Place
  deriving Repr, DecidableEq

/-- The place exists in this hierarchy. -/
def Place.Valid : Place → Forest → Prop
  | _, .nil => False
  | .here, .cons _ _ _ => True
  | .inside p, .cons _ parts _ => p.Valid parts
  | .beside p, .cons _ _ rest => p.Valid rest

/-- The count at a place. Places that do not exist read as zero. -/
def Counts.at : Counts → Place → Int
  | .nil, _ => 0
  | .cons v _ _, .here => v
  | .cons _ below _, .inside p => below.at p
  | .cons _ _ after, .beside p => after.at p

/-- Limits on one report from itself and everything beneath it. -/
def nodeLow (r : Report) (parts : Forest) : Int :=
  if parts = .nil then r.lo else max r.lo (low parts)

def nodeHigh (r : Report) (parts : Forest) : Int :=
  if parts = .nil then r.hi else min r.hi (high parts)

/-- Limits on the count at a place when the top-level total lies in `[a, b]`. -/
def limits : Forest → Int → Int → Place → Int × Int
  | .nil, a, b, _ => (a, b)
  | .cons r parts rest, a, b, .here =>
      (max (nodeLow r parts) (a - high rest), min (nodeHigh r parts) (b - low rest))
  | .cons r parts rest, a, b, .inside p =>
      limits parts (max (nodeLow r parts) (a - high rest))
        (min (nodeHigh r parts) (b - low rest)) p
  | .cons r parts rest, a, b, .beside p =>
      limits rest (a - nodeHigh r parts) (b - nodeLow r parts) p

/-- One report's count lies within the limits from beneath it. -/
theorem node_bounds {r : Report} {parts : Forest} {v : Int} {below : Counts}
    (hl : r.lo ≤ v) (hu : v ≤ r.hi) (hs : parts ≠ .nil → v = below.total)
    (hp : Fits parts below) : nodeLow r parts ≤ v ∧ v ≤ nodeHigh r parts := by
  obtain ⟨_, lp, up⟩ := bounds_of_fits hp
  by_cases hn : parts = .nil
  · simp only [nodeLow, nodeHigh, hn, ite_true]; omega
  · have := hs hn
    simp only [nodeLow, nodeHigh, hn, ite_false]; omega

/-- Any count within those limits extends to everything beneath the report. -/
theorem node_fill {r : Report} {parts : Forest} {v : Int} (h : Sound parts)
    (hl : nodeLow r parts ≤ v) (hu : v ≤ nodeHigh r parts) :
    ∃ below, r.lo ≤ v ∧ v ≤ r.hi ∧ (parts ≠ .nil → v = below.total) ∧ Fits parts below := by
  by_cases hn : parts = .nil
  · simp only [nodeLow, nodeHigh, hn, ite_true] at hl hu
    exact ⟨.nil, hl, hu, fun k => absurd hn k, by simp [hn, Fits]⟩
  · simp only [nodeLow, nodeHigh, hn, ite_false] at hl hu
    obtain ⟨below, hb, ht⟩ := fits_of_bounds v h (by omega) (by omega)
    exact ⟨below, by omega, by omega, fun _ => ht.symm, hb⟩

/-- No assignment of counts escapes the limits. -/
theorem limits_necessary : ∀ {f : Forest} {x : Counts} {a b : Int} {p : Place},
    Fits f x → a ≤ x.total → x.total ≤ b → p.Valid f →
      (limits f a b p).1 ≤ x.at p ∧ x.at p ≤ (limits f a b p).2
  | .nil, _, _, _, p, _, _, _, hv => by cases p <;> simp [Place.Valid] at hv
  | .cons _ _ _, .nil, _, _, _, h, _, _, _ => by simp [Fits] at h
  | .cons r parts rest, .cons v below after, a, b, p, h, ha, hb, hv => by
      obtain ⟨hl, hu, hs, hp, hr⟩ := h
      obtain ⟨_, lr, ur⟩ := bounds_of_fits hr
      obtain ⟨nl, nu⟩ := node_bounds hl hu hs hp
      simp only [Counts.total] at ha hb
      cases p with
      | here => simp only [limits, Counts.at]; omega
      | inside p =>
          simp only [Place.Valid] at hv
          have hn : parts ≠ .nil := by
            intro k; subst k; cases p <;> simp [Place.Valid] at hv
          have := hs hn
          simp only [limits, Counts.at]
          exact limits_necessary hp (by omega) (by omega) hv
      | beside p =>
          simp only [Place.Valid] at hv
          simp only [limits, Counts.at]
          exact limits_necessary hr (by omega) (by omega) hv

/-- Every value within the limits occurs in a complete assignment. -/
theorem limits_sufficient : ∀ {f : Forest} {a b s : Int} {p : Place},
    Sound f → a ≤ b → a ≤ high f → low f ≤ b → p.Valid f →
      (limits f a b p).1 ≤ s → s ≤ (limits f a b p).2 →
        ∃ x, Fits f x ∧ a ≤ x.total ∧ x.total ≤ b ∧ x.at p = s
  | .nil, _, _, _, p, _, _, _, _, hv, _, _ => by cases p <;> simp [Place.Valid] at hv
  | .cons r parts rest, a, b, s, p, h, hab, hah, hlb, hv, hs1, hs2 => by
      obtain ⟨hn, hp, hr⟩ := h
      have hn' : nodeLow r parts ≤ nodeHigh r parts := hn
      have hlow : low (.cons r parts rest) = nodeLow r parts + low rest := rfl
      have hhigh : high (.cons r parts rest) = nodeHigh r parts + high rest := rfl
      have hrr := hr.low_le_high
      rw [hhigh] at hah
      rw [hlow] at hlb
      cases p with
      | here =>
          simp only [limits] at hs1 hs2
          obtain ⟨below, h1, h2, h3, h4⟩ :=
            node_fill (r := r) (v := s) hp (by omega) (by omega)
          obtain ⟨after, ha, hat⟩ :=
            fits_of_bounds (max (low rest) (a - s)) hr (by omega) (by omega)
          refine ⟨.cons s below after, ⟨h1, h2, h3, h4, ha⟩, ?_, ?_, rfl⟩ <;>
            simp only [Counts.total] <;> omega
      | inside p =>
          simp only [Place.Valid] at hv
          simp only [limits] at hs1 hs2
          have hne : parts ≠ .nil := by
            intro k; subst k; cases p <;> simp [Place.Valid] at hv
          have el : nodeLow r parts = max r.lo (low parts) := by simp [nodeLow, hne]
          have eh : nodeHigh r parts = min r.hi (high parts) := by simp [nodeHigh, hne]
          obtain ⟨below, hb, h1, h2, h3⟩ := limits_sufficient hp
            (by omega) (by omega) (by omega) hv hs1 hs2
          obtain ⟨after, ha, hat⟩ :=
            fits_of_bounds (max (low rest) (a - below.total)) hr (by omega) (by omega)
          refine ⟨.cons below.total below after,
            ⟨by omega, by omega, fun _ => rfl, hb, ha⟩, ?_, ?_, h3⟩ <;>
            simp only [Counts.total] <;> omega
      | beside p =>
          simp only [Place.Valid] at hv
          simp only [limits] at hs1 hs2
          obtain ⟨after, ha, h1, h2, h3⟩ := limits_sufficient hr
            (by omega) (by omega) (by omega) hv hs1 hs2
          obtain ⟨below, g1, g2, g3, g4⟩ :=
            node_fill (r := r) (v := max (nodeLow r parts) (a - after.total)) hp
              (by omega) (by omega)
          refine ⟨.cons _ below after, ⟨g1, g2, g3, g4, ha⟩, ?_, ?_, h3⟩ <;>
            simp only [Counts.total] <;> omega

/-- The exact limits on one figure, given every report. -/
def figureLimits (f : Forest) (p : Place) : Int × Int := limits f (low f) (high f) p

/-- **Exact range of any one figure.** When the reports are compatible, the
count at `p` can be `s` exactly when `s` lies between the two limits. -/
theorem value_possible_iff {f : Forest} {p : Place} (h : Feasible f) (hv : p.Valid f)
    (s : Int) : (∃ x, Fits f x ∧ x.at p = s) ↔
      (figureLimits f p).1 ≤ s ∧ s ≤ (figureLimits f p).2 := by
  have hs := (feasible_iff_sound f).1 h
  constructor
  · rintro ⟨x, hx, rfl⟩
    obtain ⟨_, hl, hu⟩ := bounds_of_fits hx
    exact limits_necessary hx hl hu hv
  · rintro ⟨h1, h2⟩
    have := hs.low_le_high
    obtain ⟨x, hx, _, _, he⟩ :=
      limits_sufficient hs this this this hv h1 h2
    exact ⟨x, hx, he⟩

/-- **When hiding a figure hides nothing.** All compatible counts agree at `p`
exactly when the two limits are equal. -/
theorem recoverable_iff {f : Forest} {p : Place} (h : Feasible f) (hv : p.Valid f) :
    (∀ x y, Fits f x → Fits f y → x.at p = y.at p) ↔
      (figureLimits f p).1 = (figureLimits f p).2 := by
  constructor
  · intro hall
    obtain ⟨z, hz⟩ := h
    have hr := (value_possible_iff ⟨z, hz⟩ hv (z.at p)).1 ⟨z, hz, rfl⟩
    obtain ⟨x, hx, ex⟩ := (value_possible_iff ⟨z, hz⟩ hv (figureLimits f p).1).2
      ⟨Int.le_refl _, by omega⟩
    obtain ⟨y, hy, ey⟩ := (value_possible_iff ⟨z, hz⟩ hv (figureLimits f p).2).2
      ⟨by omega, Int.le_refl _⟩
    have := hall x y hx hy
    omega
  · intro he x y hx hy
    have h1 := (value_possible_iff h hv _).1 ⟨x, hx, rfl⟩
    have h2 := (value_possible_iff h hv _).1 ⟨y, hy, rfl⟩
    omega

/-! ## Two invented tables -/

/-- 100 people in two arms. Arm A reports 60 and arm B is withheld. Within arm
B, one site reports 25 and the other is withheld. -/
def oneHidden : Forest :=
  .cons ⟨"trial", 100, 100⟩
    (.cons ⟨"arm A", 60, 60⟩ .nil
      (.cons ⟨"arm B", 0, 100⟩
        (.cons ⟨"site B1", 25, 25⟩ .nil (.cons ⟨"site B2", 0, 100⟩ .nil .nil)) .nil)) .nil

/-- Site B2, two levels below the trial total. -/
def siteB2 : Place := .inside (.beside (.inside (.beside .here)))

/-- **Withholding two nested figures protects neither.** Site B2 must be 15. -/
theorem hidden_site_recovered :
    Feasible oneHidden ∧ figureLimits oneHidden siteB2 = (15, 15) := by decide

/-- The same table with site B1 also withheld. -/
def twoHidden : Forest :=
  .cons ⟨"trial", 100, 100⟩
    (.cons ⟨"arm A", 60, 60⟩ .nil
      (.cons ⟨"arm B", 0, 100⟩
        (.cons ⟨"site B1", 0, 100⟩ .nil (.cons ⟨"site B2", 0, 100⟩ .nil .nil)) .nil)) .nil

/-- Withholding both sites leaves every value from 0 to 40 possible. -/
theorem hidden_site_protected :
    Feasible twoHidden ∧ figureLimits twoHidden siteB2 = (0, 40) := by decide

end FraudLib.NestedTotals
