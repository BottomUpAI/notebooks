import itertools

import pytest

import teach

_n = itertools.count()

GOOD = '''from teach import Exercise
EXERCISES = {
    "double": Exercise(
        setup="xs = [1, 2]",
        tests="assert double(xs) == [2, 4]",
        solution="def double(xs):\\n    return [2*x for x in xs]",
        notes="A comprehension reads as the result.",
    ),
}
'''

BROKEN = '''from teach import Exercise
EXERCISES = {
    "ok": Exercise(setup="", tests="assert f() == 1", solution="def f():\\n    return 1"),
    "bad": Exercise(setup="", tests="assert f() == 2", solution="def f():\\n    return 1"),
}
'''


def _module(tmp_path, monkeypatch, src):
    name = f"exmod_{next(_n)}"
    (tmp_path / f"{name}.py").write_text(src)
    monkeypatch.syspath_prepend(str(tmp_path))
    return name


@pytest.fixture
def fixture_mod(tmp_path, monkeypatch):
    return _module(tmp_path, monkeypatch, GOOD)


@pytest.fixture
def broken_mod(tmp_path, monkeypatch):
    return _module(tmp_path, monkeypatch, BROKEN)


def test_try_cell_passes(fixture_mod, capsys):
    teach.use(fixture_mod)
    assert teach.try_cell("double", "def double(xs):\n    return [x + x for x in xs]") is True
    assert "✅ double" in capsys.readouterr().out


def test_try_cell_reports_failure(fixture_mod, capsys):
    teach.use(fixture_mod)
    assert teach.try_cell("double", "def double(xs):\n    return xs") is False
    assert "got [1, 2], expected [2, 4]" in capsys.readouterr().out


def test_unknown_id_lists_known(fixture_mod, capsys):
    teach.use(fixture_mod)
    assert teach.try_cell("nope", "") is False
    assert "double" in capsys.readouterr().out


def test_reveal_prints_solution_and_notes(fixture_mod, capsys):
    teach.use(fixture_mod)
    teach.reveal("double")
    out = capsys.readouterr().out
    assert "[2*x for x in xs]" in out and "reads as the result" in out


def test_validate_catches_a_broken_reference(broken_mod):
    assert list(teach.validate(broken_mod)) == ["bad"]


def test_try_magic_runs_cell_in_kernel_then_checks(fixture_mod, capsys):
    shell_mod = pytest.importorskip("IPython.testing.globalipapp")
    ip = shell_mod.get_ipython()
    teach.load_ipython_extension(ip)
    teach.use(fixture_mod)
    ip.run_cell("xs = [1, 2]")
    ip.run_cell_magic("try", "double", "def double(xs):\n    return [x * 2 for x in xs]")
    assert "✅ double" in capsys.readouterr().out
    assert "double" in ip.user_ns          # the code stays defined for later cells


def test_try_checks_in_a_fresh_namespace_not_the_kernel(fixture_mod):
    teach.use(fixture_mod)  # setup xs = [1, 2]
    assert teach.try_cell("double", "def double(xs):\n    return [x * 2 for x in xs]") is True
    # a function reading the global xs sees the setup's xs, not a kernel's
    assert teach.try_cell("double", "def double(ys):\n    return [y * 2 for y in xs]") is True


CHAIN = '''from teach import Exercise
EXERCISES = {
    "a": Exercise(setup="", tests="assert a() == 1", solution="def a():\\n    return 1"),
    "b": Exercise(setup="", tests="assert b() == 2", solution="def b():\\n    return a() + 1", requires=("a",)),
    "c": Exercise(setup="", tests="assert c() == 4", solution="def c():\\n    return b() * 2", requires=("b",)),
}
'''


@pytest.fixture
def chain_mod(tmp_path, monkeypatch):
    return _module(tmp_path, monkeypatch, CHAIN)


def test_requires_missing_says_which_first(chain_mod, capsys):
    teach.use(chain_mod)
    assert teach.try_cell("b", "def b():\n    return a() + 1") is False
    assert "Run a's cell until it passes first." in capsys.readouterr().out


def test_requires_uses_the_learners_own_earlier_code(chain_mod):
    teach.use(chain_mod)
    teach.try_cell("a", "def a():\n    return 1")
    assert teach.try_cell("b", "def b():\n    return a() + 1") is True
    assert teach.try_cell("c", "def c():\n    return b() * 2") is True  # transitive: a, then b
    teach.try_cell("a", "def a():\n    return 5")  # a later wrong a() breaks b, honestly
    assert teach.try_cell("b", "def b():\n    return a() + 1") is False


def test_validate_resolves_requires_with_references(chain_mod):
    assert teach.validate(chain_mod) == {}


