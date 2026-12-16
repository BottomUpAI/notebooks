"""Tick today's card lines in the day file from what the drill has graded.

The day file's Givens hold one line per kind of card under "Anki review":

      - [ ] Tensors: 15 + 3        (15 due, 3 new; standup writes the numbers)

After each grade the drill rewrites those lines from its own log (drill/card-times.jsonl):

      - [x] Tensors: 15 + 3, 18 done

A line is ticked when as many different cards were graded today as the line planned, or
when a drill of that kind ran out of cards. "Anki review" is ticked when every line under
it is. Nothing here ever stops a drill: a day file that is missing or can't be written is
left alone.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path

import card_times
import paths

ROOT = paths.day_file_root()   # the private folder (tools/paths.py)
LABEL = {"code": "Tensors", "lean": "Lean", "cell": "DSA", "ml-cell": "ML", "shader": "Shaders", "rust": "Rust", "math": "Math"}   # log kind -> the line's label
LINE = re.compile(r"^  - \[[ xX]\] (Tensors|Lean|DSA|ML|Shaders|Rust|Math):(.*)$")
PLAN = re.compile(r"^\s*(\d+)\s*\+\s*(\d+)")
DONE = re.compile(r",?\s*\d+ done\s*$")
PARENT = "- [ ] Anki review"


def day_file(day: date, root: Path | None = None) -> Path:
    return (root or ROOT) / f"{day.year}" / f"{day.month:02d}" / f"{day.day:02d}.md"


def done_today(day: date, rows: list[dict]) -> dict[str, int]:
    """How many different cards of each label were graded on `day`."""
    seen: dict[str, set] = {}
    for row in rows:
        label = LABEL.get(row.get("kind", ""))
        try:
            same_day = datetime.fromisoformat(row.get("at", "")).date() == day
        except ValueError:
            continue
        if label and same_day:
            seen.setdefault(label, set()).add(row.get("card"))
    return {label: len(cards) for label, cards in seen.items()}


def ticked(text: str, done: dict[str, int], exhausted=()) -> str:
    """The day file's text with its card lines brought up to date. `exhausted` names the
    labels whose drill ran out of cards. A tick is never removed."""
    lines = text.split("\n")
    kids, open_kids, parent = 0, 0, None
    for i, line in enumerate(lines):
        if line.startswith("- ["):
            if line.startswith("- [") and "Anki review" in line and parent is None:
                parent = i
                continue
            if parent is not None and kids:
                break                      # the next given: the card lines are behind us
        m = LINE.match(line)
        if not m or parent is None:
            continue
        label, rest = m.groups()
        rest = DONE.sub("", rest).rstrip()
        n = done.get(label, 0)
        plan = PLAN.match(rest)
        full = (plan is not None and n >= int(plan.group(1)) + int(plan.group(2)) and n > 0) or label in exhausted
        box = "x" if full or line.startswith("  - [x]") or line.startswith("  - [X]") else " "
        tail = f"{rest}, {n} done" if rest and n else (f" {n} done" if n else rest)
        lines[i] = f"  - [{box}] {label}:{tail}"
        kids += 1
        open_kids += box == " "
    if parent is not None and kids and not open_kids and lines[parent].startswith(PARENT):
        lines[parent] = "- [x]" + lines[parent][len("- [ ]"):]
    return "\n".join(lines)


def update(exhausted=(), day: date | None = None) -> None:
    """Bring today's day file up to date. `exhausted` takes log kinds (code, lean, cell, ml-cell, shader)."""
    day = day or date.today()
    path = day_file(day)
    try:
        text = path.read_text()
        new = ticked(text, done_today(day, card_times.read()), {LABEL[k] for k in exhausted if k in LABEL})
        if new != text:
            path.write_text(new)
    except OSError:
        pass
