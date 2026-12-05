"""Add approved Lean cards to Anki from a JSON file.

Run: uv run tools/add_lean_cards.py lean/cards01.json [--deck "Boot Camp::Formal"] [--dry-run]

The file is a list of {kind, ask, context, goal, target, answer, after, notes, source, tags},
plus optional `variants` ([{context, goal, target, answer}], other instances of the same step
or lemma, shown in place of the card's own). `kind` is "step" (one tactic; `target` lists the
goals it must leave, [] if it finishes the goal) or "proof" (no target). `after` is the last
Natural Number Game lemma the answer may use. Every reference answer is run through lean
(tools/lean_check.py); if one fails, nothing is added. Fronts are printed by Lean.
"""

from __future__ import annotations

import argparse
import json
import sys

import exec_cards
import lean_cards


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("path")
    p.add_argument("--deck", default=lean_cards.LEAN_DECK, help=f"deck to add to (default: {lean_cards.LEAN_DECK})")
    p.add_argument("--dry-run", action="store_true", help="check only; add nothing")
    a = p.parse_args(argv)
    with open(a.path) as f:
        drafts = json.load(f)

    problems = lean_cards.validate(drafts)
    for line in problems:
        print(f"❌ {line}")
    if problems:
        print(f"Nothing added ({len(problems)} problem(s) in {len(drafts)} cards).")
        return 1
    if a.dry_run:
        print(f"All {len(drafts)} references pass. Dry run: nothing added.")
        return 0
    if lean_cards.LEAN_MODEL not in exec_cards.anki("modelNames"):
        print(f"No {lean_cards.LEAN_MODEL} note type yet: run uv run tools/make_lean_model.py first.")
        return 1
    notes = [lean_cards.to_note(d, a.deck) for d in drafts]
    exec_cards.anki("createDeck", deck=a.deck)  # does nothing if it already exists
    ids = exec_cards.anki("addNotes", notes=notes)
    print(f"Added {sum(1 for i in ids if i)} of {len(drafts)} cards to {a.deck}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
