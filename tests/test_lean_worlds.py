"""The Lean lesson notebooks: every level is provable the game's way, and the notebook ships unsolved.

The reference proofs live here, not in the notebook and not in lean/NNG.lean, where a world's
lemmas are stated as axioms. Proving each one from the lemmas before it is what keeps those
axioms honest.
"""
import importlib
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LEAN = ROOT / "lean"
sys.path.insert(0, str(ROOT / "tools"))

import lean_check as lc  # noqa: E402
import lesson  # noqa: E402

needs_lean = pytest.mark.skipif(shutil.which("lean") is None, reason="lean not installed")

# Tutorial World (lean/01-tutorial-world.ipynb), by exercise number.
PROOFS01 = {
    1: "rfl",
    2: "rw [h]\nrfl",
    3: "rw [h1]\nrw [h2]\nrfl",
    4: "rw [two_eq_succ_one]\nrw [one_eq_succ_zero]\nrfl",
    5: "rw [three_eq_succ_two, two_eq_succ_one, one_eq_succ_zero]\nrfl",
    6: "rw [← one_eq_succ_zero]\nrw [← two_eq_succ_one]\nrfl",
    7: "rw [add_zero]\nrw [add_zero]\nrfl",
    8: "repeat rw [add_zero]\nrfl",
    9: "rw [add_zero c]\nrw [add_zero b]\nrfl",
    10: "rw [one_eq_succ_zero]\nrw [add_succ]\nrw [add_zero]\nrfl",
    11: "rw [succ_eq_add_one]\nrfl",
    12: ("nth_rewrite 2 [two_eq_succ_one]\nrw [add_succ]\nrw [one_eq_succ_zero]\nrw [add_succ]\nrw [add_zero]\n"
         "rw [four_eq_succ_three]\nrw [three_eq_succ_two]\nrfl"),
}
# Addition World (lean/02-addition-world.ipynb).
PROOFS02 = {
    1: "rw [add_zero]\nrfl",
    2: "rw [add_succ]\nrw [hd]\nrfl",
    3: "induction n with d hd\nrw [add_zero]\nrfl\nrw [add_succ]\nrw [hd]\nrfl",
    4: "induction b with d hd\nrw [add_zero]\nrw [add_zero]\nrfl\nrw [add_succ]\nrw [hd]\nrw [add_succ]\nrfl",
    5: "induction b with d hd\nrw [add_zero]\nrw [zero_add]\nrfl\nrw [add_succ]\nrw [hd]\nrw [succ_add]\nrfl",
    6: ("induction c with d hd\nrw [add_zero]\nrw [add_zero]\nrfl\n"
        "rw [add_succ]\nrw [hd]\nrw [add_succ]\nrw [add_succ]\nrfl"),
    7: "rw [add_assoc]\nrw [add_comm b c]\nrw [add_assoc]\nrfl",
}
# Multiplication World (lean/03-multiplication-world.ipynb).
PROOFS03 = {
    1: "rw [one_eq_succ_zero]\nrw [mul_succ]\nrw [mul_zero]\nrw [zero_add]\nrfl",
    2: "induction m with d hd\nrw [mul_zero]\nrfl\nrw [mul_succ]\nrw [hd]\nrw [add_zero]\nrfl",
    3: ("induction b with d hd\nrw [mul_zero, mul_zero, add_zero]\nrfl\n"
        "rw [mul_succ, mul_succ, hd, add_succ, add_succ, add_right_comm]\nrfl"),
    4: "induction b with d hd\nrw [zero_mul, mul_zero]\nrfl\nrw [succ_mul, mul_succ, hd]\nrfl",
    5: "rw [mul_comm, mul_one]\nrfl",
    6: "rw [two_eq_succ_one, succ_mul, one_mul]\nrfl",
    7: ("induction c with d hd\nrw [add_zero, mul_zero, add_zero]\nrfl\n"
        "rw [add_succ, mul_succ, hd, mul_succ, add_assoc]\nrfl"),
    8: "rw [mul_comm, mul_add, mul_comm c a, mul_comm c b]\nrfl",
    9: "induction c with d hd\nrw [mul_zero, mul_zero, mul_zero]\nrfl\nrw [mul_succ, mul_succ, hd, mul_add]\nrfl",
}
# Power World (lean/04-power-world.ipynb).
PROOFS04 = {
    1: "rw [pow_zero]\nrfl",
    2: "rw [pow_succ]\nrw [mul_zero]\nrfl",
    3: "rw [one_eq_succ_zero]\nrw [pow_succ]\nrw [pow_zero]\nrw [one_mul]\nrfl",
    4: "induction m with d hd\nrw [pow_zero]\nrfl\nrw [pow_succ]\nrw [hd]\nrw [mul_one]\nrfl",
    5: "rw [two_eq_succ_one]\nrw [pow_succ]\nrw [pow_one]\nrfl",
    6: ("induction n with d hd\nrw [add_zero, pow_zero, mul_one]\nrfl\n"
        "rw [add_succ, pow_succ, pow_succ, hd, mul_assoc]\nrfl"),
    7: ("induction n with d hd\nrw [pow_zero, pow_zero, pow_zero, mul_one]\nrfl\n"
        "rw [pow_succ, pow_succ, pow_succ, hd]\nrw [mul_assoc (a ^ d) (b ^ d) (a * b)]\n"
        "rw [← mul_assoc (b ^ d) a b]\nrw [mul_comm (b ^ d) a]\nrw [mul_assoc a (b ^ d) b]\n"
        "rw [← mul_assoc (a ^ d) a (b ^ d * b)]\nrfl"),
    8: "induction n with d hd\nrw [mul_zero, pow_zero, pow_zero]\nrfl\nrw [pow_succ, hd, mul_succ, pow_add]\nrfl",
    9: ("rw [pow_two, pow_two, pow_two]\nrw [mul_add, add_mul, add_mul]\nrw [two_mul, add_mul]\nrw [mul_comm b a]\n"
        "rw [← add_assoc, ← add_assoc]\nrw [add_right_comm (a * a + a * b) (a * b) (b * b)]\n"
        "rw [add_right_comm (a * a) (a * b) (b * b)]\nrfl"),
}
# Implication World (lean/05-implication-world.ipynb). It needs Mathlib for `apply ... at`.
PROOFS05 = {
    1: "exact h1",
    2: "rw [zero_add] at h\nrw [zero_add] at h\nexact h",
    3: "apply h2 at h1\nexact h1",
    4: "rw [four_eq_succ_three] at h\nrw [← succ_eq_add_one] at h\napply succ_inj at h\nexact h",
    5: "apply succ_inj\nrw [succ_eq_add_one]\nrw [← four_eq_succ_three]\nexact h",
    6: "intro h\nexact h",
    7: "intro h\nrw [← succ_eq_add_one] at h\nrw [← succ_eq_add_one] at h\napply succ_inj at h\nexact h",
    8: "apply h2 at h1\nexact h1",
    9: "intro h\nrw [one_eq_succ_zero] at h\napply zero_ne_succ at h\nexact h",
    10: "symm\nexact zero_ne_one",
    11: ("intro h\nrw [add_succ, add_succ, add_zero] at h\nrepeat apply succ_inj at h\n"
         "apply zero_ne_succ at h\nexact h"),
}
def N(*lines):
    return "\n".join(lines)


