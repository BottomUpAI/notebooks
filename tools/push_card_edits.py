"""Bring the notes already in Anki up to date with edits made to their card files.

    uv run tools/push_card_edits.py <cards.json> ... [--since REV] [--dry-run]

The adders skip a card whose front is already in Anki, so an edit to a card file never
reaches its note on its own. This compares each file with its version at REV (default
HEAD, the last commit) and, for every card whose text changed:

- finds its note by the old front, as the adder wrote it;
- writes each changed field (Front, Setup, Solution or Answer, Tests, Notes, Source,
  Variants) only where Anki still holds the old value, so an edit made in Anki wins and
  is reported instead of overwritten;
- adds the `nb::`, `ex::` and other tags the file now names, removes a tag the file dropped,
  and swaps a `rating::` tag whose rating changed.

A card dropped from its file, or a file deleted, is suspended in Anki, never deleted.
Nothing here touches review history or scheduling beyond that suspension.

Old and new cards are paired by their reference (solution or answer) where it is unique,
so a reordered file still pairs, then by position among what is left.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import card_hold
import scale

FIELDS = ("Front", "Setup", "Solution", "Answer", "Compare", "Tests", "Notes", "Source", "Variants")


def kind(path: str, card: dict) -> str:
    if "answer" in card:
        return "code"
    top = Path(path).parts[0]
    return {"shaders": "shader", "rust": "rust", "math": "math"}.get(top, "cell")


def fields(path: str, card: dict) -> dict:
    """The fields the card's adder would write for it."""
    k = kind(path, card)
    if k == "code":
        import add_code_cards
        return add_code_cards._fields(card, True)
    if k == "shader":
        import add_shader_cards
        return add_shader_cards._fields(card)
    if k == "rust":
        import add_rust_cards
        return add_rust_cards._fields(card)
    if k == "math":
        import add_math_cards
        return add_math_cards._fields(card)
    import dsa_spec
    from add_cell_cards import _solution, _variants_field
    from code_checks import encode
    return {"Front": encode(dsa_spec.front(card)), "Setup": encode(card["setup"]),
            "Solution": encode(_solution(card)), "Tests": encode(card["tests"]),
            "Notes": encode(card.get("notes", "")), "Source": encode(card.get("source", "")),
            "Variants": _variants_field(card)}


def tags(card: dict) -> set[str]:
    out = set(card.get("tags", []))
    if card.get("nb"):
        out.add(card_hold.PREFIX + card["nb"])
    if card.get("ex"):
        out.add("ex::" + card["ex"])
    if card.get("rating") is not None:
        out.add(scale.tag(card["rating"]))
    return out


def old_version(path: str, rev: str) -> list:
    p = Path(path).resolve()
    r = subprocess.run(["git", "show", f"{rev}:./{p.name}"], cwd=p.parent, capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else []


def _same(a: str, b: str) -> bool:
    """Equal as Anki keeps them: Anki's editor drops a trailing line break."""
    import re
    trim = lambda x: re.sub(r"(<br\s*/?>|\s)+$", "", x or "")
    return trim(a) == trim(b)


def _key(card: dict) -> str:
    return card.get("solution") or card.get("answer") or ""


def pair(old: list, new: list) -> tuple[list[tuple[dict, dict]], list[dict]]:
    """(old, new) pairs, and the old cards with no new card (dropped)."""
    def unique(cards):
        keys = [_key(c) for c in cards]
        return {k: c for k, c in zip(keys, cards) if k and keys.count(k) == 1}
    uo, un = unique(old), unique(new)
    pairs = [(uo[k], un[k]) for k in uo if k in un]
    taken_o = {id(o) for o, _ in pairs}
    taken_n = {id(n) for _, n in pairs}
    rest_o = [c for c in old if id(c) not in taken_o]
    rest_n = [c for c in new if id(c) not in taken_n]
    pairs += list(zip(rest_o, rest_n))
    return pairs, rest_o[len(rest_n):]


def plan(path: str, old: list, new: list, notes_by_front: dict) -> tuple[list, list, list]:
    """(updates, suspensions, problems): updates are (note, fields, add_tags, remove_tags)."""
    updates, suspend, problems = [], [], []
    pairs, dropped = pair(old, new)
    for o, n in pairs:
        if o == n:
            continue
        before, after = fields(path, o), fields(path, n)
        hits = notes_by_front.get(before["Front"], [])
        if len(hits) != 1:
            problems.append(f"{path}: {len(hits)} notes hold the old front; left alone: {o['front'][:70]}")
            continue
        note = hits[0]
        want = {}
        for f in FIELDS:
            if f not in after or f not in note["fields"] or before.get(f) == after[f]:
                continue
            have = note["fields"][f]["value"]
            if _same(have, after[f]):
                continue
            if not _same(have, before.get(f, "")):
                problems.append(f"{path}: {f} was edited in Anki; kept Anki's: {o['front'][:60]}")
                continue
            want[f] = after[f]
        add = sorted(tags(n) - set(note["tags"]))
        gone = tags(o) - tags(n)          # tags the file dropped, e.g. an old src:: form
        remove = sorted(t for t in note["tags"] if t in gone or (
            t.startswith(scale.PREFIX) and t not in tags(n) and n.get("rating") is not None))
        if want or add or remove:
            updates.append((note, want, add, remove))
    for o in dropped:
        hits = notes_by_front.get(fields(path, o)["Front"], [])
        if len(hits) != 1:
            problems.append(f"{path}: dropped card has {len(hits)} notes; nothing suspended: {o['front'][:70]}")
            continue
        suspend.append(hits[0])
    return updates, suspend, problems


def main(argv: list[str] | None = None) -> int:
    import exec_cards
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("paths", nargs="+")
    p.add_argument("--since", default="HEAD")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    ids = exec_cards.anki("findNotes", query='deck:"Boot Camp"')
    by_front: dict[str, list] = {}
    for n in exec_cards.anki("notesInfo", notes=ids):
        by_front.setdefault(n["fields"]["Front"]["value"], []).append(n)
    total_u = total_s = bad = 0
    for path in a.paths:
        new = json.loads(Path(path).read_text()) if Path(path).exists() else []
        updates, suspend, problems = plan(path, old_version(path, a.since), new, by_front)
        for msg in problems:
            print(msg)
        bad += len(problems)
        for note, want, add, remove in updates:
            front = exec_cards.decode(note["fields"]["Front"]["value"]).splitlines()[-1][:70]
            print(f"{path}: {', '.join(want) or 'tags'}{' +' + ' +'.join(add) if add else ''}"
                  f"{' -' + ' -'.join(remove) if remove else ''}: {front}")
            if a.dry_run:
                continue
            if want:
                exec_cards.anki("updateNoteFields", note={"id": note["noteId"], "fields": want})
            if add:
                exec_cards.anki("addTags", notes=[note["noteId"]], tags=" ".join(add))
            if remove:
                exec_cards.anki("removeTags", notes=[note["noteId"]], tags=" ".join(remove))
        for note in suspend:
            front = exec_cards.decode(note["fields"]["Front"]["value"]).splitlines()[-1][:70]
            print(f"{path}: suspend: {front}")
            if not a.dry_run:
                exec_cards.anki("suspend", cards=note["cards"])
        total_u += len(updates)
        total_s += len(suspend)
    verb = "Would update" if a.dry_run else "Updated"
    print(f"{verb} {total_u} note(s), {'would suspend' if a.dry_run else 'suspended'} {total_s}; {bad} left alone.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
