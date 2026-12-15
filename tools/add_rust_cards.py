"""Add Rust cards to Anki from a JSON file.

Run: uv run tools/add_rust_cards.py rust/cards01.json [--dry-run]

The file is a list of {front, setup, solution, tests, notes, source, tags, nb}, plus an optional
`rating` and optional `variants` ([{front, setup, solution, tests}], other instances shown in
place of the card's own, each with its own reference). `tests` is the text form
tools/rust_checks.py reads (`// pass`, `// fail: why`, `// stdout`, `// keep:`, `// forbid:`).
`nb` is the notebook that introduces the card (`rust/01`). Every reference and variant is run
through rustc first; if one fails its own checks, nothing is added. A card whose front is
already in the deck is skipped, so a file can be run again.
"""

from __future__ import annotations

import argparse
import json
import sys

import card_hold
import exec_cards
import rust_cards
import rust_run
import scale
from code_checks import encode


def problems(drafts: list) -> list[str]:
    out, seen = [], {}
    for i, d in enumerate(drafts, 1):
        front = (d.get("front") or "").strip()
        name = f"card {i} ({front.splitlines()[0][:50] if front else 'no front'})"
        if front in seen:
            out.append(f"{name}: same front as card {seen[front]}")
            continue
        seen[front] = i
        if not d.get("nb"):
            out.append(f"{name}: no nb (the notebook that introduces it, like rust/01)")
        if "\n" in (d.get("notes") or "").strip():
            out.append(f"{name}: notes must be one line")
        if why := rust_cards.reference_problem(d):
            out.append(f"{name}: {why}")
        for n, v in enumerate(d.get("variants") or [], 1):
            if not (isinstance(v, dict) and rust_cards.VARIANT_NEEDS <= v.keys()):
                out.append(f"{name}: variant {n} needs front, solution and tests")
            elif why := rust_cards.reference_problem(v):
                out.append(f"{name}: variant {n}, {why}")
    return out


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
    return sorted({rust_cards.RUST_TAG, card_hold.PREFIX + d["nb"], *d.get("tags", []), *rating})


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("path")
    p.add_argument("--deck", default=rust_cards.RUST_DECK, help=f"deck to add to (default: {rust_cards.RUST_DECK})")
    p.add_argument("--dry-run", action="store_true", help="check only; add nothing")
    a = p.parse_args(argv)
    with open(a.path) as f:
        drafts = json.load(f)
    if not rust_run.rustc():
        print("rustc can't be found, so the references can't be checked. Nothing added.")
        return 1
    bad = problems(drafts)
    for line in bad:
        print(f"❌ {line}")
    if bad:
        print(f"Nothing added ({len(bad)} problem(s) in {len(drafts)} card(s)).")
        return 1
    if a.dry_run:
        for d in drafts:
            nv = len(d.get("variants") or [])
            print(f"✓ {d['nb']}  {nv} variant{'' if nv == 1 else 's'}  {d['front'].splitlines()[0]}")
        print(f"All {len(drafts)} references pass. Dry run: nothing added.")
        return 0
    try:
        ids = exec_cards.anki("findNotes", query=f'"deck:{a.deck}" note:{rust_cards.MODEL} tag:{rust_cards.RUST_TAG}')
        there = {exec_cards.decode(n["fields"]["Front"]["value"]) for n in (exec_cards.anki("notesInfo", notes=ids) if ids else [])}
        new = [d for d in drafts if d["front"].strip() not in there]
        added = 0
        if new:
            exec_cards.anki("createDeck", deck=a.deck)
            notes = [{"deckName": a.deck, "modelName": rust_cards.MODEL, "fields": _fields(d), "tags": _tags(d)} for d in new]
            added = sum(1 for i in exec_cards.anki("addNotes", notes=notes) if i)
    except OSError:
        print("Anki isn't reachable — is it open with AnkiConnect? Nothing added.")
        return 1
    print(f"Added {added} of {len(drafts)} cards to {a.deck} ({len(drafts) - len(new)} already there).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
