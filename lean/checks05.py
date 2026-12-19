"""Checks for the exercises in 05-implication-world.

    import checks05 as check

    %%prove 1
    rfl

The eleven exercises are the levels of the game's Implication World, in its order. This world
uses `apply ... at h`, which comes from Mathlib (tools/lean_mathlib.sh sets it up).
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
    1: "exact", 2: "rewrite-hypothesis", 3: "apply-at", 4: "succ-inj",
    5: "apply-backward", 6: "intro", 7: "intro-then-cancel", 8: "not-equal",
    9: "zero-ne-one", 10: "one-ne-zero", 11: "two-add-two-ne-five",
}

# `after` is the last lemma in lean/NNG.lean the proof may use.
LEVELS = {
    1: Level("", "(x y z : ℕ) (h1 : x + y = 37) (h2 : 3 * x + z = 42)", "x + y = 37", after="add_sq"),
    2: Level("", "(x y : ℕ) (h : 0 + x = 0 + y + 2)", "x = y + 2", after="add_sq"),
    3: Level("", "(x y : ℕ) (h1 : x = 37) (h2 : x = 37 → y = 42)", "y = 42", after="add_sq"),
    4: Level("", "(x : ℕ) (h : x + 1 = 4)", "x = 3", after="succ_inj"),
    5: Level("", "(x : ℕ) (h : x + 1 = 4)", "x = 3", after="succ_inj"),
    6: Level("", "(x : ℕ)", "x = 37 → x = 37", after="succ_inj"),
    7: Level("", "(x y : ℕ)", "x + 1 = y + 1 → x = y", after="succ_inj"),
    8: Level("", "(x y : ℕ) (h1 : x = y) (h2 : x ≠ y)", "False", after="succ_inj"),
    9: Level("zero_ne_one", "", "(0 : ℕ) ≠ 1", after="zero_ne_succ"),
    10: Level("one_ne_zero", "", "(1 : ℕ) ≠ 0", after="zero_ne_one"),
    11: Level("", "", "succ (succ 0) + succ (succ 0) ≠ succ (succ (succ (succ (succ 0))))", after="one_ne_zero", world="implication"),
}


def ex1(proof=...):
    """x + y = 37."""
    game.check(1, LEVELS[1], proof, __file__, EXERCISES)


def ex2(proof=...):
    """x = y + 2."""
    game.check(2, LEVELS[2], proof, __file__, EXERCISES)


def ex3(proof=...):
    """y = 42."""
    game.check(3, LEVELS[3], proof, __file__, EXERCISES)


def ex4(proof=...):
    """x = 3."""
    game.check(4, LEVELS[4], proof, __file__, EXERCISES)


def ex5(proof=...):
    """x = 3."""
    game.check(5, LEVELS[5], proof, __file__, EXERCISES)


def ex6(proof=...):
    """x = 37 → x = 37."""
    game.check(6, LEVELS[6], proof, __file__, EXERCISES)


def ex7(proof=...):
    """x + 1 = y + 1 → x = y."""
    game.check(7, LEVELS[7], proof, __file__, EXERCISES)


def ex8(proof=...):
    """False."""
    game.check(8, LEVELS[8], proof, __file__, EXERCISES)


def ex9(proof=...):
    """zero_ne_one: (0 : ℕ) ≠ 1."""
    game.check(9, LEVELS[9], proof, __file__, EXERCISES)


def ex10(proof=...):
    """one_ne_zero: (1 : ℕ) ≠ 0."""
    game.check(10, LEVELS[10], proof, __file__, EXERCISES)


def ex11(proof=...):
    """succ (succ 0) + succ (succ 0) ≠ succ (succ (succ (succ (succ 0))))."""
    game.check(11, LEVELS[11], proof, __file__, EXERCISES)


# %%prove N and %%play; a %%play with no --after may use what the world starts with.
game.magics({n: globals()[f"ex{n}"] for n in EXERCISES}, after="add_sq")
