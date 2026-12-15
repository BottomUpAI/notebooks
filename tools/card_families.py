"""Card families: a cell card whose instance is generated fresh at each review.

Anki schedules one card per atom; the family decides what that review asks. A
family crosses a few axes (the things a notebook section's reps vary, one at a
time), so the card can't be answered by recalling one solution string or one
function name. A note opts in by holding {"family": "<name>"} in its Variants
field (see tools/cell_cards.py and tools/add_cell_cards.py).

A family is a function rng -> {front, setup, tests, solution, notes, axes}; `axes`
says what this instance varied, and tools/family_log.py records it with the grade. `solution`
is the loop form followed by the Pythonic one, both for this instance.
tests/test_card_families.py runs every combination's references against its tests.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from itertools import product
from typing import Callable

import dsa_spec


@dataclass(frozen=True)
class Test:
    """What to test each value against: one axis of by-value."""
    name: str            # goes in the function name
    params: tuple        # extra arguments after the list
    cond: str            # Python condition on x
    phrase: str          # reads after "the values" in the prompt
    note: str            # the boundary, said plainly


@dataclass(frozen=True)
class Result:
    """What to return: the other axis of by-value."""
    name: str
    phrase: str          # "{phrase} {test.phrase}"
    init: str
    step: str
    var: str
    pythonic: str        # with {cond} and {xs}
    note: str


TESTS = [
    Test("negative", (), "x < 0", "that are negative", "Zero isn't negative."),
    Test("even", (), "x % 2 == 0", "that are even", "Zero is even, and so is -2: x % 2 == 0 holds for both."),
    Test("odd", (), "x % 2 != 0", "that are odd", "Test x % 2 != 0, not == 1, and negative odd values are covered in any language."),
    Test("above", ("k",), "x > k", "above `k`", "Above is strict: a value equal to k is left out."),
    Test("at_least", ("k",), "x >= k", "that are at least `k`", "At least includes k itself."),
    Test("below", ("k",), "x < k", "below `k`", "Below is strict: a value equal to k is left out."),
    Test("at_most", ("k",), "x <= k", "that are at most `k`", "At most includes k itself."),
    Test("between", ("lo", "hi"), "lo <= x <= hi", "from `lo` to `hi`, both included",
         "A closed range: both ends count, so both comparisons are <=."),
    Test("within", ("lo", "hi"), "lo <= x < hi", "from `lo` up to but not including `hi`",
         "A half-open range: lo counts and hi doesn't, so <= on the left and < on the right."),
]

RESULTS = [
    Result("count", "the number of values", "n = 0", "n += 1", "n", "sum({cond} for x in {xs})",
           "A count is a sum of comparisons."),
    Result("total", "the sum of the values", "t = 0", "t += x", "t", "sum(x for x in {xs} if {cond})",
           "Nothing matching sums to 0."),
    Result("keep", "a new list, in order, of the values", "out = []", "out.append(x)", "out", "[x for x in {xs} if {cond}]",
           "Build a new list; the input stays as it was."),
]

# (list name, what it holds): the story changes the name, never the task.
STORIES = [
    ("xs", "numbers"),
    ("readings", "sensor readings"),
    ("scores", "scores"),
    ("deltas", "daily changes"),
    ("levels", "water levels"),
]


def _values(rng: random.Random, n: int, must: tuple = ()) -> list:
    xs = [rng.randint(-9, 9) for _ in range(n)] + list(must)
    rng.shuffle(xs)
    return xs


def by_value_instance(test: Test, result: Result, story: tuple, rng: random.Random) -> dict:
    xs, holds = story
    name = f"{result.name}_{test.name}"
    args = ", ".join((xs, *test.params))
    loop = (f"def {name}({args}):\n    {result.init}\n    for x in {xs}:\n        if {test.cond}:\n"
            f"            {result.step}\n    return {result.var}")
    pythonic = f"def {name}({args}):\n    return {result.pythonic.format(cond=test.cond, xs=xs)}"
    oracle = f"lambda {args}: {result.pythonic.format(cond=test.cond, xs=xs)}"
    ref = eval(oracle)  # built from the constants above, nothing else

    # Fixed cases put values exactly on each boundary, where the slips are.
    if len(test.params) == 2:
        lo = rng.randint(-4, 2)
        hi = lo + rng.randint(2, 5)
        extra = (lo, hi)
        cases = [(_values(rng, 5, (lo, hi, lo - 1, hi + 1)), lo, hi), ([hi], lo, hi), ([lo], lo, hi), ([], lo, hi)]
        gen = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 12))], *sorted([r.randint(-9, 9), r.randint(-9, 9)]))"
    elif len(test.params) == 1:
        k = rng.randint(-3, 5)
        extra = (k,)
        cases = [(_values(rng, 5, (k, k - 1, k + 1)), k), ([k], k), ([], k)]
        gen = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 12))], r.randint(-9, 9))"
    else:
        extra = ()
        cases = [(_values(rng, 5, (0, -1, 1, 2)),), ([0],), ([],)]
        gen = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 12))],)"
    first = cases[0][0]
    shown = ", ".join((xs, *map(repr, extra)))
    asserts = [f"assert {name}({shown}) == {ref(first, *extra)!r}"]
    asserts += [f"assert {name}({', '.join(map(repr, c))}) == {ref(*c)!r}" for c in cases[1:]]
    asserts.append(f"against({name}, {oracle}, {gen})")

    where = [f"0 <= len({xs}) <= 20", f"-10 <= {xs}[i] <= 10"]
    if len(test.params) == 2:
        where.append("-10 <= lo <= hi <= 10")
    elif len(test.params) == 1:
        where.append("-10 <= k <= 10")
    returns = "list[int]" if result.name == "keep" else "int"
    spec = {"sig": f"{name}({', '.join(f'{p}: ' + ('list[int]' if p == xs else 'int') for p in (xs, *test.params))}) -> {returns}",
            "where": where, "in_place": []}
    prose = f"`{xs}` holds {holds}. Write `{name}({args})`: {result.phrase} {test.phrase}."
    return {
        "front": dsa_spec.front({"front": prose, "spec": spec}),
        "spec": spec,   # for the tests; the drill shows it through the front
        "setup": f"{xs} = {first!r}",
        "tests": "\n\n".join(asserts),
        "solution": f"# Loop\n{loop}\n\n# Pythonic\n{pythonic}",
        "notes": f"Loop over the values themselves: no index needed. {test.note} {result.note}",
        "axes": {"test": test.name, "result": result.name, "list": xs},
    }


def by_value(rng: random.Random) -> dict:
    return by_value_instance(rng.choice(TESTS), rng.choice(RESULTS), rng.choice(STORIES), rng)


def by_value_all(rng: random.Random):
    """Every combination once, for the tests."""
    for test, result, story in product(TESTS, RESULTS, STORIES):
        yield by_value_instance(test, result, story, rng)


FAMILIES: dict[str, Callable[[random.Random], dict]] = {"by-value": by_value}
