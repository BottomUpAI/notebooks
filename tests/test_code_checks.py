import code_checks as cc
from exec_cards import decode

SETUP = "nums = [3, 1, 4]"
TESTS = "assert total(nums) == 8\n\nassert total([]) == 0"


def test_cases_split_on_blank_lines():
    assert cc.cases("a = 1\nassert a == 1\n\n\nassert 2 == 2\n") == ["a = 1\nassert a == 1", "assert 2 == 2"]


def test_pass_returns_none():
    assert cc.check(SETUP, "def total(xs):\n    return sum(xs)", TESTS) is None


def test_failed_equality_shows_got_and_expected():
    msg = cc.check(SETUP, "def total(xs):\n    return 0", TESTS)
    assert msg.startswith("assert total(nums) == 8") and "got 0, expected 8" in msg


def test_other_failed_assert_says_so():
    msg = cc.check(SETUP, "def total(xs):\n    return 0", "assert total(nums) > 5")
    assert msg == "assert total(nums) > 5\n  assertion failed"


def test_a_failed_is_shows_what_came_back():
    """`is True` and `is None` asserts say what the function gave, as `==` does (Dec 25)."""
    assert cc.check("", "def f():\n    return 0", "assert f() is True") == "assert f() is True\n  got 0, expected True"
    assert cc.check("", "def f():\n    return 3.0", "assert type(f()) is int") == "assert type(f()) is int\n  got <class 'float'>, expected <class 'int'>"
    assert cc.check("", "def f():\n    return None", "assert f() is None") is None
    copy = cc.check("xs = [1, 2]", "def f(xs):\n    return list(xs)", "assert f(xs) is xs")
    assert copy == "assert f(xs) is xs\n  not the same object, though equal: a copy?"


def test_error_in_code_is_a_miss_not_a_crash():
    assert cc.check(SETUP, "def total(xs) return 1", TESTS).startswith("your code raised SyntaxError")
    assert "raised NameError" in cc.check(SETUP, "def total(xs):\n    return nope", TESTS)


def test_error_in_setup_is_blamed_on_the_card():
    assert cc.check("nums = [", "x = 1", TESTS).startswith("card setup raised SyntaxError")


def test_interrupt_is_reported():
    assert "interrupted" in cc.check(SETUP, "raise KeyboardInterrupt", TESTS)


def test_each_case_gets_fresh_setup():
    code = "def pop_last(xs):\n    xs.pop()\n    return xs"
    tests = "assert pop_last(nums) == [3, 1]\n\nassert pop_last(nums) == [3, 1]"
    assert cc.check(SETUP, code, tests) is None


def test_encode_round_trips_through_decode():
    src = "def f(a, n):\n    if 0 < n and a[0] > 1 and n != 2:\n        return a & 1\n    return '<b>'"
    assert decode(cc.encode(src)) == src


def test_failure_names_the_failing_statement_not_the_first_line():
    code = "def clamp(xs, hi):\n    pass"
    tests = "xs = [70, 50]\nclamp(xs, 65)\nassert xs == [65, 50]"
    msg = cc.check("", code, tests)
    assert msg.startswith("assert xs == [65, 50]") and "got [70, 50]" in msg


def test_infinite_loop_times_out_readably():
    msg = cc.check("", "def f():\n    while True:\n        pass", "assert f() == 1", timeout=0.2)
    assert msg.startswith("assert f() == 1") and "took over 0.2s" in msg


def test_timer_is_disarmed_after_every_outcome():
    import signal
    before = signal.getsignal(signal.SIGALRM)
    for code in ["def f():\n    return 1", "def f():\n    return 2",
                 "def f():\n    while True: pass", "def f(:"]:
        cc.check("", code, "assert f() == 1", timeout=0.2)
        assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
        assert signal.getsignal(signal.SIGALRM) is before


