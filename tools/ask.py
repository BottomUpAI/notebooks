"""ask(): a question from inside a lesson notebook, answered by Claude knowing where he is.

    %run ../tools/bootstrap.py        # DSA notebooks start with this; it loads ask
    ask()                             # type the question at the prompt that opens
    ask("why does hi start at len(xs) - 1 here?")

or, so the question needs no quoting:

    %%ask
    why does `hi` start at len(xs) - 1 and not len(xs)?

A lesson notebook is published as saved, so the question and the answer are kept out of
the saved file: the answer is shown in a widget (the saved output is only the widget's id),
the ask(...) call is taken out of the cell when the run ends, and ask() with no argument
takes the question at a prompt, so it is never in a cell at all. docs/ask.md has the limits.

In a notebook that doesn't run bootstrap, `%load_ext ask` does the same once tools/ is on
the path (the checks modules of the ML notebooks put it there), and so does
`%run ../tools/bootstrap.py`.

Where he is comes from three places (docs/ask.md says what was verified):

    the notebook   the path the front end gives the kernel: JupyterLab's JPY_SESSION_NAME, or
                   VS Code's __vsc_ipynb_file__. Without one, the notebook in the working
                   directory that holds the cells this kernel has run.
    the cell       the id JupyterLab sends with each run, looked up in the saved .ipynb. A cell
                   not saved yet is placed just below the latest cell he ran that is saved.
    the section    from that cell back to the nearest heading, and on to the next one.

What is sent: the notebook's title and outline, that section's prose and cells (saved text
outputs included), the nearest exercise cell as he last ran it, and the question. Reference
solutions (`<details>` blocks) are cut out before anything is sent. One Claude call per
question, through tools/explainer.py; the key comes from tools/claude_client.py.

It refuses, without a call, anywhere under arena/ (those notebooks have no AI inside them)
and in the drill (eli5() is the drill's explainer and it settles the grade).

Each question is noted in the private folder (tools/paths.py: questions_log), never here:
the questions that repeat show where a notebook's text is thin.
"""

from __future__ import annotations

import ast
import json
import os
import re
import textwrap
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import paths

SECTION_LIMIT = 12_000   # characters of the section sent; the cells nearest to him are kept
OUTPUT_LIMIT = 800       # characters of one cell's saved output
REMEMBERED = 3           # earlier exchanges in this notebook sent along, so a follow-up makes sense

ARENA_LINE = "ask() doesn't answer under arena/: those notebooks have no AI inside them. Ask Claude in conversation instead."
DRILL_LINE = "ask() is for lesson notebooks. In the drill, eli5() explains the card."
EMPTY_LINE = 'Nothing asked. Run ask() and type the question at the prompt.'
PROMPT = "Your question: "
WITHHELD = "[A reference solution sits here in the notebook. It is withheld from you.]"
SAVED_LINE = "(No ipywidgets in this kernel, so this answer is saved with the notebook, and the notebook is published as saved. Delete the cell.)"
WIDGET = "application/vnd.jupyter.widget-view+json"

HEADING = re.compile(r"^(#{1,6})\s+(.*\S)")
TRY = re.compile(r"^%%try\s+(\S+)")
EXERCISE = re.compile(r"^\s*# Exercise (\d+)\b", re.M)
DETAILS = re.compile(r"<details\b.*?(</details>|\Z)", re.S | re.I)
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
ASKING = re.compile(r"^\s*(%%ask\b|ask\()")

_EARLIER: dict[str, list[tuple[str, str]]] = {}   # notebook -> (question, answer), oldest first; this kernel only


# ---------- Where it refuses ----------

def _under_arena(path: Path) -> bool:
    """Whether any folder on the way to `path` is named arena, as written or with links followed."""
    parts = set(path.parts)
    try:
        parts |= set(path.resolve().parts)
    except OSError:
        pass
    return any(part.lower() == "arena" for part in parts)


