"""The tag prefixes a card carries, spelled once.

    nb::<subject>/<NN>   the notebook the card comes from; the hold waits on it (card_hold.py)
    ex::<name>           the exercise the card builds on, for the drill's link (card_links.py)

Other prefixes have owners already: rating:: in scale.py, atom:: in dsa_coverage.py.
"""

from __future__ import annotations

import scale

NB = "nb::"
EX = "ex::"


def value(tags, prefix: str) -> str:
    """What follows `prefix` in the first tag (in sorted order) that starts with it, or ""."""
    return next((t[len(prefix):] for t in sorted(tags) if t.startswith(prefix)), "")


def solution_tags(kind_tag: str, d: dict) -> list:
    """The tags the math, rust and shader adders write: the kind's tag, its notebook, the draft's own, its rating."""
    rating = [scale.tag(d["rating"])] if d.get("rating") is not None else []
    return sorted({kind_tag, NB + d["nb"], *d.get("tags", []), *rating})