# Algorithm World (lean/06-algorithm-world.ipynb).
PROOFS06 = {
    1: N("rw [← add_assoc]", "rw [add_comm a b]", "rw [add_assoc]", "rfl"),
    2: N("rw [add_assoc a b]", "rw [add_left_comm b c]", "rw [add_comm b d]", "rw [← add_assoc]", "rw [← add_assoc]", "rfl"),
    3: N("simp only [add_assoc, add_left_comm, add_comm]"),
    4: N("simp_add"),
    5: N("rw [← pred_succ a]", "rw [h]", "rw [pred_succ]", "rfl"),
    6: N("intro h", "rw [← is_zero_succ a]", "rw [h]", "rw [is_zero_zero]", "trivial"),
    7: N("contrapose! h", "apply succ_inj at h", "exact h"),
    8: N("decide"),
    9: N("decide"),
}
# Advanced Addition World (lean/07-advanced-addition-world.ipynb).
PROOFS07 = {
    1: N("induction n with d hd", "intro h", "rw [add_zero, add_zero] at h", "exact h", "intro h", "rw [add_succ, add_succ] at h", "apply succ_inj at h", "apply hd at h", "exact h"),
    2: N("intro h", "rw [add_comm n a, add_comm n b] at h", "apply add_right_cancel at h", "exact h"),
    3: N("intro h", "nth_rewrite 2 [← zero_add y] at h", "apply add_right_cancel at h", "exact h"),
    4: N("intro h", "rw [add_comm] at h", "apply add_left_eq_self at h", "exact h"),
    5: N("apply succ_ne_zero at h", "cases h"),
    6: N("cases b with d", "intro h", "rw [add_zero] at h", "exact h", "intro h", "rw [add_succ] at h", "apply succ_ne_zero at h", "cases h"),
    7: N("intro h", "rw [add_comm] at h", "apply add_right_eq_zero at h", "exact h"),
}
# ≤ World (lean/08-le-world.ipynb).
PROOFS08 = {
    1: N("use 3", "rfl"),
    2: N("use 0", "rw [add_zero]", "rfl"),
    3: N("use x", "rw [zero_add]", "rfl"),
    4: N("use 1", "rw [succ_eq_add_one]", "rfl"),
    5: N("cases h with c hc", "use succ c", "rw [hc, add_succ]", "rfl"),
    6: N("cases hxy with a ha", "cases hyz with b hb", "use a + b", "rw [hb, ha, add_assoc]", "rfl"),
    7: N("cases hx with y hy", "symm at hy", "apply add_right_eq_zero at hy", "exact hy"),
    8: N("cases hxy with a ha", "cases hyx with b hb", "rw [ha] at hb", "rw [add_assoc] at hb", "symm at hb", "apply add_right_eq_self at hb", "apply add_right_eq_zero at hb", "rw [hb, add_zero] at ha", "symm at ha", "exact ha"),
    9: N("right", "exact h"),
    10: N("cases h with hx hy", "right", "exact hx", "left", "exact hy"),
    11: N("induction y with d hd", "right", "exact zero_le x", "cases hd with h1 h2", "left", "cases h1 with e he", "use e + 1", "rw [he, succ_eq_add_one, add_assoc]", "rfl", "cases h2 with e he", "cases e with f", "rw [add_zero] at he", "left", "rw [he]", "exact le_succ_self d", "right", "use f", "rw [he, add_succ, succ_add]", "rfl"),
    12: N("cases hx with d hd", "use d", "rw [succ_add] at hd", "apply succ_inj at hd", "exact hd"),
    13: N("cases x with y", "left", "rfl", "right", "rw [one_eq_succ_zero] at hx", "apply le_of_succ_le_succ at hx", "apply le_zero at hx", "rw [hx, one_eq_succ_zero]", "rfl"),
    14: N("cases x with y", "left", "rfl", "cases y with z", "right", "left", "rw [one_eq_succ_zero]", "rfl", "right", "right", "rw [two_eq_succ_one] at hx", "apply le_of_succ_le_succ at hx", "rw [one_eq_succ_zero] at hx", "apply le_of_succ_le_succ at hx", "apply le_zero at hx", "rw [hx, two_eq_succ_one, one_eq_succ_zero]", "rfl"),
}
# Advanced Multiplication World (lean/09-advanced-multiplication-world.ipynb).
PROOFS09 = {
    1: N("cases h with d hd", "use d * t", "rw [hd, add_mul]", "rfl"),
    2: N("intro hb", "apply h", "rw [hb, mul_zero]", "rfl"),
    3: N("tauto"),
    4: N("cases a with d", "tauto", "use d", "rfl"),
    5: N("apply eq_succ_of_ne_zero at ha", "cases ha with n hn", "use n", "rw [hn, succ_eq_add_one, add_comm]", "rfl"),
    6: N("apply mul_left_ne_zero at h", "apply one_le_of_ne_zero at h", "apply mul_le_mul_right 1 b a at h", "rw [one_mul, mul_comm] at h", "exact h"),
    7: N("rw [h]", "exact one_ne_zero"),
    8: N("have h2 : x * y ≠ 0", "rw [h]", "exact one_ne_zero", "apply le_mul_right at h2", "rw [h] at h2", "apply le_one at h2", "cases h2 with h0 h1", "rw [h0, zero_mul] at h", "apply zero_ne_one at h", "cases h", "exact h1"),
    9: N("apply eq_succ_of_ne_zero at ha", "apply eq_succ_of_ne_zero at hb", "cases ha with c hc", "cases hb with d hd", "rw [hc, hd, mul_succ, add_succ]", "apply succ_ne_zero"),
    10: N("have h2 := mul_ne_zero a b", "tauto"),
    11: N("rw [mul_zero] at h", "symm at h", "apply mul_eq_zero at h", "cases h with h1 h2", "tauto", "rw [h2]", "rfl"),
    12: N("induction b with d hd generalizing c", "rw [mul_zero] at h", "symm at h", "apply mul_eq_zero at h", "cases h with h1 h2", "tauto", "rw [h2]", "rfl", "cases c with e", "rw [mul_succ, mul_zero] at h", "apply add_left_eq_zero at h", "tauto", "rw [mul_succ, mul_succ] at h", "apply add_right_cancel at h", "apply hd at h", "rw [h]", "rfl"),
    13: N("nth_rewrite 2 [← mul_one a] at h", "exact mul_left_cancel a b 1 ha h"),
}
WORLDS = {"01": ("01-tutorial-world", PROOFS01), "02": ("02-addition-world", PROOFS02),
          "03": ("03-multiplication-world", PROOFS03), "04": ("04-power-world", PROOFS04),
          "05": ("05-implication-world", PROOFS05), "06": ("06-algorithm-world", PROOFS06),
          "07": ("07-advanced-addition-world", PROOFS07), "08": ("08-le-world", PROOFS08),
          "09": ("09-advanced-multiplication-world", PROOFS09)}
