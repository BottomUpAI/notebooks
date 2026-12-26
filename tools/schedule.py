"""Which notebook comes next in each series, and when a notebook's cards come in (his calls, Dec 18, 2026).

The rules, in one place; card_hold (the drill's hold), card_load, notebook_cards (the today page),
the tracker and the boot-camp standup all read them from here:

1. **Unlock by series.** Within a subject, notebook N+1 is unlocked only when every notebook before
   it is settled: finished, with all its cards shown and at least SETTLE_SHARE of them settled
   (interval of SETTLED_DAYS or more, card_load's line). A finished notebook with no cards counts as
   settled. So only the first unfinished notebook of a series is ever open, and only once the ones
   before it have settled. Standup schedules only unlocked notebooks.
2. Cards come in right after their notebook, within the WIP limit, oldest series first: that is the
   hold (tools/card_hold.py) and the limit (tools/wip.py), unchanged.
3. **Stale redo.** A finished notebook whose cards haven't started STALE_DAYS days after its latest
   pass was finished is "redo first": its new cards are held (card_hold.released) until a second
   pass from blank is finished. A second pass is recorded as `reset: <date>` in the subject's
   index.yaml when the notebook is blanked; once it is finished again, its latest pass is the last
   commit to the notebook (the auto-commit job saves within minutes), never before the reset.
4. No new notebook in a series while that series has finished notebooks with cards not yet shown:
   rule 1 already says so (all shown is part of settled).
5. The unlock view replaces the LATE alarm: one line per series, as in
   "Shaders 3 unlocks when Shaders 1–2 settle (12 of 25 settled)."
6. **One shared limit across every series (his call, Dec 21, 2026).** No notebook opens for the first
   time in any series while the cards waiting from finished notebooks (`waiting`: not yet shown, from
   notebooks finished now or finished before and reset for a second pass) number more than
   WAITING_LIMIT, about a week of new cards at NEW_PER_DAY_TARGET a day. Over it, every not-yet-started
   notebook that rule 1 would open is locked too, with the reason; a redo-first notebook and a notebook
   already started stay open. The view then opens with one "All series" line offering card catch-up and
   the redo-first notebooks instead, and card_load aims new cards at NEW_PER_DAY_TARGET a day where a
   kind has room, so the backlog drains in weeks.

Suspended cards are left out of every count: the drill never shows them.

    uv run tools/schedule.py      # the unlock view, then `Locked:` and the locked notebooks' paths (Anki open)
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import paths  # noqa: E402
from wip import SETTLED_DAYS  # noqa: E402  (a card at this interval or more is settled)

SETTLE_SHARE = 0.8       # of a notebook's cards, settled before the next notebook unlocks
STALE_DAYS = 21          # a finished notebook's cards not started this long after: redo it first
NEW_PER_DAY_TARGET = 10  # new cards a day, all kinds together, while the backlog is over WAITING_LIMIT
WAITING_DAYS = 7         # the backlog that may wait: about a week of new cards
WAITING_LIMIT = NEW_PER_DAY_TARGET * WAITING_DAYS   # 70 cards waiting from finished notebooks (rule 6)
NUMBERED = re.compile(r"^(\d\d)-[a-z0-9-]+$")
HOUSE = re.compile(r"^(\S.*? \d+):")       # "Shaders 3: shaping functions" -> "Shaders 3"

SETTLED, SETTLING, NEXT, REDO, LOCKED, NO_CARDS = "settled", "settling", "next in", "redo first", "locked", "no cards"


@dataclass(frozen=True)
class Cards:
    total: int = 0       # not suspended
    shown: int = 0
    settled: int = 0


@dataclass
class Notebook:
    key: str                 # "shaders/01", as the cards' nb:: tags name it
    name: str                # "shaders/01-one-pixel-at-a-time"
    path: Path
    rel: str                 # the path from the repo root, as a day file names it
    title: str               # "Shaders 1"
    finished: bool
    completed: date | None = None
    reset: date | None = None
    last_pass: date | None = None
    cards: Cards = field(default_factory=Cards)
    stale: bool = False
    status: str = ""
    started: bool = False    # not finished, but begun: some exercise passes, or index.yaml says in-progress
    reason: str = ""         # why a locked notebook is locked, when it is the shared limit (rule 6)

    @property
    def settled(self) -> bool:
        c = self.cards
        return self.finished and not self.stale and (c.total == 0 or (c.shown == c.total and c.settled >= SETTLE_SHARE * c.total))


# --- reading ---

def entries(index: Path) -> dict[str, dict[str, str]]:
    """{notebook name: its fields} from a subject's index.yaml (the flat two-level form the repo uses)."""
    out, name = {}, None
    for line in index.read_text().splitlines():
        if m := re.match(r"^  ([a-z0-9-]+):\s*$", line):
            name = m.group(1)
            out[name] = {}
        elif (m := re.match(r"^    (\w+):\s*([^#]*?)\s*(?:#.*)?$", line)) and name:
            out[name][m.group(1)] = m.group(2)
    return out


