"""Checks for the exercises in 03-multiplication-world.

    import checks03 as check

    %%prove 1
    rw [one_eq_succ_zero]
    ...

Each exercise is one level of the game's Multiplication World: the cell under `%%prove N` is the
proof, and Lean checks it against the level's statement using only what the game had unlocked
by then. `check.ex1("rw [...]")` does the same from plain Python. A check prints and never raises.

Statements, lemma names and the order of levels follow the Natural Number Game
(leanprover-community/NNG4, Apache 2.0): https://adam.math.hhu.de/#/g/leanprover-community/nng4
"""
import game
from game import Level

# A name for each exercise these checks cover, by number. A name never changes once chosen;
# the notebook goes on calling checks by number.
EXERCISES = {
    1: "mul-one", 2: "zero-mul", 3: "succ-mul", 4: "mul-comm", 5: "one-mul", 6: "two-mul",
    7: "mul-add", 8: "add-mul", 9: "mul-assoc",
}

# The levels, in the game's order. `after` is the last lemma in lean/NNG.lean the proof may use.
LEVELS = {
    1: Level("mul_one", "(m : ℕ)", "m * 1 = m", after="mul_succ"),
    2: Level("zero_mul", "(m : ℕ)", "0 * m = 0", after="mul_one"),
    3: Level("succ_mul", "(a b : ℕ)", "succ a * b = a * b + b", after="zero_mul"),
    4: Level("mul_comm", "(a b : ℕ)", "a * b = b * a", after="succ_mul"),
    5: Level("one_mul", "(m : ℕ)", "1 * m = m", after="mul_comm"),
    6: Level("two_mul", "(m : ℕ)", "2 * m = m + m", after="one_mul"),
    7: Level("mul_add", "(a b c : ℕ)", "a * (b + c) = a * b + a * c", after="two_mul"),
    8: Level("add_mul", "(a b c : ℕ)", "(a + b) * c = a * c + b * c", after="mul_add"),
    9: Level("mul_assoc", "(a b c : ℕ)", "a * b * c = a * (b * c)", after="add_mul"),
}


def ex1(proof=...):
    """mul_one: m * 1 = m."""
    game.check(1, LEVELS[1], proof, __file__, EXERCISES)


def ex2(proof=...):
    """zero_mul: 0 * m = 0."""
    game.check(2, LEVELS[2], proof, __file__, EXERCISES)


def ex3(proof=...):
    """succ_mul: succ a * b = a * b + b."""
    game.check(3, LEVELS[3], proof, __file__, EXERCISES)


def ex4(proof=...):
    """mul_comm: a * b = b * a."""
    game.check(4, LEVELS[4], proof, __file__, EXERCISES)


def ex5(proof=...):
    """one_mul: 1 * m = m."""
    game.check(5, LEVELS[5], proof, __file__, EXERCISES)


def ex6(proof=...):
    """two_mul: 2 * m = m + m."""
    game.check(6, LEVELS[6], proof, __file__, EXERCISES)


def ex7(proof=...):
    """mul_add: a * (b + c) = a * b + a * c."""
    game.check(7, LEVELS[7], proof, __file__, EXERCISES)


def ex8(proof=...):
    """add_mul: (a + b) * c = a * c + b * c."""
    game.check(8, LEVELS[8], proof, __file__, EXERCISES)


def ex9(proof=...):
    """mul_assoc: a * b * c = a * (b * c)."""
    game.check(9, LEVELS[9], proof, __file__, EXERCISES)


# %%prove N and %%play; a %%play with no --after may use what the world starts with.
game.magics({n: globals()[f"ex{n}"] for n in EXERCISES}, after="mul_succ")
