"""The Natural Number Game prelude and the checker that runs answers through lean."""
import pathlib
import shutil
import subprocess

import pytest

LEAN = shutil.which("lean")
pytestmark = pytest.mark.skipif(LEAN is None, reason="lean not installed")
PRELUDE = pathlib.Path(__file__).parent.parent / "lean" / "NNG.lean"


def run_with(tmp_path, extra: str) -> subprocess.CompletedProcess:
    f = tmp_path / "t.lean"
    f.write_text(PRELUDE.read_text() + "\n" + extra)
    return subprocess.run([LEAN, str(f)], capture_output=True, text=True, timeout=60)


def test_prelude_compiles(tmp_path):
    r = run_with(tmp_path, "")
    assert r.returncode == 0, r.stdout


def test_rw_does_not_finish_the_goal(tmp_path):
    # after the rewrite both sides match; the game's rw leaves that goal open
    r = run_with(tmp_path, "open MyNat in\nexample (a : MyNat) : succ (a + 0) = succ a := by\n  rw [add_zero]\n  guard_target =ₛ succ a = succ a\n  rfl\n")
    assert r.returncode == 0, r.stdout


def test_rfl_does_not_prove_add_zero(tmp_path):
    # addition is axioms, as in the game, so rfl can't compute through it
    r = run_with(tmp_path, "example (a : MyNat) : a + 0 = a := by\n  rfl\n")
    assert r.returncode != 0


def test_goals_print_the_games_way(tmp_path):
    r = run_with(tmp_path, "open MyNat in\nexample (n : MyNat) : 0 + n = n := by\n  induction n with d hd\n  trace_state\n  all_goals sorry\n")
    assert "0 + 0 = 0" in r.stdout and "0 + succ d = succ d" in r.stdout
    assert "zero" not in r.stdout and ".succ" not in r.stdout


# ---------- tools/lean_check.py ----------

import sys  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "tools"))
import lean_check as lc  # noqa: E402


def test_order_comes_from_the_prelude():
    assert lc.ORDER[:5] == ["one_eq_succ_zero", "two_eq_succ_one", "three_eq_succ_two", "four_eq_succ_three", "add_zero"]
    assert lc.ORDER[lc.ORDER.index("mul_zero") - 1] == "add_right_comm"
    assert lc.ORDER[lc.ORDER.index("pow_zero") - 1] == "mul_assoc"
    assert lc.ORDER[lc.ORDER.index("succ_inj") - 1] == "add_sq"
    assert lc.ORDER[lc.ORDER.index("add_left_comm") - 1] == "one_ne_zero"
    assert lc.ORDER[-1] == "mul_right_eq_self"


def test_prelude_upto_cuts_after_the_named_lemma():
    text = lc.prelude_upto("add_succ")
    assert "@lemma add_succ" in text and "@lemma succ_eq_add_one" not in text
    with pytest.raises(ValueError):
        lc.prelude_upto("nope")


def test_allowed_tactics_grow_by_world():
    assert "induction" not in lc.allowed_tactics("add_succ")
    assert {"rw", "rfl", "induction"} <= lc.allowed_tactics("zero_add")


def test_step_right_and_any_route_counts():
    args = ("(a : MyNat)", "succ (a + 0) = succ a", ["succ a = succ a"])
    assert lc.check_step(*args, "rw [add_zero]", "add_succ").ok
    assert lc.check_step(*args, "rw [add_zero a]", "add_succ").ok


def test_step_ascii_arrow_passes():
    assert lc.check_step("(a b : MyNat) (h : a = b)", "b + 0 = a + 0", ["a + 0 = a + 0"], "rw [<- h]", "add_succ").ok


def test_step_wrong_rewrite_shows_lean_message_without_paths():
    r = lc.check_step("(a : MyNat)", "succ (a + 0) = succ a", ["succ a = succ a"], "rw [add_succ]", "add_succ")
    assert not r.ok and "succ (a + 0) = succ a" in r.message
    assert ".lean" not in r.message and "/tmp" not in r.message and "/var" not in r.message
    assert "error:" not in r.message


def test_step_that_lands_elsewhere_names_both_goals():
    r = lc.check_step("(a : MyNat)", "a + succ 0 = succ a", ["succ (a + 0) = succ a"], "rw [← one_eq_succ_zero]", "add_succ")
    assert not r.ok
    assert "That gives:" in r.message and "a + 1 = succ a" in r.message
    assert "The card wants:" in r.message and "succ (a + 0) = succ a" in r.message


