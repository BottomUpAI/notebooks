"""How the ratings compare with how he does: uv run tools/ratings.py

Every DSA exercise and card carries a rating (tools/scale.py): an estimate of how hard
the problem is. This prints, and saves nothing:

  by subject and rating   how many cards, their settled reviews, the share right first
                          try, the median seconds, and how many misses were typing slips.
  off their rating        cards that play at least a point harder or easier for him than
                          the other cards with the same rating, with the rating each
                          plays at. Needs five settled reviews of the card, and its rate
                          is pulled toward its mates' so chance alone doesn't name it.
  average gap             between estimate and effective rating: how good the estimates are.
  level                   per subject, from unseen whole problems only (the private
                          drill/whole-problems.jsonl that %%try <id> alone|hint|reference
                          writes): the rating at which he solves half alone.

A card's reviews say how hard that card is for him, never his level: he has seen it
before. Only settled reviews count (the card's interval was a week or more), so a new
card is never mistaken for a hard one. Since Dec 25, 2026 a typo is not a miss, so the slips here are older ones.

What he did is read from Anki and from the private folder (tools/paths.py). Nothing
here is written into this repository.
"""

from __future__ import annotations

import json
import statistics
import sys
from dataclasses import dataclass, field

import card_load
import card_times
import paths
import scale
from card_load import AWAY_S, GOOD, REVIEW, SETTLED_DAYS

MIN_SETTLED = 5      # settled reviews before a card's own rate says anything
MIN_GAP = 1.0        # a card this many points off its estimate is named
PRIOR = 8            # how many reviews at its mates' rate a card is assumed to start with
SHOWN = 10           # at most this many off-rating cards
ATOM = "atom::"
CELL_NOTE = "exec-cell-v1"


@dataclass
class CardRow:
    card: int
    subject: str
    atom: str
    rating: int
    settled: int = 0          # settled reviews
    right: int = 0            # of those, right first try
    slips: int = 0            # logged reviews whose every miss was a typing slip
    seconds: list = field(default_factory=list)

    @property
    def rate(self) -> float | None:
        return self.right / self.settled if self.settled else None


@dataclass
class Cell:
    cards: int = 0
    settled: int = 0
    right: int = 0
    slips: int = 0
    seconds: list = field(default_factory=list)

    @property
    def rate(self) -> float | None:
        return self.right / self.settled if self.settled else None

    @property
    def median_seconds(self) -> float | None:
        return statistics.median(self.seconds) if self.seconds else None


def _subjects() -> set[str]:
    return {p.parent.name for p in paths.REPO.glob("*/index.yaml")}


def card_rows(reviews, tags_by_card: dict, times=(), subjects: set[str] | None = None) -> list[CardRow]:
    """One row per rated card, with its settled reviews counted."""
    subjects = _subjects() if subjects is None else subjects
    rows = {}
    for card, tags in tags_by_card.items():
        rating = scale.from_tags(tags)
        if rating is None:
            continue
        subject = next((t for t in tags if t in subjects), "other")
        atom = next((t[len(ATOM):] for t in tags if t.startswith(ATOM)), "")
        rows[card] = CardRow(card, subject, atom, rating)
    for r in reviews:
        row = rows.get(r.card)
        if row is not None and r.kind_of_review == REVIEW and r.last_ivl >= SETTLED_DAYS:
            row.settled += 1
            row.right += r.ease >= GOOD
    for t in times:
        row = rows.get(t.get("card"))
        if row is None:
            continue
        row.slips += card_times.only_slips(t)
        if isinstance(t.get("seconds"), (int, float)) and t["seconds"] <= AWAY_S:
            row.seconds.append(t["seconds"])
    return list(rows.values())


def by_subject(rows: list[CardRow]) -> dict[tuple[str, int], Cell]:
    cells: dict[tuple[str, int], Cell] = {}
    for r in rows:
        c = cells.setdefault((r.subject, r.rating), Cell())
        c.cards += 1
        c.settled += r.settled
        c.right += r.right
        c.slips += r.slips
        c.seconds += r.seconds
    return cells


def _effective(row: CardRow, rows: list[CardRow]) -> float:
    """The rating this card plays at, against the other cards given the same estimate."""
    mates = [r for r in rows if r.rating == row.rating and r is not row]
    settled = sum(r.settled for r in mates)
    if not settled:
        return float(row.rating)
    mates_rate = sum(r.right for r in mates) / settled
    # A handful of reviews differs from its mates by chance alone, so the card's rate is
    # pulled toward theirs as if it had PRIOR more reviews at their rate.
    rate = (row.right + PRIOR * mates_rate) / (row.settled + PRIOR)
    return scale.effective(row.rating, rate, mates_rate)


def _judged(rows: list[CardRow], min_settled: int) -> list[tuple[CardRow, float]]:
    return [(r, _effective(r, rows)) for r in rows if r.settled >= min_settled]


