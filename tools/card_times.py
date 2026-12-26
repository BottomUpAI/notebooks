"""Time on each card: from when the drill showed it to when it was graded.

Anki records no duration for answers the drills send, so the drills keep their own log,
drill/card-times.jsonl, one line per graded card:

    {"at": "2026-11-18T09:14:03", "card": 1794, "kind": "cell", "grade": "hard",
     "seconds": 142.3, "misses": ["SyntaxError", "value"], "attempts": ["def f(xs) ...", "..."]}

`seconds` is null when the drill never said it showed the card. `misses` lists each failed
try before the grade: the exception's name when your code didn't run (SyntaxError,
NameError, ...) and "value" when it ran and gave the wrong thing. `attempts` holds the code of
each of those failed tries, in the same order (since Dec 17, 2026), so a card that keeps missing
can be read for what was actually typed. Since Dec 25, 2026 a typo (code that didn't parse, or an
undefined name) is not a miss: it goes in `typos`, with its code in `typo_attempts`, and both are
left out of a row without one. Rows before that date list them in `misses`. tools/card_load.py reads the log. A log that can't be written never stops a drill.

Since Dec 19, 2026 a row also carries what the drill already knew about the review (`note`):
the session, the card's place in the queue, the front end and host, the variant shown, how many
answers were submitted, the outcome (passed, missed, gave-up or explained), `interrupted` when a
send cut off by Stop turned out to have reached Anki, the kind's work-in-progress limit, and
`matched`: which accepted answer a pass was ("answer", "alt-N" or "other" on code cards, the
only kind with listed alternatives; null on every other kind, whose checks accept any answer
that runs right: a proof, a picture, tests, an equal expression). A
skipped card is graded nothing, so it gets a line of its own in drill/skips.jsonl (`skipped`),
without the code typed, its time with the UTC offset. So does a card left with no grade when the
drill ends under it (outcome "abandoned": 'q' in the input box, finish(), a rerun of start(), or
the kernel shutting down). Nothing new is asked of him.
"""

from __future__ import annotations

import json
import re
import time
from datetime import datetime
from pathlib import Path

import paths

LOG = paths.drill_log()   # private: never inside a public repository (tools/paths.py)
SKIPS = paths.skips_log()
GRADES = {1: "again", 2: "hard", 3: "good"}
SLIPS = frozenset({"SyntaxError", "IndentationError", "TabError", "NameError"})  # typed wrong, not recalled wrong
ROW_KEYS = frozenset({"at", "card", "kind", "grade", "seconds", "misses", "attempts", "typos", "typo_attempts"})
_ERROR = re.compile(r"\b([A-Z]\w*(?:Error|Exception))\b")

_shown: dict[int, float] = {}
_stopped: dict[int, float] = {}   # card -> when its grade was decided, if that was before it was sent
_misses: dict[int, list[str]] = {}
_attempts: dict[int, list[str]] = {}   # card -> the code of each failed try
_typos: dict[int, list[tuple[str, str]]] = {}   # card -> (label, code) of each try that couldn't run as typed
_facts: dict[int, dict] = {}   # card -> what the drill knew about this review (note)


def shown(card_id: int, clock=time.monotonic) -> None:
    """The drill has just put this card in front of him."""
    _shown[card_id] = clock()
    _stopped.pop(card_id, None)
    _misses[card_id] = []
    _attempts[card_id] = []
    _typos[card_id] = []
    _facts[card_id] = {}


def label(failure: str) -> str:
    """A failed try as one word: the first exception named in the message, else "value"."""
    m = _ERROR.search(failure or "")
    return m.group(1) if m else "value"


def note(card_id: int, **facts) -> None:
    """Facts about this review for its row (session, position, outcome, ...). A fact never takes
    the name of one of the row's own keys, so typed code can't come in this way."""
    _facts.setdefault(card_id, {}).update((k, v) for k, v in facts.items() if k not in ROW_KEYS)


def miss(card_id: int, failure: str, code: str | None = None) -> None:
    _misses.setdefault(card_id, []).append(label(failure))
    _attempts.setdefault(card_id, []).append(code if code is not None else "")


def typo(card_id: int, failure: str, code: str | None = None) -> None:
    """A try that couldn't run as typed: logged beside the misses, never as one."""
    _typos.setdefault(card_id, []).append((label(failure), code if code is not None else ""))


def _typo_fields(card_id: int) -> dict:
    typos = _typos.pop(card_id, [])
    return {"typos": [t for t, _ in typos], "typo_attempts": [c for _, c in typos]} if typos else {}


def stop(card_id: int, clock=time.monotonic) -> None:
    """The grade is decided now, though it is sent later (the cell drill holds a passed card's
    grade while the next card is up): the card's time ends here, not when the grade goes out."""
    if card_id in _shown and card_id not in _stopped:
        _stopped[card_id] = clock()


def forget(card_id: int) -> None:
    """The card was skipped: drop its start time and its misses, so nothing carries into its next review."""
    _shown.pop(card_id, None)
    _stopped.pop(card_id, None)
    _misses.pop(card_id, None)
    _attempts.pop(card_id, None)
    _typos.pop(card_id, None)
    _facts.pop(card_id, None)


def skipped(card, kind: str, clock=time.monotonic, path: Path | None = None, outcome: str = "skipped", **facts) -> None:
    """Write the line for a skipped (or abandoned) card to its own log, then forget the card as `forget` does."""
    card_id = getattr(card, "card_id", None)
    start = _shown.get(card_id)
    row = {**_facts.get(card_id, {}), **facts,
           "at": datetime.now().astimezone().isoformat(timespec="seconds"), "card": card_id, "kind": kind,
           "outcome": outcome, "seconds": round(clock() - start, 1) if start is not None else None,
           "misses": list(_misses.get(card_id, []))}
    typos = _typo_fields(card_id)
    if typos:
        row["typos"] = typos["typos"]      # what they were, never the code
    forget(card_id)
    _append(row, path or SKIPS)


def _append(row: dict, path: Path) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as f:
            f.write(json.dumps(row) + "\n")
    except OSError as e:
        print(f"  (time not logged: {e})")


def graded(card, ease: int, kind: str, clock=time.monotonic, path: Path | None = None) -> None:
    """Write the line for a graded card. `kind` is the drill kind's log name (code, cell,
    ml-cell, lean, shader). Only the first grade after `shown` has a time."""
    card_id = getattr(card, "card_id", None)
    start = _shown.pop(card_id, None)
    end = _stopped.pop(card_id, None)
    row = {"at": datetime.now().isoformat(timespec="seconds"), "card": card_id,
           "kind": kind,
           "grade": GRADES.get(ease, str(ease)),
           "seconds": round((clock() if end is None else end) - start, 1) if start is not None else None,
           "misses": _misses.pop(card_id, [])}
    attempts = _attempts.pop(card_id, [])
    if any(attempts):
        row["attempts"] = attempts
    row.update(_typo_fields(card_id))
    row.update(_facts.pop(card_id, {}))
    _append(row, path or LOG)


def read(path: Path | None = None) -> list[dict]:
    path = path or LOG
    if not path.exists():
        return []
    out = []
    for raw in path.read_text().splitlines():
        try:
            out.append(json.loads(raw))
        except ValueError:
            continue
    return out


def only_slips(row: dict) -> bool:
    """Missed at least once, and every miss was a typing slip (code that didn't parse, or a wrong name)."""
    misses = row.get("misses") or []
    return bool(misses) and all(m in SLIPS for m in misses)
