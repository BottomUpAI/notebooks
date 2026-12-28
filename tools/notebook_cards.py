"""Cards by notebook, for the today page: which cards belong to which notebook, and where they stand.

His point (Dec 15, 2026): he couldn't tell which cards were attached to which notebook, so he
couldn't judge whether he was doing too many notebooks (cards piling up) or too few (nothing new
coming in). The table answers that per notebook: how far the notebook is, how many of its cards
are not yet shown, still being learned, settled, and due today. Above it, one line on DSA:
which notebook's cards the drill brings in next and how many DSA cards are not yet shown.

A card's notebook comes from its nb:: tag, as the schedule and the hold count it; a card with no
nb:: tag falls back to its Source field: `dsa/arrays/09-prefix-suffix`, `shaders/01-...`,
`cnns/01-modules-to-mlp, *...*`, or a Natural Number Game world, which maps to its `lean/` notebook.
Anything else (ARENA preparation, tutorials) is grouped as one row of other sources.

Learning and settled split at a 7-day interval, as in tools/card_load.py. The counts are read
from Anki when it is open and kept in the private drill folder for when it isn't.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import paths
from wip import SETTLED_DAYS

OTHER = "other"
NOTEBOOK_KEY = re.compile(r"^([a-z0-9-]+/\d\d-[a-z0-9-]+)")
NNG_WORLD = re.compile(r"· (.+?) World, level")


def footer(key: str) -> str:
    """The source footer for a card drafted from the notebook `key` (`arrays/01-traversal`): its
    path and its title, `arrays/01-traversal, *Arrays 1: traversal*, Bottom-Up Labs notebooks`.
    The path comes first, so `notebook_of` still finds the notebook. Only the title is read, so
    rewording a notebook's prose never changes its cards."""
    nb = json.loads((paths.REPO / f"{key}.ipynb").read_text())
    title = "".join(nb["cells"][0]["source"]).split("\n")[0].removeprefix("# ").strip()
    return f"{key}, *{title}*, Bottom-Up Labs notebooks"


@dataclass
class Row:
    key: str
    cards: int = 0
    new: int = 0
    learning: int = 0
    settled: int = 0
    due: int = 0


def notebook_of(source: str, keys: set[str]) -> str:
    """The notebook a card's Source names, as `<subject>/<NN-name>`; OTHER when it names none."""
    src = re.sub(r"<[^>]+>", "", source or "").strip().removeprefix("dsa/")
    if m := NOTEBOOK_KEY.match(src):
        return m.group(1)
    if m := NNG_WORLD.search(src):
        world = m.group(1).lower().replace(" ", "-") + "-world"
        for key in sorted(keys):
            if key.startswith("lean/") and key.endswith(world):
                return key
    return OTHER


def tally(cards: list[dict], due: set[int], keys: set[str], nb_tags: dict[int, str] | None = None) -> dict[str, Row]:
    """Rows from AnkiConnect cardsInfo entries (suspended cards left out). A card's notebook is its nb:: tag
    (`nb_tags`: note id to the tag's key, as schedule.read_counts counts), else the one its Source names."""
    nb_tags = nb_tags or {}
    rows: dict[str, Row] = {}
    for c in cards:
        if c.get("queue") == -1:
            continue
        tag = nb_tags.get(c.get("note"), "")
        key = (next((k for k in sorted(keys) if k.startswith(tag + "-")), tag) if tag
               else notebook_of(c.get("fields", {}).get("Source", {}).get("value", ""), keys))
        row = rows.setdefault(key, Row(key))
        row.cards += 1
        if c.get("type") == 0:
            row.new += 1
        elif c.get("type") == 2 and c.get("interval", 0) >= SETTLED_DAYS:
            row.settled += 1
        else:
            row.learning += 1
        row.due += c["cardId"] in due
    return rows


def cache_file() -> Path:
    return paths.PRIVATE / "drill" / "cards-by-notebook.json"


def _fetch(keys: set[str]) -> dict[str, Row]:
    import card_hold
    import card_load

    ids, due = [], set()
    for name, note_type, _ in card_load.KINDS:
        deck = card_load.KIND_DECK.get(name, card_load.DECK)
        query = f'deck:"{deck}" note:{note_type}'
        ids += card_load.anki("findCards", query=query)
        due |= set(card_load.anki("findCards", query=query + " is:due"))
    ids = sorted(set(ids))
    cards = card_load.anki("cardsInfo", cards=ids) if ids else []
    notes = card_load.anki("notesInfo", notes=sorted({c["note"] for c in cards})) if cards else []
    return tally(cards, due, keys, {n["noteId"]: card_hold.notebook_of(n.get("tags", [])) for n in notes if "noteId" in n})