NEEDS_MATHLIB = {"05", "06", "07", "08", "09"}
needs_mathlib = pytest.mark.skipif(not lc._lean_path(), reason="Mathlib isn't set up (tools/lean_mathlib.sh)")


def checks(nn, monkeypatch):
    monkeypatch.syspath_prepend(str(LEAN))
    for name in [m for m in sys.modules if re.fullmatch(r"checks\d\d|game", m)]:
        monkeypatch.delitem(sys.modules, name)
    return importlib.import_module(f"checks{nn}")


def said(capsys, fn, *args):
    assert fn(*args) is None
    return capsys.readouterr().out


@pytest.mark.parametrize("nn", WORLDS)
def test_names_levels_and_proofs_cover_the_same_exercises(nn, monkeypatch):
    check = checks(nn, monkeypatch)
    numbers = [n for n, _ in lesson.exercises(LEAN / f"checks{nn}.py")]
    assert numbers == sorted(check.LEVELS) == sorted(WORLDS[nn][1])
    for n, name in lesson.exercises(LEAN / f"checks{nn}.py"):   # a level that proves a lemma is named for it
        if check.LEVELS[n].name:
            assert name.replace("-", "_") == check.LEVELS[n].name


@pytest.mark.parametrize("nn", WORLDS)
def test_each_level_is_stated_as_the_prelude_states_it(nn, monkeypatch):
    """A level's statement and the lemma later levels use must be the same sentence."""
    check = checks(nn, monkeypatch)
    prelude = " ".join(lc.PRELUDE.read_text().split())
    for n, level in check.LEVELS.items():
        assert level.after in lc.ORDER
        if not level.name:
            continue
        kind = "axiom" if nn >= "03" else "theorem"   # the first two worlds keep their proofs in the prelude
        assert lc.playing(level.after) == lc.WORLD_OF[level.name]
        said = " ".join(f"{kind} {level.name} {level.context} : {level.goal} ".split()) + " "
        assert said in prelude, level.name
        i = lc.ORDER.index(level.name)
        assert lc.ORDER[i - 1] == level.after, f"{level.name} may use lemmas only up to the one before it"