def test_step_that_finishes_the_goal_says_so():
    r = lc.check_step("(a : MyNat)", "a = a", ["a = a"], "rfl", "add_succ")
    assert not r.ok and "finished the goal" in r.message


def test_step_meant_to_finish():
    assert lc.check_step("(a : MyNat)", "a = a", [], "rfl", "add_succ").ok


def test_step_meant_to_finish_that_does_not():
    r = lc.check_step("(a : MyNat)", "a + 0 = a", [], "rw [add_zero]", "add_succ")
    assert not r.ok and "a = a" in r.message


def test_induction_step_has_two_targets():
    assert lc.check_step("(n : MyNat)", "0 + n = n", ["0 + 0 = 0", "0 + succ d = succ d"], "induction n with d hd", "succ_eq_add_one").ok


def test_rfl_cannot_unfold_a_numeral_at_any_cut():
    # the seal on numerals must sit in the header, not after the numeral lemmas
    r = lc.check_proof("", "(2 : MyNat) = succ (succ 0)", "rfl", "one_eq_succ_zero")
    assert not r.ok


def test_proof_right():
    typed = "induction n with d hd\nrw [add_zero]\nrfl\nrw [add_succ, hd]\nrfl"
    assert lc.check_proof("(n : MyNat)", "0 + n = n", typed, "succ_eq_add_one").ok


def test_proof_keeps_relative_indentation_and_tabs():
    typed = "induction n with d hd\n\t· rw [add_zero]\n\t  rfl\n\t· rw [add_succ, hd]\n\t  rfl"
    assert lc.check_proof("(n : MyNat)", "0 + n = n", typed, "succ_eq_add_one").ok


def test_proof_unfinished_shows_the_goal_left():
    r = lc.check_proof("(n : MyNat)", "0 + n = n", "induction n with d hd\nrw [add_zero]\nrfl", "succ_eq_add_one")
    assert not r.ok and "0 + succ d = succ d" in r.message


def test_tactics_outside_the_game_are_refused_before_lean_runs(monkeypatch):
    monkeypatch.setattr(lc.subprocess, "run", lambda *a, **k: pytest.fail("lean ran"))
    for typed in ("simp", "sorry", "decide", "omega", "exact add_zero a", "rw [add_zero]; simp",
                  "repeat simp", "· simp", "rw [by simp]", "induction a with d hd"):
        r = lc.check_proof("(a : MyNat)", "a + 0 = a", typed, "add_succ")
        assert not r.ok and "isn't in the game yet" in r.message, typed


def test_a_later_lemma_is_not_available():
    r = lc.check_proof("(a b : MyNat)", "a + b = b + a", "rw [add_comm]\nrfl", "succ_add")
    assert not r.ok


def test_goal_text_matches_the_game():
    assert lc.goal_text("(a b : MyNat) (h : a = b)", "succ a = succ b", "add_succ") == "a b : ℕ\nh : a = b\n⊢ succ a = succ b"


def test_goal_text_refuses_a_goal_that_does_not_parse():
    with pytest.raises(ValueError):
        lc.goal_text("(a : MyNat)", "a +* = a", "add_succ")


def test_timeout_is_reported(monkeypatch):
    monkeypatch.setattr(lc, "TIMEOUT", 0.001)
    r = lc.check_proof("(a : MyNat)", "a = a", "rfl", "add_succ")
    assert not r.ok and r.timed_out


# ---------- from the final review ----------

STEP = ("(a : MyNat)", "succ (a + 0) = succ a", ["succ a = succ a"])


@pytest.mark.parametrize("typed", [
    "induction c with | base => simp [add_zero] | step d hd => simp [add_succ, hd]",
    "rw [(by? simp [add_zero] : a + b + c = a + (b + c))]\nrfl",
    "rw (config := {}) [add_assoc]",
    "induction c with d hd simp",
    "rfl simp",
])
def test_automation_cannot_ride_along_on_a_proof(typed, monkeypatch):
    monkeypatch.setattr(lc.subprocess, "run", lambda *a, **k: pytest.fail("lean ran"))
    r = lc.check_proof("(a b c : MyNat)", "a + b + c = a + (b + c)", typed, "add_comm")
    assert not r.ok and "game" in r.message, typed


