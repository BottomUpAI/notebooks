"""One table for every notebook family: what is unfinished, and what still owes cards.

Run: uv run tools/tracker.py   (with Anki open; without it, card columns show draft files only)

A row is printed for each notebook that is unfinished or owes something; the rest
are counted on one line. What a finished notebook owes, per family:

  DSA      a card in Anki for every section (the rules are dsa_coverage.py's)
  ML       cards drafted from it (cardsNN*.json beside it), then added to Anki
  Shaders  the same: code cards for the NumPy notebook, WGSL cards (tools/shader_cards.py) after it
  NES      nothing
  Lean     the cards drafted for each finished world, added to Anki (a row per cards file);
           a world's notebook has a row of its own for its exercises

Nothing is run. For ML, shaders, NES and Lean, progress is read from the saved output
of each `check.exN(...)` cell, or `%%prove N` cell in a Lean notebook ("Exercise N: correct."), so a notebook must be
saved to count, and a cell edited after its check passed still counts as done.
Which exercises a notebook has, and their names, come from checksNN.py beside it
(tools/lesson.py); a notebook with three or fewer left shows their names.
Cards drafted for a notebook are matched to Anki by the tag
`nb::<subject folder>/<NN>`, for example `nb::cnns/01`. Drafts kept
somewhere else, under another tag, are listed in `elsewhere`.

A family is one or more subject folders at the top of this repository (SUBJECTS).
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import card_tags  # noqa: E402
import paths  # noqa: E402

ROOT = paths.REPO

# Which subject folders (top-level, one per subject on the notebooks site) make up each family row.
SUBJECTS = {
    "DSA": ("arrays",),
    "ML": ("cnns", "optimization", "linear-algebra", "tensors", "rays"),
    "Shaders": ("shaders",),
    "NES": ("nes",),
    "Lean": ("lean",),
    "Atproto": ("atproto",),
    "Rust": ("rust",),
    "Math": ("math",),
    "Ideonomy": ("ideonomy-and-diversity",),
}

NB_PREFIX = card_tags.NB
LEAN_PREFIX = "src::nng::"
CHECK = re.compile(r"check\.ex(\d+)\(|^%%(?:prove|rust)[ \t]+(\d+)[ \t]*$", re.M)   # a Lean cell is `%%prove N` and the proof; a Rust cell `%%rust N`
CODE = re.compile(r"""("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|#.*""")   # a one-line string, or a comment


def elsewhere(root: Path) -> dict:
    """Notebooks whose card drafts aren't beside them: key -> (draft file, the tag its cards carry in Anki)."""
    return {"linear-algebra/01": (root / "cards" / "linear-algebra-names" / "cards.json", "src::notebook::linear-algebra-1")}


@dataclass
class Row:
    family: str
    name: str
    done: int | None = None    # None when the family has no exercises to count (Lean)
    total: int | None = None
    cards: str = ""            # text of the Cards column
    owed: bool = False         # finished, and cards are still owed
    left: tuple = ()           # names of the exercises not done yet, when the checks file names them

    @property
    def complete(self) -> bool:
        return not self.owed and (self.done is None or self.done == self.total)


# --- readers ---

def _scan(nb_path: Path) -> tuple[set, set]:
    """The exercise numbers a notebook's cells check, and those whose saved output says correct."""
    asked, done = set(), set()
    for cell in json.loads(nb_path.read_text())["cells"]:
        if cell["cell_type"] != "code":
            continue
        code = CODE.sub(lambda m: m.group(1) or "", "".join(cell["source"]))   # comments out, strings kept
        here = {a or b for a, b in CHECK.findall(code)}
        asked |= here
        printed = "".join("".join(o.get("text", "")) for o in cell.get("outputs", []) if o.get("output_type") == "stream")
        done |= {n for n in here if f"Exercise {n}: correct." in printed}
    return {int(n) for n in asked}, {int(n) for n in done}


def exercises(nb_path: Path) -> tuple[int, int]:
    """(done, total) exercises of a notebook, from its check.exN(...) cells and their saved output."""
    asked, done = _scan(nb_path)
    return len(done), len(asked)


def progress(nb_path: Path) -> tuple[int, int, tuple[str, ...]]:
    """(done, total, names left). The exercises are the ones checksNN.py beside the notebook names
    (see lesson.py); when it names none, they are the ones the notebook's cells check, and no names come back."""
    import lesson
    asked, done = _scan(nb_path)
    checks = lesson.checks_file(nb_path)   # checksNN.py, or checksNN.ts in a TypeScript notebook
    names = dict(lesson.exercises(checks)) if asked and checks.exists() else {}   # no check cells: not a lesson
    if not names:
        return len(done), len(asked), ()
    for n in sorted(asked - set(names)):
        raise ValueError(f"{nb_path.name} checks exercise {n}, which {checks.name} doesn't name")
    return len(done & set(names)), len(names), tuple(name for n, name in sorted(names.items()) if n not in done)


