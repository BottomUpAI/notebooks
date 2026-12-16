"""The cards he misses again and again, so each can get a ladder (docs/predictions.md, "Repeated misses").

    uv run tools/missed_cards.py                  # Anki open; cards with 4 or more Again grades
    uv run tools/missed_cards.py --min-again 3 --top 40

Reads the drill's own log (paths.drill_log(): one line per graded card) and asks Anki for each
card's front, deck and tags. A card is listed when it has been graded Again at least --min-again
times; the list is sorted by how many Agains, then by the share of its reviews that were Again.

The scan only finds the cards. Claude reads each one, counts the steps it chains together, and
drafts the rungs it lacks as exercises in the card's own notebook (cards come from notebooks,
docs/decks.md), then cards for those rungs. A rung's note carries the tag `rung-of::<note id>`,
so the list shows which cards already have a ladder, and whether they still miss after it.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from collections import defaultdict

import exec_cards
import paths


def anki(action: str, **params):
    req = urllib.request.Request("http://localhost:8765",
                                 json.dumps({"action": action, "version": 6, "params": params}).encode())
    reply = json.load(urllib.request.urlopen(req, timeout=10))
    if reply["error"]:
        raise RuntimeError(f"{action}: {reply['error']}")
    return reply["result"]


def tally(lines) -> dict[int, dict]:
    """card id -> {"again": n, "reviews": n, "last_again": iso time or "", "after_rungs": [grades]}."""
    out: dict[int, dict] = defaultdict(lambda: {"again": 0, "reviews": 0, "last_again": "", "grades": []})
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if "card" not in r or "grade" not in r:
            continue
        t = out[r["card"]]
        t["reviews"] += 1
        t["grades"].append((r.get("at", ""), r["grade"]))
        if r["grade"] == "again":
            t["again"] += 1
            t["last_again"] = max(t["last_again"], r.get("at", ""))
    return dict(out)


def ranked(counts: dict[int, dict], min_again: int) -> list[tuple[int, dict]]:
    rows = [(c, t) for c, t in counts.items() if t["again"] >= min_again]
    return sorted(rows, key=lambda ct: (-ct[1]["again"], -ct[1]["again"] / ct[1]["reviews"], ct[0]))


def home(tags: list[str]) -> str:
    """Where a card comes from: its notebook, else its DSA atom, else its source (older cards; their
    planned notebooks are in docs/tensors.md, "Coverage")."""
    for prefix in ("nb::", "atom::", "src::"):
        found = next((tag for tag in tags if tag.startswith(prefix)), None)
        if found:
            return found if prefix != "nb::" else found[4:]
    return "no source"


def one_line(field: str, width: int = 100) -> str:
    text = " ".join(exec_cards.decode(field).split())
    return text if len(text) <= width else text[: width - 1] + "…"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--min-again", type=int, default=4)
    p.add_argument("--top", type=int, default=25)
    args = p.parse_args(argv)
    try:
        counts = tally(paths.drill_log().read_text().splitlines())
    except OSError:
        print(f"No drill log at {paths.drill_log()}.")
        return 1
    rows = ranked(counts, args.min_again)
    if not rows:
        print(f"No card has {args.min_again} or more Again grades.")
        return 0
    try:
        cards = {c["cardId"]: c for c in anki("cardsInfo", cards=[c for c, _ in rows])}
        rung_tags = {t for t in anki("getTags") if t.startswith("rung-of::")}
    except (OSError, RuntimeError):
        print("Anki isn't reachable — is it open with AnkiConnect?")
        return 1
    notes = {n["noteId"]: n for n in anki("notesInfo", notes=list({c["note"] for c in cards.values()}))}
    rungs = defaultdict(int)
    for tag in rung_tags:
        rungs[int(tag.split("::", 1)[1])] = len(anki("findNotes", query=f"tag:{tag}"))
    shown = 0
    print(f"Cards graded Again {args.min_again} or more times ({len(rows)}), most first:\n")
    for card, t in rows:
        info = cards.get(card)
        if info is None:   # deleted since
            continue
        note = notes.get(info["note"], {"tags": [], "fields": {}})
        front = info["fields"].get("Front") or next(iter(info["fields"].values()))
        nb = home(note["tags"])
        ladder = f", ladder of {rungs[info['note']]}" if rungs.get(info["note"]) else ""
        print(f"{t['again']:>2}/{t['reviews']:<3} {info['deckName'].split('::')[-1]:<8} {nb:<20} "
              f"note {info['note']}{ladder}\n       {one_line(front['value'])}")
        shown += 1
        if shown >= args.top:
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
