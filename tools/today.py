"""One place to work: write today.ipynb and open it in one JupyterLab.

    uv run tools/today.py              # from the root of this repository
    uv run tools/today.py --no-launch  # only rewrite the page (standup does this)
    uv run tools/today.py --tab        # open in an ordinary browser tab instead

On a Mac with Chrome, JupyterLab opens in one bare Chrome window (no tabs, no address bar;
⌃⌘F for full screen), so nothing else is in reach while working through the page.

The page is a list of links, in the order to take them: the drill, MathAcademy, then the notebooks today's
day file names (the DSA given, then Deep, Medium and Light), then every notebook that is
started and not finished, so nothing drops out of sight. A link opens in the same JupyterLab.
Locked notebooks (tools/schedule.py) are never offered as next: a day item naming one says it is
locked, the not-started list leaves them out, and while the shared limit holds (rule 6, his call,
Dec 21, 2026) its line says what to do instead: card catch-up and the redo-first notebooks.
Then the cards by notebook (tools/notebook_cards.py): each notebook's cards, not yet shown,
learning, settled and due, and which notebook's cards the drill brings in next. Below that comes
the progress section (tools/progress.py): charts of the cards, the
notebooks and MathAcademy. The lists stay on top so they can be read at a glance.

The day file is private (tools/paths.py) and so is the page: today.ipynb is git-ignored.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

import paths

PAGE = "today.ipynb"
DRILL = "tools/drill.ipynb"
MATHACADEMY = "https://mathacademy.com/learn"   # linked from the page, not the day file (his call, Dec 16)
NOTEBOOK = re.compile(r"(?:jupyter lab |`)([\w./-]+\.ipynb)")   # a command, or just the path in backticks
START = re.compile(r"`(start\([^`]*\))`")
ITEM = re.compile(r"^- \[( |x|X)\] (.*)$")
CARD = re.compile(r"^  - \[( |x|X)\] ((?:Tensors|Lean|DSA|ML|Shaders|Rust|Math):.*)$")
COMMAND = re.compile(r":?\s*`[^`]*jupyter lab[^`]*`|`[\w./-]+\.ipynb`")
SECTIONS = ("Givens", "Deep", "Medium", "Light")
ENTRY = re.compile(r"^  ([a-z0-9-]+):\s*$")
STATUS = re.compile(r"^    status:\s*([\w-]+)")
HOUSE_TITLE = re.compile(r"^\S.*? \d+: \S")   # "Series N: title"


def day_plan(text: str) -> dict:
    """What today's day file says to do in notebooks: the drill's call and card lines, and the
    notebook items in order as (path, what the item says, done)."""
    plan = {"start": "", "cards": [], "items": []}
    section = ""
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        if section not in SECTIONS:
            continue
        card = CARD.match(line)
        if card and section == "Givens":
            plan["cards"].append(("x" if card.group(1) != " " else " ", card.group(2)))
            continue
        item = ITEM.match(line)
        if not item:
            continue
        done, words = item.group(1) != " ", item.group(2)
        if section == "Givens" and words.startswith("Anki review"):   # bare since Dec 16; the numbers are on its card lines
            continue
        found = NOTEBOOK.search(words)
        if not found:
            continue
        if found.group(1) == DRILL:
            call = START.search(words)
            plan["start"] = call.group(1) if call else ""
            continue
        said = " ".join(COMMAND.sub("", words).split()).rstrip(":").strip()
        plan["items"].append((found.group(1), said, done))
    if not plan["start"]:
        import day_cards

        new = day_cards.numbers(text)
        plan["start"] = day_cards.as_call(new) if new else ""
    return plan


def statuses(root: Path) -> dict[str, str]:
    """`<subject>/<notebook>` -> its status in the subject's index.yaml, for every listed notebook."""
    out = {}
    for index in sorted(root.glob("*/index.yaml")):
        name = None
        for line in index.read_text().splitlines():
            entry, status = ENTRY.match(line), STATUS.match(line)
            if entry:
                name = entry.group(1)
            elif status and name:
                out[f"{index.parent.name}/{name}"] = status.group(1)
    return out


def title(path: Path) -> str:
    """A notebook's own first heading, or its file name."""
    try:
        for cell in json.loads(path.read_text())["cells"]:
            if cell["cell_type"] == "markdown":
                for line in "".join(cell["source"]).splitlines():
                    if line.startswith("# "):
                        return line[2:].strip()
    except (OSError, ValueError, KeyError):
        pass
    return path.stem


