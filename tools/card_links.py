"""Where a card came from: a link under its question that opens its notebook at its exercise.

His ask (Dec 17, 2026): some cards, the ML ones above all, came up with too little context to
place them, so each card carries a link to its notebook, and to the exercise where the card
names one.

The notebook comes from the note's `nb::<subject>/<NN>` tag, else from its Source field
(`dsa/arrays/09-prefix-suffix`, `cnns/01-modules-to-mlp, ...`; see tools/notebook_cards.py).
The exercise comes from an `ex::<name>` tag, the exercise's stable name: a card file's `ex`
field, which `tools/dsa_spec.py push` copies onto the note. The link lands on a cell by its id
(JupyterLab's `#cell-id=` fragment): the exercise's prompt cell in a DSA notebook, the heading
of its section in a lesson notebook, so the teaching above the exercise is in view. A card that
names no exercise links to the notebook's top; one whose notebook can't be found shows nothing.

Everything is resolved when the card is shown, from the notebook as it is now, so a renumbered
section or a resynced notebook never leaves a stale link. Any failure means no link, never no
card.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

import paths

NB_TAG = "nb::"
EX_TAG = "ex::"
_KEY = re.compile(r"^([a-z0-9-]+)/(\d\d)")


@dataclass
class Where:
    path: Path          # the notebook
    cell: str = ""      # the id of the cell to land on; "" for the top
    label: str = ""     # what the link says after the notebook's name


def notebook(key: str, root: Path | None = None) -> Path | None:
    """`cnns/01` or `arrays/09-prefix-suffix` -> the notebook file, if there is exactly one."""
    m = _KEY.match(key.removeprefix("dsa/"))
    if not m:
        return None
    found = sorted((root or paths.REPO).glob(f"{m.group(1)}/{m.group(2)}-*.ipynb"))
    return found[0] if len(found) == 1 else None


def _heading(cell: dict) -> str:
    src = "".join(cell.get("source", ""))
    return src.splitlines()[0].lstrip("#").strip() if cell.get("cell_type") == "markdown" and src.startswith("#") else ""


def _number(path: Path, name: str) -> int | None:
    """The exercise number a lesson notebook's checks file gives this name."""
    import lesson
    try:
        checks = lesson.checks_file(path)
        return next((n for n, nm in lesson.exercises(checks) if nm == name), None) if checks.exists() else None
    except Exception:
        return None


def locate(path: Path, ex: str) -> Where:
    """The cell for exercise `ex` in this notebook, or the notebook's top when it can't be found."""
    try:
        cells = json.loads(path.read_text())["cells"]
    except (OSError, ValueError, KeyError):
        return Where(path)
    if not ex:
        return Where(path)
    # A DSA notebook marks each exercise's cells with its name (tools/dsa_sync.py).
    for i, c in enumerate(cells):
        meta = c.get("metadata", {}).get("dsa", {})
        if meta.get("id") == ex and meta.get("role") == "prompt":
            section = next((_heading(p) for p in reversed(cells[:i]) if _heading(p)), "")
            return Where(path, c.get("id", ""), f"{section} · {ex}" if section else ex)
    # A lesson notebook: the `# Exercise N` cell, and the heading of the section it sits in.
    n = _number(path, ex)
    if n is None:
        return Where(path)
    mark = re.compile(rf"#\s*Exercise {n}\b")
    for i, c in enumerate(cells):
        if c.get("cell_type") == "code" and mark.match("".join(c.get("source", "")).lstrip()):
            for p in reversed(cells[:i]):
                if _heading(p):
                    return Where(path, p.get("id", ""), f"{_heading(p)} · exercise {n}")
            return Where(path, c.get("id", ""), f"exercise {n}")
    return Where(path)


def where(tags: list[str], source: str, root: Path | None = None) -> Where | None:
    """Where a note with these tags and this Source field came from, or None."""
    import notebook_cards
    key = next((t[len(NB_TAG):] for t in sorted(tags) if t.startswith(NB_TAG)), "")
    if not key:
        key = notebook_cards.notebook_of(source, set())
        if key == notebook_cards.OTHER:
            return None
    path = notebook(key, root)
    if path is None:
        return None
    ex = next((t[len(EX_TAG):] for t in sorted(tags) if t.startswith(EX_TAG)), "")
    return locate(path, ex)


def for_card(card_id: int) -> Where | None:
    """Where an Anki card came from; None when Anki or the notebook can't say."""
    import exec_cards
    try:
        info = exec_cards.anki("cardsInfo", cards=[card_id])[0]
        note = exec_cards.anki("notesInfo", notes=[info["note"]])[0]
        source = re.sub(r"<[^>]+>", "", info.get("fields", {}).get("Source", {}).get("value", ""))
        return where(note.get("tags", []), source)
    except Exception:
        return None


def href(w: Where, base: Path | None = None) -> str:
    """The link, relative to the running notebook's folder (the kernel's working directory)."""
    rel = os.path.relpath(w.path, base or Path.cwd())
    return rel + (f"#cell-id={w.cell}" if w.cell else "")


def markdown(w: Where, base: Path | None = None) -> str:
    name = w.path.relative_to(paths.REPO).with_suffix("").as_posix() if w.path.is_relative_to(paths.REPO) else w.path.stem
    text = f"{name}, {w.label}" if w.label else name
    return f"*From [{text}]({href(w, base)})*"


def plain(w: Where) -> str:
    name = w.path.relative_to(paths.REPO).as_posix() if w.path.is_relative_to(paths.REPO) else str(w.path)
    return f"From {name}" + (f" ({w.label})" if w.label else "")


def show(card_id: int) -> None:
    """Print or render the card's link under its question; nothing when there's none."""
    w = for_card(card_id)
    if w is None:
        return
    import exec_cards
    if exec_cards.in_jupyter():
        from IPython.display import Markdown, display
        display(Markdown(markdown(w)))
    else:
        print(plain(w))