def test_use_reloads_an_edited_module(tmp_path, monkeypatch):
    name = _module(tmp_path, monkeypatch, GOOD)
    teach.use(name)
    (tmp_path / f"{name}.py").write_text(GOOD.replace("== [2, 4]", "== [9]"))
    teach.use(name)
    assert teach.try_cell("double", "def double(xs):\n    return [9]") is True


BOTH = '''from teach import Exercise
EXERCISES = {
    "evens": Exercise(
        setup="",
        tests="assert evens([1, 2, 4]) == [2, 4]",
        solution="def evens(xs):\\n    out = []\\n    for x in xs:\\n        if x % 2 == 0:\\n            out.append(x)\\n    return out",
        pythonic="def evens(xs):\\n    return [x for x in xs if x % 2 == 1]",
        notes="A filter.",
    ),
}
'''


def test_validate_checks_the_pythonic_form_too(tmp_path, monkeypatch):
    name = _module(tmp_path, monkeypatch, BOTH)
    assert list(teach.validate(name)) == ["evens (pythonic)"]


def test_reference_md_labels_loop_and_pythonic():
    ex = teach.Exercise(setup="", tests="", solution="LOOP", pythonic="PY", notes="Why.")
    md = teach.reference_md(ex)
    assert md.startswith("<details><summary>Reference</summary>") and md.rstrip().endswith("</details>")
    assert md.index("**Loop**") < md.index("LOOP") < md.index("**Pythonic**") < md.index("PY") < md.index("Why.")


def test_reference_md_without_pythonic_has_no_labels():
    md = teach.reference_md(teach.Exercise(setup="", tests="", solution="ONLY"))
    assert "ONLY" in md and "**Loop**" not in md and "**Pythonic**" not in md


def test_a_failing_earlier_attempt_is_not_used(chain_mod, capsys):
    teach.use(chain_mod)
    teach.try_cell("a", "def a():\n    return 5")          # fails
    capsys.readouterr()
    assert teach.try_cell("b", "def b():\n    return a() + 1") is False
    out = capsys.readouterr().out
    assert "Run a's cell until it passes first." in out and "got" not in out


def test_try_magic_accepts_ipython_syntax(fixture_mod, capsys):
    shell_mod = pytest.importorskip("IPython.testing.globalipapp")
    ip = shell_mod.get_ipython()
    teach.load_ipython_extension(ip)
    teach.use(fixture_mod)
    ip.run_cell_magic("try", "double", "def double(xs):\n    return [x * 2 for x in xs]\n%time double([1])")
    assert "✅ double" in capsys.readouterr().out


def test_marks_are_colored(fixture_mod, capsys):
    teach.use(fixture_mod)
    teach.try_cell("double", "def double(xs):\n    return [x + x for x in xs]")
    assert "\x1b[1;32m✅ double\x1b[0m" in capsys.readouterr().out
    teach.try_cell("double", "def double(xs):\n    return xs")
    out = capsys.readouterr().out
    assert "\x1b[1;31m❌ double\x1b[0m" in out and "✗" not in out


def test_an_exercise_has_no_rating_unless_given_one():
    from teach import Exercise, reference_md
    ex = Exercise(setup="", tests="", solution="x = 1")
    assert ex.rating is None
    assert reference_md(ex) == reference_md(ex, show_rating=True)      # nothing to show
    rated = Exercise(setup="", tests="", solution="x = 1", rating=2)
    assert "Rating" not in reference_md(rated)
    assert "Rating 2 · atom" in reference_md(rated, show_rating=True)


WHOLE = GOOD.replace('notes="A comprehension reads as the result.",', 'notes="", rating=4,') + "LOG_ATTEMPTS = True\n"
RIGHT_DOUBLE = "def double(xs):\n    return [x + x for x in xs]"
WRONG_DOUBLE = "def double(xs):\n    return xs"


@pytest.fixture
def attempts(tmp_path, monkeypatch):
    (tmp_path / "private").mkdir()
    log = tmp_path / "private" / "drill" / "whole-problems.jsonl"
    monkeypatch.setattr(teach, "_attempts_log", lambda: log)
    return log


