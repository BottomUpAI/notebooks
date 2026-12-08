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

-- @world algorithm
-- The game lists this world last. Its level files are what Advanced Addition World imports, so
-- in the order the worlds stand on each other it comes here. `contrapose!` is Mathlib's.

set_option linter.unusedSimpArgs false

/-- The game's `simp_add`, and the `simp only [...]` it stands for, put a sum in one fixed order. -/
syntax (name := gameSimpAdd) "simp_add" : tactic

-- @lemma add_left_comm
axiom add_left_comm (a b c : ℕ) : a + (b + c) = b + (a + c)

macro_rules
  | `(tactic| simp_add) => `(tactic| simp only [add_assoc, add_left_comm, add_comm])

/-- The number before. `pred 0` has to be something; the game picks 37. -/
def pred : ℕ → ℕ
  | zero => 37
  | succ n => n

-- @lemma pred_succ
theorem pred_succ (n : ℕ) : pred (succ n) = n := rfl

/-- "Is zero", as a statement: true of `0`, false of every `succ n`. -/
def is_zero : ℕ → Prop
  | zero => True
  | succ _ => False

-- @lemma is_zero_zero
theorem is_zero_zero : is_zero 0 = True := by with_unfolding_all rfl

-- @lemma is_zero_succ
theorem is_zero_succ (n : ℕ) : is_zero (succ n) = False := rfl

-- @lemma succ_ne_zero
axiom succ_ne_zero (a : ℕ) : succ a ≠ 0

-- @lemma succ_ne_succ
axiom succ_ne_succ (m n : ℕ) (h : m ≠ n) : succ m ≠ succ n

-- `decide`, for statements about written-out numbers. The game builds a procedure that decides
-- equality from the lemmas of this world and lets Lean run it. Here `+` has no definition to run,
-- so the same answer is reached another way: each numeral is carried over to Lean's own numbers
-- with the lemmas below, and Lean decides the statement there.
def toNat : MyNat → Nat
  | zero => 0
  | succ n => toNat n + 1

theorem ofNat_lit (n : Nat) : (OfNat.ofNat n : MyNat) = ofNat n := rfl

theorem ofNat_zero' : ofNat 0 = (0 : MyNat) := rfl

theorem ofNat_succ' (n : Nat) : succ (ofNat n) = ofNat (n + 1) := by with_unfolding_all rfl

