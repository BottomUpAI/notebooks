"""Math card families: a math card whose instance is generated fresh at each review.

A note opts in with {"family": "<name>"} in its Variants field (see tools/math_cards.py and
tools/card_families.py, which this follows). A family is a function rng -> {front, solution, tests,
notes, axes, plain}: `front` and `solution` and `tests` (the spec JSON) are what MathKind.present shows and
checks; `plain` is the front without LaTeX, for the terminal; `axes` says what this instance varied, and tools/family_log.py records it with the grade.
tests/test_math_families.py runs every combination's reference against its own spec.
"""

from __future__ import annotations

import json
import random
from typing import Callable

import sympy

import math_check

FUNCTIONS = ("sin", "cos", "tan", "csc", "sec", "cot")
QUADRANTS = ("I", "II", "III", "IV", "axis")


def _angles() -> list:
    """Multiples of pi/6 and pi/4 in [0, 2 pi), each once."""
    found = {sympy.Rational(k, 6) for k in range(12)} | {sympy.Rational(k, 4) for k in range(8)}
    return sorted(found)


def _quadrant(turns) -> str:
    """The angle is `turns` times pi."""
    if turns * 2 == int(turns * 2):
        return "axis"
    return ("I", "II", "III", "IV")[int(turns * 2)]


def _text(turns) -> str:
    """The angle in the plain math the checker reads: 7*pi/6."""
    if turns == 0:
        return "0"
    p, q = turns.p, turns.q
    top = "pi" if p == 1 else f"{p}*pi"
    return top if q == 1 else f"{top}/{q}"


def _latex(turns) -> str:
    return math_check.latex(turns * sympy.pi)


def _instance(fn: str, turns) -> dict:
    ask = f"{fn}({_text(turns)})"
    value = math_check.parse(ask)
    undefined = value.has(sympy.zoo, sympy.nan)
    quadrant = _quadrant(turns)
    where = "on an axis" if quadrant == "axis" else f"in quadrant {quadrant}"
    spec = {"check": "value", "ask": ask}
    if not undefined:
        spec["forms"] = ["exact", "rationalized"]
    return {
        "front": f"Find the exact value of $\\{fn}\\left({_latex(turns)}\\right)$. Type `undefined` if it has none.",
        "plain": (f"Find the exact value of {math_check.render(math_check.parse(ask, evaluate=False))}. "
                  "Type `undefined` if it has none."),   # the terminal's front: no LaTeX to typeset there
        "solution": "undefined" if undefined else math_check.render(value),
        "tests": json.dumps(spec),
        "notes": f"The angle is {where}; the sign comes from the quadrant and the size from the reference angle.",
        "axes": {"function": fn, "quadrant": quadrant},
    }


def unit_circle_value(rng: random.Random) -> dict:
    """Pick a function and a quadrant (or the axes) evenly, then an angle in it."""
    fn = rng.choice(FUNCTIONS)
    quadrant = rng.choice(QUADRANTS)
    return _instance(fn, rng.choice([t for t in _angles() if _quadrant(t) == quadrant]))


def unit_circle_value_all():
    for fn in FUNCTIONS:
        for turns in _angles():
            yield _instance(fn, turns)


FAMILIES: dict[str, Callable[[random.Random], dict]] = {"unit-circle-value": unit_circle_value}
_ALL = {"unit-circle-value": unit_circle_value_all}


def instance(name: str, rng: random.Random) -> dict:
    if name not in FAMILIES:
        raise KeyError(f"no math family {name!r}: use one of {', '.join(FAMILIES)}")
    return FAMILIES[name](rng)


def all_instances(name: str) -> list[dict]:
    """Every combination, for the tests."""
    if name not in _ALL:
        raise KeyError(f"no math family {name!r}: use one of {', '.join(FAMILIES)}")
    return list(_ALL[name]())