def _date(text: str | None) -> date | None:
    try:
        return date.fromisoformat(text) if text else None
    except ValueError:
        return None


def numbered(folder: Path) -> list[tuple[str, Path]]:
    """(name, path) of a subject's numbered notebooks, in order: <NN-name>.ipynb or <NN-name>/<NN-name>.ipynb."""
    out = []
    for path in sorted(folder.iterdir()):
        stem = path.stem if path.suffix == ".ipynb" else path.name
        nb = path if path.suffix == ".ipynb" else path / f"{path.name}.ipynb"
        if NUMBERED.match(stem) and nb.is_file():
            out.append((stem, nb))
    return out


def last_commit(path: Path) -> date | None:
    """The day of the last commit that touched a notebook, or None outside git."""
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path.name], cwd=path.parent,
                             capture_output=True, text=True, timeout=20).stdout.strip()
        return _date(out)
    except (OSError, subprocess.SubprocessError):
        return None


def _title(path: Path, key: str) -> str:
    import today
    m = HOUSE.match(today.title(path))
    return m.group(1) if m else key.replace("/", " ")


def latest_pass(completed: date | None, reset: date | None, finished: bool, path: Path, committed=last_commit) -> date | None:
    """When the notebook's latest pass was finished: its `completed` date, or after a reset that is
    finished again, its last commit (never before the reset)."""
    if reset and finished:
        return max(d for d in (reset, committed(path)) if d)
    return completed


def is_stale(finished: bool, cards: Cards, last_pass: date | None, today: date) -> bool:
    return bool(finished and cards.total and not cards.shown and last_pass and (today - last_pass).days >= STALE_DAYS)


def has_started(folder: Path, name: str, path: Path, fields: dict[str, str]) -> bool:
    """Whether an unfinished notebook is begun: index.yaml says in-progress, or an exercise passes as
    saved (DSA notebooks by their %%try cells, the rest by their checks, as tracker reads them)."""
    if fields.get("status") == "in-progress":
        return True
    try:
        import tracker
        if folder.name in tracker.SUBJECTS.get("DSA", ()):
            import dsa_coverage
            return any(nb.passed for nb in dsa_coverage.notebooks([folder], name[:2]))
        return tracker.progress(path)[0] > 0
    except (Exception, SystemExit):     # a half-written notebook or exercise module: not started
        return False


def waiting(found: dict[str, list[Notebook]]) -> int:
    """Rule 6's count: cards not yet shown from notebooks that are finished, or were finished and are
    reset for a second pass (their cards come back with the redo). card_load reports this number."""
    return sum(nb.cards.total - nb.cards.shown for nbs in found.values() for nb in nbs
               if nb.finished or nb.completed or nb.reset)


def over_limit(found: dict[str, list[Notebook]], limit: int = WAITING_LIMIT) -> bool:
    return waiting(found) > limit


def subjects(root: Path) -> list[Path]:
    return sorted(index.parent for index in Path(root).glob("*/index.yaml"))