@needs_lean
@pytest.mark.parametrize("nn,n", [(nn, n) for nn, (_, proofs) in WORLDS.items() for n in proofs])
def test_the_reference_proof_passes(nn, n, monkeypatch, capsys):
    if nn in NEEDS_MATHLIB and not lc._lean_path():
        pytest.skip("Mathlib isn't set up (tools/lean_mathlib.sh)")
    check = checks(nn, monkeypatch)
    out = said(capsys, getattr(check, f"ex{n}"), WORLDS[nn][1][n])
    assert out.startswith(f"Exercise {n}: correct.\n"), out
    assert out.rstrip().endswith("no goals")


@needs_lean
def test_a_blank_cell_shows_the_goal(monkeypatch, capsys):
    check = checks("03", monkeypatch)
    for blank in [(), (...,), ("",), ("-- your proof, one tactic to a line\n",)]:
        out = said(capsys, check.ex1, *blank)
        assert out.startswith("Exercise 1: type your proof under the %%prove line")
        assert "m : ℕ" in out and "⊢ m * 1 = m" in out
        assert "correct" not in out


@needs_lean
def test_an_unfinished_proof_shows_each_line_and_the_goals_left(monkeypatch, capsys):
    check = checks("03", monkeypatch)
    out = said(capsys, check.ex2, "induction m with d hd\nrw [mul_zero]")
    assert out.startswith("Exercise 2: not yet. Every line ran, and 2 goals are left.")
    assert "induction m with d hd   ⊢ 0 * 0 = 0   (and 1 more goal)" in out
    assert "rw [mul_zero]           ⊢ 0 = 0   (and 1 more goal)" in out
    assert "hd : 0 * d = 0" in out and "⊢ 0 * succ d = 0" in out
    assert "correct" not in out


