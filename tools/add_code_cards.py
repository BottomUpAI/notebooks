"""Add approved one-line code cards to Anki from a JSON file.

Run: uv run tools/add_code_cards.py tensors/cards01.json [--deck "Boot Camp::Tensors"] [--dry-run]

The file is a list of {front, setup, answer, alts, compare, notes, nb}, plus optional
`tags`, `source` and `variants` ([{front, setup, answer, alts, compare}], rewordings with
their own inputs and answer; a review shows the card or one of them). `front` and `notes`
are written in the Markdown of tools/card_markup.py. `nb` is the notebook that introduces
the card (`tensors/01`); it becomes the `nb::` tag the drill holds a new card by
(tools/card_hold.py). `alts` are other right answers: they are checked here and not
stored, since the drill compares values, not text.

Nothing is added unless every card names its notebook, every setup and answer runs (the
card's and each variant's), and every alt gives its answer's value under the card's
compare mode. A card whose Front is already in the deck is skipped, so a file can be run
again.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter

import card_hold
import card_markup
import exec_cards
from code_checks import encode
from exec_cards import MODEL, TAG

DECK = "Boot Camp::Tensors"   # where the one-line cards live (moved out of Boot Camp::ML on Dec 8, 2026)
ADD_FIELD = 'Anki > Tools > Manage Note Types > exec-python-v1 > Fields > Add "Variants"'
VARIANT_KEYS = ("front", "setup", "answer", "alts", "compare")


def is_code_drafts(drafts) -> bool:
    """Whether a draft file is in this format (a cell card has a solution and tests, a Lean card a goal)."""
    return (isinstance(drafts, list) and bool(drafts)
            and all(isinstance(d, dict) and {"front", "setup", "answer"} <= d.keys() and "goal" not in d
                    for d in drafts))


def plain_front(front: str) -> str:
    """A front as the terminal drill shows it, and as two fronts are compared."""
    return exec_cards.unmath(exec_cards.decode(card_markup.to_html(front)))


def _form_problems(form: dict) -> list[str]:
    """What is wrong with one card or one variant: its setup, its answer, each alt."""
    compare = str(form.get("compare") or "").lower()
    probe = exec_cards.Card(0, form["front"], form["setup"], form["answer"], compare, "")
    try:
        target = exec_cards.evaluate(probe.answer, exec_cards.namespace(probe))
    except Exception as e:
        return [f"its setup or answer doesn't run ({e!r})"]
    out = []
    try:   # the drill computes the target and his answer in two namespaces: the answer must match itself
        again = exec_cards.evaluate(probe.answer, exec_cards.namespace(probe))
        if not exec_cards.same(again, target, compare):
            out.append("its answer doesn't match itself run on fresh inputs (an unseeded random setup, or a "
                       f"value compared by identity: {exec_cards.diagnose(again, target)})")
    except Exception as e:
        out.append(f"its answer doesn't run a second time ({e!r})")
    for alt in form.get("alts") or []:
        try:
            mine = exec_cards.evaluate(alt, exec_cards.namespace(probe))   # fresh inputs, as in the drill
        except Exception as e:
            out.append(f"the alt {alt} doesn't run ({e!r})")
            continue
        if not exec_cards.same(mine, target, compare):
            out.append(f"the alt {alt} doesn't give the answer's value ({exec_cards.diagnose(mine, target)})")
    return out


def problems(drafts: list) -> list[str]:
    """Every reason this file can't be added, one line each; empty when it can. Needs no Anki."""
    out = []
    for d in drafts:
        name = plain_front(d["front"])
        if not d.get("nb"):
            out.append(f"{name}: no nb (the notebook that introduces it, like tensors/01)")
        out += [f"{name}: {p}" for p in _form_problems(d)]
        for i, v in enumerate(d.get("variants") or [], 1):
            out += [f"{name}: variant {i}, {p}" for p in _form_problems(v)]
    out += [f"{name}: this front is in the file twice"
            for name, n in Counter(plain_front(d["front"]) for d in drafts).items() if n > 1]
    return out


def _fields(d: dict, with_variants: bool) -> dict:
    fields = {
        "Front": card_markup.to_html(d["front"]),
        "Setup": encode(d["setup"]),
        "Answer": encode(d["answer"]),
        "Compare": str(d.get("compare") or "").lower(),
        "Notes": card_markup.to_html(d.get("notes") or ""),
        "Source": d.get("source") or "",       # the source footer is HTML already (it holds a link)
    }
    if with_variants:
        variants = [{k: v[k] for k in VARIANT_KEYS if k in v} for v in d.get("variants") or []]
        fields["Variants"] = encode(json.dumps(variants)) if variants else ""
    return fields


def _line(d: dict, state: str) -> str:
    nv, na = len(d.get("variants") or []), len(d.get("alts") or [])
    return (f"{state:<8}{d['nb']}  {nv} variant{'' if nv == 1 else 's'}, {na} alt{'' if na == 1 else 's'}  "
            f"{plain_front(d['front'])}")


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("path")
    p.add_argument("--deck", default=DECK, help=f"deck to add to (default: {DECK})")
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
    try:
        has_field = "Variants" in exec_cards.anki("modelFieldNames", modelName=MODEL)
        if not has_field and any(d.get("variants") for d in drafts):
            print(f"These cards have variants, but the note type has no Variants field yet. Add it: {ADD_FIELD}.\n"
                  "Nothing added.")
            return 1
        # The deck term is quoted whole: deck names hold spaces and colons.
        ids = exec_cards.anki("findNotes", query=f'"deck:{a.deck}" note:{MODEL}')
        there = {exec_cards.unmath(exec_cards.decode(n["fields"]["Front"]["value"]))
                 for n in (exec_cards.anki("notesInfo", notes=ids) if ids else [])}
        new = [d for d in drafts if plain_front(d["front"]) not in there]
        if a.dry_run:
            for d in drafts:
                print(_line(d, "add" if d in new else "skip"))
            skipped = f"; {len(drafts) - len(new)} already in {a.deck}" if len(new) < len(drafts) else ""
            print(f"Dry run: all {len(drafts)} cards pass, and {len(new)} of {len(drafts)} would be added "
                  f"to {a.deck}{skipped}. Nothing added.")
            return 0
        for d in drafts:
            if d not in new:
                print(f"Skipped, already in {a.deck}: {plain_front(d['front'])}")
        added = 0
        if new:
            exec_cards.anki("createDeck", deck=a.deck)  # does nothing if it already exists
            notes = [{"deckName": a.deck, "modelName": MODEL, "fields": _fields(d, has_field),
                      "tags": sorted({TAG, card_hold.PREFIX + d["nb"], *d.get("tags", [])})} for d in new]
            added = sum(1 for i in exec_cards.anki("addNotes", notes=notes) if i)
    except OSError:
        print("Anki isn't reachable — is it open with AnkiConnect? Nothing added.")
        return 1
    print(f"Added {added} of {len(drafts)} cards to {a.deck}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
