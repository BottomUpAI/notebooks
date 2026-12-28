"""A card's note fields: reading the rating on its tags and the JSON in its Variants field into a card, and
the fields the rust and shader adders write for a draft.

The cell, math, rust and shader kinds each had a copy of the reading; they read here now.
"""

from __future__ import annotations

import json

import exec_cards
import scale
from code_checks import encode


def ratings_of(infos: list) -> dict:
    """Each card's note's rating, from its tags. Cards carry no tags, so this asks for the notes.
    Any failure means no ratings this session, never no drill."""
    note_ids = [c["note"] for c in infos if "note" in c]
    if not note_ids:
        return {}
    try:
        return {n["noteId"]: scale.from_tags(n.get("tags", [])) for n in exec_cards.anki("notesInfo", notes=note_ids) if n}
    except Exception:      # a rating is a label: the drill starts without it
        return {}


def family_of(raw: str) -> str:
    """A Variants field holding {"family": name} names a generated family instead of rewordings."""
    try:
        spec = json.loads(raw) if raw else None
    except ValueError:
        return ""
    return str(spec.get("family", "")) if isinstance(spec, dict) else ""


SOLUTION_VARIANT_KEYS = ("front", "solution", "tests")   # what a variant of a math, rust or shader card holds


def variants_of(card_id: int, raw: str, needs: tuple, warn_dropped: bool) -> list:
    """The variants in a Variants field: dicts holding every key in `needs`. A field that isn't JSON is
    ignored with a warning, never fatal; with `warn_dropped`, so is a variant that lacks a key (cell and shader
    cards say so; math and rust drop it silently)."""
    if not raw:
        return []
    try:
        vs = json.loads(raw)
    except ValueError:
        print(f"Card {card_id}: its Variants field isn't valid JSON; drilling it without variants.")
        return []
    good = [v for v in vs if isinstance(v, dict) and set(needs) <= v.keys()] if isinstance(vs, list) else []
    if warn_dropped and len(good) != (len(vs) if isinstance(vs, list) else 1):
        print(f"Card {card_id}: skipping variants without {', '.join(needs[:-1])} and {needs[-1]}.")
    return good


def solution_fields(d: dict) -> dict:
    """The note fields the rust and shader adders write for a draft: Front, Setup, Solution, Tests, Notes,
    Source and the variants as JSON."""
    variants = [{"front": v["front"], "setup": v.get("setup", ""), "solution": v["solution"], "tests": v["tests"]}
                for v in d.get("variants") or []]
    return {
        "Front": encode(d["front"]), "Setup": encode(d.get("setup") or ""),
        "Solution": encode(d["solution"]), "Tests": encode(d["tests"]),
        "Notes": encode(d.get("notes") or ""), "Source": encode(d.get("source") or ""),
        "Variants": encode(json.dumps(variants)) if variants else "",
    }