def off_rating(rows: list[CardRow], min_settled: int = MIN_SETTLED, min_gap: float = MIN_GAP) -> list[tuple[CardRow, float]]:
    """Cards whose effective rating is at least `min_gap` from their estimate, the furthest first."""
    off = [(r, e) for r, e in _judged(rows, min_settled) if abs(e - r.rating) >= min_gap]
    return sorted(off, key=lambda pair: -abs(pair[1] - pair[0].rating))


def loss(rows: list[CardRow], min_settled: int = MIN_SETTLED) -> float | None:
    """The mean absolute gap between estimate and effective rating; None with no card to judge."""
    judged = _judged(rows, min_settled)
    return round(sum(abs(e - r.rating) for r, e in judged) / len(judged), 2) if judged else None


def levels(attempts: list[dict]) -> dict[str, tuple[float | None, int]]:
    """Per subject: (his level or None, how many unseen problems it rests on)."""
    by: dict[str, list] = {}
    seen = set()
    for a in attempts:
        if not (isinstance(a, dict) and isinstance(a.get("module"), str) and a["module"]
                and isinstance(a.get("rating"), int) and a.get("how") in ("alone", "hint", "reference")):
            continue
        key = (a["module"], a.get("exercise"))
        if key in seen:              # only the first pass of a problem was unseen
            continue
        seen.add(key)
        by.setdefault(a["module"].split(".")[0], []).append((a["rating"], a["how"] == "alone"))
    return {s: (scale.level(xs), len(xs)) for s, xs in sorted(by.items())}


def _pct(rate: float | None) -> str:
    return "-" if rate is None else f"{rate:.0%}"


def render(rows: list[CardRow], attempts: list[dict], fronts: dict | None = None) -> str:
    fronts = fronts or {}
    out = []
    if not rows:
        out.append("No rated cards yet.")
    else:
        out.append(f"{'Subject':<14}{'rating':>7}{'cards':>7}{'settled':>9}{'first try':>11}{'median s':>10}{'slips':>7}")
        for (subject, rating), c in sorted(by_subject(rows).items()):
            med = "-" if c.median_seconds is None else f"{c.median_seconds:.0f}"
            out.append(f"{subject:<14}{rating:>7}{c.cards:>7}{c.settled:>9}{_pct(c.rate):>11}{med:>10}{c.slips:>7}")
        off = off_rating(rows)
        judged = sum(1 for r in rows if r.settled >= MIN_SETTLED)
        out.append("")
        if off:
            out.append("Off their rating:")
            for r, e in off[:SHOWN]:
                way = "plays harder" if e > r.rating else "plays easier"
                front = (fronts.get(r.card) or "").splitlines()[0:1]
                out.append(f"  rated {r.rating}, {way} at {e:.1f} ({r.right} of {r.settled} right): "
                           f"{front[0][:90] if front else f'card {r.card}'}")
        elif judged:
            out.append("No card is a point or more off its rating.")
        else:
            out.append(f"No card has {MIN_SETTLED} settled reviews yet, so none can be compared with its rating.")
        gap = loss(rows)
        if gap is not None:
            out.append(f"Average gap between estimate and effective rating: {gap:.2f} points over {judged} cards.")
    out.append("")
    lv = levels(attempts)
    if not lv:
        out.append("No unseen problems logged yet.")
    for subject, (level, n) in lv.items():
        out.append(f"Level, {subject}: " + (f"{level:.1f} (from {n} unseen problems)" if level is not None
                                             else f"not enough yet ({n} of {scale.MIN_ATTEMPTS}, with one solved alone and one not)"))
    return "\n".join(out)


def read_attempts(path=None) -> list[dict]:
    path = path or paths.attempts_log()
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def fetch_cards() -> tuple[dict, dict]:
    """(tags by card id, front by card id) for every cell card."""
    ids = card_load.anki("findCards", query=f"note:{CELL_NOTE}")
    infos = card_load.anki("cardsInfo", cards=ids) if ids else []
    notes = {n["noteId"]: n for n in card_load.anki("notesInfo", notes=sorted({c["note"] for c in infos})) if n} if infos else {}
    import exec_cards
    tags = {c["cardId"]: notes.get(c["note"], {}).get("tags", []) for c in infos}
    fronts = {c["cardId"]: exec_cards.decode(c["fields"]["Front"]["value"]) for c in infos}
    return tags, fronts


def main(argv=None) -> int:
    try:
        tags, fronts = fetch_cards()
        reviews = card_load.fetch_reviews()
    except (OSError, RuntimeError):
        print("Anki isn't reachable — is it open with AnkiConnect?")
        return 1
    print(render(card_rows(reviews, tags, card_times.read()), read_attempts(), fronts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