def _cards(path: Path) -> list:
    cards = json.loads(path.read_text())
    if not isinstance(cards, list) or not all(isinstance(c, dict) for c in cards):
        raise ValueError(f"{path.name} isn't a list of cards")
    return cards


def _draft_state(drafted: int, have: int | None, note: str = "") -> tuple[str, bool]:
    """(Cards column, owed) for a finished thing with `drafted` cards on disk and `have` in Anki."""
    if not drafted:
        return "owed: none drafted" + (f" ({note})" if note else ""), True
    if have is None:
        return f"{drafted} drafted", False
    if have < drafted:
        return f"owed: {drafted - have} of {drafted} drafted cards not in Anki", True
    return f"{have} in Anki", False


def check_rows(family: str, folder: Path, owes_cards: bool, in_anki: Counter | None, note: str = "",
               elsewhere: dict | None = None) -> list[Row]:
    """Rows for one subject folder whose notebooks check exercises with check.exN(...). A row is named
    `<subject>/<notebook>`. `in_anki` counts notes per full tag."""
    rows = []
    for path in sorted(folder.rglob("[0-9][0-9]-*.ipynb")):
        if ".ipynb_checkpoints" in path.parts:
            continue
        row = Row(family, path.relative_to(folder.parent).with_suffix("").as_posix())
        try:  # one bad file shows on its own row and never hides the rest of the family
            row.done, row.total, row.left = progress(path)
            if not row.total:
                continue
            if owes_cards and row.done == row.total:
                nn = path.name[:2]
                key = (Path(folder.name) / path.parent.relative_to(folder) / nn).as_posix()
                files, tag = sorted(path.parent.glob(f"cards{nn}*.json")), NB_PREFIX + key
                if key in (elsewhere or {}):
                    files, tag = [elsewhere[key][0]], elsewhere[key][1]
                drafted = sum(len(_cards(p)) for p in files)
                row.cards, row.owed = _draft_state(drafted, None if in_anki is None else in_anki[tag], note)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, SyntaxError) as e:
            what = str(e) if type(e) is ValueError else f"{path.name} ({type(e).__name__})"   # ours are worded
            row.cards, row.owed = f"couldn't read: {what}", True
        rows.append(row)
    return rows


def dsa_rows(nbs: list, in_anki: Counter | None) -> list[Row]:
    """Rows from dsa_coverage's notebooks. With Anki closed, sections count as carded when a card is drafted."""
    rows = []
    for nb in nbs:
        if not nb.tries:
            continue
        have = nb.drafted if in_anki is None else in_anki
        carded = sum(1 for _, atom in nb.sections if have[atom])
        owed = nb.finished and carded < len(nb.sections)
        cards = f"{carded}/{len(nb.sections)} sections" + (" drafted" if in_anki is None else "")
        rows.append(Row("DSA", nb.key, nb.passed, nb.tries, ("owed: " if owed else "") + cards, owed))
    return rows


def lean_rows(folder: Path, in_anki: Counter | None) -> list[Row]:
    """One row per cards file: the worlds it covers and whether its cards are in Anki."""
    rows, left = [], Counter(in_anki or {})   # cards in Anki not yet counted toward an earlier file
    for path in sorted(folder.glob("cards*.json")):
        cards = _cards(path)
        if not cards:
            continue
        per_world = Counter(t[len(LEAN_PREFIX):] for c in cards for t in c.get("tags", []) if t.startswith(LEAN_PREFIX))
        worlds, have = list(per_world), None
        if in_anki is not None:
            took = {w: min(n, left[w]) for w, n in per_world.items()}
            left.subtract(took)
            have = sum(took.values())
        text, owed = _draft_state(len(cards), have)
        rows.append(Row("Lean", ", ".join(w.replace("-", " ").title() for w in worlds) or path.stem, cards=text, owed=owed))
    return rows


