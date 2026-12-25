"""A new card waits for its notebook.

The rule (Dec 5, 2026): a notebook introduces an idea and takes the first test; cards build
it afterward. So a card that has never been shown is offered only once the notebook that
introduces it is finished. A card names its notebook with the tag the tracker already uses,
`nb::<subject folder>/<NN>` (for example `nb::cnns/01`). A new card with no
such tag has no notebook yet, and waits until it gets one.

Cards already in review are never held: this is about first sight only.

Since Dec 18, 2026 (rule 3 in tools/schedule.py): a finished notebook whose cards haven't started
21 days after its latest pass was finished is "redo first", and its new cards wait too, until a
second pass from blank is finished. `released` is the test the drill uses.

Since Dec 19, 2026 (boot-camp learning-experiments #7): within a notebook, its exercise cards come
before its drafted cards, and a drafted card (a new task on the same atom) waits until each of the
notebook's exercise cards has passed once. `exercises_first` is that rule.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import card_tags
import paths

NO_NOTEBOOK = "no notebook"
DRAFTED = "drafted::"          # a held count's key: drafted cards waiting on this notebook's exercise cards


DRAFTED_SOURCE = "src::notebook::"   # a card drafted from a notebook (docs/decks.md); its exercise cards carry src::notebook-exercise


def is_exercise(tags) -> bool:
    """Whether a card is one of its notebook's exercise cards rather than one drafted from it. Drafted
    cards carry `src::notebook::<subject>-<NN>`; the rest (the DSA exercise cards' `src::notebook-exercise`,
    the ML cards) are exercise cards. An `ex::` tag says nothing here: drafted cards may name the
    exercise they build on with it (tools/card_links.py)."""
    return not any(t.startswith(DRAFTED_SOURCE) for t in tags)


def exercises_first(groups, tags_of, exercises_passed) -> tuple[list, Counter]:
    """(the groups with each one's exercise cards first and its drafted cards kept only where their
    notebook's exercise cards have all passed once; how many drafted cards wait, keyed DRAFTED + notebook).
    `groups` is [(name, cards)]; `exercises_passed(key)` says whether every exercise card of the
    notebook `key` has passed at least once, and is asked once per notebook with drafted cards."""
    cache: dict = {}

    def passed(key):
        if key not in cache:
            cache[key] = exercises_passed(key)
        return cache[key]

    out, held = [], Counter()
    for name, cards in groups:
        exercises = [c for c in cards if is_exercise(tags_of(c))]
        drafted = []
        for c in cards:
            if is_exercise(tags_of(c)):
                continue
            key = notebook_of(tags_of(c))
            if key and not passed(key):
                held[DRAFTED + key] += 1
            else:
                drafted.append(c)
        if exercises or drafted:
            out.append((name, exercises + drafted))
    return out, held


def notebook_of(tags) -> str:
    """The notebook key a card's tags name ("cnns/01"), or "" when they name none."""
    return card_tags.value(tags, card_tags.NB)


def finished(key: str, roots=paths.notebook_roots()) -> bool:
    """Whether the notebook `key` names exists and every one of its exercises has passed, as it is
    saved now: a notebook reset to blank for a second pass is unfinished until it is done again.
    DSA notebooks are read the tracker's DSA way (dsa_coverage: every %%try cell passes, rungs added
    after the notebook left out, so a notebook finished before its rungs stays finished)."""
    import tracker

    folder, _, nn = key.rpartition("/")
    if folder in tracker.SUBJECTS["DSA"]:
        return _dsa_finished(folder, nn, roots)
    for root in roots:
        for path in sorted((Path(root) / folder).glob(f"{nn}-*.ipynb")):
            try:
                done, total, _ = tracker.progress(path)
            except (OSError, ValueError, KeyError, TypeError, AttributeError, SyntaxError):
                return False
            return total > 0 and done == total
    return False


def released(key: str, roots=paths.notebook_roots(), cards_of=None, today=None) -> bool:
    """Whether a new card of notebook `key` may be shown: the notebook is finished as it stands and
    isn't stale (tools/schedule.py, rule 3). `cards_of(key)` gives its card counts (default: Anki)."""
    if not finished(key, roots):
        return False
    import schedule

    folder = key.rpartition("/")[0]
    root = next((Path(r) for r in roots if (Path(r) / folder / "index.yaml").exists()), None)
    return root is None or not schedule.stale(key, today, cards_of, root=root)


def _dsa_finished(folder: str, nn: str, roots) -> bool:
    import dsa_coverage

    for root in roots:
        if not list((Path(root) / folder).glob(f"ex{nn}_*.py")):
            continue
        try:
            return any(nb.finished for nb in dsa_coverage.notebooks([Path(root) / folder], nn))
        except (Exception, SystemExit):     # a half-written exercise module: not finished
            return False
    return False


def waiting_on(tags, is_finished=finished) -> str:
    """"" when a new card with these tags may be shown; otherwise what it waits on (a notebook
    key, or NO_NOTEBOOK)."""
    key = notebook_of(tags)
    if not key:
        return NO_NOTEBOOK
    return "" if is_finished(key) else key


def split(cards: list, tags_of, is_finished=finished) -> tuple[list, Counter]:
    """(the cards that may be shown, how many wait on each thing). `tags_of(card)` gives a card's tags."""
    cache: dict = {}

    def done(key):
        if key not in cache:
            cache[key] = is_finished(key)
        return cache[key]

    free, held = [], Counter()
    for card in cards:
        why = waiting_on(tags_of(card), done)
        if why:
            held[why] += 1
        else:
            free.append(card)
    return free, held


def split_held(held: Counter) -> tuple[Counter, Counter]:
    """(what waits on a notebook, what waits on a notebook's exercise cards, keyed by the notebook)."""
    on_notebook = Counter({why: n for why, n in held.items() if not why.startswith(DRAFTED)})
    on_exercises = Counter({why[len(DRAFTED):]: n for why, n in held.items() if why.startswith(DRAFTED)})
    return on_notebook, on_exercises


def held_line(kind: str, held: Counter) -> str:
    """One line saying what is held back, or "" when nothing is."""
    on_notebook, on_exercises = split_held(held)
    lines = []
    if on_notebook:
        parts = ", ".join(f"{n} on {why}" if why != NO_NOTEBOOK else f"{n} with no notebook yet"
                          for why, n in sorted(on_notebook.items()))
        lines.append(f"Held back: {sum(on_notebook.values())} new {kind} card(s) waiting for their notebooks ({parts}).")
    if on_exercises:
        parts = ", ".join(f"{n} on {key}" for key, n in sorted(on_exercises.items()))
        lines.append(f"Held back: {sum(on_exercises.values())} drafted {kind} card(s) until each exercise card "
                     f"of their notebook has passed once ({parts}).")
    return " ".join(lines)