def test_every_failure_path_truncates():
    big = "list(range(100000))"
    for code, tests in [(f"def f():\n    return {big}", "assert f() == []"),
                        (f"def f():\n    raise ValueError(str({big}))", "assert f() == []"),
                        ("def f(xs):\n    return []", f"against(f, lambda xs: xs, lambda r: ({big},), n=1)")]:
        msg = cc.check("", code, tests)
        assert msg is not None and len(msg) < 1000, (code, len(msg or ""))


def test_list_tests_are_not_split():
    case = "def helper():\n    return 1\n\nassert helper() == 1"
    assert cc.check("", "", [case]) is None


def test_close_and_same_items():
    assert cc.check("", "def mean(xs):\n    return sum(xs) / len(xs)", "close(mean([0.1, 0.2, 0.3]), 0.2)") is None
    msg = cc.check("", "def f():\n    return [1, 2]", "same_items(f(), [2, 1, 1])")
    assert "got [1, 2]" in msg and "expected [2, 1, 1]" in msg


def test_unchanged_catches_mutation():
    msg = cc.check("", "def f(xs):\n    xs.pop()\n    return len(xs)", "unchanged(f, [1, 2])")
    assert "changed its input" in msg


def test_against_reports_the_smallest_failing_input():
    gen = "lambda r: ([r.randint(-5, 5) for _ in range(r.randint(0, 8))],)"
    msg = cc.check("", "def mx(xs):\n    return max(xs) if xs else 0",
                   f"against(mx, lambda xs: max(xs, default=None), {gen})")
    assert msg == "mx([])\n  got 0, expected None"   # the call that failed, not the case's source


def test_against_gives_each_side_its_own_copy():
    code = "def f(xs):\n    xs.sort()\n    return xs[0] if xs else None"
    ref = "lambda xs: min(xs) if xs else None"
    assert cc.check("", code, f"against(f, {ref}, lambda r: ([r.randint(0, 9) for _ in range(5)],))") is None


def test_prints_are_captured_and_shown_only_on_failure(capsys):
    code = "def f():\n    print('debug!')\n    return 1"
    assert cc.check("", code, "assert f() == 1\n\nassert f() == 1") is None
    assert capsys.readouterr().out == ""
    msg = cc.check("", code, "assert f() == 2")
    assert "your code printed" in msg and "debug!" in msg


def test_input_does_not_block():
    msg = cc.check("", "x = input()", "assert x == 'a'")
    assert msg is not None  # EOF, reported; never waits


def test_learner_except_exception_cannot_swallow_the_timeout():
    code = "def f():\n    try:\n        while True:\n            pass\n    except Exception:\n        return -1"
    msg = cc.check("", code, "assert f() == 0", timeout=0.2)
    assert "took over 0.2s" in msg


def test_huge_int_is_described_not_crashed():
    msg = cc.check("", "def f():\n    return 10 ** 5000", "assert f() == 1")
    assert "digits" in msg and "ValueError" not in msg


def test_long_sequences_name_the_first_difference():
    code = "def f():\n    xs = list(range(100))\n    xs[50] = -1\n    return xs"
    msg = cc.check("", code, "assert f() == list(range(100))")
    assert "first difference at index 50: got -1, expected 50" in msg
    msg = cc.check("", "def f():\n    return [1, 2]", "assert f() == [1, 2, 3]")
    assert "lengths differ: got 2, expected 3" in msg


def test_show_pair_skips_what_it_cannot_draw(monkeypatch):
    import sys, types
    import matplotlib
    matplotlib.use("Agg")
    import numpy as np
    import exec_cards
    monkeypatch.setattr(exec_cards, "in_jupyter", lambda: True)
    exec_cards.show_pair(np.float64(3.0), np.float64(5.0))      # scalars (an einsum trace)
    exec_cards.show_pair(np.zeros((0, 3)), np.zeros((0, 3)))     # empty
    exec_cards.show_pair("text", "other")                        # not numeric
    exec_cards.show_pair(np.zeros((2, 3)), np.ones((2, 3)))      # still draws a heatmap
