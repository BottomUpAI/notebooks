"""The difficulty scale: whole numbers from 0 up, where one point is three times the odds.

A rating says how hard a problem is; Nathan's level in a subject is the rating at which
he solves half of the problems he hasn't seen. A problem one point under his level is
about 75%, two under about 90%, three under about 96%. The ratings are estimates,
written beside each exercise's check and in each card draft (`rating`), and carried in
Anki as the tag `rating::N`. LeetCode's labels are rough equivalences only: a typical
Easy is about 4, a typical Medium about 6, a typical Hard about 8.
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

NAMES = {
    0: "trivial",
    1: "expression",
    2: "atom",
    3: "composition",
    4: "whole problem, one idea",
    5: "whole problem, atoms combined",
    6: "needs an argument",
    7: "more than one idea",
    8: "several ideas",
    9: "several ideas, hard to build",
}
TOP = "contest"          # 10 and above
PREFIX = "rating::"
MIN_ATTEMPTS = 8         # fewer unseen problems than this in a subject: no level yet
LO, HI = 0.05, 0.95      # a rate is clamped to this before its odds are taken


def name(rating: int) -> str:
    return NAMES.get(rating, TOP)


def line(rating: int | None) -> str:
    """What a notebook or the drill shows: "Rating 3 · composition", or "" when unrated."""
    return "" if rating is None else f"Rating {rating} · {name(rating)}"


def tag(rating: int) -> str:
    return f"{PREFIX}{rating}"


def from_tags(tags: Iterable[str]) -> int | None:
    """The rating a note's tags give: the lowest well-formed one, or None."""
    found = [int(t[len(PREFIX):]) for t in tags if t.startswith(PREFIX) and t[len(PREFIX):].isascii() and t[len(PREFIX):].isdecimal()]
    return min(found) if found else None


def p_solve(level: float, rating: float) -> float:
    """The chance of solving a problem of this rating at this level."""
    return 1 / (1 + 3 ** (rating - level))


def _odds(rate: float) -> float:
    rate = min(HI, max(LO, rate))
    return rate / (1 - rate)


def effective(rating: int, rate: float, mates_rate: float) -> float:
    """The rating a card plays at for him: its estimate, moved by how far its first-try
    rate sits from that of the other cards with the same estimate."""
    return round(rating + math.log(_odds(mates_rate) / _odds(rate), 3), 1)


def level(attempts: Sequence[tuple[float, bool]]) -> float | None:
    """His level from (rating, solved alone) pairs: the most likely one, to a decimal.
    None until there are enough attempts, with at least one solved and one not."""
    solved = sum(1 for _, ok in attempts if ok)
    if len(attempts) < MIN_ATTEMPTS or solved in (0, len(attempts)):
        return None

    def likelihood(lv: float) -> float:
        return sum(math.log(p_solve(lv, r) if ok else 1 - p_solve(lv, r)) for r, ok in attempts)

    return max((x / 10 for x in range(0, 151)), key=likelihood)