def series(root: Path, path: Path) -> str:
    """The title in the index.yaml of the subject a notebook sits in ("Arrays"), or ""."""
    try:
        subject = path.relative_to(root).parts[0]
        for line in (root / subject / "index.yaml").read_text().splitlines():
            if line.startswith("title:"):
                return line[len("title:"):].strip().strip('"\'')
    except (OSError, ValueError, IndexError):
        pass
    return ""


def label(root: Path, path: Path) -> str:
    """How the page names a notebook: its series, then its own heading (his request, Dec 13, 2026).
    A heading in the house style ("Arrays 8: running values", CLAUDE.md) already names its series
    and is left as it is; a third-party notebook's own title gets the series in front."""
    name, group = title(path), series(root, path)
    if not group or HOUSE_TITLE.match(name) or name.casefold().startswith(group.casefold()):
        return name
    return f"{group} · {name}"


def find(root: Path, key: str) -> Path | None:
    """The notebook a key names: <subject>/<name>.ipynb, or <subject>/<name>/<name>.ipynb."""
    subject, name = key.split("/", 1)
    for path in (root / subject / f"{name}.ipynb", root / subject / name / f"{name}.ipynb"):
        if path.exists():
            return path
    return None


def unfinished(root: Path, rows=None) -> tuple[list, list]:
    """(started, not started): every notebook that isn't finished, as (path, title, how far).

    A notebook with checked exercises is measured by them. One without is started when its
    index.yaml says in-progress, and finished when it says complete."""
    if rows is None:
        import tracker

        rows, _ = tracker.collect(root, None, None, None)
    counted = {r.name: r for r in rows if r.total}
    started, waiting = [], []
    for key in sorted(set(counted) | set(statuses(root))):
        path = find(root, key)
        if path is None:
            continue
        rel, row, status = path.relative_to(root).as_posix(), counted.get(key), statuses(root).get(key, "")
        if row is not None:
            if row.done >= row.total:
                continue
            entry = (rel, label(root, path), f"{row.done} of {row.total} exercises")
            (started if row.done else waiting).append(entry)
        elif status == "in-progress":
            started.append((rel, label(root, path), "in progress"))
        elif status != "complete":
            waiting.append((rel, label(root, path), "not started"))
    return started, waiting


def page(day: date, plan: dict, started: list, waiting: list, root: Path, sched=None) -> str:
    """The page, as Markdown. `sched` is schedule.plan's result, or None when the card counts couldn't be read."""
    import schedule

    locked = set(schedule.locked(sched)) if sched else set()
    shared = schedule.shared_line(sched) if sched else ""
    out = [f"# {day:%A}, {day:%B} {day.day}", "", "Take these in order. Each link opens here, in this JupyterLab.", ""]
    out += ["## 1. The drill", "", f"[Every card that is due, mixed]({DRILL})", ""]
    # The drill reads today's numbers itself (start_today(), Dec 16), so the call isn't shown to copy.
    out += [f"- [{box}] {words}" for box, words in plan["cards"]] + ([""] if plan["cards"] else [])
    out += ["## 2. MathAcademy", "", f"[MathAcademy]({MATHACADEMY})", ""]
    out += ["## 3. Today's notebooks", ""]
    for path, said, done in plan["items"]:
        name = label(root, root / path) if (root / path).exists() else path
        out.append(f"- [{'x' if done else ' '}] [{name}]({path})" + (f": {said}" if said else "")
                   + (" (locked)" if path in locked and not done else ""))
    if not plan["items"]:
        out.append("None named in today's day file.")
    if shared:
        out += ["", f"**{shared}**"]
    today = {path for path, _, _ in plan["items"]}
    rest = [e for e in started if e[0] not in today]
    out += ["", "## Started, not finished", ""]
    out += [f"- [{name}]({path}): {far}" for path, name, far in rest] or ["Nothing: everything started is finished or on today's list."]
    open_ = [e for e in waiting if e[0] not in locked]
    if open_:
        out += ["", f"<details><summary>Not started yet ({len(open_)})</summary>", ""]
        out += [f"- [{name}]({path})" for path, name, _ in open_] + ["", "</details>"]
    if len(open_) < len(waiting):
        out += ["", f"Not started and locked: {len(waiting) - len(open_)} (what unlocks them is below)."]
    return "\n".join(out) + "\n"


