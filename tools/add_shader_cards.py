"""Add approved shader cards to Anki from a JSON file.

Run: uv run tools/add_shader_cards.py shaders/cards01.json [--deck "Boot Camp::Graphics"] [--dry-run]

The file is a list of {front, setup, solution, tests, notes, source, tags, nb}, plus an
optional `rating` and optional `variants` ([{front, setup, solution, tests}], other
instances shown in place of the card's own, each with its own reference). `setup` is WGSL
the card gives him; `solution` is the reference shader; `tests` names the renders to
compare, one per line (`height width`, or `height width time`). `nb` is the notebook that
introduces the card (`shaders/01`). Every reference is rendered on the GPU first
(tools/shader_cards.py); if one doesn't render, or a variant draws the card's own picture,
nothing is added. A card whose front is already in the deck is skipped, so a file can be
run again.
"""

from __future__ import annotations

import argparse
import json
import sys

import card_hold
import exec_cards
import scale
import shader_cards
from code_checks import encode


def _fields(d: dict) -> dict:
    variants = [{"front": v["front"], "setup": v.get("setup", ""), "solution": v["solution"], "tests": v["tests"]}
                for v in d.get("variants") or []]
    return {
        "Front": encode(d["front"]), "Setup": encode(d.get("setup") or ""),
        "Solution": encode(d["solution"]), "Tests": encode(d["tests"]),
        "Notes": encode(d.get("notes") or ""), "Source": encode(d.get("source") or ""),
        "Variants": encode(json.dumps(variants)) if variants else "",
    }


def _tags(d: dict) -> list:
    rating = [scale.tag(d["rating"])] if d.get("rating") is not None else []
    return sorted({shader_cards.WGSL_TAG, card_hold.PREFIX + d["nb"], *d.get("tags", []), *rating})


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("path")
    p.add_argument("--deck", default=shader_cards.SHADER_DECK, help=f"deck to add to (default: {shader_cards.SHADER_DECK})")
    p.add_argument("--dry-run", action="store_true", help="check only; add nothing")
    a = p.parse_args(argv)
    with open(a.path) as f:
        drafts = json.load(f)

    why = shader_cards._gpu_problem()
    if why:
        print(f"The references can't be rendered here: {why}. Nothing added.")
        return 1
    bad = shader_cards.problems(drafts)
    for line in bad:
        print(f"❌ {line}")
    if bad:
        print(f"Nothing added ({len(bad)} problem(s) in {len(drafts)} card(s)).")
        return 1
    if a.dry_run:
        for d in drafts:
            nv = len(d.get("variants") or [])
            print(f"✓ {d['nb']}  {nv} variant{'' if nv == 1 else 's'}  {d['front'].splitlines()[0]}")
        print(f"All {len(drafts)} references render. Dry run: nothing added.")
        return 0
    try:
        ids = exec_cards.anki("findNotes", query=f'"deck:{a.deck}" note:{shader_cards.MODEL} tag:{shader_cards.WGSL_TAG}')
        there = {exec_cards.decode(n["fields"]["Front"]["value"]) for n in (exec_cards.anki("notesInfo", notes=ids) if ids else [])}
        new = [d for d in drafts if d["front"].strip() not in there]
        added = 0
        if new:
            exec_cards.anki("createDeck", deck=a.deck)  # does nothing if it already exists
            notes = [{"deckName": a.deck, "modelName": shader_cards.MODEL, "fields": _fields(d), "tags": _tags(d)} for d in new]
            added = sum(1 for i in exec_cards.anki("addNotes", notes=notes) if i)
    except OSError:
        print("Anki isn't reachable — is it open with AnkiConnect? Nothing added.")
        return 1
    skipped = f" ({len(drafts) - len(new)} already there)" if len(new) < len(drafts) else ""
    print(f"Added {added} of {len(drafts)} cards to {a.deck}{skipped}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