def refusal(notebook: Path | None, cwd: Path) -> str | None:
    """The line to print in place of an answer, or None where ask() may answer.

    Both the notebook's path and the working directory are checked, so a kernel that
    doesn't know its notebook, or knows a stale path, still refuses under arena/.
    """
    if _under_arena(cwd) or (notebook is not None and _under_arena(notebook)):
        return ARENA_LINE
    if notebook is not None and notebook.name == "drill.ipynb" and notebook.parent.name == "tools":
        return DRILL_LINE
    return None


# ---------- Which notebook, which cell ----------

def _ip():
    try:
        from IPython import get_ipython
    except ImportError:
        return None
    return get_ipython()


def notebook_path(ip) -> Path | None:
    """The notebook as the front end named it to the kernel; None when it didn't."""
    named = ip.user_ns.get("__vsc_ipynb_file__") if ip is not None else None
    named = named or os.environ.get("JPY_SESSION_NAME")
    if not named or not str(named).endswith(".ipynb"):
        return None
    path = Path(str(named))
    return path if path.is_absolute() else Path.cwd() / path.name


def _cell_id(ip) -> str | None:
    """The id of the cell being run: JupyterLab sends it with every run."""
    try:
        return ip.kernel.get_parent().get("metadata", {}).get("cellId") or None
    except Exception:   # no kernel (a terminal), or an older one
        return None


def _inputs(ip) -> list[str]:
    """Everything this kernel has run, oldest first; the last is the cell that is running."""
    if ip is None:
        return []
    return [s for s in ip.history_manager.input_hist_raw if s.strip()]


def _source(cell: dict) -> str:
    src = cell.get("source", "")
    return src if isinstance(src, str) else "".join(src)


def _cells(notebook: Path) -> list[dict] | None:
    try:
        cells = json.loads(notebook.read_text()).get("cells")
    except (OSError, ValueError, AttributeError):
        return None
    return cells if isinstance(cells, list) else None


def _guess(cwd: Path, inputs: list[str]) -> Path | None:
    """With no path from the front end: the one notebook in the working directory that holds
    the most of what this kernel has run. None when no notebook stands out."""
    ran = {s.strip() for s in inputs}
    scores = {}
    for nb in sorted(cwd.glob("*.ipynb")):
        cells = _cells(nb) or []
        scores[nb] = len({_source(c).strip() for c in cells if c.get("cell_type") == "code"} & ran)
    best = max(scores.values(), default=0)
    winners = [nb for nb, n in scores.items() if n == best]
    return winners[0] if best and len(winners) == 1 else None


def locate(cells: list[dict], cell_id: str | None, inputs: list[str]) -> tuple[int | None, bool]:
    """(index of the cell he asked from, True), when that cell is in the saved notebook;
    (index of the latest cell he ran that is saved, False) when it is a new cell, which puts
    him just below that one; (None, False) when nothing he ran is in the saved notebook.
    An exercise cell counts as saved even if he has edited it since: it is known by its name."""
    if cell_id:
        for i, c in enumerate(cells):
            if c.get("id") == cell_id:
                return i, True
    saved, exercises = {}, {}
    for i, c in enumerate(cells):
        if c.get("cell_type") == "code" and _source(c).strip():
            saved.setdefault(_source(c).strip(), i)
            if key := exercise_key(_source(c)):
                exercises.setdefault(key, i)
    if inputs and inputs[-1].strip() in saved:
        return saved[inputs[-1].strip()], True
    for ran in reversed(inputs[:-1]):
        if ran.strip() in saved:
            return saved[ran.strip()], False
        if exercise_key(ran) in exercises:     # an exercise cell he has edited since the save
            return exercises[exercise_key(ran)], False
    return None, False


# ---------- The section and the exercise ----------

