/-
The Natural Number Game, in plain Lean: just enough of it to check cards and lesson notebooks.

Names, statements and order follow the game (leanprover-community/NNG4,
Apache 2.0): https://adam.math.hhu.de/#/g/leanprover-community/nng4

tools/lean_check.py cuts this file after a `-- @lemma <name>` block, so a card
can only use what the game had unlocked by then. Keep one marker per lemma, in
the game's order, and keep `-- @end` last. A `-- @world <name>` line opens each
world; a level sees the worlds its own world stands on (DEPENDS in lean_check.py),
not every world above it in this file. The namespace is left open on
purpose: a check appends its `example` to the cut file.
-/
set_option pp.fieldNotation false
set_option autoImplicit false

inductive MyNat where
  | zero : MyNat
  | succ : MyNat → MyNat

/-- The game writes `ℕ` for its numbers. It is this type, not Lean's own `Nat`. -/
notation (name := MyNatNotation) (priority := 1000000) "ℕ" => MyNat

namespace MyNat

instance : Inhabited MyNat := ⟨zero⟩

/-- Numerals. Sealed below, so `rfl` can't unfold `2` on its own. -/
def ofNat : Nat → MyNat
  | 0 => zero
  | n + 1 => succ (ofNat n)

instance (n : Nat) : OfNat MyNat n := ⟨ofNat n⟩

attribute [irreducible] ofNat

/-- Addition has no definition to compute with, only the game's two axioms. -/
opaque add : MyNat → MyNat → MyNat

instance : Add MyNat := ⟨add⟩

/-- Multiplication, the same way: its two axioms come with Multiplication World. -/
opaque mul : MyNat → MyNat → MyNat

instance : Mul MyNat := ⟨mul⟩

/-- Powers, the same way: two axioms, in Power World. The exponent is one of these numbers too. -/
opaque pow : MyNat → MyNat → MyNat

instance : Pow MyNat MyNat := ⟨pow⟩

macro_rules | `($x ^ $y) => `(HPow.hPow ($x : MyNat) ($y : MyNat))

/-- Induction the game's way: the cases are about `0` and `succ d`. -/
@[induction_eliminator]
theorem induction_on {motive : MyNat → Prop} (base : motive 0)
    (step : ∀ d : MyNat, motive d → motive (succ d)) (n : MyNat) : motive n := by
  induction n with
  | zero => with_unfolding_all exact base
  | succ d hd => exact step d hd

/-- `induction n with d hd`, the game's one-line form: two goals are left. -/
syntax (name := gameInduction) "induction " term " with " ident ident : tactic
macro_rules
  | `(tactic| induction $n:term with $d:ident $hd:ident) =>
    `(tactic| induction $n:term with
      | base => ?_
      | step $d $hd => ?_)

/-- The game's `rw` only rewrites. Lean's own also tries `rfl` afterward. -/
macro_rules
  | `(tactic| rw $s:rwRuleSeq $[$loc:location]?) => `(tactic| rewrite $s:rwRuleSeq $[$loc:location]?)

/-- `nth_rewrite 2 [h]` rewrites only the second place `h` applies. -/
syntax (name := nthRewrite) "nth_rewrite " num Lean.Parser.Tactic.rwRuleSeq (Lean.Parser.Tactic.location)? : tactic
macro_rules
  | `(tactic| nth_rewrite $n:num $s:rwRuleSeq $[$loc:location]?) =>
    `(tactic| rewrite (occs := .pos [$n]) $s:rwRuleSeq $[$loc:location]?)

-- @world tutorial

-- @lemma one_eq_succ_zero
theorem one_eq_succ_zero : (1 : ℕ) = succ 0 := by with_unfolding_all rfl

-- @lemma two_eq_succ_one
theorem two_eq_succ_one : (2 : ℕ) = succ 1 := by with_unfolding_all rfl

-- @lemma three_eq_succ_two
theorem three_eq_succ_two : (3 : ℕ) = succ 2 := by with_unfolding_all rfl

-- @lemma four_eq_succ_three
theorem four_eq_succ_three : (4 : ℕ) = succ 3 := by with_unfolding_all rfl

-- @lemma add_zero
axiom add_zero (a : ℕ) : a + 0 = a

-- @lemma add_succ
axiom add_succ (a d : ℕ) : a + succ d = succ (a + d)

-- @lemma succ_eq_add_one
theorem succ_eq_add_one (n : ℕ) : succ n = n + 1 := by
  rw [one_eq_succ_zero]
  rw [add_succ]
  rw [add_zero]
  rfl

-- @world addition

-- @lemma zero_add
theorem zero_add (n : ℕ) : 0 + n = n := by
  induction n with d hd
  rw [add_zero]
  rfl
  rw [add_succ]
  rw [hd]
  rfl

