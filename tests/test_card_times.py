import json

import card_times as ct


class Shown:
    def __init__(self, card_id):
        self.card_id = card_id


def ticking(*values):
    it = iter(values)
    return lambda: next(it)


def test_shown_to_graded_is_timed_with_the_misses_in_order(tmp_path):
    path = tmp_path / "t.jsonl"
    ct.shown(8, clock=ticking(100.0))
    ct.miss(8, "your code\n  raised SyntaxError: invalid syntax")
    ct.miss(8, "test 2\n  got [1], expected [2]")
    ct.graded(Shown(8), 2, "cell", clock=ticking(142.34), path=path)
    row = json.loads(path.read_text())
    assert row["card"] == 8 and row["kind"] == "cell" and row["grade"] == "hard"
    assert row["seconds"] == 42.3 and row["misses"] == ["SyntaxError", "value"]


def test_a_second_grade_or_a_card_never_shown_has_no_time(tmp_path):
    path = tmp_path / "t.jsonl"
    ct.shown(7, clock=ticking(0.0))
    ct.graded(Shown(7), 3, "code", clock=ticking(5.0), path=path)
    ct.graded(Shown(7), 1, "code", clock=ticking(9.0), path=path)
    first, second = ct.read(path)
    assert first["seconds"] == 5.0 and first["kind"] == "code"
    assert second["seconds"] is None and second["misses"] == []


def test_only_slips():
    assert ct.only_slips({"misses": ["SyntaxError", "NameError"]})
    assert not ct.only_slips({"misses": ["SyntaxError", "value"]})
    assert not ct.only_slips({"misses": []})
    assert ct.label("NameError") == "NameError" and ct.label("") == "value"


def test_an_unwritable_log_never_stops_a_drill(tmp_path, capsys):
    ct.shown(7)
    ct.graded(Shown(7), 3, "code", path=tmp_path)      # a directory: can't be opened for append
    assert "not logged" in capsys.readouterr().out


def test_a_held_grade_is_timed_to_when_it_was_decided(tmp_path):
    """The cell drill sends a passed card's grade while the next card is up; that wait isn't time on the card."""
    class C:
        card_id = 901
    ct.shown(901, clock=lambda: 0.0)
    ct.stop(901, clock=lambda: 5.0)
    ct.graded(C(), 3, "code", clock=lambda: 50.0, path=tmp_path / "t.jsonl")
    assert json.loads((tmp_path / "t.jsonl").read_text())["seconds"] == 5.0


def test_each_failed_try_keeps_its_code(tmp_path):
    path = tmp_path / "t.jsonl"
    ct.shown(9, clock=ticking(0.0))
    ct.miss(9, "test 1\n  got 1, expected 2", "def f(xs):\n    return 1")
    ct.miss(9, "raised NameError: name 'x' is not defined", "def f(xs):\n    return x")
    ct.graded(Shown(9), 1, "cell", clock=ticking(3.0), path=path)
    row = json.loads(path.read_text())
    assert row["attempts"] == ["def f(xs):\n    return 1", "def f(xs):\n    return x"]


def test_a_clean_pass_writes_no_attempts(tmp_path):
    path = tmp_path / "t.jsonl"
    ct.shown(10, clock=ticking(0.0))
    ct.graded(Shown(10), 3, "cell", clock=ticking(3.0), path=path)
    assert "attempts" not in json.loads(path.read_text())


def test_facts_noted_for_a_card_go_into_its_graded_row(tmp_path):
    path = tmp_path / "t.jsonl"
    ct.shown(9, clock=ticking(0.0))
    ct.note(9, session="s1", position=2, outcome="passed")
    ct.graded(Shown(9), 3, "code", clock=ticking(4.0), path=path)
    row = ct.read(path)[0]
    assert (row["session"], row["position"], row["outcome"]) == ("s1", 2, "passed")


def test_noted_facts_never_overwrite_the_row_or_outlive_it(tmp_path):
    path = tmp_path / "t.jsonl"
    ct.shown(9, clock=ticking(0.0))
    ct.note(9, grade="sneaky", attempts=["x"], session="s1")
    ct.graded(Shown(9), 3, "code", clock=ticking(4.0), path=path)
    ct.graded(Shown(9), 1, "code", clock=ticking(9.0), path=path)
    first, second = ct.read(path)
    assert first["grade"] == "good" and "attempts" not in first
    assert "session" not in second


def test_a_skip_is_its_own_line_in_its_own_log(tmp_path):
    path = tmp_path / "skips.jsonl"
    ct.shown(5, clock=ticking(10.0))
    ct.miss(5, "raised NameError: nope", "y")
    ct.skipped(Shown(5), "cell", clock=ticking(13.0), path=path, session="s1")
    row = ct.read(path)[0]
    assert row["card"] == 5 and row["kind"] == "cell" and row["outcome"] == "skipped"
    assert row["seconds"] == 3.0 and row["misses"] == ["NameError"] and row["session"] == "s1"
    assert "attempts" not in row
