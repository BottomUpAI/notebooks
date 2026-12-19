"""The still shown when a drill ends: the last 14 days of the cards reviewed today.

One row per card reviewed today (by any front end), a tick at each of its reviews in the last
14 days, in the miss color for Again or Hard (the learning record's miss, every era) and green for
Good or Easy; under it, how many cards were settled 14 days ago and how many are now (settled: the
interval after the card's latest review is a week or more, card_load.SETTLED_DAYS). So he finishes
on the trend, not the misses (queued Dec 19). A still, nothing moves; it reads Anki and writes
nothing. Any failure shows nothing: the drill's own summary has already printed.
"""

from __future__ import annotations

import html
import time
from dataclasses import dataclass

DAYS = 14
MISS, PASS = "#c0392b", "#2e8b57"


@dataclass(frozen=True)
class Tick:
    at: float        # epoch seconds
    card: int
    ease: int        # 1 Again, 2 Hard, 3 Good, 4 Easy
    ivl: int         # the interval after the review: days if positive, seconds if negative


CRAM = 3          # a review in a filtered deck; types 4 and 5 (manual, rescheduled) carry ease 0


def ticks_from(rows) -> list[Tick]:
    """AnkiConnect's cardReviews rows: [time ms, card, usn, ease, new interval, last interval, factor, ms, type].
    Only real answers: a forget, set-due-date or reset (ease 0) and a cram review are not reviews of his."""
    return [Tick(r[0] / 1000, r[1], r[3], r[4]) for r in rows if r[3] >= 1 and r[8] != CRAM]


def day_start(now: float, rollover_h: int) -> float:
    """When Anki's day began (its day starts at rollover_h local time)."""
    t = time.localtime(now - rollover_h * 3600)
    return time.mktime((t.tm_year, t.tm_mon, t.tm_mday, rollover_h, 0, 0, 0, 0, -1))


def settled(ticks: list[Tick], at: float, days: int) -> int:
    """Cards whose latest review at or before `at` left an interval of `days` days or more."""
    last: dict[int, Tick] = {}
    for t in ticks:
        if t.at <= at and (t.card not in last or t.at >= last[t.card].at):
            last[t.card] = t
    return sum(1 for t in last.values() if t.ivl >= days)


def rows(ticks: list[Tick], now: float, today: float) -> list[tuple[int, list[Tick]]]:
    """The cards reviewed since `today`, each with its reviews in the last DAYS days, in the order
    the cards were first reviewed in that window."""
    since = now - DAYS * 86400
    cards = {t.card for t in ticks if t.at >= today}
    by_card: dict[int, list[Tick]] = {}
    for t in sorted(ticks, key=lambda t: t.at):
        if t.card in cards and t.at >= since:
            by_card.setdefault(t.card, []).append(t)
    return sorted(by_card.items(), key=lambda kv: kv[1][0].at)


def svg(card_rows, now: float, width: int = 560, row_h: int = 6) -> str:
    """The raster: time runs left to right over DAYS days, one row per card, a tick per review."""
    since = now - DAYS * 86400
    height = max(1, len(card_rows)) * row_h
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height + 14}" role="img" '
           f'aria-label="{len(card_rows)} cards, one row each, a tick per review over {DAYS} days">']
    for d in range(DAYS + 1):
        x = round(d * width / DAYS, 1)
        out.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{height}" stroke="#ddd" stroke-width="0.5"/>')
    out.append(f'<text x="0" y="{height + 12}" font-size="10" fill="#666">{DAYS} days ago</text>')
    out.append(f'<text x="{width}" y="{height + 12}" font-size="10" fill="#666" text-anchor="end">now</text>')
    for i, (_, ts) in enumerate(card_rows):
        for t in ts:
            x = round((t.at - since) / (DAYS * 86400) * (width - 2), 1)
            color = MISS if t.ease <= 2 else PASS
            out.append(f'<rect x="{x}" y="{i * row_h + 1}" width="2" height="{row_h - 2}" fill="{color}"/>')
    out.append("</svg>")
    return "".join(out)


def caption(n_cards: int, then: int, now_settled: int, misses: int, passes: int) -> str:
    return (f"The {n_cards} card(s) you reviewed today, over the last {DAYS} days: one row each, a tick per review, "
            f"red a miss (Again or Hard), green a pass ({passes} pass{'' if passes == 1 else 'es'}, "
            f"{misses} miss{'' if misses == 1 else 'es'}). "
            f"Settled (interval a week or more): {then} cards {DAYS} days ago, {now_settled} now.")


def show(now: float | None = None) -> None:
    """Fetch, draw, display. Nothing at all if anything fails or nothing was reviewed today."""
    try:
        import card_load
        from IPython.display import HTML, display

        now = time.time() if now is None else now
        raw = []
        for deck in card_load.anki("deckNames"):
            if deck == card_load.DECK or deck.startswith(card_load.DECK + "::"):
                raw += card_load.anki("cardReviews", deck=deck, startID=0)
        ticks = ticks_from(raw)
        card_rows = rows(ticks, now, day_start(now, card_load.ROLLOVER_H))
        if not card_rows:
            return
        shown = [t for _, ts in card_rows for t in ts]
        misses = sum(1 for t in shown if t.ease <= 2)
        text = caption(len(card_rows), settled(ticks, now - DAYS * 86400, card_load.SETTLED_DAYS),
                       settled(ticks, now, card_load.SETTLED_DAYS), misses, len(shown) - misses)
        display(HTML(f'<div style="margin-top: 0.8em">{svg(card_rows, now)}<p style="max-width: 560px">'
                     f'{html.escape(text)}</p></div>'))
    except (Exception, KeyboardInterrupt):      # a courtesy at the end of the drill, never an error in it
        return