@pytest.mark.parametrize("typed", [
    "rw [sorryAx (a + 0 = a) false]",
    "rw [congrArg succ (add_zero a)]",
    "rw [id (add_zero a)]",
    "rw [(Classical.choice ⟨add_zero a⟩)]",
    "rw [Eq.symm (Eq.symm (add_zero a))]",
    "rw [MyNat.add_zero]",
    "rw [add_zero (id a)]" if False else "rw [add_zero (a : MyNat)]",
])
def test_rw_takes_only_lemmas_and_hypotheses(typed, monkeypatch):
    monkeypatch.setattr(lc.subprocess, "run", lambda *a, **k: pytest.fail("lean ran"))
    r = lc.check_step(*STEP, typed, "add_succ")
    assert not r.ok and "game" in r.message, typed


@pytest.mark.parametrize("typed", [
    "rw [add_zero]", "rw [add_zero a]", "rw [← add_zero a] ; rw [add_zero, add_zero]", "rw [add_zero (a)]",
    "rw [add_zero] -- by hand", "repeat rw [add_zero]", "nth_rewrite 1 [add_zero]", "  rw  [ add_zero ]  ",
])
def test_game_style_steps_are_not_refused(typed):
    assert lc.refused(typed, "add_succ") == "", typed


def test_game_style_proofs_are_not_refused():
    for typed in ("-- twice\nrw [add_zero, add_zero]\nrfl", "rw [add_zero,\n  add_zero]\nrfl",
                  "rw [h] at h2 ⊢\nrfl", "induction n with d hd\n· rw [add_zero]\n  rfl\n· rw [add_succ, hd]\n  rfl",
                  "rw [add_comm b, add_assoc]", "rw [add_succ 0 (succ d)]", "repeat rfl"):
        assert lc.refused(typed, "add_assoc") == "", typed


def test_a_locked_lemma_is_named_in_the_message():
    r = lc.check_proof("(a b : MyNat)", "a + b = b + a", "rw [add_comm]\nrfl", "succ_add")
    assert not r.ok and "add_comm" in r.message


def test_goal_text_refuses_an_unknown_name():
    with pytest.raises(ValueError):
        lc.goal_text("(a b : MyNat) (h : a = b)", "a + b = c", "add_succ")


def test_cases_indented_under_induction_without_bullets_still_check():
    typed = "induction n with d hd\n  rw [add_zero]\n  rfl\n  rw [add_succ, hd]\n  rfl"
    assert lc.check_proof("(n : MyNat)", "0 + n = n", typed, "succ_eq_add_one").ok


# A proof whose lines all run but leave goals is unfinished, not wrong: the goals left are what
# the game would show him next (his call, Dec 7).

def test_a_proof_that_runs_so_far_is_partial_and_carries_the_goals_left():
    r = lc.check_proof("(n : MyNat)", "succ n = n + 1", "rw [one_eq_succ_zero]", "add_succ")
    assert not r.ok and r.partial and r.message == "n : ℕ\n⊢ succ n = n + succ 0"


def test_a_partial_proof_shows_every_goal_left_with_its_case():
    r = lc.check_proof("(n : MyNat)", "0 + n = n", "induction n with d hd", "succ_eq_add_one")
    assert r.partial and "case base\n⊢ 0 + 0 = 0" in r.message and "case step" in r.message


def test_a_tactic_that_fails_is_not_partial():
    r = lc.check_proof("(n : MyNat)", "succ n = n + 1", "rw [one_eq_succ_zero]\nrw [add_zero]", "add_succ")
    assert not r.ok and not r.partial and "Did not find" in r.message


def test_a_finished_proof_and_a_refused_one_are_not_partial(monkeypatch):
    assert not lc.check_proof("(n : MyNat)", "succ n = n + 1", "rw [one_eq_succ_zero, add_succ, add_zero]\nrfl", "add_succ").partial
    assert not lc.check_proof("(a : MyNat)", "a + 0 = a", "simp", "add_succ").partial


# ---------- trace_proof: a proof with the goals after each line ----------


