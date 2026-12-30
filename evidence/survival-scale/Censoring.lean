import Std

set_option autoImplicit false
namespace FraudLib.Censoring

/-- N initial observations, R at risk, C censored, KM product P/Q.
Tied events expand into consecutive events before censorings. -/
inductive History (N : Nat) : Nat → Nat → Nat → Nat → Prop
  | start : History N N 0 1 1
  | event {r c p q} : History N (r+1) c p q →
      History N r c (p*r) (q*(r+1))
  | censor {r c p q} : History N (r+1) c p q →
      History N r (c+1) p q

variable {n r c p q : Nat}

theorem positive (h : History n r c p q) : 0 < q := by
  induction h with
  | start => decide
  | event _ ih => exact Nat.mul_pos ih (Nat.succ_pos _)
  | censor _ ih => exact ih

theorem envelope (h : History n r c p q) : n*p ≤ (r+c)*q := by
  induction h with
  | start => simp
  | @event r c p q _ ih =>
    have step : (r+1+c)*r ≤ (r+c)*(r+1) := by
      simp only [Nat.add_mul, Nat.mul_add, Nat.one_mul, Nat.mul_one]
      omega
    calc
      n*(p*r) = n*p*r := by ac_rfl
      _ ≤ (r+1+c)*q*r := Nat.mul_le_mul_right r ih
      _ = (r+1+c)*r*q := by ac_rfl
      _ ≤ (r+c)*(r+1)*q := Nat.mul_le_mul_right q step
      _ = (r+c)*(q*(r+1)) := by ac_rfl
  | @censor r c p q _ ih =>
    rw [show r+(c+1) = r+1+c by omega]
    exact ih

theorem eventPrefix (n d : Nat) (hd : d ≤ n) :
    ∃ p q, History n (n-d) 0 p q ∧ n*p = (n-d)*q := by
  induction d with
  | zero => exact ⟨1,1,.start,rfl⟩
  | succ d ih =>
    obtain ⟨p,q,h,e⟩ := ih (by omega)
    let a := n-(d+1)
    have he : n-d = a+1 := by unfold a; omega
    rw [he] at h e
    refine ⟨p*a,q*(a+1),h.event,?_⟩
    change n*(p*a) = a*(q*(a+1))
    rw [← Nat.mul_assoc, e]
    ac_rfl

theorem attain (n r c : Nat) (h : r+c ≤ n) :
    ∃ p q, History n r c p q ∧ n*p = (r+c)*q := by
  induction c generalizing r with
  | zero =>
    have he : n-(n-r) = r := by omega
    have z := eventPrefix n (n-r) (by omega)
    rw [he] at z
    exact z
  | succ c ih =>
    obtain ⟨p,q,hp,e⟩ := ih (r+1) (by omega)
    exact ⟨p,q,hp.censor,by rw [show r+(c+1) = r+1+c by omega]; exact e⟩

/-- Least integer censor count for lower threshold a/b. -/
def minimum (n r a b : Nat) : Nat := (n*a+b-1)/b - r

theorem arithmetic {a b : Nat} (hb : 0 < b) :
    minimum n r a b ≤ c ↔ n*a ≤ (r+c)*b := by
  unfold minimum
  have hd : (n*a+b-1)/b < r+c+1 ↔ n*a+b-1 < (r+c+1)*b := Nat.div_lt_iff_lt_mul hb
  rw [Nat.add_mul, Nat.one_mul] at hd
  omega

theorem necessary {a b : Nat} (hb : 0 < b) (h : History n r c p q)
    (floor : q*a ≤ p*b) : minimum n r a b ≤ c := by
  apply (arithmetic hb).mpr
  apply Nat.le_of_mul_le_mul_left _ (positive h)
  calc
    q*(n*a) = n*(q*a) := by ac_rfl
    _ ≤ n*(p*b) := Nat.mul_le_mul_left n floor
    _ = n*p*b := by ac_rfl
    _ ≤ (r+c)*q*b := Nat.mul_le_mul_right b (envelope h)
    _ = q*((r+c)*b) := by ac_rfl

theorem sharp {a b : Nat} (hn : 0 < n) (hr : r ≤ n) (hb : 0 < b)
    (ha : a ≤ b) :
    ∃ p q, History n r (minimum n r a b) p q ∧ q*a ≤ p*b := by
  have hc : minimum n r a b ≤ n-r := by
    apply (arithmetic hb).mpr
    rw [show r+(n-r)=n by omega]
    exact Nat.mul_le_mul_left n ha
  obtain ⟨p,q,h,e⟩ := attain n r (minimum n r a b) (by omega)
  refine ⟨p,q,h,?_⟩
  have hu : n*a ≤ (r+minimum n r a b)*b := (arithmetic hb).mp (Nat.le_refl _)
  apply Nat.le_of_mul_le_mul_left _ hn
  calc
    n*(q*a) = q*(n*a) := by ac_rfl
    _ ≤ q*((r+minimum n r a b)*b) := Nat.mul_le_mul_left q hu
    _ = ((r+minimum n r a b)*q)*b := by ac_rfl
    _ = n*(p*b) := by rw [← e, Nat.mul_assoc]

theorem overall : minimum 316 50 40 100 + minimum 315 24 15 100 +
    minimum 314 65 45 100 = 178 := by decide
theorem subgroup : minimum 208 31 30 100 + minimum 202 12 10 100 +
    minimum 210 42 40 100 = 83 := by decide

theorem radiotherapy : minimum 361 126 111 200 = 75 ∧
    minimum 314 48 47 200 = 26 ∧ minimum 317 103 143 200 = 124 := by decide

theorem colorectal : minimum 62 15 107 200 = 19 ∧ minimum 138 44 141 200 = 54 ∧
    minimum 63 19 155 200 = 30 ∧ minimum 138 52 169 200 = 65 := by decide

theorem nestedAge (stageTwo : Nat) : stageTwo + 92 ≠ 58 := by omega

end FraudLib.Censoring