def _counts() -> dict:
    """The notebooks' card counts from Anki (schedule.read_counts); raises OSError or RuntimeError when closed."""
    import card_load
    import schedule
    return schedule.read_counts(card_load.anki)


def schedule_plan(root: Path, day: date):
    """schedule.plan with Anki's card counts, or None when Anki can't be read."""
    import schedule
    if not schedule.subjects(root):
        return None
    try:
        return schedule.plan(root, day, _counts())
    except (OSError, RuntimeError):
        return None


def by_notebook(root: Path, day: date, start: str, rows, sched=None) -> str:
    """The cards-by-notebook table (tools/notebook_cards.py): which cards belong to which notebook."""
    import notebook_cards

    counted = {r.name: (r.done, r.total) for r in rows if r.total}
    keys = set(counted) | set(statuses(root))
    found, read_on = notebook_cards.read(day, keys)

    def name(key):
        path = find(root, key)
        return label(root, path) if path else key
    if not found:
        return ""
    import schedule

    plan = sched
    if plan is None:   # the schedule's own read of Anki failed (or was not asked for): read it here
        try:
            plan = schedule.plan(root, day, _counts())   # the rules, in one place
        except (OSError, RuntimeError):
            plan = None   # no status is made up from the kept Source counts
    if plan is None:
        return (notebook_cards.section(found, read_on, day, counted, notebook_cards.dsa_new_today(start), name)
                + "\nUnlock status needs Anki open.\n")
    nbs = [nb for series in plan.values() for nb in series]
    status = {nb.name: schedule.status_text(nb) for nb in nbs}
    shown = [nb.name for nb in nbs if nb.status in (schedule.NEXT, schedule.REDO, schedule.NO_CARDS)]
    rows = notebook_cards.with_schedule_rows(found, shown)
    unlock = "\n".join(f"- {line}" for line in schedule.view(plan))
    return (notebook_cards.section(rows, read_on, day, counted, notebook_cards.dsa_new_today(start), name, status)
            + "\n**What unlocks next, by series:**\n\n" + unlock + "\n")


def write(path: Path, markdown: str, images: dict[str, bytes] | None = None) -> None:
    import base64

    cell = {"cell_type": "markdown", "metadata": {}, "source": markdown.splitlines(keepends=True)}
    if images:
        cell["attachments"] = {name: {"image/png": base64.b64encode(png).decode()} for name, png in images.items()}
    nb = {"cells": [cell],
          "metadata": {"kernelspec": {"display_name": "Python 3 (ipykernel)", "language": "python", "name": "python3"}},
          "nbformat": 4, "nbformat_minor": 5}
    path.write_text(json.dumps(nb, indent=1) + "\n")


def build(day: date | None = None, root: Path | None = None) -> Path:
    day, root = day or date.today(), root or paths.REPO
    day_file = paths.day_file_root() / f"{day.year}" / f"{day.month:02d}" / f"{day.day:02d}.md"
    plan = day_plan(day_file.read_text() if day_file.exists() else "")
    import progress
    import tracker

    rows, _ = tracker.collect(root, None, None, None)
    started, waiting = unfinished(root, rows)
    sched = schedule_plan(root, day)
    charts, images = progress.section(root, day, plan["start"], rows)
    cards = by_notebook(root, day, plan["start"], rows, sched)
    body = page(day, plan, started, waiting, root, sched) + ("\n" + cards if cards else "")
    write(root / PAGE, body + ("\n" + charts + "\n" if charts else ""), images)
    return root / PAGE


CHROME = "/Applications/Google Chrome.app"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--no-launch", action="store_true", help="write the page and stop")
    p.add_argument("--tab", action="store_true", help="open in a browser tab, not a bare window")
    a = p.parse_args()
    out = build()
    print(f"Wrote {out.name}.")
    if a.no_launch:
        return 0
    os.chdir(paths.REPO)
    jupyter = Path(sys.executable).parent / "jupyter"
    args = [str(jupyter), "lab", PAGE]
    if not a.tab and Path(CHROME).exists():
        args.append(f"--ServerApp.browser=open -na '{Path(CHROME).stem}' --args --app=%s")
    os.execv(str(jupyter), args)


if __name__ == "__main__":
    sys.exit(main())
