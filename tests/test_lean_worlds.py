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
WORLDS = {"01": ("01-tutorial-world", PROOFS01), "02": ("02-addition-world", PROOFS02),
          "03": ("03-multiplication-world", PROOFS03), "04": ("04-power-world", PROOFS04),
          "05": ("05-implication-world", PROOFS05)}
NEEDS_MATHLIB = {"05"}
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