def _lines(log):
    import json
    return [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []


@pytest.fixture
def whole_mod(tmp_path, monkeypatch):
    return _module(tmp_path, monkeypatch, WHOLE)


def test_a_pass_with_a_word_logs_how_it_went(whole_mod, attempts):
    teach.use(whole_mod)
    teach.try_cell("double", WRONG_DOUBLE, "alone")
    teach.try_cell("double", WRONG_DOUBLE)
    assert _lines(attempts) == []                      # a failed run logs nothing
    assert teach.try_cell("double", RIGHT_DOUBLE, "alone") is True
    (line,) = _lines(attempts)
    assert {k: line[k] for k in ("module", "exercise", "rating", "how", "tries")} == {
        "module": whole_mod, "exercise": "double", "rating": 4, "how": "alone", "tries": 3}
    assert line["at"][:2] == "20"


def test_a_pass_is_logged_once(whole_mod, attempts):
    teach.use(whole_mod)
    teach.try_cell("double", RIGHT_DOUBLE, "hint")
    teach.try_cell("double", RIGHT_DOUBLE, "alone")
    assert [l["how"] for l in _lines(attempts)] == ["hint"]


def test_a_pass_without_a_word_asks_for_one(whole_mod, attempts, capsys):
    teach.use(whole_mod)
    assert teach.try_cell("double", RIGHT_DOUBLE) is True
    assert "Say how it went: %%try double alone, hint or reference" in capsys.readouterr().out
    assert _lines(attempts) == []
    teach.try_cell("double", RIGHT_DOUBLE, "reference")     # the word can come on a rerun
    assert [(l["how"], l["tries"]) for l in _lines(attempts)] == [("reference", 2)]


def test_a_mistyped_word_still_checks_the_answer(whole_mod, attempts, capsys):
    teach.use(whole_mod)
    assert teach.try_cell("double", RIGHT_DOUBLE, "alnoe") is True
    out = capsys.readouterr().out
    assert "✅ double" in out and "alone, hint or reference" in out
    assert _lines(attempts) == []


def test_an_ordinary_notebook_never_logs(fixture_mod, attempts, capsys):
    teach.use(fixture_mod)
    assert teach.try_cell("double", RIGHT_DOUBLE, "alone") is True
    assert teach.try_cell("double", RIGHT_DOUBLE) is True
    assert _lines(attempts) == [] and "Say how it went" not in capsys.readouterr().out


def test_the_magic_takes_the_word_after_the_id(whole_mod, attempts):
    shell_mod = pytest.importorskip("IPython.testing.globalipapp")
    ip = shell_mod.get_ipython()
    teach.load_ipython_extension(ip)
    teach.use(whole_mod)
    ip.run_cell_magic("try", "double  alone", RIGHT_DOUBLE)
    assert [l["how"] for l in _lines(attempts)] == ["alone"]


def test_a_log_that_cannot_be_written_never_breaks_the_check(whole_mod, tmp_path, monkeypatch, capsys):
    blocker = tmp_path / "private"
    blocker.mkdir()
    (blocker / "drill").write_text("a file where the folder should be")
    monkeypatch.setattr(teach, "_attempts_log", lambda: blocker / "drill" / "whole-problems.jsonl")
    teach.use(whole_mod)
    assert teach.try_cell("double", RIGHT_DOUBLE, "alone") is True
    assert "✅ double" in capsys.readouterr().out


def test_no_private_folder_means_no_log_and_no_folder_made(whole_mod, tmp_path, monkeypatch):
    monkeypatch.setattr(teach, "_attempts_log", lambda: tmp_path / "nobody" / "drill" / "whole-problems.jsonl")
    teach.use(whole_mod)
    assert teach.try_cell("double", RIGHT_DOUBLE, "alone") is True
    assert not (tmp_path / "nobody").exists()


def test_a_problem_already_in_the_log_is_not_logged_again_by_a_new_kernel(whole_mod, attempts):
    teach.use(whole_mod)
    teach.try_cell("double", RIGHT_DOUBLE, "alone")
    teach.use(whole_mod)                                  # a restart, then Run All
    teach.try_cell("double", RIGHT_DOUBLE, "alone")
    assert len(_lines(attempts)) == 1


def test_each_try_of_a_dsa_exercise_is_a_line_in_the_check_run_log(fixture_mod, monkeypatch, capsys):
    import json
    import lesson
    teach.use(fixture_mod)
    monkeypatch.setattr(teach, "MODULE", "arrays.ex09_prefix_suffix")
    teach.try_cell("double", "def double(xs):\n    return xs")
    teach.try_cell("double", "def double(xs):\n    return xs[")
    teach.try_cell("double", "def double(xs):\n    return [2*x for x in xs]")
    runs = [json.loads(line) for line in lesson._runs_log().read_text().splitlines()]
    assert [(r["notebook"], r["exercise"], r["passed"], r["error"]) for r in runs] == [
        ("arrays/09", "double", False, "value"), ("arrays/09", "double", False, "SyntaxError"),
        ("arrays/09", "double", True, None)]


def test_a_module_outside_a_subject_logs_no_runs(fixture_mod, capsys):
    import lesson
    teach.use(fixture_mod)
    teach.try_cell("double", "def double(xs):\n    return xs")
    assert not lesson._runs_log().exists()
