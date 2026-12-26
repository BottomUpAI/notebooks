"""Run code against hidden test cases and say what went wrong, readably.

A card's or exercise's tests are Python statements: a string whose cases are
separated by blank lines, or a list of cases (used as given, so a case may
contain blank lines). Each case runs in a fresh namespace: setup, then your
code, then the case, under a time limit. The first failing case comes back as
a short message naming the failing statement, e.g.

    assert total(nums) == 8
      got 0, expected 8

Cases can use these helpers (already in their namespace):
    close(got, want)          floats, element-wise for lists/tuples
    same_items(got, want)     unordered results; duplicates count
    unchanged(fn, *args)      calls fn(*args); fails if it changed its input
    against(fn, ref, gen, n)  n random inputs gen(rng) -> args tuple, compared
                              with the reference; reports the smallest failing input
                              as the call that failed, e.g. total([1, 2])

Used by tools/teach.py (%%try), tools/cell_cards.py (%%submit) and
tools/add_cell_cards.py.
"""

from __future__ import annotations

import ast
import copy
import html
import io
import math
import random
import re
import reprlib
import signal
import sys
import threading
from collections import Counter
from contextlib import contextmanager, redirect_stdout

LIMIT = 300  # characters per value shown in a message

_repr = reprlib.Repr()
_repr.maxlevel = 4
_repr.maxlist = _repr.maxtuple = _repr.maxset = _repr.maxdict = 20
_repr.maxstring = _repr.maxother = 200


def short(x) -> str:
    try:
        s = _repr.repr(x)
    except ValueError:   # an int too long to print; reprlib describes it itself only from Python 3.13.6 or so
        s = f"<{type(x).__name__} instance with roughly {int(x.bit_length() * 0.30103) + 1} digits>" if isinstance(x, int) else object.__repr__(x)
    return s if len(s) <= LIMIT else s[: LIMIT - 3] + "..."


def _diff(got, want) -> str:
    """For two sequences that differ, where: shortened reprs can hide it."""
    seqs = (list, tuple, str)
    if not (isinstance(got, seqs) and isinstance(want, seqs)):
        return ""
    for i, (g, w) in enumerate(zip(got, want)):
        if g != w:
            return f"\n  first difference at index {i}: got {short(g)}, expected {short(w)}"
    if len(got) != len(want):
        return f"\n  lengths differ: got {len(got)}, expected {len(want)}"
    return ""


def _clip(s: str) -> str:
    return s if len(s) <= LIMIT else s[: LIMIT - 3] + "..."


class Mismatch(AssertionError):
    """A helper's failure; its message already says got and expected.
    `head`, when set, replaces the case's source as the first line of the report."""

    def __init__(self, msg: str, head: str | None = None):
        super().__init__(msg)
        self.head = head


class TooSlow(BaseException):
    """BaseException, like KeyboardInterrupt, so a learner's `except Exception`
    can't swallow the time limit."""


# ---------- helpers available in every case ----------


def close(got, want, rel=1e-9, abs_tol=1e-9):
    try:
        if isinstance(want, (list, tuple)):
            ok = len(got) == len(want) and all(
                math.isclose(g, w, rel_tol=rel, abs_tol=abs_tol) for g, w in zip(got, want))
        else:
            ok = math.isclose(got, want, rel_tol=rel, abs_tol=abs_tol)
    except TypeError:
        ok = False
    if not ok:
        raise Mismatch(f"got {short(got)}, expected {short(want)}")


def mark(ok: bool, text: str = "") -> str:
    """✅ or ❌ (with text after it) in bold green or red; Jupyter renders the color."""
    head = "✅" if ok else "❌"
    return f"\x1b[1;{32 if ok else 31}m{head}{' ' + text if text else ''}\x1b[0m"


def same_items(got, want):
    try:
        ok = Counter(got) == Counter(want)
    except TypeError:  # unhashable items
        ok = sorted(got, key=repr) == sorted(want, key=repr)
    if not ok:
        raise Mismatch(f"got {short(got)}, expected {short(want)} (in any order)")


def unchanged(fn, *args):
    before = copy.deepcopy(args)
    result = fn(*args)
    if args != before:
        raise Mismatch(f"changed its input: {short(before)} became {short(args)}")
    return result


def against(fn, ref, gen, n=200, seed=0):
    rng = random.Random(seed)
    inputs = sorted((gen(rng) for _ in range(n)), key=lambda a: len(repr(a)))
    for args in inputs:
        call = f"{getattr(fn, '__name__', 'your function')}({', '.join(short(a) for a in args)})"
        want = ref(*copy.deepcopy(args))
        try:
            got = fn(*copy.deepcopy(args))
        except (TooSlow, KeyboardInterrupt):
            raise
        except Exception as e:
            raise Mismatch(f"raised {_why(e)}", head=call) from None
        if not got == want:
            raise Mismatch(f"got {short(got)}, expected {short(want)}{_diff(got, want)}", head=call)


HELPERS = {"close": close, "same_items": same_items, "unchanged": unchanged, "against": against}


# ---------- running ----------