def headings(cells: list[dict]) -> list[tuple[int, int, str]]:
    """(cell index, level, text) for every Markdown heading, in order; code fences are skipped."""
    out = []
    for i, c in enumerate(cells):
        if c.get("cell_type") != "markdown":
            continue
        fenced = False
        for line in _source(c).splitlines():
            if line.lstrip().startswith("```"):
                fenced = not fenced
            elif not fenced and (m := HEADING.match(line)):
                out.append((i, len(m.group(1)), m.group(2)))
    return out


def section(cells: list[dict], at: int) -> tuple[int, int, str]:
    """(first cell, one past the last cell, heading) of the section that holds cell `at`."""
    heads = headings(cells)
    before = [h for h in heads if h[0] <= at]
    if not before:
        return 0, next((i for i, _, _ in heads), len(cells)), ""
    start, level, title = before[-1]
    end = next((i for i, lvl, _ in heads if i > start and lvl <= max(level, 2)), len(cells))
    return start, end, title


def exercise_key(source: str) -> str | None:
    """What marks a cell as an exercise: `%%try name` (DSA) or a `# Exercise N` line."""
    if m := TRY.match(source):
        return m.group(1)
    if m := EXERCISE.search(source):
        return f"Exercise {m.group(1)}"
    return None


def _exercise_name(notebook: Path, key: str) -> str:
    """The stable name: DSA's is the key itself; a numbered one is looked up in the checks file."""
    if not key.startswith("Exercise "):
        return key
    number = re.match(r"\d+", notebook.stem)
    if number:
        try:
            import lesson
            names = dict(lesson.exercises(lesson.checks_file(notebook)))
            if int(key.split()[1]) in names:
                return names[int(key.split()[1])]
        except (OSError, ValueError):
            pass
    return key.lower().replace(" ", "-")


def _dsa_check(name: str, source: str, ip) -> str:
    """What the exercise's own checks say about his latest code, run afresh as %%try runs them.
    Empty when that can't be told (another family, no kernel, an earlier exercise not passed)."""
    try:
        import teach
        from code_checks import check
        ex = teach.EXERCISES.get(name)
        if ex is None or ip is None:
            return ""
        body = source.partition("\n")[2]
        if not body.strip():
            return "He hasn't written anything in it yet."
        chain = teach._chain(teach.EXERCISES, name)
        if any(r not in teach.PASSED for r in chain):
            return ""
        prior = "\n\n".join(teach.PASSED[r] for r in chain)
        code = ip.transform_cell(body)
        fail = check(ex.setup, f"{prior}\n\n{code}" if prior else code, ex.tests, ex.timeout)
    except Exception:   # a question must never fail because the recheck did
        return ""
    return f"It fails its checks:\n{fail}" if fail else "It passes its checks."


# ---------- What is sent ----------

def _outputs(cell: dict) -> str:
    """A code cell's saved outputs as text: printed lines, plain-text values, the name of an error."""
    out = []
    for o in cell.get("outputs", []):
        kind = o.get("output_type")
        if kind == "stream":
            text = o.get("text", "")
            out.append(text if isinstance(text, str) else "".join(text))
        elif kind == "error":
            out.append(f"{o.get('ename')}: {o.get('evalue')}\n")
        elif kind in ("execute_result", "display_data"):
            data = o.get("data", {})
            if any(k.startswith("image/") for k in data):
                out.append("[a picture]\n")
            elif "text/plain" in data:
                text = data["text/plain"]
                out.append((text if isinstance(text, str) else "".join(text)) + "\n")
    text = ANSI.sub("", "".join(out)).strip()
    return text if len(text) <= OUTPUT_LIMIT else text[:OUTPUT_LIMIT] + " [...]"


def _prose(cell: dict) -> str:
    """A Markdown cell without its reference solution."""
    if cell.get("metadata", {}).get("dsa", {}).get("role") == "ref":
        return WITHHELD
    return DETAILS.sub(WITHHELD, _source(cell)).strip()


