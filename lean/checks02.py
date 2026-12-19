"""Checks for the exercises in 02-addition-world.

    import checks02 as check

    %%prove 1
    rfl

Exercises 3 to 7 are the five levels of the game's Addition World, in its order. Exercises 1
and 2 are the two halves of the first level, written for this notebook.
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
    1: "zero-add-base", 2: "zero-add-step", 3: "zero-add", 4: "succ-add",
    5: "add-comm", 6: "add-assoc", 7: "add-right-comm",
}

# `after` is the last lemma in lean/NNG.lean the proof may use.
LEVELS = {
    1: Level("", "", "(0 : ℕ) + 0 = 0", after="succ_eq_add_one"),
    2: Level("", "(d : ℕ) (hd : 0 + d = d)", "0 + succ d = succ d", after="succ_eq_add_one"),
    3: Level("zero_add", "(n : ℕ)", "0 + n = n", after="succ_eq_add_one"),
    4: Level("succ_add", "(a b : ℕ)", "succ a + b = succ (a + b)", after="zero_add"),
    5: Level("add_comm", "(a b : ℕ)", "a + b = b + a", after="succ_add"),
    6: Level("add_assoc", "(a b c : ℕ)", "a + b + c = a + (b + c)", after="add_comm"),
    7: Level("add_right_comm", "(a b c : ℕ)", "a + b + c = a + c + b", after="add_assoc"),
}


def ex1(proof=...):
    """(0 : ℕ) + 0 = 0."""
    game.check(1, LEVELS[1], proof, __file__, EXERCISES)


def ex2(proof=...):
    """0 + succ d = succ d."""
    game.check(2, LEVELS[2], proof, __file__, EXERCISES)


def ex3(proof=...):
    """zero_add: 0 + n = n."""
    game.check(3, LEVELS[3], proof, __file__, EXERCISES)


def ex4(proof=...):
    """succ_add: succ a + b = succ (a + b)."""
    game.check(4, LEVELS[4], proof, __file__, EXERCISES)


def ex5(proof=...):
    """add_comm: a + b = b + a."""
    game.check(5, LEVELS[5], proof, __file__, EXERCISES)


def ex6(proof=...):
    """add_assoc: a + b + c = a + (b + c)."""
    game.check(6, LEVELS[6], proof, __file__, EXERCISES)


def ex7(proof=...):
    """add_right_comm: a + b + c = a + c + b."""
    game.check(7, LEVELS[7], proof, __file__, EXERCISES)


# %%prove N and %%play; a %%play with no --after may use what the world starts with.
game.magics({n: globals()[f"ex{n}"] for n in EXERCISES}, after="succ_eq_add_one")
