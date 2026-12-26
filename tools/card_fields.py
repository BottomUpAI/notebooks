"""Reading a note's extra fields into a card: the rating on its tags and the JSON in its Variants field.

The cell, math, rust and shader kinds each had a copy of these; they read here now.
"""

from __future__ import annotations

import json
from dataclasses import replace

import card_tags
import exec_cards
import scale
from code_checks import encode
from drill_core import Kind


def ratings_for(note_ids: list) -> dict:
    """Each note's rating, from its tags. Cards carry no tags, so this asks for the notes.
    Any failure means no ratings this session, never no drill."""
    if not note_ids:
        return {}
    try:
        return {n["noteId"]: scale.from_tags(n.get("tags", [])) for n in exec_cards.anki("notesInfo", notes=note_ids) if n}
    except Exception:      # a rating is a label: the drill starts without it
        return {}


def ratings_of(infos: list) -> dict:
    """`ratings_for` the notes of these cardsInfo replies."""
    return ratings_for([c["note"] for c in infos if "note" in c])


def family_of(raw: str) -> str:
    """A Variants field holding {"family": name} names a generated family instead of rewordings."""
    try:
        spec = json.loads(raw) if raw else None
    except ValueError:
        return ""
    return str(spec.get("family", "")) if isinstance(spec, dict) else ""


SOLUTION_VARIANT = ("front", "solution", "tests")   # what a variant of a math, rust or shader card holds


def variants_of(card_id: int, raw: str, needs: tuple, warn: bool) -> list:
    """The variants in a Variants field: dicts holding every key in `needs`. A field that isn't JSON is
    ignored with a warning, never fatal; with `warn`, so is a variant that lacks a key (cell and shader
    cards say so; math and rust drop it silently)."""
    if not raw:
        return []
    try:
        vs = json.loads(raw)
    except ValueError:
        print(f"Card {card_id}: its Variants field isn't valid JSON; drilling it without variants.")
        return []
    good = [v for v in vs if isinstance(v, dict) and set(needs) <= v.keys()] if isinstance(vs, list) else []
    if warn and len(good) != (len(vs) if isinstance(vs, list) else 1):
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


def solution_tags(kind_tag: str, d: dict) -> list:
    """The tags the math, rust and shader adders write: the kind's tag, its notebook, the draft's own, its rating."""
    rating = [scale.tag(d["rating"])] if d.get("rating") is not None else []
    return sorted({kind_tag, card_tags.NB + d["nb"], *d.get("tags", []), *rating})


def with_variant(card, v: dict | None):
    """The card as one of its variants (a rust or shader card's question, setup, solution and tests; the
    id and notes stay the stored card's), or the card itself for None."""
    return card if v is None else replace(card, front=v["front"], setup=v.get("setup", ""),
                                          solution=v["solution"], tests=v["tests"])


class SolutionKind(Kind):
    """A kind whose cards are notes of the cell cards' note type with a Solution and Tests (math, rust, shader).
    A subclass names `base` (the Anki search for its cards) and builds a card from a note's decoded fields."""
    base = ""

    def build(self, info: dict, fields: dict, ratings: dict):
        """One card from its cardsInfo reply, its decoded fields (name -> text) and the notes' ratings."""
        raise NotImplementedError

    def due(self, new: int = 0) -> list:
        ids = exec_cards.due_now(self.base)
        if new:
            # A new card waits for its notebook (tools/card_hold.py).
            ids += exec_cards.released(exec_cards.new_ids(self.base), self.key)[:new]
        if not ids:
            return []
        infos = exec_cards.anki("cardsInfo", cards=ids)
        ratings = ratings_of(infos)
        return [self.build(c, {k: exec_cards.decode(v["value"]) for k, v in c["fields"].items()}, ratings) for c in infos]

    def unseen(self) -> int:
        return len(exec_cards.new_ids(self.base))

    def answer_text(self, card) -> str:
        return card.solution
