"""The math notebooks: every shown solution passes its check, a shown first try fails with the
message of the form rule it breaks, and `math` is a subject the tracker reads."""
import contextlib
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import lesson  # noqa: E402
import math_check  # noqa: E402
import tracker  # noqa: E402

NOTEBOOK = ROOT / "math" / "01-notation-and-logs.ipynb"
CHECKS = ROOT / "math" / "checks01.py"
SOLUTION = re.compile(r"<summary>Solution to exercise (\d+)</summary>\s*```python\n(.*?)```", re.S)
CALL = re.compile(r'^check\.ex(\d+)\("((?:[^"\\]|\\.)*)"\)\s*$')

# Section 2 of notebook 01: each form exercise shows a first try failing with its rule's message.
FIRST_TRIES = {8: ("0.75", "exact"), 9: ("6/12", "lowest"), 10: ("1/sqrt(2)", "rationalized"),
               11: ("log(10*10)", "evaluated")}


def checks():
    spec = importlib.util.spec_from_file_location("math_checks01", CHECKS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cells():
    return json.loads(NOTEBOOK.read_text())["cells"]


def solutions():
    found = {}
    for c in cells():
        if c["cell_type"] == "markdown":
            for n, body in SOLUTION.findall("".join(c["source"])):
                m = CALL.match(body.strip())
                assert m and int(m[1]) == int(n), body
                found[int(n)] = m[2]
    return found


def printed(fn, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        fn(*args)
    return out.getvalue()


def test_every_solution_passes_its_check():
    check, shown = checks(), solutions()
    assert sorted(shown) == [n for n, _ in lesson.exercises(CHECKS)]
    for n, answer in shown.items():
        assert printed(getattr(check, f"ex{n}"), answer) == f"Exercise {n}: correct.\n", (n, answer)


def test_a_wrong_form_fails_with_its_rule():
    check = checks()
    shown = {"".join(c["source"]).strip(): c for c in cells() if c["cell_type"] == "code"}
    for n, (wrong, rule) in FIRST_TRIES.items():
        line = f"Exercise {n}: not yet. {math_check.MESSAGES[rule]}\n"
        assert printed(getattr(check, f"ex{n}"), wrong) == line
        cell = shown[f'check.ex{n}("{wrong}")']   # the notebook shows that first try, and its output
        assert line in "".join("".join(o.get("text", "")) for o in cell["outputs"])


def test_math_is_a_subject():
    assert tracker.SUBJECTS["Math"] == ("math",)


def test_a_blank_or_unreadable_answer_prints_one_line():
    check = checks()
    assert printed(check.ex1, "...") == "Exercise 1: put your answer in place of the ...\n"
    assert printed(check.ex1, "") == "Exercise 1: put your answer in place of the ...\n"
    assert printed(check.ex1, "3x^2 y +").startswith("Exercise 1: not yet. can't read")
    assert printed(check.ex14, "a^(mn)") == "Exercise 14: not yet. unknown name: mn\n"


def test_a_wrong_value_says_where_it_differs_and_the_echo_shows_the_reading():
    check = checks()
    assert printed(check.ex2, "(x+1)/2x").startswith("Exercise 2: not yet. at x = ")
    bundle = check.echo("(x+1)/2x")
    assert bundle["text/plain"] == "read as: x*(x/2 + 1/2)"
    assert bundle["text/latex"].startswith("$\\displaystyle \\text{read as } ")
    assert check.echo("ln|x|")["text/plain"] == "read as: ln(|x|)"


def test_exercise_cells_are_blank_and_the_title_is_house_style():
    sources = ["".join(c["source"]) for c in cells()]
    assert sources[0].startswith("# Math 1: notation, exponents and logs\n")
    blanks = [s for s in sources if s.startswith("# Exercise ")]
    assert len(blanks) == len(lesson.exercises(CHECKS))
    for s in blanks:
        n = int(s.split()[2])
        assert s == f'# Exercise {n}\ncheck.ex{n}("...")', s


def test_typing_the_question_back_in_another_spelling_is_refused():
    check = checks()
    line = "Exercise 20: not yet. that's the question: give the other side\n"
    assert printed(check.ex20, "exp(ln(x))") == line and printed(check.ex20, "e^ln(x)") == line
    assert printed(check.ex20, "x") == "Exercise 20: correct.\n"
    assert printed(check.ex19, "ln(exp(x))") == "Exercise 19: not yet. that's the question: give the other side\n"


@pytest.mark.parametrize("n, question", [(8, "1/4 + 1/2"), (9, "3/4 * 2/3"), (11, "log(100)")])
def test_typing_a_form_question_back_is_refused(n, question):
    line = f"Exercise {n}: not yet. that's the question: give the other side\n"
    assert printed(getattr(checks(), f"ex{n}"), question) == line


def test_the_instructions_ex24_and_ex28_state_are_checked():
    check = checks()
    assert printed(check.ex24, "log(x)/log(b)") == "Exercise 24: not yet. use only ln\n"
    assert printed(check.ex24, "ln(x)/ln(b)") == "Exercise 24: correct.\n"
    assert printed(check.ex28, "e^(ln(x^2))") == "Exercise 28: not yet. type it without logs\n"
    assert printed(check.ex28, "x^2") == "Exercise 28: correct.\n"
