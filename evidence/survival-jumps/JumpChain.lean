import Std

set_option autoImplicit false
namespace FraudLib.JumpChain

/-- Positive exact nontrivial surviving fraction a/b at a tied event time. -/
structure Jump where
  a : Nat
  b : Nat
  apos : 0 < a
  alt : a < b

def Fits (N R : Nat) : List Jump → List Nat → Prop
  | [], [] => R ≤ N
  | j :: js, k :: ks =>
    1 ≤ k ∧ j.b * k ≤ N ∧ Fits (j.a * k) R js ks
  | _, _ => False

/-- Coordinatewise comparison, also requiring equal lengths. -/
def Below : List Nat → List Nat → Prop
  | [], [] => True
  | x :: xs, y :: ys => x ≤ y ∧ Below xs ys
  | _, _ => False

def forward (N : Nat) : List Jump → List Nat
  | [] => []
  | j :: js => let k := N / j.b; k :: forward (j.a * k) js

def ceilingPos (a m : Nat) : Nat := max 1 ((m+a-1)/a)

/-- Minimum initial risk and a least multiplier witness, computed from the end. -/
def backward (R : Nat) : List Jump → Nat × List Nat
  | [] => (R, [])
  | j :: js =>
    let tail := backward R js
    let k := ceilingPos j.a tail.1
    (j.b*k, k :: tail.2)

/-- Censor-only intervals before each tied event and after the final event. -/
def censors (N R : Nat) : List Jump → List Nat → Nat
  | [], [] => N-R
  | j :: js, k :: ks => N-j.b*k + censors (j.a*k) R js ks
  | _, _ => 0

def events : List Jump → List Nat → Nat
  | j :: js, k :: ks => (j.b-j.a)*k + events js ks
  | _, _ => 0

theorem fits_mono {N M R : Nat} {js : List Jump} {ks : List Nat}
    (h : Fits N R js ks) (hNM : N ≤ M) : Fits M R js ks := by
  cases js <;> cases ks <;> simp [Fits] at *
  · omega
  · exact ⟨h.1, Nat.le_trans h.2.1 hNM, h.2.2⟩

theorem ceiling_spec {a m k : Nat} (ha : 0 < a) :
    ceilingPos a m ≤ k ↔ 1 ≤ k ∧ m ≤ a*k := by
  unfold ceilingPos
  have h : (m+a-1)/a < k+1 ↔ m+a-1 < (k+1)*a := Nat.div_lt_iff_lt_mul ha
  rw [Nat.add_mul, Nat.one_mul, Nat.mul_comm k a] at h
  omega

theorem forward_extremal {N R : Nat} {js : List Jump} {ks : List Nat}
    (h : Fits N R js ks) :
    Fits N R js (forward N js) ∧ Below ks (forward N js) := by
  induction js generalizing N ks with
  | nil =>
    cases ks <;> simp [Fits,forward,Below] at *
    exact h
  | cons j js ih =>
    cases ks with
    | nil => simp [Fits] at h
    | cons k ks =>
      simp only [Fits] at h
      have hb : 0 < j.b := Nat.lt_trans j.apos j.alt
      have hk : k ≤ N / j.b :=
        (Nat.le_div_iff_mul_le hb).mpr (by simpa [Nat.mul_comm] using h.2.1)
      have htail := fits_mono h.2.2 (Nat.mul_le_mul_left j.a hk)
      obtain ⟨hf, hle⟩ := ih htail
      have hf1 : j.b * (N / j.b) ≤ N := by
        rw [Nat.mul_comm]
        exact Nat.div_mul_le_self N j.b
      exact ⟨⟨Nat.le_trans h.1 hk,hf1,hf⟩,hk,hle⟩

theorem backward_attain (R : Nat) (js : List Jump) :
    Fits (backward R js).1 R js (backward R js).2 := by
  induction js with
  | nil => simp [backward,Fits]
  | cons j js ih =>
    have h := (ceiling_spec (a := j.a) (m := (backward R js).1)
      (k := ceilingPos j.a (backward R js).1) j.apos).mp (Nat.le_refl _)
    simp only [backward,Fits]
    exact ⟨h.1,Nat.le_refl _,fits_mono ih h.2⟩

theorem backward_extremal {N R : Nat} {js : List Jump} {ks : List Nat}
    (h : Fits N R js ks) :
    (backward R js).1 ≤ N ∧ Below (backward R js).2 ks := by
  induction js generalizing N ks with
  | nil =>
    cases ks <;> simp [Fits,backward,Below] at *
    exact h
  | cons j js ih =>
    cases ks with
    | nil => simp [Fits] at h
    | cons k ks =>
      simp only [Fits] at h
      obtain ⟨hc,ht⟩ := ih h.2.2
      have hk := (ceiling_spec j.apos).mpr ⟨h.1,hc⟩
      exact ⟨Nat.le_trans (Nat.mul_le_mul_left j.b hk) h.2.1,hk,ht⟩