def _render(cell: dict, source: str | None = None, label: str = "") -> str:
    if cell.get("cell_type") == "markdown":
        return _prose(cell)
    if cell.get("cell_type") != "code":
        return ""
    edited = source is not None and source.strip() != _source(cell).strip()
    text = f"[{label or 'code'}]\n{(source if source is not None else _source(cell)).rstrip()}"
    shown = "" if edited else _outputs(cell)    # the saved output is of older code
    if shown:
        text += f"\n[its output when the notebook was last saved]\n{shown}"
    return text


def _fit(pieces: dict[int, str], keep: int, near: int) -> str:
    """The section's cells in order, within SECTION_LIMIT: its heading cell and the cells
    nearest to him are kept, and each run of cells left out is marked."""
    order = sorted(pieces, key=lambda i: (i != keep, abs(i - near), i))
    chosen, used = set(), 0
    for i in order:
        if used + len(pieces[i]) > SECTION_LIMIT and chosen:
            continue
        chosen.add(i)
        used += len(pieces[i])
    out, gap = [], 0
    for i in sorted(pieces):
        if i in chosen:
            if gap:
                out.append(f"[{gap} cell{'s' if gap > 1 else ''} left out here]")
            out.append(pieces[i])
            gap = 0
        else:
            gap += 1
    if gap:
        out.append(f"[{gap} cell{'s' if gap > 1 else ''} left out here]")
    return "\n\n".join(p for p in out if p)


def _label(notebook: Path) -> str:
    """arrays/05-two-pointers: the notebook as the tracker and the cards name it."""
    for root in paths.notebook_roots():
        try:
            return notebook.resolve().relative_to(root.resolve()).with_suffix("").as_posix()
        except (ValueError, OSError):
            continue
    return f"{notebook.parent.name}/{notebook.stem}"


def family(label: str, cells: list[dict]) -> str:
    """Which of explainer.FAMILY_RULES applies: any notebook with %%try cells is DSA; the rest
    go by their subject folder, as the tracker groups them."""
    if any(c.get("cell_type") == "code" and TRY.match(_source(c)) for c in cells):
        return "dsa"
    subject = label.split("/")[0]
    try:
        from tracker import SUBJECTS
    except Exception:
        SUBJECTS = {}
    names = {"DSA": "dsa", "ML": "ml", "Shaders": "shader", "NES": "nes", "Lean": "lean", "Rust": "rust", "Math": "math"}
    for name, folders in SUBJECTS.items():
        if subject in folders:
            return names.get(name, "")
    return "ml" if subject == "arena-preparation" else ""


@dataclass
class Where:
    notebook: str = ""     # arrays/05-two-pointers
    family: str = ""
    section: str = ""      # the heading he is under
    exercise: str = ""     # the stable name of the nearest exercise at or above him
    text: str = "Where he is in the notebook could not be worked out, so nothing of it is shown here."

    @property
    def line(self) -> str:
        """One line he reads above the answer, so a wrong guess about where he is shows."""
        if not self.notebook:
            return "(Couldn't tell which notebook this is, so the answer doesn't know where you are.)"
        if not self.section:
            return f"({self.notebook}: couldn't find where you are in the saved notebook. Save it and ask again.)"
        return "(" + " · ".join(p for p in (self.notebook, self.section, self.exercise) if p) + ")"


