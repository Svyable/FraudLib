import Std

/-!
# Exact discrepancy certificates

A nonnegative attainable minimum of an explicitly supplied integer cost
over an admissible subset. This does not assert that arbitrary optimization
problems attain minima. The product rule requires independent choices and
additive costs. Intersecting constraints on a shared choice generally give
a maximum lower bound rather than an additive formula.
-/

set_option autoImplicit false

namespace FraudLib

structure ExactDiscrepancy {α : Type} (admissible : α → Prop)
    (cost : α → Int) (v : Int) : Prop where
  nonneg : 0 ≤ v
  lower : ∀ x, admissible x → v ≤ cost x
  attains : ∃ x, admissible x ∧ cost x = v

namespace ExactDiscrepancy

variable {α β : Type} {P Q : α → Prop} {c : α → Int} {v w : Int}

/-- A certified minimum is an exact budget threshold. -/
theorem budget_iff (h : ExactDiscrepancy P c v) (B : Int) :
    (∃ x, P x ∧ c x ≤ B) ↔ v ≤ B := by
  constructor
  · rintro ⟨x, hx, hb⟩
    exact Int.le_trans (h.lower x hx) hb
  · intro hb
    obtain ⟨x, hx, he⟩ := h.attains
    exact ⟨x, hx, by omega⟩

/-- Additional restrictions cannot reduce the minimum shared cost,
provided both admissibility problems have certificates. -/
theorem mono (h : ExactDiscrepancy P c v) (g : ExactDiscrepancy Q c w)
    (hsub : ∀ x, Q x → P x) : v ≤ w := by
  obtain ⟨x, hx, he⟩ := g.attains
  have hl := h.lower x (hsub x hx)
  omega

theorem unique (h : ExactDiscrepancy P c v) (g : ExactDiscrepancy P c w) :
    v = w := by
  have h₁ := h.mono g (fun _ hx => hx)
  have h₂ := g.mono h (fun _ hx => hx)
  omega

/-- Independent choices with additive costs compose exactly. -/
theorem product (h : ExactDiscrepancy P c v)
    {R : β → Prop} {d : β → Int} (g : ExactDiscrepancy R d w) :
    ExactDiscrepancy
      (fun x : α × β => P x.1 ∧ R x.2)
      (fun x => c x.1 + d x.2) (v + w) := by
  refine ⟨?_, ?_, ?_⟩
  · have hv := h.nonneg
    have hw := g.nonneg
    omega
  · intro x hx
    have hv := h.lower x.1 hx.1
    have hw := g.lower x.2 hx.2
    omega
  · obtain ⟨x, hx, he⟩ := h.attains
    obtain ⟨y, hy, hf⟩ := g.attains
    exact ⟨(x,y), ⟨hx,hy⟩, by simp [he,hf]⟩

/-- Shared choices pay one cost, not two independent costs. -/
theorem intersection_lower (h : ExactDiscrepancy P c v)
    (g : ExactDiscrepancy Q c w) (x : α) (hp : P x) (hq : Q x) :
    max v w ≤ c x := by
  have hp' := h.lower x hp
  have hq' := g.lower x hq
  omega

/-- The maximum bound is exact precisely when a shared admissible
witness attains it. No assumption of a feasible intersection is hidden. -/
theorem intersection_exact_iff (h : ExactDiscrepancy P c v)
    (g : ExactDiscrepancy Q c w) :
    ExactDiscrepancy (fun x => P x ∧ Q x) c (max v w) ↔
      ∃ x, P x ∧ Q x ∧ c x = max v w := by
  constructor
  · intro hg
    obtain ⟨x, hx, he⟩ := hg.attains
    exact ⟨x, hx.1, hx.2, he⟩
  · rintro ⟨x, hp, hq, he⟩
    refine ⟨?_, fun y hy => h.intersection_lower g y hy.1 hy.2,
      ⟨x, ⟨hp,hq⟩, he⟩⟩
    have hv := h.nonneg
    have hw := g.nonneg
    omega

end ExactDiscrepancy
end FraudLib