@needs_lean
def test_a_failed_line_is_named_with_leans_message(monkeypatch, capsys):
    check = checks("03", monkeypatch)
    out = said(capsys, check.ex1, "rw [one_eq_succ_zero]\nrw [mul_succ]\nrw [mul_zero]\nrw [add_zero]\nrfl")
    assert out.startswith("Exercise 1: not yet. Lean stopped at `rw [add_zero]`.")
    assert "rw [mul_zero]           ⊢ 0 + m = m" in out and "?a + 0" in out
    assert ".lean" not in out and "/tmp" not in out and "/var" not in out
    out = said(capsys, check.ex1, "rw [one_eq_succ_zero]\nrw [nope]")
    assert "Unknown identifier `nope`" in out and "Goals before that line:\n  m : ℕ\n  ⊢ m * succ 0 = m" in out


@needs_lean
def test_a_level_cannot_use_itself_a_later_lemma_or_a_tactic_not_unlocked(monkeypatch, capsys):
    check = checks("03", monkeypatch)
    assert "Unknown identifier `mul_one`" in said(capsys, check.ex1, "rw [mul_one]\nrfl")
    assert "Unknown identifier `mul_comm`" in said(capsys, check.ex2, "rw [mul_comm, mul_zero]\nrfl")
    assert said(capsys, check.ex1, "simp") == "Exercise 1: not yet. `simp` isn't in the game yet.\n"
    assert said(capsys, check.ex1, "sorry") == "Exercise 1: not yet. `sorry` isn't in the game yet.\n"


@needs_lean
def test_play_runs_any_statement_and_counts_for_nothing(monkeypatch, capsys):
    check = checks("03", monkeypatch)
    game = sys.modules["game"]
    out = said(capsys, game.play, "(3 : ℕ) * succ 1 = 3 * 1 + 3", "rw [mul_succ]\nrfl", "mul_succ")
    assert out.startswith("Proved.") and "Exercise" not in out
    out = said(capsys, game.play, "(n : ℕ) : 0 + n = n", "induction n with d hd", "mul_succ")
    assert out.startswith("Every line ran, and 2 goals are left.") and "case step" in out
    assert "⊢ 0 * a = 0" in said(capsys, game.play, "(a : ℕ) : 0 * a = 0", "", "mul_succ")
    assert said(capsys, game.play, "", "rfl", "mul_succ").startswith("That didn't run")
    assert check.EXERCISES   # the checks module is what the notebook imports