def where(notebook: Path, cell_id: str | None, inputs: list[str], ip=None) -> Where:
    """Read the saved notebook and work out what to send about where he is."""
    cells = _cells(notebook)
    if cells is None:
        return Where()
    label = _label(notebook)
    w = Where(notebook=label, family=family(label, cells))
    heads = headings(cells)
    title = next((t for _, lvl, t in heads if lvl == 1), "")
    parts = [f'Notebook: {label}' + (f' ("{title}")' if title else "")]
    at, exact = locate(cells, cell_id, inputs)
    if at is None:
        outline = "\n".join(f"{'  ' * (lvl - 1)}{t}" for _, lvl, t in heads if lvl <= 2)
        w.text = "\n\n".join(parts + [f"Outline:\n{outline}", "Which cell he asked from could not be found in the saved notebook."])
        return w
    start, end, w.section = section(cells, at)
    outline = "\n".join(f"{'  ' * (lvl - 1)}{t}" + ("   <- he is here" if i == start else "")
                        for i, lvl, t in heads if lvl <= 2)
    parts.append(f"Outline:\n{outline}")

    # What he typed around the question, when the cell he asked from holds more than the question.
    asked = inputs[-1] if inputs else ""
    around = "" if asked.lstrip().startswith("%%ask") else "\n".join(l for l in asked.splitlines() if not ASKING.match(l)).strip()

    # The nearest exercise at or above him in the section, and his latest run of it.
    on, latest = None, ""
    for i in range(at, start - 1, -1):
        key = exercise_key(_source(cells[i])) if cells[i].get("cell_type") == "code" else None
        if key:
            on = i
            latest = around if i == at and exact and around else next(
                (s for s in reversed(inputs[:-1]) if exercise_key(s) == key), _source(cells[i]))
            w.exercise = _exercise_name(notebook, key)
            break

    pieces = {}
    for i in range(start, end):
        here = i == at and exact
        if i == on:
            piece = _render(cells[i], latest, f"exercise cell `{w.exercise}`, as he last ran it")
        elif here:
            piece = f"[code]\n{around}" if around else ""
        else:
            piece = _render(cells[i])
        if here:
            piece = (piece + "\n\n" if piece else "") + "[He asked from this cell.]"
        elif i == at:
            piece += "\n\n[He asked from a new cell just below this one.]"
        pieces[i] = piece
    parts.append(f"The section he is in:\n\n{_fit(pieces, start, at)}")
    if on is not None:
        found = _dsa_check(w.exercise, latest, ip) if w.family == "dsa" else ""
        parts.append(f"The exercise he is on: `{w.exercise}`." + (f" {found}" if found else ""))
    w.text = "\n\n".join(parts)
    return w


# ---------- The private note ----------

def _log() -> Path:
    return paths.questions_log()


def _note(w: Where, question: str, answered: bool) -> None:
    """Append the question and where he was to the private log. A machine without the private
    folder notes nothing, and a log that can't be written never gets in the way of the answer."""
    log = _log()
    if not log.parent.parent.exists():       # not Nathan's machine: this is a public repository
        return
    line = {"at": datetime.now().isoformat(timespec="seconds"), "notebook": w.notebook, "section": w.section,
            "exercise": w.exercise, "question": question, "answered": answered}
    try:
        log.parent.mkdir(exist_ok=True)
        with log.open("a") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    except OSError:
        pass


# ---------- Keeping the question and the answer out of the saved notebook ----------

def without_question(source: str) -> str:
    """A cell's source with its ask(...) calls (or the whole of a %%ask cell) taken out."""
    if source.lstrip().startswith("%%ask"):
        return ""
    lines = source.splitlines()
    try:
        calls = [n for n in ast.parse(source).body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                 and isinstance(n.value.func, ast.Name) and n.value.func.id == "ask"]
        drop = {i for n in calls for i in range(n.lineno - 1, n.end_lineno)}
    except SyntaxError:      # a cell with magics in it: go by lines
        drop = {i for i, l in enumerate(lines) if ASKING.match(l)}
    return "\n".join(l for i, l in enumerate(lines) if i not in drop).strip("\n")


def _scrub(ip) -> None:
    """Take the question out of the cell it was typed in. The kernel can't edit a cell, but it
    can ask the front end to replace the running cell's text when the run ends (JupyterLab does)."""
    try:
        source = ip.history_manager.input_hist_raw[-1]
        cleaned = without_question(source)
        if cleaned != source:
            ip.set_next_input(cleaned, replace=True)
    except Exception:    # no kernel, or a front end without this; the tests' sweep is the net
        pass


