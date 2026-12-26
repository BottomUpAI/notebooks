"""Add approved cell cards to Anki from a JSON file.

Run: uv run tools/add_cell_cards.py arrays/cards01.json [--deck "Boot Camp::ML"] [--dry-run]

The file is a list of {front, setup, solution, tests, notes, source, tags}, plus an
optional `rating` (tools/scale.py; it becomes the tag rating::N), an
optional `spec` (the given block, tools/dsa_spec.py: shown above the front and checked
against the tests), an optional `pythonic` form and optional `variants` ([{front, setup, tests}], rewordings
shown in place of the card's own), or instead of variants a `family` name from
tools/card_families.py, which generates a fresh instance at each review (the card's
own front and tests are then only the fallback). `solution` is the loop form (the
atom). Every reference form must pass the card's tests and every variant's, or
nothing is added.
"""

from __future__ import annotations

import argparse
import json
import sys

import card_tags
import dsa_spec
import exec_cards
import scale
from card_families import FAMILIES
from cell_cards import CELL_DECK, CELL_MODEL, CELL_TAG
from code_checks import check, encode


def _solution(d: dict) -> str:
    if d.get("pythonic"):
        return f"# Loop\n{d['solution']}\n\n# Pythonic\n{d['pythonic']}"
    return d["solution"]


def _variants_field(d: dict) -> str:
    if d.get("family"):
        return encode(json.dumps({"family": d["family"]}))
    if not d.get("variants"):
        return ""
    return encode(json.dumps(dsa_spec.variants_with_fronts(d)))


def cell_fields(d: dict) -> dict:
    """The note fields a cell card is added with."""
    return {
        "Front": encode(dsa_spec.front(d)), "Setup": encode(d["setup"]),
        "Solution": encode(_solution(d)), "Tests": encode(d["tests"]),
        "Notes": encode(d.get("notes", "")), "Source": encode(d.get("source", "")),
        "Variants": _variants_field(d),
    }


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("path")
    p.add_argument("--deck", default=CELL_DECK, help=f"deck to add to (default: {CELL_DECK})")
    p.add_argument("--dry-run", action="store_true", help="check only; add nothing")
    a = p.parse_args(argv)
    with open(a.path) as f:
        drafts = json.load(f)

    bad = [(d["front"], fail) for d in drafts
           for setup, tests in [(d["setup"], d["tests"])] + [(v["setup"], v["tests"]) for v in d.get("variants", [])]
           for form in (d["solution"], d.get("pythonic"))
           if form and (fail := check(setup, form, tests))]
    for front, fail in bad:
        print(f"❌ reference fails its own tests: {front}\n{fail}\n")
    if bad:
        print(f"Nothing added ({len(bad)} broken of {len(drafts)}).")
        return 1
    unsaid = [(d["front"], p) for d in drafts if d.get("spec") for p in dsa_spec.all_problems(d)]
    for front, p in unsaid:
        print(f"❌ the given block and the tests disagree: {front[:80]}\n  {p}\n")
    if unsaid:
        print("Nothing added (tools/dsa_spec.py says what each block promises).")
        return 1
    unknown = sorted({d["family"] for d in drafts if d.get("family") and d["family"] not in FAMILIES})
    both = [d["front"] for d in drafts if d.get("family") and d.get("variants")]
    if unknown or both:
        for name in unknown:
            print(f"No family named {name!r} in tools/card_families.py.")
        for front in both:
            print(f"A card takes variants or a family, not both: {front}")
        print("Nothing added.")
        return 1
    if any(d.get("variants") or d.get("family") for d in drafts) and "Variants" not in exec_cards.anki("modelFieldNames", modelName=CELL_MODEL):
        print("These cards have variants, but the note type has no Variants field yet: run uv run tools/make_cell_model.py first.")
        return 1
    if a.dry_run:
        print(f"All {len(drafts)} references pass. Dry run: nothing added.")
        return 0

    notes = [{
        "deckName": a.deck,
        "modelName": CELL_MODEL,
        "fields": cell_fields(d),
        "tags": sorted({CELL_TAG, *d.get("tags", []), *([scale.tag(d["rating"])] if d.get("rating") is not None else []),
                        *([card_tags.EX + d["ex"]] if d.get("ex") else [])}),   # its exercise, for the drill's link (tools/card_links.py)
    } for d in drafts]
    exec_cards.anki("createDeck", deck=a.deck)  # does nothing if it already exists
    ids = exec_cards.add_notes(notes)
    print(f"Added {sum(1 for i in ids if i)} of {len(drafts)} cards to {a.deck}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
