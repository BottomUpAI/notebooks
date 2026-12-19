import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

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
