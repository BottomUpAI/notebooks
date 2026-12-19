"""Checks for the exercises in 08-le-world.

    import checks08 as check

    %%prove 1
    rfl

Exercises 2 to 4, 6 to 8 and 10 to 14 are the eleven levels of the game's ≤ World, in its
order. Exercises 1, 5 and 9 are not levels of the game: smaller steps put between them.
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
    1: "le-add-three", 2: "le-refl", 3: "zero-le", 4: "le-succ-self",
    5: "le-succ-of-le", 6: "le-trans", 7: "le-zero", 8: "le-antisymm",
    9: "or-right", 10: "or-symm", 11: "le-total", 12: "le-of-succ-le-succ",
    13: "le-one", 14: "le-two",
}

# `after` is the last lemma in lean/NNG.lean the proof may use.
LEVELS = {
    1: Level("", "(x : ℕ)", "x ≤ x + 3", after="add_left_eq_zero"),
    2: Level("le_refl", "(x : ℕ)", "x ≤ x", after="add_left_eq_zero"),
    3: Level("zero_le", "(x : ℕ)", "0 ≤ x", after="le_refl"),
    4: Level("le_succ_self", "(x : ℕ)", "x ≤ succ x", after="zero_le"),
    5: Level("", "(x y : ℕ) (h : x ≤ y)", "x ≤ succ y", after="le_succ_self"),
    6: Level("le_trans", "(x y z : ℕ) (hxy : x ≤ y) (hyz : y ≤ z)", "x ≤ z", after="le_succ_self"),
    7: Level("le_zero", "(x : ℕ) (hx : x ≤ 0)", "x = 0", after="le_trans"),
    8: Level("le_antisymm", "(x y : ℕ) (hxy : x ≤ y) (hyx : y ≤ x)", "x = y", after="le_zero"),
    9: Level("", "(x : ℕ) (h : x = 2)", "x = 1 ∨ x = 2", after="le_antisymm"),
    10: Level("", "(x y : ℕ) (h : x = 37 ∨ y = 42)", "y = 42 ∨ x = 37", after="le_antisymm"),
    11: Level("le_total", "(x y : ℕ)", "x ≤ y ∨ y ≤ x", after="le_antisymm"),
    12: Level("le_of_succ_le_succ", "(x y : ℕ) (hx : succ x ≤ succ y)", "x ≤ y", after="le_total"),
    13: Level("le_one", "(x : ℕ) (hx : x ≤ 1)", "x = 0 ∨ x = 1", after="le_of_succ_le_succ"),
    14: Level("le_two", "(x : ℕ) (hx : x ≤ 2)", "x = 0 ∨ x = 1 ∨ x = 2", after="le_one"),
}


def ex1(proof=...):
    """x ≤ x + 3."""
    game.check(1, LEVELS[1], proof, __file__, EXERCISES)


def ex2(proof=...):
    """le_refl: x ≤ x."""
    game.check(2, LEVELS[2], proof, __file__, EXERCISES)


def ex3(proof=...):
    """zero_le: 0 ≤ x."""
    game.check(3, LEVELS[3], proof, __file__, EXERCISES)


def ex4(proof=...):
    """le_succ_self: x ≤ succ x."""
    game.check(4, LEVELS[4], proof, __file__, EXERCISES)


def ex5(proof=...):
    """x ≤ succ y."""
    game.check(5, LEVELS[5], proof, __file__, EXERCISES)


def ex6(proof=...):
    """le_trans: x ≤ z."""
    game.check(6, LEVELS[6], proof, __file__, EXERCISES)


def ex7(proof=...):
    """le_zero: x = 0."""
    game.check(7, LEVELS[7], proof, __file__, EXERCISES)


def ex8(proof=...):
    """le_antisymm: x = y."""
    game.check(8, LEVELS[8], proof, __file__, EXERCISES)


def ex9(proof=...):
    """x = 1 ∨ x = 2."""
    game.check(9, LEVELS[9], proof, __file__, EXERCISES)


def ex10(proof=...):
    """y = 42 ∨ x = 37."""
    game.check(10, LEVELS[10], proof, __file__, EXERCISES)


def ex11(proof=...):
    """le_total: x ≤ y ∨ y ≤ x."""
    game.check(11, LEVELS[11], proof, __file__, EXERCISES)


def ex12(proof=...):
    """le_of_succ_le_succ: x ≤ y."""
    game.check(12, LEVELS[12], proof, __file__, EXERCISES)


def ex13(proof=...):
    """le_one: x = 0 ∨ x = 1."""
    game.check(13, LEVELS[13], proof, __file__, EXERCISES)


def ex14(proof=...):
    """le_two: x = 0 ∨ x = 1 ∨ x = 2."""
    game.check(14, LEVELS[14], proof, __file__, EXERCISES)


# %%prove N and %%play; a %%play with no --after may use what the world starts with.
game.magics({n: globals()[f"ex{n}"] for n in EXERCISES}, after="add_left_eq_zero")
