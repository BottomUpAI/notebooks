"""Checks for the exercises in 07-advanced-addition-world.

    import checks07 as check

    %%prove 1
    rfl

Exercises 1 to 4, 6 and 7 are the six levels of the game's Advanced Addition World, in its
order. Exercise 5 is not a level of the game: a smaller step put before the level that needs it.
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
    1: "add-right-cancel", 2: "add-left-cancel", 3: "add-left-eq-self", 4: "add-right-eq-self",
    5: "false-hypothesis", 6: "add-right-eq-zero", 7: "add-left-eq-zero",
}

# `after` is the last lemma in lean/NNG.lean the proof may use.
LEVELS = {
    1: Level("add_right_cancel", "(a b n : ℕ)", "a + n = b + n → a = b", after="succ_ne_succ"),
    2: Level("add_left_cancel", "(a b n : ℕ)", "n + a = n + b → a = b", after="add_right_cancel"),
    3: Level("add_left_eq_self", "(x y : ℕ)", "x + y = y → x = 0", after="add_left_cancel"),
    4: Level("add_right_eq_self", "(x y : ℕ)", "x + y = x → y = 0", after="add_left_eq_self"),
    5: Level("", "(a b : ℕ) (h : succ a = 0)", "a = b", after="add_right_eq_self"),
    6: Level("add_right_eq_zero", "(a b : ℕ)", "a + b = 0 → a = 0", after="add_right_eq_self"),
    7: Level("add_left_eq_zero", "(a b : ℕ)", "a + b = 0 → b = 0", after="add_right_eq_zero"),
}


def ex1(proof=...):
    """add_right_cancel: a + n = b + n → a = b."""
    game.check(1, LEVELS[1], proof, __file__, EXERCISES)


def ex2(proof=...):
    """add_left_cancel: n + a = n + b → a = b."""
    game.check(2, LEVELS[2], proof, __file__, EXERCISES)


def ex3(proof=...):
    """add_left_eq_self: x + y = y → x = 0."""
    game.check(3, LEVELS[3], proof, __file__, EXERCISES)


def ex4(proof=...):
    """add_right_eq_self: x + y = x → y = 0."""
    game.check(4, LEVELS[4], proof, __file__, EXERCISES)


def ex5(proof=...):
    """a = b."""
    game.check(5, LEVELS[5], proof, __file__, EXERCISES)


def ex6(proof=...):
    """add_right_eq_zero: a + b = 0 → a = 0."""
    game.check(6, LEVELS[6], proof, __file__, EXERCISES)


def ex7(proof=...):
    """add_left_eq_zero: a + b = 0 → b = 0."""
    game.check(7, LEVELS[7], proof, __file__, EXERCISES)


# %%prove N and %%play; a %%play with no --after may use what the world starts with.
game.magics({n: globals()[f"ex{n}"] for n in EXERCISES}, after="succ_ne_succ")
