"""Checks for the exercises in 06-algorithm-world.

    import checks06 as check

    %%prove 1
    rfl

The nine exercises are the levels of the game's Algorithm World, in its order. The game lists
this world last; it is numbered here by what stands on it. It needs Mathlib for `contrapose!`.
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
    1: "add-left-comm", 2: "reorder-by-hand", 3: "simp-only", 4: "simp-add",
    5: "succ-inj-from-pred", 6: "succ-ne-zero", 7: "succ-ne-succ", 8: "decide-equal",
    9: "decide-not-equal",
}

# `after` is the last lemma in lean/NNG.lean the proof may use.
LEVELS = {
    1: Level("add_left_comm", "(a b c : ℕ)", "a + (b + c) = b + (a + c)", after="one_ne_zero"),
    2: Level("", "(a b c d : ℕ)", "a + b + (c + d) = a + c + d + b", after="add_left_comm",
             forbid=frozenset({"simp_add", "simp"})),
    3: Level("", "(a b c d e f g h : ℕ)", "(d + f) + (h + (a + c)) + (g + e + b) = a + b + c + d + e + f + g + h", after="add_left_comm",
             forbid=frozenset({"simp_add"})),
    4: Level("", "(a b c d e f g h : ℕ)", "(d + f) + (h + (a + c)) + (g + e + b) = a + b + c + d + e + f + g + h", after="add_left_comm"),
    5: Level("", "(a b : ℕ) (h : succ a = succ b)", "a = b", after="pred_succ", forbid=frozenset({"succ_inj"})),
    6: Level("succ_ne_zero", "(a : ℕ)", "succ a ≠ 0", after="is_zero_succ"),
    7: Level("succ_ne_succ", "(m n : ℕ) (h : m ≠ n)", "succ m ≠ succ n", after="succ_ne_zero"),
    8: Level("", "", "(20 : ℕ) + 20 = 40", after="succ_ne_succ", world="algorithm"),
    9: Level("", "", "(2 : ℕ) + 2 ≠ 5", after="succ_ne_succ", world="algorithm"),
}


def ex1(proof=...):
    """add_left_comm: a + (b + c) = b + (a + c)."""
    game.check(1, LEVELS[1], proof, __file__, EXERCISES)


def ex2(proof=...):
    """a + b + (c + d) = a + c + d + b."""
    game.check(2, LEVELS[2], proof, __file__, EXERCISES)


def ex3(proof=...):
    """(d + f) + (h + (a + c)) + (g + e + b) = a + b + c + d + e + f + g + h."""
    game.check(3, LEVELS[3], proof, __file__, EXERCISES)


def ex4(proof=...):
    """(d + f) + (h + (a + c)) + (g + e + b) = a + b + c + d + e + f + g + h."""
    game.check(4, LEVELS[4], proof, __file__, EXERCISES)


def ex5(proof=...):
    """a = b."""
    game.check(5, LEVELS[5], proof, __file__, EXERCISES)


def ex6(proof=...):
    """succ_ne_zero: succ a ≠ 0."""
    game.check(6, LEVELS[6], proof, __file__, EXERCISES)


def ex7(proof=...):
    """succ_ne_succ: succ m ≠ succ n."""
    game.check(7, LEVELS[7], proof, __file__, EXERCISES)


def ex8(proof=...):
    """(20 : ℕ) + 20 = 40."""
    game.check(8, LEVELS[8], proof, __file__, EXERCISES)


def ex9(proof=...):
    """(2 : ℕ) + 2 ≠ 5."""
    game.check(9, LEVELS[9], proof, __file__, EXERCISES)


# %%prove N and %%play; a %%play with no --after may use what the world starts with.
game.magics({n: globals()[f"ex{n}"] for n in EXERCISES}, after="one_ne_zero")