def read(today: date, keys: set[str], fetch=None) -> tuple[dict[str, Row], date | None]:
    """(rows, the day they were read): from Anki when it is open, else the last ones kept."""
    file = cache_file()
    try:
        rows = (fetch or _fetch)(keys)
        if file.parent.exists():
            file.write_text(json.dumps({"on": today.isoformat(),
                                        "rows": {k: [r.cards, r.new, r.learning, r.settled, r.due] for k, r in rows.items()}}) + "\n")
        return rows, today
    except (OSError, RuntimeError, ValueError):
        pass
    try:
        kept = json.loads(file.read_text())
        rows = {k: Row(k, *v) for k, v in kept["rows"].items()}
        return rows, date.fromisoformat(kept["on"])
    except (OSError, ValueError, KeyError, TypeError):
        return {}, None


def dsa_new_today(start: str) -> int:
    m = re.search(r'"dsa":\s*(\d+)', start or "")
    return int(m.group(1)) if m else 0


def lead(rows: dict[str, Row], progress: dict[str, tuple[int, int]], a_day: int, name) -> str:
    """One line on DSA: whose cards come in next, how many are not yet shown, and whether that notebook is done."""
    waiting = [k for k in sorted(rows) if k.startswith("arrays/") and rows[k].new]
    if not waiting:
        return "No DSA cards are waiting: the drill has nothing new to bring in, so it's time for the next notebook."
    first = waiting[0]
    total = sum(rows[k].new for k in waiting)
    done, of = progress.get(first, (0, 0))
    if of and done < of:
        now = f"Do {name(first)} before its cards come up ({done} of {of} exercises)."
    else:
        now = f"{name(first)} is done, so its cards are ready."
    after = f" Then {name(waiting[1])} ({rows[waiting[1]].new})." if len(waiting) > 1 else ""
    return (f"New DSA cards come next from {name(first)} ({rows[first].new} waiting). "
            f"{total} DSA cards are not yet shown, some held until their notebooks are finished. {now}{after}")


def with_schedule_rows(rows: dict[str, Row], names: list[str]) -> dict[str, Row]:
    """The rows, plus an empty one for each notebook the schedule names that has no cards (a finished
    notebook with none, or the next one in its series), so the table shows its status too."""
    return {**{n: Row(n) for n in names}, **rows}


def counts(rows: dict[str, Row]) -> dict:
    """The rows as tools/schedule.py counts them: {"arrays/09": Cards(total, shown, settled)}."""
    import schedule
    out = {}
    for key, r in rows.items():
        if key != OTHER and "/" in key:
            out[key[:key.index("/") + 3]] = schedule.Cards(r.cards, r.cards - r.new, r.settled)
    return out


def section(rows: dict[str, Row], read_on: date | None, today: date, progress: dict[str, tuple[int, int]],
            a_day: int, name, status: dict[str, str] | None = None) -> str:
    """The Markdown for the page. `progress` maps a notebook to (exercises done, exercises);
    `name` turns a notebook key into its title; `status` gives each notebook's status in its series
    (tools/schedule.py: settling, next in, redo first, locked, no cards). Every count is shown,
    zeros included (his ask, Dec 18, 2026)."""
    status = status or {}
    if not rows:
        return ""
    out = ["## Cards by notebook", "", lead(rows, progress, a_day, name), ""]
    out += ["| Notebook | Exercises | Cards | Not yet shown | Learning | Settled | Due today | Status |",
            "|---|---|---|---|---|---|---|---|"]
    for key in sorted(rows, key=lambda k: (k == OTHER, not k.startswith("arrays/"), k)):
        r = rows[key]
        done, of = progress.get(key, (None, None))
        ex = f"{done} of {of}" if of else "—"
        label = "Other sources (ARENA preparation, tutorials)" if key == OTHER else name(key)
        out.append(f"| {label} | {ex} | {r.cards} | {r.new} | {r.learning} | {r.settled} | {r.due} | {status.get(key, '')} |")
    out.append("")
    out.append(f"Learning means shown but not yet at a {SETTLED_DAYS}-day interval; settled means at {SETTLED_DAYS} days or more. "
               "Status is the notebook's place in its series (tools/schedule.py): the next notebook unlocks once every "
               "card of the ones before it is shown and 80% are settled; a finished notebook whose cards haven't started "
               "in 21 days is redone first.")
    if read_on and read_on != today:
        out.append(f"Counts are from {read_on:%b} {read_on.day}, the last time Anki was open when this page was built.")
    return "\n".join(out) + "\n"
