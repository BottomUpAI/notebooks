"""A line per review of a generated card: which axis values it asked, and the grade.

The drill (tools/cell_cards.py) appends to drill/family-reviews.jsonl when a
family card's grade goes to Anki. This prints the tally per axis value, so a
slip that keeps landing on one value (say, half-open ranges) shows up.

Run: python3 tools/family_log.py
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import paths

LOG = paths.family_log()   # private (tools/paths.py)
GRADES = ("good", "hard", "again")


def record(card_id: int, family: str, axes: dict, grade: str, misses: int, path: Path | None = None) -> None:
    """`misses` is failed submits before the grade was set. A log that can't be written never stops a drill."""
    line = {"at": datetime.now().isoformat(timespec="seconds"), "card": card_id, "family": family,
            "axes": axes, "grade": grade, "misses": misses}
    try:
        path = path or LOG
        path.parent.mkdir(exist_ok=True)
        with path.open("a") as f:
            f.write(json.dumps(line) + "\n")
    except OSError as e:
        print(f"  (review not logged: {e})")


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


def summary(rows: list[dict]) -> str:
    if not rows:
        return "No generated-card reviews logged yet."
    tally: dict = defaultdict(lambda: dict.fromkeys(GRADES, 0))
    for r in rows:
        for axis, value in r.get("axes", {}).items():
            if r.get("grade") in GRADES:
                tally[(r.get("family", "?"), axis, value)][r["grade"]] += 1
    lines = [f"{len(rows)} reviews of generated cards. Not good, out of reviews, per axis value (worst first):"]
    last = None
    for (family, axis, value), t in sorted(tally.items(), key=lambda kv: (kv[0][0], kv[0][1], -(kv[1]["hard"] + kv[1]["again"]) / sum(kv[1].values()), kv[0][2])):
        if (family, axis) != last:
            lines.append(f"\n{family} · {axis}")
            last = (family, axis)
        n = sum(t.values())
        lines.append(f"  {value:<10} {t['hard'] + t['again']}/{n}" + (f"  ({t['again']} again)" if t["again"] else ""))
    return "\n".join(lines)


if __name__ == "__main__":
    print(summary(read()))
    sys.exit(0)
