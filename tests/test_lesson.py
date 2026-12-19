import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import lesson  # noqa: E402

BLANK = "Exercise 3: put your answer in place of the ...\n"


@lesson.exercise(3, "double")
def ex3(double=...):
    """double(x): twice x."""
    return None if double(2) == 4 else "It should give 4 for 2."


@lesson.exercise(4, "pair")
def ex4(a=..., b=...):
    return None if (a, b) == (1, 2) else f"Got {a}, {b}."


# --- the decorator ---

def test_blank_and_none_and_no_answers_print_the_blank_line(capsys):
    for call in (lambda: ex3(), lambda: ex3(...), lambda: ex3(None), lambda: ex4(1, ...), lambda: ex4(1, b=None)):
        assert call() is None
        assert capsys.readouterr().out == BLANK.replace("3", call.__code__.co_names[0][2:])


def test_right_and_wrong(capsys):
    ex3(lambda x: 2 * x)
    assert capsys.readouterr().out == "Exercise 3: correct.\n"
    ex3(lambda x: x)
    assert capsys.readouterr().out == "Exercise 3: not yet. It should give 4 for 2.\n"


def test_raising_uses_default_wording_and_never_raises(capsys):
    def boom(x):
        raise RuntimeError("went   wrong\n here " + "z" * 300)
    assert ex3(boom) is None
    out = capsys.readouterr().out
    assert out.startswith("Exercise 3: not yet. It raised RuntimeError: went wrong here zzz")
    assert len(out) == len("Exercise 3: not yet. It raised RuntimeError: ") + 160 + 1


def test_raised_hook_words_the_hint(capsys):
    @lesson.exercise(7, "seven", raised=lambda e: f"Oops, {type(e).__name__}.")
    def ex7(f=...):
        return f()
    ex7(lambda: 1 / 0)
    assert capsys.readouterr().out == "Exercise 7: not yet. Oops, ZeroDivisionError.\n"


def test_keyword_answers_pass_through(capsys):
    ex4(b=2, a=1)
    assert capsys.readouterr().out == "Exercise 4: correct.\n"
    ex4(1, b=3)
    assert capsys.readouterr().out == "Exercise 4: not yet. Got 1, 3.\n"


def test_wrapper_keeps_name_doc_and_declares():
    assert ex3.__name__ == "ex3" and ex3.__doc__ == "double(x): twice x."
    assert ex3.exercise == (3, "double")


# --- the reader ---

def checks(tmp_path, source, name="checks01.py"):
    path = tmp_path / name
    path.write_text(source)
    return path


def test_reads_decorators(tmp_path):
    path = checks(tmp_path, '''
import nothing_that_exists
exercise = functools.partial(lesson.exercise, raised=_raised)

@exercise(2, "second")
def ex2(x=...): ...

@exercise(1, "first", raised=None)
def ex1(x=...): ...

def _helper(): ...
''')
    assert lesson.exercises(path) == [(1, "first"), (2, "second")]


def test_reads_attribute_decorator(tmp_path):
    path = checks(tmp_path, '@lesson.exercise(1, "first")\ndef ex1(x=...): ...\n')
    assert lesson.exercises(path) == [(1, "first")]


def test_reads_table(tmp_path):
    path = checks(tmp_path, 'EXERCISES = {1: "teal", 3: "green-down"}\ndef ex1(c=...): ...\ndef ex3(c=...): ...\ndef solution(n): ...\n')
    assert lesson.exercises(path) == [(1, "teal"), (3, "green-down")]


def test_nothing_declared_and_no_checks_is_empty(tmp_path):
    assert lesson.exercises(checks(tmp_path, "import os\ndef helper(): ...\n")) == []


@pytest.mark.parametrize("source, says", [
    ('@exercise(1, "a")\ndef ex1(): ...\n@exercise(1, "b")\ndef ex1(): ...\n', "number 1 is declared twice"),
    ('@exercise(1, "a")\ndef ex1(): ...\n@exercise(2, "a")\ndef ex2(): ...\n', 'the name "a" is used twice'),
    ('@exercise(1, "Not_ok")\ndef ex1(): ...\n', '"Not_ok" isn\'t a name'),
    ('@exercise(1, "a")\ndef ex1(): ...\ndef ex2(): ...\n', "ex2 has no name"),
    ('EXERCISES = {1: "a", 2: "b"}\ndef ex1(): ...\n', "exercise 2 is named but there is no ex2"),
    ('@exercise(2, "a")\ndef ex1(): ...\n', "ex1 is declared as exercise 2"),
    ('EXERCISES = {1: "a"}\n@exercise(1, "a")\ndef ex1(): ...\n', "uses both a table and decorators"),
    ('EXERCISES = {1: name}\ndef ex1(): ...\n', "EXERCISES must be a plain {number: name} table"),
    ('@exercise(n, "a")\ndef ex1(): ...\n', "ex1's @exercise must give a number and a name"),
])
def test_rejects(tmp_path, source, says):
    with pytest.raises(ValueError) as e:
        lesson.exercises(checks(tmp_path, source))
    assert str(e.value).startswith("checks01.py: ") and says in str(e.value)


