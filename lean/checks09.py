"""Checks for the exercises in 09-advanced-multiplication-world.

    import checks09 as check

    %%prove 1
    rfl

Exercises 1, 2, 4 to 6, 8 to 10, 12 and 13 are the ten levels of the game's Advanced
Multiplication World, in its order. Exercises 3, 7 and 11 are not levels of the game: smaller
steps put between them. It needs Mathlib for `tauto` and `have`.
A cell under `%%prove N` is the proof of exercise N, and Lean checks it using only what the
game had unlocked by then. `check.ex1("rfl")` does the same from plain Python. A check prints
and never raises.

Statements, lemma names and the order of levels follow the Natural Number Game
(leanprover-community/NNG4, Apache 2.0): https://adam.math.hhu.de/#/g/leanprover-community/nng4
"""
import game
from game import Level

# A name for each exercise these checks cover, by number. A name never changes once chosen;
# the notebook goes on calling checks by number.
EXERCISES = {
    1: "mul-le-mul-right", 2: "mul-left-ne-zero", 3: "tauto-contradiction", 4: "eq-succ-of-ne-zero",
    5: "one-le-of-ne-zero", 6: "le-mul-right", 7: "ne-zero-of-eq-one", 8: "mul-right-eq-one",
    9: "mul-ne-zero", 10: "mul-eq-zero", 11: "mul-left-cancel-base", 12: "mul-left-cancel",
    13: "mul-right-eq-self",
}

# `after` is the last lemma in lean/NNG.lean the proof may use.
LEVELS = {
    1: Level("mul_le_mul_right", "(a b t : ℕ) (h : a ≤ b)", "a * t ≤ b * t", after="le_two"),
    2: Level("mul_left_ne_zero", "(a b : ℕ) (h : a * b ≠ 0)", "b ≠ 0", after="mul_le_mul_right"),
    3: Level("", "(a b : ℕ) (h1 : a = 0) (h2 : a ≠ 0)", "b = 37", after="mul_left_ne_zero"),
    4: Level("eq_succ_of_ne_zero", "(a : ℕ) (ha : a ≠ 0)", "∃ n, a = succ n", after="mul_left_ne_zero"),
    5: Level("one_le_of_ne_zero", "(a : ℕ) (ha : a ≠ 0)", "1 ≤ a", after="eq_succ_of_ne_zero"),
    6: Level("le_mul_right", "(a b : ℕ) (h : a * b ≠ 0)", "a ≤ a * b", after="one_le_of_ne_zero"),
    7: Level("", "(x y : ℕ) (h : x * y = 1)", "x * y ≠ 0", after="le_mul_right"),
    8: Level("mul_right_eq_one", "(x y : ℕ) (h : x * y = 1)", "x = 1", after="le_mul_right"),
    9: Level("mul_ne_zero", "(a b : ℕ) (ha : a ≠ 0) (hb : b ≠ 0)", "a * b ≠ 0", after="mul_right_eq_one"),
    10: Level("mul_eq_zero", "(a b : ℕ) (h : a * b = 0)", "a = 0 ∨ b = 0", after="mul_ne_zero"),
    11: Level("", "(a c : ℕ) (ha : a ≠ 0) (h : a * 0 = a * c)", "0 = c", after="mul_eq_zero"),
    12: Level("mul_left_cancel", "(a b c : ℕ) (ha : a ≠ 0) (h : a * b = a * c)", "b = c", after="mul_eq_zero"),
    13: Level("mul_right_eq_self", "(a b : ℕ) (ha : a ≠ 0) (h : a * b = a)", "b = 1", after="mul_left_cancel"),
}


def ex1(proof=...):
    """mul_le_mul_right: a * t ≤ b * t."""
    game.check(1, LEVELS[1], proof, __file__, EXERCISES)


def ex2(proof=...):
    """mul_left_ne_zero: b ≠ 0."""
    game.check(2, LEVELS[2], proof, __file__, EXERCISES)


def ex3(proof=...):
    """b = 37."""
    game.check(3, LEVELS[3], proof, __file__, EXERCISES)


def ex4(proof=...):
    """eq_succ_of_ne_zero: ∃ n, a = succ n."""
    game.check(4, LEVELS[4], proof, __file__, EXERCISES)


def ex5(proof=...):
    """one_le_of_ne_zero: 1 ≤ a."""
    game.check(5, LEVELS[5], proof, __file__, EXERCISES)


def ex6(proof=...):
    """le_mul_right: a ≤ a * b."""
    game.check(6, LEVELS[6], proof, __file__, EXERCISES)


def ex7(proof=...):
    """x * y ≠ 0."""
    game.check(7, LEVELS[7], proof, __file__, EXERCISES)


def ex8(proof=...):
    """mul_right_eq_one: x = 1."""
    game.check(8, LEVELS[8], proof, __file__, EXERCISES)


def ex9(proof=...):
    """mul_ne_zero: a * b ≠ 0."""
    game.check(9, LEVELS[9], proof, __file__, EXERCISES)


def ex10(proof=...):
    """mul_eq_zero: a = 0 ∨ b = 0."""
    game.check(10, LEVELS[10], proof, __file__, EXERCISES)


def ex11(proof=...):
    """0 = c."""
    game.check(11, LEVELS[11], proof, __file__, EXERCISES)


def ex12(proof=...):
    """mul_left_cancel: b = c."""
    game.check(12, LEVELS[12], proof, __file__, EXERCISES)


def ex13(proof=...):
    """mul_right_eq_self: b = 1."""
    game.check(13, LEVELS[13], proof, __file__, EXERCISES)


# %%prove N and %%play; a %%play with no --after may use what the world starts with.
game.magics({n: globals()[f"ex{n}"] for n in EXERCISES}, after="le_two")