def test_trace_gives_the_goal_after_each_line_and_the_start():
    t = lc.trace_proof("(a : MyNat)", "succ (a + 0) = succ a", "rw [add_zero]\nrfl", "add_succ")
    assert t.result.ok and t.failed == ""
    assert t.start == "a : ℕ\n⊢ succ (a + 0) = succ a"
    assert [(s.line, s.goals) for s in t.steps] == [("rw [add_zero]", "a : ℕ\n⊢ succ a = succ a"), ("rfl", "")]


def test_trace_agrees_with_check_proof_on_a_partial_proof():
    args = ("(n : MyNat)", "0 + n = n", "induction n with d hd\nrw [add_zero]", "succ_eq_add_one")
    t, r = lc.trace_proof(*args), lc.check_proof(*args)
    assert t.result.partial and r.partial and t.result.message == r.message
    assert [s.line for s in t.steps] == ["induction n with d hd", "rw [add_zero]"]
    assert "case step" in t.steps[0].goals and "0 + succ d = succ d" in t.steps[0].goals


def test_trace_stops_at_the_failed_line_and_keeps_the_lines_before_it():
    t = lc.trace_proof("(a : MyNat)", "succ (a + 0) = succ a", "rw [add_zero]\nrw [add_succ]\nrfl", "add_succ")
    assert not t.result.ok and not t.result.partial and t.failed == "rw [add_succ]"
    assert [s.line for s in t.steps] == ["rw [add_zero]"]
    assert ".lean" not in t.result.message and "/var" not in t.result.message


def test_trace_keeps_a_rewrite_list_over_two_lines_as_one_step_and_handles_bullets():
    t = lc.trace_proof("(a : MyNat)", "succ (a + 0) = succ a", "rw [add_zero, -- first\n  ← add_zero a]\n-- a note\nrw [add_zero]\nrfl", "add_succ")
    assert t.result.ok and [s.line for s in t.steps] == ["rw [add_zero,\n← add_zero a]", "rw [add_zero]", "rfl"]
    t = lc.trace_proof("(n : MyNat)", "0 + n = n", "induction n with d hd\n· rw [add_zero]\n  rfl\n· rw [add_succ]\n  rw [hd]\n  rfl", "succ_eq_add_one")
    assert t.result.ok and len(t.steps) == 6 and t.steps[2].goals == "" and t.steps[-1].goals == ""


def test_trace_refuses_what_check_proof_refuses():
    t = lc.trace_proof("(a : MyNat)", "a + 0 = a", "simp", "add_succ")
    assert not t.result.ok and t.result.message == "`simp` isn't in the game yet." and t.steps == []


def test_a_rewrite_takes_a_product_as_an_argument():
    assert lc.check_proof("(a b c : MyNat)", "a * b + c = c + a * b", "rw [add_comm (a * b) c]\nrfl", "mul_succ").ok


def test_multiplication_has_axioms_only_and_no_new_tactic():
    assert lc.WORLD_OF["mul_zero"] == lc.WORLD_OF["mul_assoc"] == "multiplication"
    assert lc.allowed_tactics("mul_succ") == lc.allowed_tactics("add_assoc")
    assert not lc.check_proof("(a : MyNat)", "a * 0 = 0", "rfl", "add_right_comm").ok   # nothing to compute with


def test_the_last_lemma_can_be_the_cut():
    """The file's opening comment mentions `-- @end` too; the cut is at the real one."""
    text = lc.prelude_upto(lc.ORDER[-1])
    assert text.rstrip().endswith("axiom mul_right_eq_self (a b : ℕ) (ha : a ≠ 0) (h : a * b = a) : b = 1")
    assert lc.check_proof("(a : ℕ)", "a = a", "rfl", "add_sq").ok or not lc._lean_path()


# ---------- worlds: a level sees the worlds its own world stands on ----------


def test_worlds_come_from_the_prelude_and_each_has_its_rules():
    assert lc.WORLDS == ["tutorial", "addition", "multiplication", "power", "implication", "algorithm",
                         "advanced_addition", "le", "advanced_multiplication"]
    assert set(lc.DEPENDS) == set(lc.WORLD_TACTICS) == set(lc.WORLDS)
    for world, on in lc.DEPENDS.items():   # a world stands only on worlds above it in the file
        assert all(lc.WORLDS.index(w) < lc.WORLDS.index(world) for w in on), world
    assert set(lc.WORLD_IMPORTS) <= set(lc.WORLDS)
    assert set(lc.WORLDS) == set(lc.DEPENDS) == set(lc.WORLD_TACTICS)
    assert set(lc.WORLD_OF) == set(lc.ORDER)
    for world, on in lc.DEPENDS.items():   # a world stands only on worlds above it in the file
        assert all(lc.WORLDS.index(w) < lc.WORLDS.index(world) for w in on)


