"""Compare the notes in Anki with the card files, read-only.

    uv run tools/card_drift.py

Nothing else compares them (Dec 18 review, content-pipeline finding 2: a card dropped from its
file Dec 17 "and suspended" was never suspended, and came up as new the next day). This lists:

- **active notes in no card file:** a note in a `Boot Camp` deck with an unsuspended card whose
  front matches no card in any `*/cards*.json` or `cards/*/*.json` (a dropped card left active, or
  a front reworded in Anki); suspend it, or put the card back in its file;
- **cards in a file with no note:** never added, or reworded in the file without a push
  (`tools/push_card_edits.py --reconcile` pairs those by `ex::` tag or reference).

The one-line code cards that were added with no notebook and are waiting for one are listed by note
id in `docs/tensors.md` ("Coverage: every unlinked code card"); one of those that still has no `nb::` tag
is counted, not listed. (Most ids there have since got a notebook and a card file; once a note has
an `nb::` tag, being in no file is a stray like any other.)

A note is matched by the Front its adder writes (`push_card_edits.fields`). Lean notes are matched by
their goal and answer instead, since their front is printed by Lean. Exit 1 when any active note is
in no file, so a standup can flag it; it changes nothing.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import card_tags
import paths

DECKS = '"deck:Boot Camp*"'     # quoted whole: the deck name holds a space


def known_unlinked(doc: Path = paths.REPO / "docs" / "tensors.md") -> set[int]:
    """The note ids docs/tensors.md accounts for in its coverage of the unlinked code cards."""
    import re
    try:
        text = doc.read_text()
    except OSError:
        return set()
    start = text.find("## Coverage: every unlinked code card")
    if start < 0:
        return set()
    end = text.find("\n## ", start + 1)
    return {int(m) for m in re.findall(r"\b(1\d{12})\b", text[start:end if end > 0 else None])}


def unlinked_tags(note: dict) -> list[str]:
    """The note's `nb::` tags: none on a card still waiting for a notebook."""
    return [t for t in note.get("tags", []) if t.startswith(card_tags.NB)]


def card_files(root: Path = paths.REPO) -> list[Path]:
    return sorted(root.glob("*/cards*.json")) + sorted(root.glob("cards/*/*.json"))


def keys_of_card(path: str, card: dict) -> set:
    """What a note made from this card looks like to us: ("front", Front) or ("lean", goal, answer)."""
    import push_card_edits
    from code_checks import encode

    if push_card_edits.kind(path, card) == "lean":
        return {("lean", encode(card["goal"]), encode(card["answer"]))}
    return {("front", push_card_edits.fields(path, card)["Front"])}


def keys_of_note(note: dict) -> set:
    f = {k: v["value"] for k, v in note.get("fields", {}).items()}
    if "Goal" in f and "Answer" in f:
        return {("lean", f["Goal"], f["Answer"])}
    return {("front", f.get("Front", ""))}


def drift(cards: list[tuple[str, dict]], notes: list[dict], suspended=frozenset()) -> tuple[list, list]:
    """(active notes whose keys match no card, (path, card) pairs whose keys match no note)."""
    card_keys = {}
    for path, card in cards:
        for k in keys_of_card(path, card):
            if k in card_keys and card_keys[k][1] is not card:
                print(f"Two cards look alike to this check ({card_keys[k][0]} and {path}); the second is not compared.")
            card_keys.setdefault(k, (path, card))
    note_keys = set().union(*(keys_of_note(n) for n in notes)) if notes else set()
    active = [n for n in notes if not set(n.get("cards", [])) <= set(suspended)]
    orphans = [n for n in active if not keys_of_note(n) & card_keys.keys()]
    missing, seen = [], set()
    for k, pc in card_keys.items():
        if k not in note_keys and id(pc[1]) not in seen:
            seen.add(id(pc[1]))
            missing.append(pc)
    return orphans, missing


def _label(note: dict) -> str:
    from exec_cards import decode
    f = note["fields"]
    text = decode(f.get("Front", {}).get("value", "") or f.get("Answer", {}).get("value", ""))
    lines = [line for line in text.splitlines() if line.strip()]
    return (lines[-1] if lines else "")[:80]


def main(argv: list[str]) -> int:
    import exec_cards

    cards = [(str(p), c) for p in card_files() for c in json.loads(p.read_text())]
    try:
        ids = exec_cards.anki("findNotes", query=DECKS)
        notes = exec_cards.anki("notesInfo", notes=ids) if ids else []
        suspended = set(exec_cards.anki("findCards", query=f"{DECKS} is:suspended"))
    except (OSError, RuntimeError) as e:
        print(f"Anki isn't reachable or refused ({e}). Nothing compared.")
        return 2
    orphans, missing = drift(cards, notes, suspended)
    known = known_unlinked()
    excused = {n["noteId"] for n in orphans if n["noteId"] in known and not unlinked_tags(n)}
    waiting = [n for n in orphans if n["noteId"] in excused]
    orphans = [n for n in orphans if n["noteId"] not in excused]
    for n in orphans:
        print(f"In Anki, active, in no card file: note {n['noteId']} ({n.get('modelName', '')}): {_label(n)}")
    for path, c in missing:
        front = (c.get("front") or c.get("ask") or "").strip().splitlines()
        print(f"In {Path(path).relative_to(paths.REPO)}, no note in Anki: {(front[-1] if front else '')[:80]}")
    print(f"{len(notes)} notes, {len(cards)} cards: {len(orphans)} active note(s) in no file, "
          f"{len(missing)} card(s) with no note; {len(waiting)} unlinked code card(s) docs/tensors.md accounts for.")
    return 1 if orphans else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
