/-
The ten exercises from chapter 13, "Proofs", of *From Zero to QED* (Stephen Diehl,
MIT): https://sdiehl.github.io/zero-to-qed/13_proving.html

Statements and names are the book's; the proofs are taken out. Replace each `sorry`.
Unlike the Natural Number Game, this is Lean's own `Nat`, and every tactic is allowed.
None of these needs Mathlib.

Check your work from the root of this repository:

    lean lean/zero-to-qed/Proving.lean

No output means every proof holds. A `sorry` that is left prints a warning.
The book prints its answers under "Exercises", so stop reading at "The Tactics You Need".
-/

-- Exercise 1: use rfl to prove this computation
theorem ex_rfl : 3 * 4 = 12 := by
  sorry

-- Exercise 2: use simp to simplify this expression
theorem ex_simp (n : Nat) : n * 1 + 0 = n := by
  sorry

-- Exercise 3: use the hypotheses with exact
theorem ex_intro_exact (P Q : Prop) (h : P) (hpq : P → Q) : Q := by
  sorry

-- Exercise 4: use cases to prove this about booleans
theorem ex_bool_not_not (b : Bool) : !!b = b := by
  sorry

-- Exercise 5: use induction to prove addition is commutative
theorem ex_add_comm (n m : Nat) : n + m = m + n := by
  sorry

-- Exercise 6: use omega to prove this inequality
theorem ex_omega (x y : Nat) (h1 : x ≤ 5) (h2 : y ≤ 3) : x + y ≤ 8 := by
  sorry

-- Exercise 7: a fact about lists
theorem ex_combined (xs : List Nat) : ([] ++ xs).length = xs.length := by
  sorry

-- Exercise 8: prove implication transitivity
theorem ex_imp_chain (A B C D : Prop) : (A → B) → (B → C) → (C → D) → A → D := by
  sorry

-- Exercise 9: use cases on a natural number
theorem ex_nat_lt (n : Nat) : n = 0 ∨ 0 < n := by
  sorry

-- Exercise 10: prove a property about list reversal
theorem ex_reverse_nil : ([] : List Nat).reverse = [] := by
  sorry