def test_split_statement(monkeypatch):
    checks("03", monkeypatch)
    split = sys.modules["game"].split_statement
    assert split("(a b : ℕ) (h : a = b) : a + 0 = b") == ("(a b : ℕ) (h : a = b)", "a + 0 = b")
    assert split("(2 : ℕ) = succ 1") == ("", "(2 : ℕ) = succ 1")
    assert split(": (2 : ℕ) = succ 1") == ("", "(2 : ℕ) = succ 1")


def test_without_lean_a_check_says_so(monkeypatch, capsys):
    check = checks("03", monkeypatch)
    monkeypatch.setattr(lc, "available", lambda: False)
    out = said(capsys, check.ex1, "rfl")
    assert out.startswith("Exercise 1: Lean isn't installed here") and "correct" not in out


@needs_lean
@needs_mathlib
def test_implication_shows_a_changed_hypothesis_and_sees_only_its_own_branch(monkeypatch, capsys):
    check = checks("05", monkeypatch)
    out = said(capsys, check.ex7, "intro h\nrw [← succ_eq_add_one] at h")
    assert "intro h                       h : x + 1 = y + 1   ⊢ x = y" in out
    assert "rw [← succ_eq_add_one] at h   h : succ x = y + 1" in out
    assert "Unknown identifier `mul_comm`" in said(capsys, check.ex1, "exact mul_comm x x")   # another branch's lemma
    assert "Unknown identifier `succ_inj`" in said(capsys, check.ex3, "apply succ_inj at h1")   # a later level's
    out = said(capsys, check.ex1, "exact h2")
    assert out.startswith("Exercise 1: not yet. Lean stopped at `exact h2`.") and "no goals" not in out


def test_a_world_that_needs_mathlib_says_so_when_it_is_missing(monkeypatch, capsys):
    check = checks("05", monkeypatch)
    monkeypatch.setenv("LEAN_MATHLIB_HOME", "/nowhere")
    if shutil.which("lean") is None:
        pytest.skip("lean not installed")
    assert said(capsys, check.ex1, "exact h1") == f"Exercise 1: not yet. {lc.NO_MATHLIB}\n"
    assert lc.NO_MATHLIB in said(capsys, check.ex1)
    check03 = checks("03", monkeypatch)   # the worlds below need nothing
    assert said(capsys, check03.ex5, "rw [mul_comm, mul_one]\nrfl").startswith("Exercise 5: correct.")


@needs_lean
@needs_mathlib
def test_the_later_worlds_show_what_a_split_and_a_have_leave(monkeypatch, capsys):
    le = checks("08", monkeypatch)
    out = said(capsys, le.ex6, "cases hxy with a ha")
    assert "cases hxy with a ha   a : ℕ   ha : y = x + a" in out and "hxy" not in out.split("Goals now:")[1]
    out = said(capsys, le.ex10, "cases h with hx hy")
    assert "2 goals are left" in out and "case first" in out and "case second" in out
    assert "cases x with y   hx : 0 ≤ 1   ⊢ 0 = 0 ∨ 0 = 1   (and 1 more goal)" in said(capsys, le.ex13, "cases x with y")
    assert "Unknown identifier `mul_comm`" in said(capsys, le.ex2, "exact mul_comm x x")   # ≤ World has no `*`
    assert "`tauto` isn't in the game yet." in said(capsys, le.ex2, "tauto")
    am = checks("09", monkeypatch)
    out = said(capsys, am.ex8, "have h2 : x * y ≠ 0")
    assert "have h2 : x * y ≠ 0   ⊢ x * y ≠ 0   (and 1 more goal)" in out
    out = said(capsys, am.ex12, "induction b with d hd generalizing c")
    assert "hd : ∀ (c : ℕ), a * d = a * c → d = c" in out
    aa = checks("07", monkeypatch)
    out = said(capsys, aa.ex6, "cases b with d\nintro h")   # the next line is not read as a second name
    assert "cases b with d   ⊢ a + 0 = 0 → a = 0   (and 1 more goal)" in out
    al = checks("06", monkeypatch)
    assert said(capsys, al.ex8, "decide").startswith("Exercise 8: correct.")
    assert "not yet" in said(capsys, al.ex8, "rfl")
    assert "`cases` isn't in the game yet." in said(capsys, al.ex6, "cases a with d")