def test_reads_annotated_table_and_async_checks(tmp_path):
    assert lesson.exercises(checks(tmp_path, 'EXERCISES: dict = {1: "a"}\ndef ex1(): ...\n')) == [(1, "a")]
    assert lesson.exercises(checks(tmp_path, '@exercise(1, "a")\nasync def ex1(): ...\n')) == [(1, "a")]


def test_file_that_does_not_parse_is_named(tmp_path):
    with pytest.raises(ValueError) as e:
        lesson.exercises(checks(tmp_path, '@exercise(1, "a")\ndef ex1(:\n'))
    assert str(e.value) == "checks01.py: doesn't parse (line 2)"


# --- the run log (Dec 19: the learning record) ---

def runs():
    import json
    path = lesson._runs_log()
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def test_each_checked_answer_is_one_line_in_the_private_run_log(monkeypatch, capsys):
    monkeypatch.setattr(lesson, "notebook_of", lambda path: "cnns/01")
    ex3(lambda x: x)
    ex3(lambda x: 2 * x)
    ex3(lambda x: 1 / 0)
    ex3()                                      # a blank is not a run
    assert [(r["exercise"], r["n"], r["passed"], r["error"]) for r in runs()] == [
        ("double", 3, False, None), ("double", 3, True, None), ("double", 3, False, "ZeroDivisionError")]
    assert all(r["at"] and r["notebook"] == "cnns/01" and "hint" not in r for r in runs())


def test_a_check_outside_a_notebook_logs_nothing(capsys):
    ex3(lambda x: 2 * x)
    assert runs() == []


def test_a_run_names_its_notebook_from_the_checks_file_beside_it():
    assert lesson.notebook_of(Path("cnns/checks01.py")) == "cnns/01"
    assert lesson.notebook_of(Path("/x/nes/02-sprites/checks02.py")) == "nes/02"
    assert lesson.notebook_of(Path("/x/tests/test_lesson.py")) is None


def test_a_run_log_that_cannot_be_written_never_stops_a_check(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(lesson, "notebook_of", lambda path: "cnns/01")
    (tmp_path / "file").write_text("")
    monkeypatch.setattr(lesson, "_runs_log", lambda: tmp_path / "file" / "runs.jsonl")
    ex3(lambda x: 2 * x)
    assert capsys.readouterr().out == "Exercise 3: correct.\n"


def test_a_machine_without_the_private_folder_logs_nothing(monkeypatch, tmp_path):
    monkeypatch.setattr(lesson, "_runs_log", lambda: tmp_path / "nobody" / "drill" / "check-runs.jsonl")
    lesson.log_run("cnns/01", "relu", True, None)
    assert not (tmp_path / "nobody").exists()


# --- families whose checks print their own lines: shaders, NES, Lean (Dec 19) ---

TABLE = {1: "teal", 2: "repaired"}


def test_a_table_family_logs_its_run_by_the_name_in_its_table():
    lesson.table_run("/x/shaders/checks02.py", TABLE, 2, False)
    lesson.table_run("/x/shaders/checks02.py", TABLE, 1, True)
    lesson.table_run("/x/shaders/checks02.py", TABLE, 1, False, "ShaderError")
    assert [(r["notebook"], r["exercise"], r["n"], r["passed"], r["error"]) for r in runs()] == [
        ("shaders/02", "repaired", 2, False, None), ("shaders/02", "teal", 1, True, None),
        ("shaders/02", "teal", 1, False, "ShaderError")]


def test_a_table_run_outside_a_notebook_or_unnamed_logs_nothing_and_never_raises():
    lesson.table_run("/x/tests/test_lesson.py", TABLE, 1, True)    # not a checks file
    lesson.table_run("/x/shaders/checks02.py", TABLE, 9, True)      # no such exercise
    lesson.table_run(None, None, 1, True)
    assert runs() == []


def test_shader_checks_log_each_answer_never_the_answer(capsys):
    import importlib.util
    spec = importlib.util.spec_from_file_location("shaders_checks01", ROOT / "shaders" / "checks01.py")
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)
    check.ex3(0.5, 0.0025)
    check.ex3((4 + 0.5) / 5, (0 + 0.5) / 200)
    check.ex3(...)                               # a blank is not a run
    assert [(r["notebook"], r["exercise"], r["passed"]) for r in runs()] == [
        ("shaders/01", "u-of-column", False), ("shaders/01", "u-of-column", True)]
    assert all(set(r) == {"at", "notebook", "exercise", "n", "passed", "error"} for r in runs())


