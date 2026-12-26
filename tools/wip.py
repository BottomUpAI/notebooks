"""A work-in-progress limit per kind of card (his call, Dec 18, 2026).

A kind gets new cards only while it has fewer than its limit of unsettled cards: cards shown at
least once, not suspended, whose interval is still under SETTLED_DAYS (7 days, defined below), the
same line card_load.py draws between young and settled. A day's new count for a kind is
min(the number asked for it - those already first shown today, limit - unsettled), never
below 0. The number asked for is the day's total, so starting the drill again brings no fresh
batch. The hold comes first (tools/card_hold.py): a card whose notebook isn't finished is never
counted as available.

The drill (drill_core.wip_cap, used by the cell drill and the input box), card_load.py and the
boot-camp standup all read the limits here. Change a kind's limit in LIMITS, by its day-file name.
"""

from __future__ import annotations

SETTLED_DAYS = 7           # a card is settled once its interval is this many days or more (his point, Nov 19); every count of settled and unsettled cards reads it
LIMIT = 15                 # every kind, unless LIMITS says otherwise
LIMITS: dict[str, int] = {}   # per kind, by its day-file name, e.g. {"DSA": 20}


def limit(kind: str) -> int:
    return LIMITS.get(kind, LIMIT)


def room(kind: str, unsettled: int) -> int:
    """How many new cards `kind` may take today with `unsettled` cards unsettled."""
    return max(0, limit(kind) - unsettled)


def cap(kind: str, asked: int, unsettled: int) -> int:
    return min(asked, room(kind, unsettled))


def base(kind: str) -> str:
    """The Anki search for a kind's cards: its deck and note type as card_load.py counts them."""
    import card_load
    note_type = dict((label, nt) for label, nt, _ in card_load.KINDS)[kind]
    return f'deck:"{card_load.KIND_DECK.get(kind, card_load.DECK)}" note:{note_type}'


def query(kind: str) -> str:
    """The Anki search for a kind's unsettled cards."""
    import card_load
    return f"{base(kind)} -is:new -is:suspended prop:ivl<{SETTLED_DAYS}"


def _anki(anki):
    if anki is None:
        import exec_cards
        anki = exec_cards.anki
    return anki


def unsettled(kind: str, anki=None) -> int:
    return len(_anki(anki)("findCards", query=query(kind)))


def shown_today(kind: str, anki=None) -> int:
    """Cards of a kind first answered today. Anki's `introduced:1` counts from its own day
    rollover (4am here, card_load.ROLLOVER_H), so the drill's day is Anki's day."""
    return len(_anki(anki)("findCards", query=f"{base(kind)} introduced:1"))


def left_today(asked: int, shown: int) -> int:
    """The new cards still to come today when `asked` is the day's total (the day file's `+ N`, or
    start(new=...)) and `shown` were already first shown today: a rerun brings no fresh batch."""
    return max(0, asked - shown)


def line(kind: str, asked: int, unsettled: int) -> str:
    """What the limit did to a kind's new cards, or "" when it took nothing away."""
    allowed = cap(kind, asked, unsettled)
    if allowed >= asked:
        return ""
    if allowed == 0:
        return f"{kind}: {unsettled} unsettled of {limit(kind)}, no new today"
    return f"{kind}: {unsettled} unsettled of {limit(kind)}, {allowed} new today instead of {asked}"
