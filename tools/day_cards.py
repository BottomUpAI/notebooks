"""Today's new-card numbers, read from the day file's Anki lines (his call, Dec 16).

Standup writes one line per kind under the Anki given, due cards plus new ones:

    - [ ] Anki review:
      - [ ] DSA: 27 + 5
      - [ ] ML: 9 + 3

and the drill ticks them (`, 32 done`). The `+ N` is how many new cards of that kind to bring in.
Day files before Dec 16 carried the numbers as a `start(new={...})` call on the Anki line; that
is still read.
"""

from __future__ import annotations

import ast
import re

KEYS = {"Tensors": "tensors", "Lean": "lean", "DSA": "dsa", "ML": "ml", "Shaders": "shader", "Rust": "rust", "Math": "math"}
HEAD = re.compile(r"^- \[[ xX]\] Anki review\b")
LINE = re.compile(r"^  - \[[ xX]\] (\w+):\s*\d+\s*\+\s*(\d+)")
CALL = re.compile(r"`start\(new=(\{[^}]*\})")


def numbers(text: str) -> dict[str, int] | None:
    """{"dsa": 5, ...} from the day file's text, or None when it gives no numbers."""
    rows = text.splitlines()
    for i, row in enumerate(rows):
        if not HEAD.match(row):
            continue
        old = CALL.search(row)
        if old:   # an older file: its call is what the drill ran
            try:
                return ast.literal_eval(old.group(1))
            except (ValueError, SyntaxError):
                return None
        found = {}
        for line in rows[i + 1:]:
            m = LINE.match(line)
            if not m:
                break
            if m.group(1) in KEYS:
                found[KEYS[m.group(1)]] = int(m.group(2))
        return found or None
    return None


def as_call(new: dict[str, int]) -> str:
    """The numbers as the drill call they stand for."""
    return "start(new={" + ", ".join(f'"{k}": {n}' for k, n in new.items()) + "}, kinds=ALL, mix=True)"