def test_below_follows_the_map_and_not_the_file(monkeypatch):
    assert lc.below("power") == ["tutorial", "addition", "multiplication"]
    monkeypatch.setitem(lc.DEPENDS, "power", ("addition",))   # as a branch would be
    assert lc.below("power") == ["tutorial", "addition"]
    text = lc.prelude_upto("pow_succ")
    assert "axiom pow_succ" in text and "theorem add_comm" in text and "axiom mul_comm" not in text
    text = lc.prelude_upto("mul_assoc")   # the branch's first level: the lemma above it is another world's
    assert "theorem add_comm" in text and "axiom mul_assoc" not in text and "pow_zero" not in text


def test_a_level_plays_in_the_world_of_the_next_lemma():
    assert lc.playing("succ_eq_add_one") == "addition" and lc.playing("zero_add") == "addition"
    assert lc.playing("mul_assoc") == "power" and lc.playing(lc.ORDER[-1]) == lc.WORLD_OF[lc.ORDER[-1]]
    with pytest.raises(ValueError):
        lc.playing("nope")


def test_an_exercise_after_a_worlds_last_lemma_can_stay_in_that_world():
    # Without `world`, the level after succ_eq_add_one is Addition World's, with induction.
    assert "induction" in lc.allowed_tactics("succ_eq_add_one")
    assert "induction" not in lc.allowed_tactics("succ_eq_add_one", "tutorial")
    assert "isn't in the game yet" in lc.refused("induction a with d hd", "succ_eq_add_one", world="tutorial")
    assert "cases" not in lc.allowed_tactics("succ_ne_succ", "algorithm")
    assert lc.imports_for("one_ne_zero", "implication") == ["Mathlib.Tactic.ApplyAt"]
    text = lc.prelude_upto("succ_eq_add_one", "tutorial")
    assert "succ_eq_add_one" in text and "@world addition" not in text
    with pytest.raises(ValueError):
        lc.playing("succ_eq_add_one", "multiplication")   # only its own world or the next


def test_powers_take_the_games_numbers_as_exponents_and_rewrites_take_powers():
    assert lc.check_proof("(a : ℕ)", "a ^ succ 0 = a", "rw [pow_succ, pow_zero, one_mul]\nrfl", "pow_succ").ok
    assert lc.check_proof("(a b : ℕ)", "a ^ 2 * b = b * a ^ 2", "rw [mul_comm (a ^ 2) b]\nrfl", "pow_succ").ok
    assert not lc.check_proof("(a : ℕ)", "a ^ 0 = 1", "rfl", "pow_succ").ok


# ---------- Implication World: a branch of the map, tactics that take terms, Mathlib ----------

needs_mathlib = pytest.mark.skipif(not lc._lean_path(), reason="Mathlib isn't set up (tools/lean_mathlib.sh)")


def test_implication_stands_on_addition_only():
    assert lc.below("implication") == ["tutorial", "addition"]
    assert lc.playing("add_sq") == "implication"   # its first level: the lemma above it in the file is Power's
    text = lc.prelude_upto("add_sq")
    assert text.startswith("import Mathlib.Tactic.ApplyAt\n")
    assert "theorem add_comm" in text and "axiom mul_comm" not in text and "axiom add_sq" not in text
    assert "succ_inj" not in text.split("-- @world addition")[1]
    assert "theorem succ_inj" in lc.prelude_upto("succ_inj") and "zero_ne_succ" not in lc.prelude_upto("succ_inj").split("@world implication")[1]
    assert lc.imports_for("mul_assoc") == [] and not lc.prelude_upto("mul_assoc").startswith("import")