-- @lemma succ_add
theorem succ_add (a b : ℕ) : succ a + b = succ (a + b) := by
  induction b with d hd
  rw [add_zero]
  rw [add_zero]
  rfl
  rw [add_succ]
  rw [hd]
  rw [add_succ]
  rfl

-- @lemma add_comm
theorem add_comm (a b : ℕ) : a + b = b + a := by
  induction b with d hd
  rw [add_zero]
  rw [zero_add]
  rfl
  rw [add_succ]
  rw [hd]
  rw [succ_add]
  rfl

-- @lemma add_assoc
theorem add_assoc (a b c : ℕ) : a + b + c = a + (b + c) := by
  induction c with d hd
  rw [add_zero]
  rw [add_zero]
  rfl
  rw [add_succ]
  rw [hd]
  rw [add_succ]
  rw [add_succ]
  rfl

-- @lemma add_right_comm
theorem add_right_comm (a b c : ℕ) : a + b + c = a + c + b := by
  rw [add_assoc]
  rw [add_comm b c]
  rw [add_assoc]
  rfl

-- @world multiplication
-- From here on a level's lemma is stated as an axiom: the proof is the exercise (the world's
-- notebook, lean/NN-<world>.ipynb), and tests/test_lean_worlds.py proves each one from the
-- lemmas its level may use, so nothing here is assumed that the game doesn't prove.

-- @lemma mul_zero
axiom mul_zero (a : ℕ) : a * 0 = 0

-- @lemma mul_succ
axiom mul_succ (a b : ℕ) : a * succ b = a * b + a

-- @lemma mul_one
axiom mul_one (m : ℕ) : m * 1 = m

-- @lemma zero_mul
axiom zero_mul (m : ℕ) : 0 * m = 0

-- @lemma succ_mul
axiom succ_mul (a b : ℕ) : succ a * b = a * b + b

-- @lemma mul_comm
axiom mul_comm (a b : ℕ) : a * b = b * a

-- @lemma one_mul
axiom one_mul (m : ℕ) : 1 * m = m

-- @lemma two_mul
axiom two_mul (m : ℕ) : 2 * m = m + m

-- @lemma mul_add
axiom mul_add (a b c : ℕ) : a * (b + c) = a * b + a * c

-- @lemma add_mul
axiom add_mul (a b c : ℕ) : (a + b) * c = a * c + b * c

-- @lemma mul_assoc
axiom mul_assoc (a b c : ℕ) : a * b * c = a * (b * c)

-- @world power

-- @lemma pow_zero
axiom pow_zero (m : ℕ) : m ^ 0 = 1

-- @lemma pow_succ
axiom pow_succ (m n : ℕ) : m ^ succ n = m ^ n * m

-- @lemma zero_pow_zero
axiom zero_pow_zero : (0 : ℕ) ^ 0 = 1

-- @lemma zero_pow_succ
axiom zero_pow_succ (m : ℕ) : (0 : ℕ) ^ succ m = 0

-- @lemma pow_one
axiom pow_one (a : ℕ) : a ^ 1 = a

-- @lemma one_pow
axiom one_pow (m : ℕ) : (1 : ℕ) ^ m = 1

-- @lemma pow_two
axiom pow_two (a : ℕ) : a ^ 2 = a * a

-- @lemma pow_add
axiom pow_add (a m n : ℕ) : a ^ (m + n) = a ^ m * a ^ n

-- @lemma mul_pow
axiom mul_pow (a b n : ℕ) : (a * b) ^ n = a ^ n * b ^ n

-- @lemma pow_pow
axiom pow_pow (a m n : ℕ) : (a ^ m) ^ n = a ^ (m * n)

-- @lemma add_sq
axiom add_sq (a b : ℕ) : (a + b) ^ 2 = a ^ 2 + b ^ 2 + 2 * a * b

-- @world implication
-- This world's proofs use `apply ... at h`, which is Mathlib's: tools/lean_check.py puts the
-- import at the top of the file it runs (WORLD_IMPORTS), so this file itself stays plain Lean.
-- The first two are the game's last two Peano axioms. Here they are proved from how MyNat is
-- built, outside the game's tactics; they are given to the player, not asked of him.

-- @lemma succ_inj
theorem succ_inj (a b : ℕ) (h : succ a = succ b) : a = b := MyNat.succ.inj h

-- @lemma zero_ne_succ
theorem zero_ne_succ (a : ℕ) : 0 ≠ succ a := by
  intro h
  with_unfolding_all cases h

-- @lemma zero_ne_one
axiom zero_ne_one : (0 : ℕ) ≠ 1

-- @lemma one_ne_zero
axiom one_ne_zero : (1 : ℕ) ≠ 0

-- @end
