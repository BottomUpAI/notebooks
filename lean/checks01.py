"""Checks for the exercises in 01-tutorial-world.

    import checks01 as check

    %%prove 1
    rfl

Exercises 1, 2, 4, 6, 7, 9, 10 and 12 are the eight levels of the game's Tutorial World, in its
order. The others are extra steps written for this notebook, in between.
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
    1: "rfl", 2: "rw", 3: "two-hypotheses", 4: "two-is-succ-succ-zero",
    5: "three-is-three-succs", 6: "rewrite-backward", 7: "add-zero", 8: "repeat-add-zero",
    9: "add-zero-precise", 10: "succ-eq-add-one", 11: "use-succ-eq-add-one", 12: "two-add-two",
}

# `after` is the last lemma in lean/NNG.lean the proof may use.
LEVELS = {
    1: Level("", "(x q : ℕ)", "37 * x + q = 37 * x + q", after="one_eq_succ_zero"),
    2: Level("", "(x y : ℕ) (h : y = x + 7)", "2 * y = 2 * (x + 7)", after="one_eq_succ_zero"),
    3: Level("", "(a b c : ℕ) (h1 : a = b) (h2 : b = c)", "a + 1 = c + 1", after="one_eq_succ_zero"),
    4: Level("", "", "(2 : ℕ) = succ (succ 0)", after="four_eq_succ_three"),
    5: Level("", "", "(3 : ℕ) = succ (succ (succ 0))", after="four_eq_succ_three"),
    6: Level("", "", "(2 : ℕ) = succ (succ 0)", after="four_eq_succ_three"),
    7: Level("", "(a b c : ℕ)", "a + (b + 0) + (c + 0) = a + b + c", after="add_zero"),
    8: Level("", "(a b : ℕ)", "a + 0 + (b + 0 + 0) = a + b", after="add_zero"),
    9: Level("", "(a b c : ℕ)", "a + (b + 0) + (c + 0) = a + b + c", after="add_zero"),
    10: Level("succ_eq_add_one", "(n : ℕ)", "succ n = n + 1", after="add_succ"),
    11: Level("", "(a b : ℕ)", "a + succ b = a + (b + 1)", after="succ_eq_add_one", world="tutorial"),
    12: Level("", "", "(2 : ℕ) + 2 = 4", after="succ_eq_add_one", world="tutorial"),
}


def ex1(proof=...):
    """37 * x + q = 37 * x + q."""
    game.check(1, LEVELS[1], proof, __file__, EXERCISES)


def ex2(proof=...):
    """2 * y = 2 * (x + 7)."""
    game.check(2, LEVELS[2], proof, __file__, EXERCISES)


def ex3(proof=...):
    """a + 1 = c + 1."""
    game.check(3, LEVELS[3], proof, __file__, EXERCISES)


def ex4(proof=...):
    """(2 : ℕ) = succ (succ 0)."""
    game.check(4, LEVELS[4], proof, __file__, EXERCISES)


def ex5(proof=...):
    """(3 : ℕ) = succ (succ (succ 0))."""
    game.check(5, LEVELS[5], proof, __file__, EXERCISES)


def ex6(proof=...):
    """(2 : ℕ) = succ (succ 0)."""
    game.check(6, LEVELS[6], proof, __file__, EXERCISES)


def ex7(proof=...):
    """a + (b + 0) + (c + 0) = a + b + c."""
    game.check(7, LEVELS[7], proof, __file__, EXERCISES)


def ex8(proof=...):
    """a + 0 + (b + 0 + 0) = a + b."""
    game.check(8, LEVELS[8], proof, __file__, EXERCISES)


def ex9(proof=...):
    """a + (b + 0) + (c + 0) = a + b + c."""
    game.check(9, LEVELS[9], proof, __file__, EXERCISES)


def ex10(proof=...):
    """succ_eq_add_one: succ n = n + 1."""
    game.check(10, LEVELS[10], proof, __file__, EXERCISES)


def ex11(proof=...):
    """a + succ b = a + (b + 1)."""
    game.check(11, LEVELS[11], proof, __file__, EXERCISES)


def ex12(proof=...):
    """(2 : ℕ) + 2 = 4."""
    game.check(12, LEVELS[12], proof, __file__, EXERCISES)


# %%prove N and %%play; a %%play with no --after may use what the world starts with.
game.magics({n: globals()[f"ex{n}"] for n in EXERCISES}, after="one_eq_succ_zero")