def test_term_tactics_are_allowed_only_from_implication_on_and_only_in_the_games_shapes():
    assert {"exact", "apply", "intro", "symm"} <= lc.allowed_tactics("add_sq")
    assert not {"exact", "apply", "intro", "symm"} & lc.allowed_tactics("pow_pow")
    monkey = lc._lean_path() or None
    if monkey is None:
        pytest.skip("Mathlib isn't set up, so nothing in this world gets as far as the shapes")
    ok = ["exact h", "exact zero_ne_one", "exact succ_inj a b h", "apply succ_inj", "apply h2 at h1", "intro h",
          "intro a b", "symm", "symm at h", "repeat apply succ_inj at h", "rw [zero_add] at h", "exact (h)"]
    for answer in ok:
        assert lc.refused(answer, "one_ne_zero") == "", answer
    bad = ["exact by rfl", "exact Nat.rec h", "exact h.symm", "exact fun x => x", "exact?", "exact",
           "apply succ_inj at h ⊢", "intro ⟨a, b⟩", "exact sorry", "exact @h", "simp at h", "apply h $ g", "exact h ▸ g"]
    for answer in bad:
        assert lc.refused(answer, "one_ne_zero") != "", answer


@needs_mathlib
def test_implication_tactics_run_with_mathlib_on_the_path():
    args = ("(x : ℕ) (h : x + 1 = 4)", "x = 3")
    proof = "rw [four_eq_succ_three] at h\nrw [← succ_eq_add_one] at h\napply succ_inj at h\nexact h"
    assert lc.check_proof(*args, proof, "succ_inj").ok
    t = lc.trace_proof(*args, proof, "succ_inj")
    assert t.result.ok and "h : x = 3" in t.steps[2].goals
    assert lc.goal_text("(x y : ℕ) (h : x ≠ y)", "y ≠ x", "succ_inj") == "x y : ℕ\nh : x ≠ y\n⊢ y ≠ x"
    r = lc.check_proof("(x y : ℕ) (h : x = y)", "x = y", "exact mul_comm x y", "succ_inj")
    assert not r.ok and "Unknown identifier `mul_comm`" in r.message


@needs_mathlib
def test_a_line_lean_recovers_from_is_still_where_the_trace_stops():
    t = lc.trace_proof("(x y : ℕ) (h : x = y)", "y = x", "symm\nexact nope\nrfl", "succ_inj")
    assert not t.result.ok and t.failed == "exact nope" and [s.line for s in t.steps] == ["symm"]


def test_without_mathlib_the_world_is_refused_with_how_to_get_it(monkeypatch):
    monkeypatch.setenv("LEAN_MATHLIB_HOME", "/nowhere")
    assert lc.refused("exact h", "succ_inj") == lc.NO_MATHLIB
    assert lc.refused("rfl", "mul_succ") == ""
    with pytest.raises(ValueError, match="Mathlib"):
        lc.goal_text("(a : ℕ)", "a = a", "succ_inj")


# ---------- the last four worlds ----------

def test_the_last_four_worlds_stand_where_the_games_imports_put_them():
    assert lc.below("algorithm") == ["tutorial", "addition", "implication"]
    assert lc.below("advanced_addition") == ["tutorial", "addition", "implication", "algorithm"]
    assert lc.below("le") == ["tutorial", "addition", "implication", "algorithm", "advanced_addition"]
    assert lc.below("advanced_multiplication") == [w for w in lc.WORLDS if w not in ("power", "advanced_multiplication")]
    assert lc.playing("one_ne_zero") == "algorithm" and lc.playing("succ_ne_succ") == "advanced_addition"
    assert lc.playing("add_left_eq_zero") == "le" and lc.playing("le_two") == "advanced_multiplication"
    assert lc.imports_for("le_refl") == ["Mathlib.Tactic.ApplyAt", "Mathlib.Tactic.Contrapose"]
    assert lc.imports_for("le_two")[-2:] == ["Mathlib.Tactic.Tauto", "Mathlib.Tactic.Have"]


def test_a_worlds_first_level_sees_what_the_world_opens_with():
    text = lc.prelude_upto("add_left_eq_zero")   # ≤ World's first level
    own = text.split("-- @world le\n")[1]
    assert "def le (a b : ℕ)" in own and '"use " term' in own and "-- @lemma" not in own
    assert "axiom mul_comm" not in text and "tauto" not in text
    text = lc.prelude_upto("le_two")   # Advanced Multiplication's first level sees `*` and `≤`
    assert "axiom mul_comm" in text and "axiom le_total" in text and "axiom add_sq" not in text
    assert "generalizing" in text.split("-- @world advanced_multiplication\n")[1]