theorem feasible_iff (N R : Nat) (js : List Jump) :
    (∃ ks, Fits N R js ks) ↔ (backward R js).1 ≤ N := by
  constructor
  · rintro ⟨ks,h⟩
    exact (backward_extremal h).1
  · intro h
    exact ⟨(backward R js).2,fits_mono (backward_attain R js) h⟩

theorem feasible_forward_iff (N R : Nat) (js : List Jump) :
    (∃ ks, Fits N R js ks) ↔ Fits N R js (forward N js) := by
  constructor
  · rintro ⟨ks,h⟩
    exact (forward_extremal h).1
  · intro h
    exact ⟨_,h⟩

theorem events_mono {js : List Jump} {xs ys : List Nat} (h : Below xs ys) :
    events js xs ≤ events js ys := by
  induction js generalizing xs ys with
  | nil => simp [events]
  | cons j js ih =>
    cases xs <;> cases ys <;> simp [Below,events] at *
    exact Nat.add_le_add (Nat.mul_le_mul_left _ h.1) (ih h.2)

theorem events_bound {N R : Nat} {js : List Jump} {ks : List Nat}
    (h : Fits N R js ks) : R + events js ks ≤ N := by
  induction js generalizing N ks with
  | nil =>
    cases ks <;> simp [Fits,events] at *
    exact h
  | cons j js ih =>
    cases ks with
    | nil => simp [Fits] at h
    | cons k ks =>
      simp only [Fits] at h
      have ht := ih h.2.2
      have he : (j.b-j.a)*k + j.a*k = j.b*k := by
        rw [← Nat.add_mul, Nat.sub_add_cancel (Nat.le_of_lt j.alt)]
      simp only [events]
      omega

/-- Constructive gap accounting: use N-b*k censors, then (b-a)*k tied events,
then recurse from a*k. The last gap is N-R. -/
theorem conservation {N R : Nat} {js : List Jump} {ks : List Nat}
    (h : Fits N R js ks) : censors N R js ks + events js ks + R = N := by
  induction js generalizing N ks with
  | nil =>
    cases ks <;> simp [Fits,censors,events] at *
    omega
  | cons j js ih =>
    cases ks with
    | nil => simp [Fits] at h
    | cons k ks =>
      simp only [Fits] at h
      have ht := ih h.2.2
      have he : (j.b-j.a)*k + j.a*k = j.b*k := by
        rw [← Nat.add_mul, Nat.sub_add_cancel (Nat.le_of_lt j.alt)]
      simp only [censors,events]
      omega

/-- Sharp endpoints, not a claim of interval saturation of event counts. -/
theorem sharp_bounds {N R : Nat} {js : List Jump} {ks : List Nat}
    (h : Fits N R js ks) :
    Fits N R js (backward R js).2 ∧ Fits N R js (forward N js) ∧
      events js (backward R js).2 ≤ events js ks ∧
      events js ks ≤ events js (forward N js) := by
  obtain ⟨hcap,hlo⟩ := backward_extremal h
  obtain ⟨hf,hhi⟩ := forward_extremal h
  exact ⟨fits_mono (backward_attain R js) hcap,hf,events_mono hlo,events_mono hhi⟩

/-- Censor totals at the two attaining histories, by conservation of risk. -/
theorem sharp_censors {N R : Nat} {js : List Jump} {ks : List Nat}
    (h : Fits N R js ks) :
    N-R-events js (forward N js) ≤ N-R-events js ks ∧
    N-R-events js ks ≤ N-R-events js (backward R js).2 := by
  obtain ⟨_,_,hlo,hhi⟩ := sharp_bounds h
  omega

def half : Jump := ⟨1,2,by decide,by decide⟩
def twoThirds : Jump := ⟨2,3,by decide,by decide⟩
def third : Jump := ⟨1,3,by decide,by decide⟩

theorem individuallyNotTogether :
    Fits 3 0 [half] [1] ∧ Fits 3 0 [twoThirds] [1] ∧
    ¬ (∃ ks, Fits 3 0 [half,twoThirds] ks) := by
  refine ⟨by simp [Fits,half],by simp [Fits,twoThirds],?_⟩
  rw [feasible_iff]
  change ¬ 6 ≤ 3
  decide

theorem gapBetweenExtrema :
    Fits 6 0 [third] [1] ∧ Fits 6 0 [third] [2] ∧
    ¬ (∃ ks, Fits 6 0 [third] ks ∧ events [third] ks = 3) := by
  refine ⟨by simp [Fits,third],by simp [Fits,third],?_⟩
  rintro ⟨ks,h,he⟩
  cases ks with
  | nil => simp [Fits] at h
  | cons k ks =>
    cases ks with
    | nil =>
      change 2*k+0=3 at he
      omega
    | cons x xs => simp [Fits] at h

end FraudLib.JumpChain
