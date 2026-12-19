"""Checks for the exercises in 04-power-world.

    import checks04 as check

    %%prove 1
    rfl

The nine exercises are the first nine levels of the game's Power World, in its order. The
game's tenth level is not here: it is a joke about Fermat's Last Theorem with a pretend tactic,
and has no proof to check.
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
    1: "zero-pow-zero", 2: "zero-pow-succ", 3: "pow-one", 4: "one-pow",
    5: "pow-two", 6: "pow-add", 7: "mul-pow", 8: "pow-pow",
    9: "add-sq",
}

# `after` is the last lemma in lean/NNG.lean the proof may use.
LEVELS = {
    1: Level("zero_pow_zero", "", "(0 : ℕ) ^ 0 = 1", after="pow_succ"),
    2: Level("zero_pow_succ", "(m : ℕ)", "(0 : ℕ) ^ succ m = 0", after="zero_pow_zero"),
    3: Level("pow_one", "(a : ℕ)", "a ^ 1 = a", after="zero_pow_succ"),
    4: Level("one_pow", "(m : ℕ)", "(1 : ℕ) ^ m = 1", after="pow_one"),
    5: Level("pow_two", "(a : ℕ)", "a ^ 2 = a * a", after="one_pow"),
    6: Level("pow_add", "(a m n : ℕ)", "a ^ (m + n) = a ^ m * a ^ n", after="pow_two"),
    7: Level("mul_pow", "(a b n : ℕ)", "(a * b) ^ n = a ^ n * b ^ n", after="pow_add"),
    8: Level("pow_pow", "(a m n : ℕ)", "(a ^ m) ^ n = a ^ (m * n)", after="mul_pow"),
    9: Level("add_sq", "(a b : ℕ)", "(a + b) ^ 2 = a ^ 2 + b ^ 2 + 2 * a * b", after="pow_pow"),
}


def ex1(proof=...):
    """zero_pow_zero: (0 : ℕ) ^ 0 = 1."""
    game.check(1, LEVELS[1], proof, __file__, EXERCISES)


def ex2(proof=...):
    """zero_pow_succ: (0 : ℕ) ^ succ m = 0."""
    game.check(2, LEVELS[2], proof, __file__, EXERCISES)


def ex3(proof=...):
    """pow_one: a ^ 1 = a."""
    game.check(3, LEVELS[3], proof, __file__, EXERCISES)


def ex4(proof=...):
    """one_pow: (1 : ℕ) ^ m = 1."""
    game.check(4, LEVELS[4], proof, __file__, EXERCISES)


def ex5(proof=...):
    """pow_two: a ^ 2 = a * a."""
    game.check(5, LEVELS[5], proof, __file__, EXERCISES)


def ex6(proof=...):
    """pow_add: a ^ (m + n) = a ^ m * a ^ n."""
    game.check(6, LEVELS[6], proof, __file__, EXERCISES)


def ex7(proof=...):
    """mul_pow: (a * b) ^ n = a ^ n * b ^ n."""
    game.check(7, LEVELS[7], proof, __file__, EXERCISES)


def ex8(proof=...):
    """pow_pow: (a ^ m) ^ n = a ^ (m * n)."""
    game.check(8, LEVELS[8], proof, __file__, EXERCISES)


def ex9(proof=...):
    """add_sq: (a + b) ^ 2 = a ^ 2 + b ^ 2 + 2 * a * b."""
    game.check(9, LEVELS[9], proof, __file__, EXERCISES)


# %%prove N and %%play; a %%play with no --after may use what the world starts with.
game.magics({n: globals()[f"ex{n}"] for n in EXERCISES}, after="pow_succ")
