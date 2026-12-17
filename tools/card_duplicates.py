"""Cards that ask the same thing: duplicates found by behavior, not by name or wording.

His catch (Dec 17, 2026): `reverse_chunks` (arrays/10) was `flip_blocks` (arrays/05) again under a
new name, with a helper given, so a problem he knew at a 12-day interval came back as a new card
at 2 days. Later notebooks re-ask earlier problems on purpose, inside a new idea; as a card, the
repeat only resets the clock.

Two code cards are the same problem when each one's reference, given the other's inputs, does
what the other's reference does: the same result, and the same changes to its arguments. Every
call the tests make is recorded (tools/dsa_spec.py `record`), so the inputs are the cards' own.
Only function cards with the same number of parameters are compared; a class, or a card with no
function, is left out. A pair can agree and still differ in a limit the tests don't see (no
side lists, a method the card names): the report is for a person to read, and a pair judged to
be two problems goes in KNOWN_DIFFERENT with the reason.

Run: uv run python tools/card_duplicates.py [card files...]   (default: every cell-card file)
"""

from __future__ import annotations

import copy
import glob
import json
import math
import signal
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import dsa_spec  # noqa: E402
import paths  # noqa: E402

# Pairs that agree on every input but are different problems, by their stable names.
KNOWN_DIFFERENT: dict[frozenset, str] = {}


@dataclass
class Entry:
    where: str          # file#index
    name: str           # the function the card asks for
    card: dict
    fn: object = None
    calls: list = None  # [(args before, args after, result)]


def _same(a, b) -> bool:
    try:
        import torch
        if isinstance(a, torch.Tensor) or isinstance(b, torch.Tensor):
            return (isinstance(a, torch.Tensor) and isinstance(b, torch.Tensor) and a.shape == b.shape
                    and a.dtype == b.dtype and bool(torch.allclose(a.float(), b.float(), atol=1e-5, equal_nan=True)))
    except ImportError:
        pass
    if isinstance(a, float) or isinstance(b, float):
        try:
            return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)
        except TypeError:
            return False
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return type(a) is type(b) and len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    try:
        return bool(a == b) and type(a) is type(b)
    except Exception:
        return False


class _Slow(Exception):
    pass


def _alarm(*_):
    raise _Slow()


def _load(where: str, card: dict) -> Entry | None:
    name = dsa_spec.main_name(card)
    if not name or "solution" not in card:
        return None
    e = Entry(where, name, card)
    ns: dict = {}
    try:
        exec(card.get("setup", ""), ns)
        exec(card["solution"], ns)
    except Exception:
        return None
    fn = ns.get(name)
    if not callable(fn) or not hasattr(fn, "__code__"):
        return None
    e.fn = fn
    rec = dsa_spec.record(card.get("setup", ""), card["solution"], card.get("tests", ""), name)
    params = list(fn.__code__.co_varnames[: fn.__code__.co_argcount])
    e.calls = [([c.args[p] for p in params], [c.after[p] for p in params], c.result) for c in rec.calls
               if all(p in c.args for p in params)]
    e.calls = [c for c in e.calls if not any(_big(x) for x in c[0])]
    return e if e.calls else None


def _big(x) -> bool:
    """An input too large to hand to another card's reference safely (it may build from it)."""
    if isinstance(x, bool):
        return False
    if isinstance(x, int):
        return abs(x) > 1000
    if isinstance(x, (list, tuple, str, dict)):
        return len(x) > 1000 or any(_big(y) for y in (x.values() if isinstance(x, dict) else x) if not isinstance(x, str))
    return False


def _kinds(e: Entry) -> tuple:
    """The types of the arguments of the first recorded call: cards that take different kinds of
    things are different problems, and handing a list where an int goes can run away."""
    return tuple(type(x).__name__ for x in e.calls[0][0])


def _agrees(fn, calls) -> bool:
    """Whether fn, on each recorded call's inputs, returns the same and changes its arguments the same."""
    signal.signal(signal.SIGALRM, _alarm)
    for before, after, result in calls:
        args = copy.deepcopy(before)
        signal.setitimer(signal.ITIMER_REAL, 0.5)
        try:
            got = fn(*args)
        except BaseException:
            return False
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        if not _same(got, result) or not all(_same(a, b) for a, b in zip(args, after) if not isinstance(b, (int, float, str, bytes, tuple, type(None)))):   # a rebound number is the function's own business
            return False
    return True


def files() -> list[Path]:
    return sorted(p for p in paths.REPO.glob("*/cards*.json")
                  if any("solution" in c for c in json.loads(p.read_text())))


def entries(paths_: list[Path]) -> list[Entry]:
    out = []
    for p in paths_:
        for i, c in enumerate(json.loads(p.read_text())):
            e = _load(f"{p.relative_to(paths.REPO) if p.is_relative_to(paths.REPO) else p.name}#{i}", c)
            if e:
                out.append(e)
    return out


def duplicates(es: list[Entry]) -> list[tuple[Entry, Entry, str]]:
    """(a, b, how): "same" when each reference does what the other's tests ask, "inside" when
    b's reference passes every call a's tests make (b asks at least as much; 05's `rotate_left`
    inside 10's, which also takes k > n)."""
    found = []
    for i, a in enumerate(es):
        for b in es[i + 1:]:
            if _kinds(a) != _kinds(b):
                continue
            if frozenset((a.card.get("ex") or a.where, b.card.get("ex") or b.where)) in KNOWN_DIFFERENT:
                continue
            ab, ba = _agrees(b.fn, a.calls), _agrees(a.fn, b.calls)
            if ab and ba:
                found.append((a, b, "same"))
            elif ab:
                found.append((a, b, "inside"))
            elif ba:
                found.append((b, a, "inside"))
    return found


def main(argv: list[str]) -> int:
    es = entries([Path(a).resolve() for a in argv] if argv else files())
    found = duplicates(es)
    same = sum(h == "same" for *_, h in found)
    print(f"{len(es)} function cards compared: {same} pair(s) behave the same, "
          f"{len(found) - same} where one card's reference also answers the other.")
    for a, b, how in found:
        rel = "=" if how == "same" else "is answered by"
        print(f"\n  {a.where}  {a.name}  {rel}\n  {b.where}  {b.name}")
        print(f"    {a.card['front'][:110]}\n    {b.card['front'][:110]}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
