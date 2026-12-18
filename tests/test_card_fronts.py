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

# Saying how to write it (Dec 18, 2026 review): what the drafts slipped in most. Checked on card
# fronts only, outside a closing `Approach: ...` sentence, which may name the approach when the
# cards drill more than one (rule 9's exception). Exercise prompts may name their section's atom.
HOW = re.compile(
    r"\bpreallocat|fill(ed)? (it )?by index|(?<!n't )\bUse (`|(a|an|one|only|prefix)\b)|walk(ing)? in\b"
    r"|with (three|3) (in-place )?reversals|with a `while` loop|\bLet `|\bWhile `|by append\b|by counting\b"
    r"|two (read )?pointers|three indices|one loop of swaps|\bthe plain way\b|\bwalking (from|through)\b"
    r"|\bsearch `\w+` from\b|\bskip the first\b",
    re.I,
)


def _outside_approach(text: str) -> str:
    return re.split(r"\bApproach:", text or "", maxsplit=1)[0]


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
                if m := COACHING.search(f or "") or HOW.search(_outside_approach(f)):
                    bad.append(f"{p.relative_to(REPO)}#{i}: …{f[max(0, m.start() - 30):m.end() + 30]}…")
    assert not bad, "\n".join(bad)


def test_how_pattern_catches_the_known_leaks():
    leaks = [
        "Write `twice(xs)`: a new list, preallocated and filled by index.",
        "Write `count_below(xs, t)`, with a `while` loop and its invariant as an assert.",
        "Write `sent_to(xs, i)`. Let `h = xs[i] - 1`.",
        "While `h = xs[i] - 1` is an index of `xs`: record `xs[i]`.",
        "found by walking in from both ends.",
        "Change `line` in place with three in-place reversals.",
        "Use `range(1, len(xs))` and `xs[i - 1]`.",
        "in one pass with two read pointers and one write index.",
    ]
    for text in leaks:
        assert HOW.search(_outside_approach(text)), text
    assert not HOW.search(_outside_approach("Write `twice(xs)`. Approach: preallocate, then fill by index."))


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