def collect(root: Path, dsa_anki: Counter | None, nb_anki: Counter | None,
            lean_anki: Counter | None) -> tuple[list[Row], list[str]]:
    """Every family's rows, and a line for each subject folder that couldn't be read."""
    import dsa_coverage
    readers = {  # family -> how to read one of its subject folders
        "DSA": lambda d: dsa_rows(dsa_coverage.notebooks([d]), dsa_anki),
        "ML": lambda d: check_rows("ML", d, True, nb_anki, elsewhere=elsewhere(root)),
        "Shaders": lambda d: check_rows("Shaders", d, True, nb_anki),
        "NES": lambda d: check_rows("NES", d, True, nb_anki),   # one-line code cards since Dec 18, 2026
        "Lean": lambda d: check_rows("Lean", d, False, nb_anki) + lean_rows(d, lean_anki),
        "Atproto": lambda d: check_rows("Atproto", d, False, nb_anki),   # owes no cards until there's a TS card kind
        "Rust": lambda d: check_rows("Rust", d, True, nb_anki),
        "Math": lambda d: check_rows("Math", d, True, nb_anki),
        "Ideonomy": lambda d: check_rows("Ideonomy", d, True, nb_anki),
    }
    rows, problems = [], []
    for name, subjects in SUBJECTS.items():
        for folder in (root / subject for subject in subjects):
            if not folder.is_dir():
                problems.append(f"Couldn't read {name}: {folder} is missing.")
                continue
            try:
                rows += readers[name](folder)
            except (Exception, SystemExit) as e:  # a half-written exercise module, a bad cards file
                problems.append(f"Couldn't read {name}: {type(e).__name__}: {e}")
    return rows, problems


# --- the table ---

def mark_locked(rows: list[Row], locked: set[str]) -> list[Row]:
    """Say so on an unfinished notebook's row when its series hasn't unlocked it yet (tools/schedule.py):
    standup doesn't schedule it."""
    for r in rows:
        if r.name in locked and not r.complete:
            r.cards = "locked" + (f"; {r.cards}" if r.cards else "")
    return rows


def render(rows: list[Row], due: dict[str, int] | None, problems: list[str]) -> str:
    shown = [r for r in rows if not r.complete]
    lines = []
    if shown:
        def count(r):
            if r.total is None:
                return ""
            return f"{r.done}/{r.total}" + (f" (left: {', '.join(r.left)})" if 1 <= len(r.left) <= 3 else "")
        wide, cwide = max(len(r.name) for r in shown), max(len("Exercises"), *(len(count(r)) for r in shown))
        lines.append(f"{'Family':<9}{'Notebook':<{wide + 2}}{'Exercises':<{cwide + 2}}Cards")
        for r in shown:
            lines.append(f"{r.family:<9}{r.name:<{wide + 2}}{count(r):<{cwide + 2}}{r.cards}".rstrip())
    else:
        lines.append("Nothing open: every notebook is finished and has what it owes.")
    if due is not None:
        lines.append("Cards due: " + " · ".join(f"{kind} {n}" for kind, n in due.items()))
    complete = Counter(r.family for r in rows if r.complete and r.total is not None)   # card-file rows aren't notebooks
    if complete:
        lines += ["", "Complete: " + ", ".join(f"{family} {n}" for family, n in complete.items()) + "."]
    if problems:
        lines += ["", *problems]
    return "\n".join(lines)


# --- Anki ---

def anki_tags(prefix: str, query: str) -> Counter | None:
    """Notes in Anki per tag starting with `prefix` (the prefix removed), or None when Anki isn't reachable."""
    import card_load
    try:
        ids = card_load.anki("findNotes", query=query)
        notes = card_load.anki("notesInfo", notes=ids) if ids else []
    except (OSError, RuntimeError):
        return None
    return Counter(t[len(prefix):] for n in notes for t in n["tags"] if t.startswith(prefix))


def cards_due() -> dict[str, int] | None:
    import card_load
    try:
        return {label: card_load.fetch_counts(note_type, card_load.KIND_DECK.get(label, card_load.DECK)).due
                for label, note_type, _ in card_load.KINDS}
    except (OSError, RuntimeError):
        return None


def main() -> int:
    import dsa_coverage
    dsa_anki = anki_tags(dsa_coverage.PREFIX, f"note:exec-cell-v1 tag:{dsa_coverage.PREFIX}*")
    nb_anki = anki_tags("", f"tag:{NB_PREFIX}* OR " + " OR ".join(f"tag:{tag}" for _, tag in elsewhere(ROOT).values()))
    lean_anki = anki_tags(LEAN_PREFIX, f"note:exec-lean-v1 tag:{LEAN_PREFIX}*")
    rows, problems = collect(ROOT, dsa_anki, nb_anki, lean_anki)
    try:   # which notebooks their series hasn't unlocked (tools/schedule.py)
        import card_load
        import schedule
        from datetime import date
        found = schedule.plan(ROOT, date.today(), schedule.read_counts(card_load.anki))
        mark_locked(rows, {nb.name for nbs in found.values() for nb in nbs if nb.status == schedule.LOCKED})
    except (OSError, RuntimeError):
        pass
    if None in (dsa_anki, nb_anki, lean_anki):
        problems.append("Anki isn't reachable: card columns show draft files only.")
    print(render(rows, cards_due(), problems))
    return 0


if __name__ == "__main__":
    sys.exit(main())
