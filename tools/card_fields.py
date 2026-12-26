"""Reading a note's extra fields into a card: the rating on its tags and the JSON in its Variants field.

The cell, math, rust and shader kinds each had a copy of these; they read here now.
"""

from __future__ import annotations

import json

import exec_cards
import scale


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