def plan(root: Path, today: date, counts: dict[str, Cards], committed=last_commit, finished=None, started=has_started,
         limit: int = WAITING_LIMIT) -> dict[str, list[Notebook]]:
    """{subject: its numbered notebooks in order, each with its status}. `finished(key)` is the hold's
    (card_hold.finished: every exercise passes as saved; DSA notebooks by their %%try cells);
    `started(folder, name, path, fields)` says whether an unfinished notebook is begun (rule 6)."""
    if finished is None:
        import card_hold
        finished = lambda key: card_hold.finished(key, roots=(root,))   # noqa: E731
    out = {}
    for folder in subjects(root):
        fields = entries(folder / "index.yaml")
        nbs, unlocked = [], True
        for name, path in numbered(folder):
            key = f"{folder.name}/{name[:2]}"
            f = fields.get(name, {})
            nb = Notebook(key, f"{folder.name}/{name}", path, path.relative_to(folder.parent).as_posix(), _title(path, key), finished(key),
                          _date(f.get("completed")), _date(f.get("reset")), cards=counts.get(key) or Cards())
            nb.last_pass = latest_pass(nb.completed, nb.reset, nb.finished, path, committed)
            nb.stale = is_stale(nb.finished, nb.cards, nb.last_pass, today)
            nb.started = not nb.finished and started(folder, name, path, f)
            if nb.finished:
                nb.status = REDO if nb.stale else NO_CARDS if not nb.cards.total else SETTLED if nb.settled else SETTLING
            else:
                nb.status = LOCKED if not unlocked else REDO if nb.reset else NEXT
            unlocked = unlocked and nb.settled
            nbs.append(nb)
        if nbs:
            out[folder.name] = nbs
    n = waiting(out)
    if n > limit:     # rule 6: nothing opens for the first time while the backlog is over the limit
        for nbs in out.values():
            for nb in nbs:
                if nb.status == NEXT and not nb.started:
                    nb.status, nb.reason = LOCKED, f"cards waiting {n} of {limit}"
    return out


def read_counts(anki) -> dict[str, Cards]:
    """{notebook key: Cards} for every card with an nb:: tag, suspended cards left out."""
    import card_hold
    notes = anki("notesInfo", notes=anki("findNotes", query="tag:nb::*"))
    key_of = {cid: card_hold.notebook_of(n["tags"]) for n in notes for cid in n["cards"]}
    key_of = {cid: k for cid, k in key_of.items() if k}
    tally: dict[str, list[int]] = {}
    for c in (anki("cardsInfo", cards=sorted(key_of)) if key_of else []):
        if c.get("queue") == -1:
            continue
        t = tally.setdefault(key_of[c["cardId"]], [0, 0, 0])
        t[0] += 1
        t[1] += c.get("type") != 0
        t[2] += c.get("type") == 2 and c.get("interval", 0) >= SETTLED_DAYS
    return {k: Cards(*v) for k, v in tally.items()}


def counts_for(key: str, anki) -> Cards:
    """One notebook's Cards, for the drill's hold (a few quick searches)."""
    base = f"tag:nb::{key} -is:suspended"
    return Cards(len(anki("findCards", query=base)), len(anki("findCards", query=base + " -is:new")),
                 len(anki("findCards", query=base + f" -is:new prop:ivl>={SETTLED_DAYS}")))


def stale(key: str, today: date | None = None, cards_of=None, root: Path = paths.REPO, committed=last_commit) -> bool:
    """Rule 3 for one finished notebook: are its new cards held until it is redone from blank?
    `cards_of(key)` gives its Cards (default: Anki, through the drill's pinned connection)."""
    folder, _, nn = key.rpartition("/")
    found = [(name, path) for name, path in numbered(Path(root) / folder)] if (Path(root) / folder / "index.yaml").exists() else []
    found = [(name, path) for name, path in found if name[:2] == nn]
    if not found:
        return False
    name, path = found[0]
    f = entries(Path(root) / folder / "index.yaml").get(name, {})
    if cards_of is None:
        import exec_cards
        cards_of = lambda k: counts_for(k, exec_cards.anki)   # noqa: E731
    cards = cards_of(key) or Cards()
    last = latest_pass(_date(f.get("completed")), _date(f.get("reset")), True, path, committed)
    return is_stale(True, cards, last, today or date.today())


# --- what it says ---

