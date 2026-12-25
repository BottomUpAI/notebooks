"""Helpers for DSA teaching notebooks: check a cell where you wrote it.

Each notebook has an exercise module beside it (e.g. arrays/ex01_traversal.py)
defining EXERCISES = {"id": Exercise(setup, tests, solution, notes)}.

In the notebook:
    %run ../tools/bootstrap.py            # loads this extension
    use("arrays.ex01_traversal")

    %%try by-value
    ...your code...                       # runs in the notebook, then the checks

The checks run the cell's code in a fresh namespace (the exercise's setup,
then the code of any exercises it requires, as you last passed them, then
this cell), exactly as validate() and cards do (tools/code_checks.py). The closed
Reference under each cell holds the reference; reveal("id") prints it.
Nathan writes every line of code in the cells.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass

import card_times
import lesson
import paths
import scale
from code_checks import check, mark


@dataclass
class Exercise:
    setup: str
    tests: str
    solution: str        # the loop form: the atom itself; only this exercise's own code
    notes: str = ""
    pythonic: str = ""   # a comprehension or library form, only where a clean one exists
    prompt: str = ""     # Markdown task text (dsa_sync puts it above the %%try cell)
    how: str = ""        # coaching: method, what to write first; its own **How:** cell above the %%try cell, never on a card
    section: str = ""    # heading of the atom section this exercise belongs to
    requires: tuple[str, ...] = ()  # earlier exercises whose code this one builds on
    contract: str = ""   # "`f(x)`: what it returns", restated in the prompt of any exercise that uses it
    timeout: float = 2.0
    rating: int | None = None   # difficulty, 0 up (tools/scale.py); None: not rated yet
    spec: dict | None = None    # the given block: sig, where, in_place (tools/dsa_spec.py)
    rung: str = ""       # a rung added after the notebook, toward the card it names (docs/predictions.md):
                         # left out of the notebook's finished test and its atom tags (tools/dsa_coverage.py)


@dataclass
class Sweep:
    """An unchecked play cell (system design notebooks): a prompt naming the one
    property to vary, then a Prediction cell, an empty code cell and a What
    happened cell, all Nathan's. No tests and no reference."""
    prompt: str
    section: str = ""


EXERCISES: dict[str, Exercise] = {}
PASSED: dict[str, str] = {}  # %%try source per exercise id, while its latest attempt passes

# Unseen whole problems: a module with LOG_ATTEMPTS = True has each exercise's first
# pass logged, privately, with the one word he gives for how it went.
HOW = ("alone", "hint", "reference")
MODULE = ""                   # the active module's name
LOG_ATTEMPTS = False          # whether the active module logs
TRIES: dict[str, int] = {}    # runs of each %%try cell in this kernel
LOGGED: set[str] = set()      # exercises whose pass has been logged in this kernel


def _attempts_log() -> Path:
    return paths.attempts_log()


def _log_attempt(ex_id: str, ex: Exercise, how: str) -> None:
    """Append the first pass of an unseen problem to the private log. A problem already
    there (an earlier kernel) is not logged again, a machine without the private folder
    logs nothing, and a log that can't be written never gets in the way of the check."""
    LOGGED.add(ex_id)
    log = _attempts_log()
    if not log.parent.parent.exists():       # not Nathan's machine: this is a public repository
        return
    line = {"at": datetime.now().isoformat(timespec="seconds"), "module": MODULE, "exercise": ex_id,
            "rating": ex.rating, "how": how, "tries": TRIES[ex_id]}
    try:
        if log.exists():
            for old in log.read_text().splitlines():
                try:
                    seen = json.loads(old)
                except ValueError:
                    continue
                if isinstance(seen, dict) and (seen.get("module"), seen.get("exercise")) == (MODULE, ex_id):
                    return
        log.parent.mkdir(exist_ok=True)
        with log.open("a") as f:
            f.write(json.dumps(line) + "\n")
    except OSError as e:
        print(f"(Couldn't note how that went: {e})")


_DSA_MODULE = re.compile(r"([a-z0-9][a-z0-9-]*)\.ex(\d{2})_\w+")


def _log_run(ex_id: str, fail: str) -> None:
    """The try, in the check-run log every lesson family shares (tools/lesson.py)."""
    m = _DSA_MODULE.fullmatch(MODULE)
    if m:
        lesson.log_run(f"{m.group(1)}/{m.group(2)}", ex_id, not fail, card_times.label(fail) if fail else None)


def _load(module: str):
    importlib.invalidate_caches()
    if module in sys.modules:
        # Drop the cached bytecode first: an edit of the same size within the same
        # second (say, reordering exercises) would otherwise reload the old version.
        src = getattr(sys.modules[module], "__file__", None)
        if src:
            Path(importlib.util.cache_from_source(src)).unlink(missing_ok=True)
        return importlib.reload(sys.modules[module])
    return importlib.import_module(module)