def _widget(ip):
    """An ipywidgets Output, already displayed in the running cell; None outside a kernel or
    where ipywidgets is missing. The cell's saved output is then a pointer to the widget (its
    id), and what the widget shows lives in the kernel and the open page, not in the .ipynb."""
    if ip is None or not hasattr(ip, "kernel"):
        return None
    try:
        import ipywidgets
        from IPython.display import display
        out = ipywidgets.Output()
        # Our own bundle, so the saved fallback text is empty rather than the widget's repr.
        display({WIDGET: {"version_major": 2, "version_minor": 0, "model_id": out.model_id}, "text/plain": ""}, raw=True)
        return out
    except Exception:
        return None


class Panel:
    """Where the question and the answer are shown: the widget when there is one, print otherwise."""

    def __init__(self, ip):
        self.widget, self.printed = _widget(ip), ""
        self.saved = self.widget is None and ip is not None and hasattr(ip, "kernel")   # printed into a notebook

    def show(self, text: str) -> None:
        """Show `text` in place of what was shown (each call's text starts with the last one's)."""
        if self.widget is not None:
            self.widget.outputs = ({"output_type": "stream", "name": "stdout", "text": text + "\n"},)
            return
        print(text[len(self.printed):].lstrip("\n") if text.startswith(self.printed) else text, flush=True)
        self.printed = text

    def close(self) -> None:
        if self.saved:
            print(SAVED_LINE)


def _prompt(ip) -> str:
    """Ask for the question at a prompt, so it is never typed into a cell, then wipe the
    prompt's echo from the cell's output. Empty where there is no one to type."""
    try:
        typed = input(PROMPT)
    except Exception:     # nbconvert and other runs with no stdin
        return ""
    if ip is not None and hasattr(ip, "kernel"):
        from IPython.display import clear_output
        clear_output()
    return typed.strip()


# ---------- ask ----------

def ask(question: str = "") -> None:
    """Show a short answer to `question`, for the section of the notebook he is in.
    With no question, it asks for one at a prompt: that way the question is never in a cell."""
    ip = _ip()
    if ip is not None:
        _scrub(ip)
    notebook, cwd = notebook_path(ip), Path.cwd()
    no = refusal(notebook, cwd)
    if no:
        print(no)
        return
    question = str(question).strip() or _prompt(ip)
    if not question:
        print(EMPTY_LINE)
        return
    inputs = _inputs(ip)
    if notebook is None or not notebook.is_file():
        notebook = _guess(cwd, inputs)
    w = where(notebook, _cell_id(ip), inputs, ip) if notebook is not None else Where()
    panel = Panel(ip)
    shown = f"{question}\n{w.line}"
    panel.show(shown)

    import explainer
    from claude_client import GraderError
    earlier = _EARLIER.setdefault(w.notebook, [])
    try:
        text = explainer.answer(w.family, w.text, question, tuple(earlier))
    except GraderError as e:
        panel.show(f"{shown}\n\nCouldn't answer ({e}).")
        panel.close()
        _note(w, question, False)
        return
    paras = [textwrap.fill(" ".join(para.split()), width=88) for para in text.split("\n\n")]
    panel.show(shown + "\n\n" + "\n\n".join(paras))
    panel.close()
    earlier.append((question, text))
    del earlier[:-REMEMBERED]
    _note(w, question, True)


def load_ipython_extension(ip) -> None:
    def ask_magic(line: str, cell: str = "") -> None:
        ask(f"{line}\n{cell or ''}")

    ip.register_magic_function(ask_magic, magic_kind="cell", magic_name="ask")
    ip.push({"ask": ask})


if _ip() is not None:      # imported in a notebook (`from ask import ask`, plain Python a test can run too): load %%ask as well
    load_ipython_extension(_ip())
