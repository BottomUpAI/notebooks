"""Checks for the exercises in 01-notation-and-logs.

    import checks01 as check
    check.ex12("a^(m+n)")

Each answer is one expression, typed as a string in the notation the math cards read. The check
is tools/math_check.py, the same one the cards use, so an answer that passes here passes on a
card. A check prints one line and never raises; in Jupyter it then shows, typeset, how the answer
was read. `check.read("1/2x")` shows a reading on its own.
"""
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: how every check reports, and where exercises get their names)
import math_check  # noqa: E402
from math_check import Spec  # noqa: E402

# n: (the spec, the right side). `ask` is the question's own expression: typing it back is a miss.
QUESTIONS = {
    1: (Spec("identity"), "5a b^3"),
    2: (Spec("identity"), "(x + 1)/(2x)"),
    3: (Spec("identity"), "sin^2(x) cos(x)"),
    4: (Spec("identity"), "arctan(x)/2"),
    5: (Spec("identity"), "x e^(-x^2)"),
    6: (Spec("identity"), "ln(x) - log(x, 2)"),
    7: (Spec("identity"), "2pi sqrt(x) + |x|"),
    8: (Spec("value", ask="1/4 + 1/2"), "3/4"),
    9: (Spec("value", ask="3/4 * 2/3"), "1/2"),
    10: (Spec("value", ask="sqrt(1/2)"), "sqrt(2)/2"),
    11: (Spec("value", ask="log(100)"), "2"),
    12: (Spec("identity", ask="a^m a^n"), "a^(m + n)"),
    13: (Spec("identity", ask="a^m/a^n"), "a^(m - n)"),
    14: (Spec("identity", ask="(a^m)^n"), "a^(m n)"),
    15: (Spec("identity", ask="(a b)^n"), "a^n b^n"),
    16: (Spec("identity", ask="a^0"), "1"),
    17: (Spec("identity", ask="a^-n"), "1/a^n"),
    18: (Spec("value", ask="27^(2/3)"), "9"),
    19: (Spec("identity", ask="ln(e^x)"), "x"),
    20: (Spec("identity", ask="e^ln(x)"), "x"),
    21: (Spec("identity", ask="ln(x y)"), "ln(x) + ln(y)"),
    22: (Spec("identity", ask="ln(x/y)"), "ln(x) - ln(y)"),
    23: (Spec("identity", ask="ln(x^n)"), "n ln(x)"),
    24: (Spec("identity", ask="log(x, b)", forms=["only:ln"]), "ln(x)/ln(b)"),
    25: (Spec("value", ask="log(1)"), "0"),
    26: (Spec("identity", ask="log(b, b)"), "1"),
    27: (Spec("identity", ask="log(x y)"), "log(x) + log(y)"),
    28: (Spec("identity", ask="e^(2ln(x))", forms=["no-logs"]), "x^2"),
    29: (Spec("identity", ask="2^log(x, 2)"), "x"),
}

_read = []   # the last answer's reading, for the echo after the line


def _jupyter() -> bool:
    try:
        from IPython import get_ipython
    except ImportError:
        return False
    shell = get_ipython()
    return shell is not None and hasattr(shell, "kernel")


def echo(text: str) -> dict:
    """How `text` reads: one line in the typed notation, and typeset (a display bundle)."""
    expr = math_check.parse(text)
    return {"text/plain": f"read as: {math_check.render(expr)}",
            "text/latex": f"$\\displaystyle \\text{{read as }} {math_check.latex(expr)}$"}


def _show(bundle: dict) -> None:
    if _jupyter():
        from IPython.display import display
        display(bundle, raw=True)
    else:
        print(bundle["text/plain"])


def read(text: str) -> None:
    """Show how `text` reads, without checking it against anything."""
    try:
        _show(echo(text))
    except math_check.MathParseError as e:
        print(f"can't be read: {e}")


def exercise(n, name):
    """lesson.exercise, then the echo of what was read (in Jupyter only, so the line stays one line)."""
    def wrap(fn):
        checked = lesson.exercise(n, name)(fn)

        @functools.wraps(checked)
        def run(answer=None):
            if isinstance(answer, str) and answer.strip() in ("", "..."):
                answer = ...
            _read.clear()
            checked(answer)
            if _read and _jupyter():
                _show(echo(_read[0]))
        return run
    return wrap


def _grade(n: int, answer) -> str | None:
    if not isinstance(answer, str):
        return f'Type the answer as a string, in quotes: check.ex{n}("...")'
    spec, expected = QUESTIONS[n]
    result = math_check.check(spec, answer, expected)
    if result.read:
        _read.append(answer)
    if result.ok:
        return None
    return result.hint or "that isn't equal to the right side"


@exercise(1, "typing-implicit-product")
def ex1(answer): return _grade(1, answer)


@exercise(2, "typing-fraction")
def ex2(answer): return _grade(2, answer)


@exercise(3, "typing-function-power")
def ex3(answer): return _grade(3, answer)


@exercise(4, "typing-inverse-trig")
def ex4(answer): return _grade(4, answer)


@exercise(5, "typing-e-power")
def ex5(answer): return _grade(5, answer)


@exercise(6, "typing-logs")
def ex6(answer): return _grade(6, answer)


@exercise(7, "typing-root-abs-pi")
def ex7(answer): return _grade(7, answer)


@exercise(8, "exact-value")
def ex8(answer): return _grade(8, answer)


@exercise(9, "lowest-terms")
def ex9(answer): return _grade(9, answer)


@exercise(10, "rationalized-denominator")
def ex10(answer): return _grade(10, answer)


@exercise(11, "evaluated-function")
def ex11(answer): return _grade(11, answer)


@exercise(12, "product-rule")
def ex12(answer): return _grade(12, answer)


@exercise(13, "quotient-rule")
def ex13(answer): return _grade(13, answer)


@exercise(14, "power-of-a-power")
def ex14(answer): return _grade(14, answer)


@exercise(15, "power-of-a-product")
def ex15(answer): return _grade(15, answer)


@exercise(16, "zero-exponent")
def ex16(answer): return _grade(16, answer)


@exercise(17, "negative-exponent")
def ex17(answer): return _grade(17, answer)


@exercise(18, "fractional-exponent")
def ex18(answer): return _grade(18, answer)


@exercise(19, "ln-of-exp")
def ex19(answer): return _grade(19, answer)


@exercise(20, "exp-of-ln")
def ex20(answer): return _grade(20, answer)


@exercise(21, "log-product-rule")
def ex21(answer): return _grade(21, answer)


@exercise(22, "log-quotient-rule")
def ex22(answer): return _grade(22, answer)


@exercise(23, "log-power-rule")
def ex23(answer): return _grade(23, answer)


@exercise(24, "change-of-base")
def ex24(answer): return _grade(24, answer)


@exercise(25, "log-of-one")
def ex25(answer): return _grade(25, answer)


@exercise(26, "log-of-the-base")
def ex26(answer): return _grade(26, answer)


@exercise(27, "vary-base-ten-product")
def ex27(answer): return _grade(27, answer)


@exercise(28, "vary-two-ln")
def ex28(answer): return _grade(28, answer)


@exercise(29, "vary-base-two-inverse")
def ex29(answer): return _grade(29, answer)
