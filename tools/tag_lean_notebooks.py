"""Give the Lean cards already in Anki the tag of the notebook each came from.

Run: uv run tools/tag_lean_notebooks.py            (a dry run: it prints what it would do)
     uv run tools/tag_lean_notebooks.py --write    (adds the tags)

The drafts (lean/cardsNN.json) say which notebook a world's cards belong to: each card carries
both `src::nng::<world>` and `nb::lean/NN`. A note in Anki with the world's tag and no `nb::`
tag gets the notebook's. Nothing else about a note is touched, and nothing is removed.

The tag changes nothing in the drill today: the Lean drill takes its new cards without asking
tools/card_hold.py (tools/lean_cards.py, `due_lean_cards`; docs/decks.md lists that hold as not
built). If the hold is built for Lean, a card that has never been shown will wait until the
notebook its tag names is finished, and the count of those is what the dry run prints.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import card_tags  # noqa: E402
import paths  # noqa: E402

WORLD, NB, MODEL = "src::nng::", card_tags.NB, "exec-lean-v1"


def world_notebooks(folder: Path) -> dict[str, str]:
    """`src::nng::<world>` -> `nb::lean/NN`, from the drafts. A world in two notebooks is an error."""
    out: dict[str, str] = {}
    for path in sorted(folder.glob("cards*.json")):
        for card in json.loads(path.read_text()):
            tags = card.get("tags", [])
            worlds, nbs = [t for t in tags if t.startswith(WORLD)], [t for t in tags if t.startswith(NB)]
            if len(worlds) != 1 or len(nbs) != 1:
                raise ValueError(f"{path.name}: a card needs one {WORLD} tag and one {NB} tag, and has {tags}")
            if out.setdefault(worlds[0], nbs[0]) != nbs[0]:
                raise ValueError(f"{path.name}: {worlds[0]} is in {out[worlds[0]]} and {nbs[0]}")
    return out


def plan(notes: list[dict], mapping: dict[str, str]) -> tuple[dict[str, list[int]], list[int]]:
    """(tag -> the notes that would get it, the notes left alone because no draft names their world)."""
    add: dict[str, list[int]] = {}
    unknown = []
    for note in notes:
        tags = note["tags"]
        if any(t.startswith(NB) for t in tags):
            continue
        nbs = {mapping[t] for t in tags if t in mapping}
        if len(nbs) == 1:
            add.setdefault(nbs.pop(), []).append(note["noteId"])
        else:
            unknown.append(note["noteId"])
    return add, unknown


def main(argv: list[str], anki=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--write", action="store_true", help="add the tags (without it, nothing is changed)")
    a = p.parse_args(argv)
    if anki is None:
        import card_load
        anki = card_load.anki
    mapping = world_notebooks(paths.REPO / "lean")
    try:
        ids = anki("findNotes", query=f"note:{MODEL}")
        notes = anki("notesInfo", notes=ids) if ids else []
        new = set(anki("findNotes", query=f"note:{MODEL} is:new")) if ids else set()
    except (OSError, RuntimeError) as e:
        print(f"Anki isn't reachable ({e}). The drafts map: " + ", ".join(f"{w} -> {nb}" for w, nb in mapping.items()))
        return 1
    add, unknown = plan(notes, mapping)
    tagged = len(notes) - sum(len(v) for v in add.values()) - len(unknown)
    print(f"{len(notes)} Lean notes in Anki; {tagged} already name a notebook.")
    for tag, note_ids in sorted(add.items()):
        waiting = len(new & set(note_ids))
        print(f"  {tag}: {len(note_ids)} notes" + (f" ({waiting} never shown)" if waiting else ""))
        if a.write:
            anki("addTags", notes=note_ids, tags=tag)
    if unknown:
        print(f"  left alone: {len(unknown)} notes whose world no draft names")
    print("Tags added." if a.write and add else "Nothing to add." if not add else "Dry run: nothing changed. Add --write to tag them.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