def cases(tests: str | list[str]) -> list[str]:
    """Split a tests string into cases on blank lines; a list is used as given."""
    if isinstance(tests, str):
        parts = re.split(r"\n\s*\n", tests)
    else:
        parts = tests
    return [c.strip() for c in parts if c.strip()]


def _why(e: BaseException) -> str:
    return f"{type(e).__name__}: {_clip(str(e))}"


def _slow(head: str, timeout: float) -> str:
    return f"{head}\n  took over {timeout:g}s: an infinite loop, or too slow for this size"


@contextmanager
def _time_limit(seconds: float | None):
    if not seconds or threading.current_thread() is not threading.main_thread():
        yield
        return

    def alarm(signum, frame):
        raise TooSlow

    old = signal.signal(signal.SIGALRM, alarm)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old if old is not None else signal.SIG_DFL)


def _eval(node: ast.expr, ns: dict):
    return eval(compile(ast.Expression(node), "<test>", "eval"), ns)


def run_case(ns: dict, case: str, timeout: float | None = None) -> str | None:
    """Run one case in ns (mutated), within `timeout` seconds if given.
    None on pass, else a failure message."""
    for k, v in HELPERS.items():
        ns.setdefault(k, v)
    head = case.splitlines()[0]
    try:
        tree = ast.parse(case)
    except SyntaxError as e:
        return f"{head}\n  raised {_why(e)}"
    try:
        with _time_limit(timeout):
            for stmt in tree.body:
                head = (ast.get_source_segment(case, stmt) or head).splitlines()[0]
                if isinstance(stmt, ast.Assert):
                    t = stmt.test
                    if isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], ast.Eq):
                        got = _eval(t.left, ns)
                        want = _eval(t.comparators[0], ns)
                        if not got == want:
                            return f"{head}\n  got {short(got)}, expected {short(want)}{_diff(got, want)}"
                    elif isinstance(t, ast.Compare) and len(t.ops) == 1 and isinstance(t.ops[0], ast.Is):
                        got = _eval(t.left, ns)                     # `is True`, `is None`, `is int`: say what came back
                        want = _eval(t.comparators[0], ns)
                        if got is not want:
                            if want is None or isinstance(want, (bool, type)):
                                return f"{head}\n  got {short(got)}, expected {short(want)}"
                            try:
                                equal = bool(got == want)
                            except Exception:
                                equal = False
                            return f"{head}\n  not the same object" + (", though equal: a copy?" if equal else f" (got {short(got)})")
                    elif not _eval(t, ns):
                        return f"{head}\n  assertion failed"
                else:
                    exec(compile(ast.Module([stmt], []), "<test>", "exec"), ns)
    except TooSlow:
        return _slow(head, timeout or 0)
    except KeyboardInterrupt:
        return f"{head}\n  interrupted"
    except Mismatch as e:
        return f"{e.head or head}\n  {e}"
    except Exception as e:
        return f"{head}\n  raised {_why(e)}"
    return None


def _run(src: str, ns: dict, who: str) -> str | None:
    try:
        exec(compile(src, f"<{who}>", "exec"), ns)
    except KeyboardInterrupt:
        return f"{who}\n  interrupted"
    except TooSlow:
        raise
    except Exception as e:
        return f"{who} raised {_why(e)}"
    return None


def check(setup: str, code: str, tests: str | list[str], timeout: float = 2.0) -> str | None:
    """Each case in a fresh namespace: setup, your code, the case, all within
    `timeout` seconds. First failure, or None. Output is captured (your code
    runs once per case) and shown, clipped, only with a failure; input() gets EOF."""
    out = io.StringIO()
    stdin, sys.stdin = sys.stdin, io.StringIO("")
    try:
        with redirect_stdout(out):
            fail = _check(setup, code, tests, timeout)
    finally:
        sys.stdin = stdin
    printed = out.getvalue().strip()
    if fail and printed:
        tail = printed if len(printed) <= LIMIT else "..." + printed[-(LIMIT - 3):]
        fail += f"\n  your code printed: {tail}"
    return fail


def _check(setup: str, code: str, tests: str | list[str], timeout: float) -> str | None:
    for case in cases(tests):
        ns: dict = {}
        stage = "card setup"
        try:
            with _time_limit(timeout):
                fail = _run(setup, ns, "card setup")
                stage = "your code"
                fail = fail or _run(code, ns, "your code")
        except TooSlow:
            fail = _slow(stage, timeout)
        fail = fail or run_case(ns, case, timeout)  # the case gets its own time limit
        if fail:
            return fail
    return None


_TYPO = re.compile(r"^(?:your code|  ) ?raised (SyntaxError|IndentationError|TabError|NameError):", re.M)


def typo(fail: str) -> str:
    """The error's name when a failure `check` returned is code that can't run as typed (it doesn't
    parse, or a name isn't defined), else "". UnboundLocalError isn't one: that is about the logic."""
    m = _TYPO.search(fail)
    return m.group(1) if m else ""


def encode(src: str) -> str:
    """Plain source to the HTML Anki stores; exec_cards.decode reverses it."""
    return html.escape(src, quote=False).replace("\n", "<br>")