# ---------- the notebook as shipped ----------


def cells(nn):
    return json.loads((LEAN / f"{WORLDS[nn][0]}.ipynb").read_text())["cells"]


@pytest.mark.parametrize("nn", WORLDS)
def test_the_notebook_has_one_empty_proof_cell_for_each_exercise(nn):
    proofs = [c for c in cells(nn) if c["cell_type"] == "code" and "".join(c["source"]).startswith("%%prove")]
    numbers = []
    for cell in proofs:
        head, *body = "".join(cell["source"]).split("\n")
        numbers.append(int(head.split()[1]))
        assert all(not ln.split("--", 1)[0].strip() for ln in body), f"exercise {numbers[-1]} ships with a proof in it"
        printed = "".join("".join(o.get("text", "")) for o in cell["outputs"])
        assert printed.startswith(f"Exercise {numbers[-1]}: type your proof") and "correct" not in printed
    assert numbers == [n for n, _ in lesson.exercises(LEAN / f"checks{nn}.py")]


@pytest.mark.parametrize("nn", WORLDS)
def test_no_worked_example_states_an_exercise_and_proves_it(nn, monkeypatch):
    check = checks(nn, monkeypatch)
    goals = {" ".join(level.goal.split()) for level in check.LEVELS.values()}
    for cell in cells(nn):
        text = "".join(cell["source"])
        if cell["cell_type"] != "code" or not text.startswith("%%play"):
            continue
        printed = "".join("".join(o.get("text", "")) for o in cell["outputs"])
        stated = " ".join(text.split("\n")[0].split(" : ", 1)[-1].split())
        assert not (stated in goals and printed.startswith("Proved.")), text.split("\n")[0]


@pytest.mark.parametrize("nn", WORLDS)
def test_the_notebook_credits_the_game_and_its_license(nn):
    top = "".join(cells(nn)[0]["source"])
    assert "leanprover-community/NNG4" in top and "Apache 2.0" in top


def test_an_exercise_can_set_an_unlocked_tactic_or_lemma_aside():
    # Algorithm World unlocks simp_add, but its "by hand" exercise sets it aside.
    assert lc.refused("simp_add", "add_left_comm") == ""
    why = lc.refused("simp_add", "add_left_comm", frozenset({"simp_add", "simp"}))
    assert why == "`simp_add` is set aside in this exercise. Do it without `simp_add`."
    assert "`succ_inj` is set aside" in lc.refused("apply succ_inj at h\nexact h", "pred_succ", frozenset({"succ_inj"}))
    assert lc.refused("rw [add_comm]", "add_left_comm", frozenset({"simp_add"})) == ""


@needs_lean
def test_algorithm_world_checks_refuse_the_shortcut(monkeypatch, capsys):
    check = checks("06", monkeypatch)
    assert check.LEVELS[2].forbid == {"simp_add", "simp"}
    assert "`simp_add` is set aside" in said(capsys, check.ex2, "simp_add")
    assert "`simp_add` is set aside" in said(capsys, check.ex3, "simp_add")
    assert "`succ_inj` is set aside" in said(capsys, check.ex5, "apply succ_inj at h\nexact h")


@needs_lean
def test_the_last_exercises_of_a_world_use_only_that_worlds_tactics(monkeypatch, capsys):
    # Tutorial World's last two come after its last lemma, but induction is Addition World's.
    check = checks("01", monkeypatch)
    for n in (11, 12):
        assert check.LEVELS[n].world == "tutorial"
        out = said(capsys, getattr(check, f"ex{n}"), "induction a with d hd")
        assert out == f"Exercise {n}: not yet. `induction` isn't in the game yet.\n", out
