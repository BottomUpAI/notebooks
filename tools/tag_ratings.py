"""Tag the cell cards already in Anki with their ratings, from the card files.

Run: uv run tools/tag_ratings.py arrays/cards*.json [--dry-run]

A card file's `rating` (tools/scale.py) becomes the tag rating::N when the card is
added. This is for cards added before they were rated, and for a rating that has been
changed since: each rated draft is matched to its note by the front the adder wrote (its
spec block, then its prose: `dsa_spec.front`), the note gets the
draft's rating tag, and a different rating tag it had is removed. Drafts with no
rating, and notes already tagged right, are left alone.
"""

from __future__ import annotations

import argparse
import json
import sys

import dsa_spec
import exec_cards
import scale
from cell_cards import CELL_MODEL, CELL_TAG
from code_checks import encode


def _front(d: dict) -> str:
    """The Front field add_cell_cards wrote for this draft (a spec block shows above the prose)."""
    return encode(dsa_spec.front(d))


def _by_front(notes: list[dict]) -> dict[str, dict]:
    return {n["fields"]["Front"]["value"]: n for n in notes}


def plan(drafts: list[dict], notes: list[dict]) -> list[tuple[int, str, list[str]]]:
    """(note id, tag to add, rating tags to remove) for each note whose rating should change."""
    by_front, out = _by_front(notes), []
    for d in drafts:
        note = by_front.get(_front(d))
        if note is None or d.get("rating") is None:
            continue
        want = scale.tag(d["rating"])
        old = [t for t in note["tags"] if t.startswith(scale.PREFIX) and t != want]
        if old or want not in note["tags"]:
            out.append((note["noteId"], want, old))
    return out


def unmatched(drafts: list[dict], notes: list[dict]) -> list[str]:
    """Fronts of rated drafts with no note in Anki (never added, or reworded there since)."""
    by_front = _by_front(notes)
    return [d["front"] for d in drafts if d.get("rating") is not None and _front(d) not in by_front]


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("files", nargs="+")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    drafts = [d for f in a.files for d in json.load(open(f))]
    try:
        ids = exec_cards.anki("findNotes", query=f"note:{CELL_MODEL} tag:{CELL_TAG}")
        notes = exec_cards.anki("notesInfo", notes=ids) if ids else []
    except OSError:
        print("Anki isn't reachable — is it open with AnkiConnect?")
        return 1
    changes = plan(drafts, notes)
    for note_id, want, old in changes:
        print(f"{note_id}: {want}" + (f" (was {', '.join(old)})" if old else ""))
        if not a.dry_run:
            if old:
                exec_cards.anki("removeTags", notes=[note_id], tags=" ".join(old))
            exec_cards.anki("addTags", notes=[note_id], tags=want)
    missing = unmatched(drafts, notes)
    for front in missing:
        print(f"No note for: {front.splitlines()[0][:90]}")
    rated = sum(1 for d in drafts if d.get("rating") is not None)
    print(f"{rated} rated drafts; {len(changes)} notes {'to change' if a.dry_run else 'changed'}; {len(missing)} with no note.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