def use(module: str) -> None:
    """Make an exercise module's EXERCISES the active set (reloading it if edited)."""
    global EXERCISES, MODULE, LOG_ATTEMPTS
    m = _load(module)
    EXERCISES, MODULE, LOG_ATTEMPTS = m.EXERCISES, module, bool(getattr(m, "LOG_ATTEMPTS", False))
    PASSED.clear()
    TRIES.clear()
    LOGGED.clear()


def _chain(exercises: dict[str, Exercise], ex_id: str) -> list[str]:
    """The ids ex_id requires, transitively, in dependency order (not ex_id itself)."""
    out: list[str] = []

    def visit(i: str) -> None:
        for r in exercises[i].requires:
            if r not in out:
                visit(r)
                out.append(r)

    visit(ex_id)
    return out


def _get(ex_id: str) -> Exercise | None:
    ex = EXERCISES.get(ex_id)
    if ex is None:
        known = ", ".join(EXERCISES) or "none (run use(...) first)"
        print(f"No exercise {ex_id!r}. Known: {known}")
    return ex


def try_cell(ex_id: str, code: str, how: str = "") -> bool:
    """Check one answer. `how` is the word after the id in an unseen-problems notebook:
    alone, hint or reference."""
    ex = _get(ex_id)
    if ex is None:
        return False
    TRIES[ex_id] = TRIES.get(ex_id, 0) + 1
    PASSED.pop(ex_id, None)
    chain = _chain(EXERCISES, ex_id)
    missing = [r for r in chain if r not in PASSED]
    if missing:
        print(f"{mark(False, ex_id)}\nRun {missing[0]}'s cell until it passes first.")
        return False
    prior = "\n\n".join(PASSED[r] for r in chain)
    fail = check(ex.setup, f"{prior}\n\n{code}" if prior else code, ex.tests, ex.timeout)
    _log_run(ex_id, fail)
    if fail:
        print(f"{mark(False, ex_id)}\n{fail}")
        return False
    PASSED[ex_id] = code
    print(mark(True, ex_id))
    if how and how not in HOW:
        print(f"{how!r} isn't one of the words: %%try {ex_id} alone, hint or reference")
    elif LOG_ATTEMPTS and ex_id not in LOGGED:
        if how:
            _log_attempt(ex_id, ex, how)
        else:
            print(f"Say how it went: %%try {ex_id} alone, hint or reference")
    return True


def reveal(ex_id: str) -> None:
    ex = _get(ex_id)
    if ex is None:
        return
    if ex.pythonic:
        print(f"# Loop\n{ex.solution}\n\n# Pythonic\n{ex.pythonic}")
    else:
        print(ex.solution)
    if ex.notes:
        print(f"\n# {ex.notes}")


def reference_md(ex: Exercise, show_rating: bool = False) -> str:
    """The closed Reference disclosure that follows each %%try cell. `show_rating` puts the
    exercise's rating at its end, for a notebook that keeps ratings out of its prompts."""
    code = lambda src: f"```python\n{src}\n```\n"
    if ex.pythonic:
        body = f"**Loop**\n\n{code(ex.solution)}\n**Pythonic**\n\n{code(ex.pythonic)}"
    else:
        body = code(ex.solution)
    if ex.notes:
        body += f"\n{ex.notes}\n"
    if show_rating and ex.rating is not None:
        body += f"\n{scale.line(ex.rating)}\n"
    return f"<details><summary>Reference</summary>\n\n{body}\n</details>"


def validate(module: str) -> dict[str, str]:
    """Exercise ids whose reference fails its own tests, with the message."""
    exercises = _load(module).EXERCISES
    out = {}
    for ex_id, ex in exercises.items():
        prior = "\n\n".join(exercises[r].solution for r in _chain(exercises, ex_id))
        for label, form in ((ex_id, ex.solution), (f"{ex_id} (pythonic)", ex.pythonic)):
            if form and (fail := check(ex.setup, f"{prior}\n\n{form}" if prior else form, ex.tests, ex.timeout)):
                out[label] = fail
    return out


def load_ipython_extension(ip) -> None:
    def try_magic(line: str, cell: str) -> None:
        ex_id, _, how = line.strip().partition(" ")
        result = ip.run_cell(cell)
        if not result.success:
            return  # IPython has already shown the error
        code = ip.transform_cell(cell)  # %magics, ?, ! become plain Python
        if "get_ipython" in code:
            code = "from IPython import get_ipython\n" + code
        try_cell(ex_id, code, how.strip())

    ip.register_magic_function(try_magic, magic_kind="cell", magic_name="try")
    ip.push({"use": use, "reveal": reveal})