theorem toNat_ofNat (n : Nat) : toNat (ofNat n) = n := by
  induction n with
  | zero => with_unfolding_all rfl
  | succ k ih => rewrite [← ofNat_succ']; show toNat (ofNat k) + 1 = k + 1; rewrite [ih]; rfl

theorem ofNat_inj' (m n : Nat) : (ofNat m = ofNat n) = (m = n) :=
  propext ⟨fun h => by have := congrArg toNat h; rewrite [toNat_ofNat, toNat_ofNat] at this; exact this,
           fun h => by rewrite [h]; rfl⟩

theorem ofNat_add' (m n : Nat) : ofNat m + ofNat n = ofNat (m + n) := by
  induction n with
  | zero => rewrite [ofNat_zero', add_zero]; rfl
  | succ k ih => rewrite [← ofNat_succ', add_succ, ih, ofNat_succ']; rfl

macro_rules
  | `(tactic| decide) =>
    `(tactic| (simp only [ofNat_lit, ofNat_succ', ofNat_add', ofNat_inj', ne_eq]; first | done | decide +kernel))

-- @world advanced_addition

@[cases_eliminator]
theorem cases_on {motive : MyNat → Prop} (base : motive 0)
    (step : ∀ d : MyNat, motive (succ d)) (n : MyNat) : motive n := by
  cases n with
  | zero => with_unfolding_all exact base
  | succ d => exact step d

/-- `cases n with d`, the game's form for a number: it is `0`, or it is `succ d`.
`cases h with a b`, its form for a hypothesis in two parts: "there is" and "and" give one goal
with both parts, "or" gives two goals with one part each. The second name is on the same line. -/
syntax (name := gameCases) "cases " term " with " ident (colGt ident)? : tactic
macro_rules
  | `(tactic| cases $n:term with $d:ident) =>
    `(tactic| cases $n:term with
      | base => ?_
      | step $d => ?_)
  | `(tactic| cases $h:term with $a:ident $b:ident) =>
    `(tactic| first
      | (refine Exists.elim $h (fun $a $b => ?_); try clear $h)
      | (refine Or.elim $h (fun $a => ?first) (fun $b => ?second) <;> try clear $h)
      | (refine And.elim (fun $a $b => ?_) $h; try clear $h))

-- @lemma add_right_cancel
axiom add_right_cancel (a b n : ℕ) : a + n = b + n → a = b

-- @lemma add_left_cancel
axiom add_left_cancel (a b n : ℕ) : n + a = n + b → a = b

-- @lemma add_left_eq_self
axiom add_left_eq_self (x y : ℕ) : x + y = y → x = 0

-- @lemma add_right_eq_self
axiom add_right_eq_self (x y : ℕ) : x + y = x → y = 0

-- @lemma add_right_eq_zero
axiom add_right_eq_zero (a b : ℕ) : a + b = 0 → a = 0

-- @lemma add_left_eq_zero
axiom add_left_eq_zero (a b : ℕ) : a + b = 0 → b = 0

-- @world le

/-- `a ≤ b` means: there is a number `c` with `b = a + c`. -/
def le (a b : ℕ) := ∃ c : ℕ, b = a + c

instance : LE MyNat := ⟨le⟩

/-- `use c`: the number that a "there is" goal asks for. The goal becomes the statement about `c`. -/
syntax (name := gameUse) "use " term : tactic
macro_rules
  | `(tactic| use $t:term) => `(tactic| refine Exists.intro $t ?_)

-- @lemma le_refl
axiom le_refl (x : ℕ) : x ≤ x

-- @lemma zero_le
axiom zero_le (x : ℕ) : 0 ≤ x

-- @lemma le_succ_self
axiom le_succ_self (x : ℕ) : x ≤ succ x

-- @lemma le_trans
axiom le_trans (x y z : ℕ) (hxy : x ≤ y) (hyz : y ≤ z) : x ≤ z

-- @lemma le_zero
axiom le_zero (x : ℕ) (hx : x ≤ 0) : x = 0

-- @lemma le_antisymm
axiom le_antisymm (x y : ℕ) (hxy : x ≤ y) (hyx : y ≤ x) : x = y

-- @lemma le_total
axiom le_total (x y : ℕ) : x ≤ y ∨ y ≤ x

-- @lemma le_of_succ_le_succ
axiom le_of_succ_le_succ (x y : ℕ) (hx : succ x ≤ succ y) : x ≤ y

-- @lemma le_one
axiom le_one (x : ℕ) (hx : x ≤ 1) : x = 0 ∨ x = 1

-- @lemma le_two
axiom le_two (x : ℕ) (hx : x ≤ 2) : x = 0 ∨ x = 1 ∨ x = 2

-- @world advanced_multiplication
-- `tauto` and the goal-opening `have h : P` are Mathlib's.

/-- `induction b with d hd generalizing c`: the hypothesis `hd` then holds for every `c`. -/
syntax (name := gameInductionGen) "induction " term " with " ident ident " generalizing " ident : tactic
macro_rules
  | `(tactic| induction $n:term with $d:ident $hd:ident generalizing $c:ident) =>
    `(tactic| induction $n:term generalizing $c:ident with
      | base => ?_
      | step $d $hd => ?_)

-- @lemma mul_le_mul_right
axiom mul_le_mul_right (a b t : ℕ) (h : a ≤ b) : a * t ≤ b * t

-- @lemma mul_left_ne_zero
axiom mul_left_ne_zero (a b : ℕ) (h : a * b ≠ 0) : b ≠ 0

-- @lemma eq_succ_of_ne_zero
axiom eq_succ_of_ne_zero (a : ℕ) (ha : a ≠ 0) : ∃ n, a = succ n

-- @lemma one_le_of_ne_zero
axiom one_le_of_ne_zero (a : ℕ) (ha : a ≠ 0) : 1 ≤ a

-- @lemma le_mul_right
axiom le_mul_right (a b : ℕ) (h : a * b ≠ 0) : a ≤ a * b

-- @lemma mul_right_eq_one
axiom mul_right_eq_one (x y : ℕ) (h : x * y = 1) : x = 1

-- @lemma mul_ne_zero
axiom mul_ne_zero (a b : ℕ) (ha : a ≠ 0) (hb : b ≠ 0) : a * b ≠ 0

-- @lemma mul_eq_zero
axiom mul_eq_zero (a b : ℕ) (h : a * b = 0) : a = 0 ∨ b = 0

-- @lemma mul_left_cancel
axiom mul_left_cancel (a b c : ℕ) (ha : a ≠ 0) (h : a * b = a * c) : b = c

-- @lemma mul_right_eq_self
axiom mul_right_eq_self (a b : ℕ) (ha : a ≠ 0) (h : a * b = a) : b = 1

-- @end
