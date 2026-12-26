"""The kinds whose cards are notes of the cell cards' note type with a Solution and Tests: math, rust, shader."""

from __future__ import annotations

from dataclasses import replace

import card_fields
import exec_cards
from drill_core import Kind


def with_variant(card, v: dict | None):
    """The card as one of its variants (a rust or shader card's question, setup, solution and tests; the
    id and notes stay the stored card's), or the card itself for None."""
    return card if v is None else replace(card, front=v["front"], setup=v.get("setup", ""),
                                          solution=v["solution"], tests=v["tests"])


class SolutionKind(Kind):
    """A kind whose cards are notes of the cell cards' note type with a Solution and Tests (math, rust, shader).
    A subclass names `base` (the Anki search for its cards) and builds a card from a note's decoded fields."""

    base: str   # the Anki search for this kind's cards; every subclass sets it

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
        ratings = card_fields.ratings_of(infos)
        return [self.build(c, {k: exec_cards.decode(v["value"]) for k, v in c["fields"].items()}, ratings) for c in infos]

    def unseen(self) -> int:
        return len(exec_cards.new_ids(self.base))

    def answer_text(self, card) -> str:
        return card.solution