def _span(nbs: list[Notebook]) -> str:
    nums = [int(nb.key[-2:]) for nb in nbs]
    word = nbs[0].title.rsplit(" ", 1)[0]
    if len(nums) == 1:
        return nbs[0].title
    if nums == list(range(nums[0], nums[-1] + 1)):
        return f"{word} {nums[0]}–{nums[-1]}"
    return f"{word} " + ", ".join(str(n) for n in nums)


def status_text(nb: Notebook) -> str:
    """The cards table's status column: settling (n of m settled) / settled / next in / redo first / locked / no cards."""
    if nb.status == SETTLING:
        return f"settling ({nb.cards.settled} of {nb.cards.total} settled)"
    if nb.status == SETTLED:
        return f"settled ({nb.cards.settled} of {nb.cards.total})"
    if nb.status == LOCKED and nb.reason:
        return f"locked ({nb.reason})"
    return nb.status


def shared_line(found: dict[str, list[Notebook]], limit: int = WAITING_LIMIT) -> str:
    """Rule 6's line, or "" when the backlog is within the limit: what waits, and what to do meanwhile."""
    n = waiting(found)
    if n <= limit:
        return ""
    nbs = [nb for series in found.values() for nb in series]
    redo = [nb.title for nb in nbs if nb.status == REDO]
    started = [nb.title for nb in nbs if not nb.finished and nb.started and nb.status != LOCKED]
    meanwhile = ["card catch-up in the drill"]
    if redo:
        meanwhile.append("redo from blank: " + ", ".join(redo))
    if started:
        meanwhile.append("finish what's started: " + ", ".join(started))
    return (f"All series: new notebooks wait until waiting cards drop to {limit} ({n} now). "
            f"Meanwhile: {'; '.join(meanwhile)}.")


def view(found: dict[str, list[Notebook]]) -> list[str]:
    """One line per series: what unlocks its next notebook (rule 5), after rule 6's line when it applies."""
    lines = [line] if (line := shared_line(found)) else []
    for nbs in found.values():
        nxt = next((nb for nb in nbs if not nb.finished), None)
        if nxt is None:
            total = sum(nb.cards.total for nb in nbs)
            settled = sum(nb.cards.settled for nb in nbs)
            word = nbs[0].title.rsplit(" ", 1)[0]
            redo = [nb.title for nb in nbs if nb.stale]
            lines.append(f"{word}: every notebook finished; {settled} of {total} cards settled."
                         + (f" {', '.join(redo)}: redo first." if redo else ""))
        elif nxt.status == LOCKED and nxt.reason:
            lines.append(f"{nxt.title} is next once waiting cards drop to {WAITING_LIMIT}.")
        elif nxt.status == LOCKED:
            behind = [nb for nb in nbs[:nbs.index(nxt)] if not nb.settled]
            settled, total = sum(nb.cards.settled for nb in behind), sum(nb.cards.total for nb in behind)
            verb = "settles" if len(behind) == 1 else "settle"
            redo = [nb.title for nb in behind if nb.stale]
            lines.append(f"{nxt.title} unlocks when {_span(behind)} {verb} ({settled} of {total} settled)."
                         + (f" {', '.join(redo)}: redo first." if redo else ""))
        elif nxt.status == REDO:
            lines.append(f"{nxt.title}: redo first, from blank.")
        elif nxt.started and over_limit(found):
            lines.append(f"{nxt.title} is next (started, so it stays open).")
        else:
            lines.append(f"{nxt.title} is next.")
    return lines


def locked(found: dict[str, list[Notebook]]) -> list[str]:
    """Paths (from the repo root) of the notebooks standup must not schedule."""
    return [nb.rel for nbs in found.values() for nb in nbs if nb.status == LOCKED]


def main() -> int:
    import card_load
    try:
        counts = read_counts(card_load.anki)
    except (OSError, RuntimeError) as e:
        print(f"Anki isn't reachable ({e}): card counts are left out, so every notebook with cards reads as unsettled.")
        counts = {}
    found = plan(paths.REPO, date.today(), counts)
    print("\n".join(view(found)))
    print("Locked: " + " ".join(locked(found)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