def lean_checks(monkeypatch, result, steps=(), failed=""):
    """lean/checks01 with Lean replaced by a trace that gives `result`."""
    import importlib.util
    monkeypatch.syspath_prepend(str(ROOT / "lean"))
    import lean_check
    monkeypatch.setattr(lean_check, "available", lambda: True)
    monkeypatch.setattr(lean_check, "trace_proof", lambda *a, **k: lean_check.Trace(result, list(steps), failed, "⊢ x"))
    spec = importlib.util.spec_from_file_location("lean_checks01", ROOT / "lean" / "checks01.py")
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)
    return check, lean_check


def test_lean_checks_log_each_proof_run_never_the_proof(monkeypatch, capsys):
    import lean_check
    check, lc = lean_checks(monkeypatch, lean_check.Result(True, ""))
    check.ex1("rfl")
    check.ex1(...)                                # a blank is not a run
    monkeypatch.setattr(lc, "trace_proof", lambda *a, **k: lc.Trace(lc.Result(False, "⊢ a = a", partial=True), [lc.Step("rw [h]", "⊢ a = a")]))
    check.ex2("rw [h]")
    monkeypatch.setattr(lc, "trace_proof", lambda *a, **k: lc.Trace(lc.Result(False, "unknown tactic"), [], "foo"))
    check.ex2("foo")
    monkeypatch.setattr(lc, "trace_proof", lambda *a, **k: lc.Trace(lc.Result(False, "uses `induction`, not yet unlocked"), []))
    check.ex3("induction a")
    monkeypatch.setattr(lc, "trace_proof", lambda *a, **k: lc.Trace(lc.Result(False, "", timed_out=True), []))
    check.ex3("rfl")                              # not checked, so not a run
    def boom(*a, **k):
        raise RuntimeError("no")
    monkeypatch.setattr(lc, "trace_proof", boom)
    check.ex4("rfl")                              # the check itself failed: not his run either
    assert [(r["notebook"], r["exercise"], r["passed"], r["error"]) for r in runs()] == [
        ("lean/01", "rfl", True, None), ("lean/01", "rw", False, None), ("lean/01", "rw", False, "LeanError"),
        ("lean/01", "two-hypotheses", False, "locked")]
    assert all(set(r) == {"at", "notebook", "exercise", "n", "passed", "error"} for r in runs())


def nes_checks(monkeypatch, n):
    import importlib.util
    monkeypatch.syspath_prepend(str(ROOT / "nes"))
    spec = importlib.util.spec_from_file_location(f"nes_checks0{n}", ROOT / "nes" / f"checks0{n}.py")
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)
    return check


def test_nes_checks_say_not_yet_when_his_function_raises_and_log_the_error_name(monkeypatch, capsys):
    """Reviewer, Dec 19: checks 02 and 03 called his function unguarded, so code that raised stopped the cell."""
    def boom(*a):
        raise IndexError("index 2 is out of bounds")
    c2, c3 = nes_checks(monkeypatch, 2), nes_checks(monkeypatch, 3)
    c2.ex1(boom)
    c2.ex5(boom)
    c3.ex2(boom)
    c3.ex3(boom)
    c3.ex2(lambda inputs, weights, bias: "a total")
    out = capsys.readouterr().out.splitlines()
    assert out[:4] == ["Exercise 1: not yet. It raised IndexError: index 2 is out of bounds",
                       "Exercise 5: not yet. It raised IndexError: index 2 is out of bounds",
                       "Exercise 2: not yet. It raised IndexError: index 2 is out of bounds",
                       "Exercise 3: not yet. It raised IndexError: index 2 is out of bounds"]
    assert out[4] == "Exercise 2: not yet. It should return the total, a number; it returns str."
    assert [(r["notebook"], r["exercise"], r["passed"], r["error"]) for r in runs()] == [
        ("nes/02", "neuron", False, "IndexError"), ("nes/02", "neuron2", False, "IndexError"),
        ("nes/03", c3.EXERCISES[2], False, "IndexError"), ("nes/03", c3.EXERCISES[3], False, "IndexError"),
        ("nes/03", c3.EXERCISES[2], False, None)]


def test_nes_checks_still_pass_a_right_answer(monkeypatch, capsys):
    import numpy as np
    c2, c3 = nes_checks(monkeypatch, 2), nes_checks(monkeypatch, 3)
    c2.ex1(lambda h, w, b: w * h + b > 0)
    c3.ex2(lambda inputs, weights, bias: bias + sum(x * w for x, w in zip(inputs, weights)))
    c3.ex3(lambda x, w, b: np.asarray(x) @ w + b)
    assert capsys.readouterr().out.splitlines() == ["Exercise 1: correct.", "Exercise 2: correct.", "Exercise 3: correct."]
