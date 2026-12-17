"""A card's front says what to compute and the limits that change the problem, never how to
write it (Nathan, Dec 16, 2026). Coaching (what to write first, which loop) lives in an
exercise's `how` field, shown in the notebook as its own **How:** cell and never on a card."""

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

COACHING = re.compile(
    r"line first|meaning lines?\b|three answers|first, (as )?(a )?comments?\b|first, one (comment )?line"
    r"|before the code, write|like the example above|use the loop above",
    re.I,
)


def _card_files():
    for p in sorted(REPO.glob("*/cards*.json")) + sorted(REPO.glob("cards/*/*.json")):
        if p.parts[-2] in {"tools", "tests", "docs", "data"}:
            continue
        yield p


def _fronts(card):
    yield card.get("front", "")
    for v in card.get("variants", []) or []:
        if isinstance(v, dict):
            yield v.get("front", "")


def test_no_card_front_coaches():
    bad = []
    for p in _card_files():
        cards = json.loads(p.read_text())
        if not isinstance(cards, list):
            continue
        for i, c in enumerate(cards):
            if not isinstance(c, dict):
                continue
            for f in _fronts(c):
                if m := COACHING.search(f or ""):
                    bad.append(f"{p.relative_to(REPO)}#{i}: …{f[max(0, m.start() - 30):m.end() + 30]}…")
    assert not bad, "\n".join(bad)


def test_no_exercise_prompt_coaches():
    import importlib
    import sys

    sys.path[:0] = [str(REPO), str(REPO / "tools")]
    bad = []
    for p in sorted(REPO.glob("arrays/ex[0-9][0-9]_*.py")):
        mod = importlib.import_module(f"arrays.{p.stem}")
        for ex_id, ex in mod.EXERCISES.items():
            if m := COACHING.search(ex.prompt):
                bad.append(f"{p.stem}:{ex_id}: …{ex.prompt[max(0, m.start() - 30):m.end() + 30]}…")
    assert not bad, "\n".join(bad)
