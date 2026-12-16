"""Add math cards to Anki from a JSON file.

Run: uv run tools/add_math_cards.py math/cards01.json [--dry-run]

The file is a list of {front, solution, tests, notes, source, tags, nb}, plus an optional `rating`
and optional `variants` ([{front, solution, tests}], other instances shown in place of the card's
own, each with its own reference). `tests` is the spec as JSON (see tools/math_check.py). A card may
name a generated `family` (a key of tools/math_families.FAMILIES) instead of a solution and tests.
`nb` is the notebook that introduces the card (`math/01`). Every reference and variant is run
through its own spec first, and a value card's `ask` must equal its solution; if anything fails,
nothing is added. A card whose front is already in the deck is skipped, so a file can be run again.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys

import card_hold
import exec_cards
import math_cards
import math_check
import math_families
import scale
from code_checks import encode


def reference_problem(d: dict) -> str:
    """Why a card's (or variant's) reference doesn't pass its own spec, or ""."""
    solution = d.get("solution") or ""
    try:
        spec = math_check.spec_from_json(d.get("tests") or "")
    except ValueError as e:
        return str(e)
    if not solution.strip():
        return "the reference fails: no solution"
    try:
        r = math_check.check(spec, solution, solution)
        if r.ok and spec.check == "value" and spec.ask:   # the question's own answer, form rules aside
            names = math_check._declared(spec)
            asked = math_check.parse(spec.ask, names, var=spec.var)
            shown = "undefined" if asked.has(math_check.sympy.zoo, math_check.sympy.nan) else math_check.render(asked)
            r = math_check.check(dataclasses.replace(spec, forms=[]), shown, solution)
            if not r.ok:
                return f"the reference fails: {spec.ask} is {shown}, not {solution}"
    except math_check.MathParseError as e:
        return f"the reference fails: {e}"
    return "" if r.ok else f"the reference fails: {r.hint or 'the solution is not equal to itself'}"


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
            out.append(f"{name}: no nb (the notebook that introduces it, like math/01)")
        if "\n" in (d.get("notes") or "").strip():
            out.append(f"{name}: notes must be one line")
        if d.get("family"):
            if d["family"] not in math_families.FAMILIES:
                out.append(f"{name}: unknown family {d['family']!r} (use one of {', '.join(math_families.FAMILIES)})")
            continue
        if why := reference_problem(d):
            out.append(f"{name}: {why}")
        for n, v in enumerate(d.get("variants") or [], 1):
            if not (isinstance(v, dict) and math_cards.VARIANT_NEEDS <= v.keys()):
                out.append(f"{name}: variant {n} needs front, solution and tests")
            elif why := reference_problem(v):
                out.append(f"{name}: variant {n}, {why}")
    return out


def _fields(d: dict) -> dict:
    if d.get("family"):
        variants = json.dumps({"family": d["family"]})
    else:
        vs = [{"front": v["front"], "solution": v["solution"], "tests": v["tests"]} for v in d.get("variants") or []]
        variants = json.dumps(vs) if vs else ""
    return {
        "Front": encode(d["front"]), "Setup": "",
        "Solution": encode(d.get("solution") or ""), "Tests": encode(d.get("tests") or ""),
        "Notes": encode(d.get("notes") or ""), "Source": encode(d.get("source") or ""),
        "Variants": encode(variants) if variants else "",
    }


def _tags(d: dict) -> list:
    rating = [scale.tag(d["rating"])] if d.get("rating") is not None else []
    return sorted({math_cards.MATH_TAG, card_hold.PREFIX + d["nb"], *d.get("tags", []), *rating})


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("path")
    p.add_argument("--deck", default=math_cards.MATH_DECK, help=f"deck to add to (default: {math_cards.MATH_DECK})")
    p.add_argument("--dry-run", action="store_true", help="check only; add nothing")
    a = p.parse_args(argv)
    with open(a.path) as f:
        drafts = json.load(f)
    bad = problems(drafts)
    for line in bad:
        print(f"❌ {line}")
    if bad:
        print(f"Nothing added ({len(bad)} problem(s) in {len(drafts)} card(s)).")
        return 1
    if a.dry_run:
        for d in drafts:
            print(f"✓ {d['nb']}  {d['front'].strip().splitlines()[0]}")
        print(f"All {len(drafts)} references pass. Dry run: nothing added.")
        return 0
    try:
        ids = exec_cards.anki("findNotes", query=f'"deck:{a.deck}" note:{math_cards.MODEL} tag:{math_cards.MATH_TAG}')
        there = {exec_cards.decode(n["fields"]["Front"]["value"]) for n in (exec_cards.anki("notesInfo", notes=ids) if ids else [])}
        new = [d for d in drafts if d["front"].strip() not in there]
        added = 0
        if new:
            exec_cards.anki("createDeck", deck=a.deck)
            notes = [{"deckName": a.deck, "modelName": math_cards.MODEL, "fields": _fields(d), "tags": _tags(d)} for d in new]
            added = sum(1 for i in exec_cards.anki("addNotes", notes=notes) if i)
    except OSError:
        print("Anki isn't reachable — is it open with AnkiConnect? Nothing added.")
        return 1
    print(f"Added {added} of {len(drafts)} cards to {a.deck} ({len(drafts) - len(new)} already there).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