def test_the_later_tactics_are_held_to_the_games_shapes():
    if not lc._lean_path():
        pytest.skip("Mathlib isn't set up, so nothing in these worlds gets as far as the shapes")
    last = "mul_left_cancel"
    ok = ["simp only [add_assoc, add_left_comm, add_comm]", "simp_add", "trivial", "decide", "contrapose! h",
          "cases b with d", "cases h with c hc", "cases h", "use a + b", "use succ c", "left", "right", "tauto",
          "have h2 : x * y ≠ 0", "have h2 := mul_ne_zero a b", "have h : ∃ n, a = succ n", "have h : a ≤ b ∨ b ≤ a",
          "induction b with d hd generalizing c", "exact succ_ne_zero _", "apply mul_le_mul_right 1 b a at h"]
    for answer in ok:
        assert lc.refused(answer, last) == "", answer
    bad = ["simp", "simp [add_comm]", "simp only [add_comm] at h", "simp only [Nat.add_comm]", "simp_all", "decide +kernel",
           "contrapose h", "contrapose!", "cases h with ⟨a, b⟩", "cases h with a b c", "rcases h with a | b", "obtain ⟨a, b⟩ := h",
           "use by rfl", "use", "left; simp", "tauto!", "have h2 : x = 1 := by rfl", "have := h", "have h : x.succ = 1",
           "induction b with d hd generalizing", "trivial h", "omega", "exfalso", "constructor", "exists 0"]
    for answer in bad:
        assert lc.refused(answer, last) != "", answer
    assert lc.refused("induction b with d hd generalizing c", "le_trans") != ""   # not before the last world
    assert lc.refused("cases h with a b", "add_left_comm") == "`cases` isn't in the game yet."
    assert lc.refused("use 0", "add_right_cancel") == "`use` isn't in the game yet."
    assert lc.refused("rfl x", "add_zero") != "" and lc.refused("rfl", "add_zero") == ""


needs_lean_and_mathlib = pytest.mark.skipif(not (lc.available() and lc._lean_path()), reason="needs lean and Mathlib")


@needs_lean_and_mathlib
def test_decide_settles_numerals_and_nothing_else():
    assert lc.check_proof("", "(7 : ℕ) + 5 = 12", "decide", "succ_ne_succ").ok
    assert lc.check_proof("", "(7 : ℕ) + 5 ≠ 13", "decide", "succ_ne_succ").ok
    assert lc.check_proof("", "succ 2 + 1 = 4", "decide", "succ_ne_succ").ok
    assert not lc.check_proof("", "(7 : ℕ) + 5 = 13", "decide", "succ_ne_succ").ok
    assert not lc.check_proof("", "(7 : ℕ) + 5 ≠ 12", "decide", "succ_ne_succ").ok
    assert not lc.check_proof("(a : ℕ)", "a + 0 = a", "decide", "succ_ne_succ").ok


@needs_lean_and_mathlib
def test_cases_reads_the_kind_of_thing_it_is_given():
    exists = lc.trace_proof("(x y : ℕ) (h : x ≤ y)", "x ≤ y", "cases h with c hc", "le_refl")
    assert exists.steps[0].goals == "x y c : ℕ\nhc : y = x + c\n⊢ x ≤ y"
    either = lc.trace_proof("(x : ℕ) (h : x = 0 ∨ x = 1)", "x = x", "cases h with h0 h1", "le_refl")
    assert either.steps[0].goals.count("⊢") == 2 and "h0 : x = 0" in either.steps[0].goals
    number = lc.trace_proof("(x : ℕ)", "x = x", "cases x with y", "le_refl")
    assert "⊢ 0 = 0" in number.steps[0].goals and "⊢ succ y = succ y" in number.steps[0].goals
    false = lc.check_proof("(a b : ℕ) (h : succ a = 0)", "a = b", "apply succ_ne_zero at h\ncases h", "le_refl")
    assert false.ok


@needs_lean_and_mathlib
def test_le_is_not_seen_through_by_rfl_or_decide():
    assert not lc.check_proof("(x : ℕ)", "x ≤ x", "rfl", "le_two").ok
    assert not lc.check_proof("", "(1 : ℕ) ≤ 2", "decide", "le_two").ok
    assert lc.check_proof("", "(1 : ℕ) ≤ 2", "use 1\ndecide", "le_two").ok
