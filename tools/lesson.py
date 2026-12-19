"""The lesson contract: every checked exercise has a stable name, declared beside its check.

A lesson notebook NN-name.ipynb has one module beside it that declares its exercises
(checksNN.py; for DSA, exNN_name.py with its EXERCISES of named entries). A name is
lowercase words joined by hyphens, unique within the notebook, and never changes once
chosen. The notebook goes on calling a check by number; the name is what the tracker,
cards and notes use: `cnns/01#relu`.

A checks file declares its exercises in one of two ways:

    from lesson import exercise

    @exercise(3, "relu")
    def ex3(relu=...):
        '''relu(x): negatives become zero.'''
        return None if right else "A hint."      # a hint, or None when the answer is right

or, where the checks print their own lines (the shader and NES notebooks), a plain table:

    EXERCISES = {1: "teal", 2: "repaired"}

or, in a TypeScript notebook (atproto/, on the Deno kernel), checksNN.ts with its own table and
exported functions that print the same lines:

    export const EXERCISES = { 1: "normalize", 2: "txt-name" };
    export async function ex1(normalize) { ... }

`exercise` is the one place that knows how a Python check reports: one printed line, never an
exception. A table family prints its own line and calls `table_run` beside it. Each answer
checked is also one line in the private run log (drill/check-runs.jsonl
under $BOOT_CAMP_HOME, tools/paths.py): when, the notebook, the exercise, passed or not, and the
exception's name if his code raised. Never the answer or the hint. `exercises(path)` lists a file's (number, name) pairs from its source, without
importing it. Standard library only, so any notebook environment can import this file.
"""

from __future__ import annotations

import ast
import functools
import json
import re
from datetime import datetime
from pathlib import Path

NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_EX = re.compile(r"ex(\d+)")
_CHECKS = re.compile(r"checks(\d{2})\.py")
_NUMBERED = re.compile(r"\d{2}-")


def _runs_log() -> Path:
    import paths     # beside this file in tools/; looked up when a run is logged
    return paths.check_runs_log()


def notebook_of(checks: Path) -> str | None:
    """The notebook a checks file belongs to, as cards tag it ("cnns/01"); None for any other file."""
    m = _CHECKS.fullmatch(checks.name)
    if not m:
        return None
    folder = checks.parent
    subject = folder.parent.name if _NUMBERED.match(folder.name) else folder.name
    return f"{subject}/{m.group(1)}"


def _log_run(fn, n: int, name: str, passed: bool, error: str | None) -> None:
    notebook = notebook_of(Path(fn.__code__.co_filename))
    if notebook is not None:
        log_run(notebook, name, passed, error, n)


def table_run(checks: str | Path | None, table: dict | None, n: int, passed: bool, error: str | None = None) -> None:
    """The run log for a family whose checks print their own lines (shaders, NES, Lean): `checks` is
    the checks file (its `__file__`), `table` its EXERCISES. An exercise the table doesn't name, or
    a file that isn't a notebook's checks, logs nothing. Never raises."""
    try:
        notebook = notebook_of(Path(checks))
        if notebook is not None and n in table:
            log_run(notebook, table[n], passed, error, n)
    except Exception:
        pass


def log_run(notebook: str, exercise: str, passed: bool, error: str | None, n: int | None = None) -> None:
    """One line per checked answer, from every family: the decorator above, DSA's %%try
    (tools/teach.py), and through `table_run` the shader, NES and Lean checks.
    `error` is the exception's name when his code raised (a shader that didn't compile included),
    "value" when it ran and gave the wrong thing (where the family can tell), for a Lean proof
    "LeanError" where Lean stopped at a line and "locked" for a tactic not yet unlocked, else None. Anything that goes wrong here is dropped: the
    check has already printed."""
    try:
        row = {"at": datetime.now().astimezone().isoformat(timespec="seconds"), "notebook": notebook,
               "exercise": exercise, "n": n, "passed": passed, "error": error}
        path = _runs_log()
        if not path.parent.parent.exists():      # not Nathan's machine: this is a public repository
            return
        path.parent.mkdir(exist_ok=True)
        with path.open("a") as f:
            f.write(json.dumps(row) + "\n")
    except Exception:
        pass


def _raised(e: Exception) -> str:
    return f"It raised {type(e).__name__}: {' '.join(str(e).split())[:160]}"


def exercise(n: int, name: str, raised=None):
    """Turn a function that returns a hint (or None when right) into a check that prints one line.

    `raised` words the hint for an exception from the answer; a file passes its own to keep its wording.
    """
    def wrap(fn):
        @functools.wraps(fn)
        def check(*answers, **named):
            given = [*answers, *named.values()]
            if not given or any(a is ... or a is None for a in given):
                print(f"Exercise {n}: put your answer in place of the ...")
                return
            error = None
            try:
                hint = fn(*answers, **named)
            except Exception as e:  # his code may raise anything; the notebook must keep running
                hint, error = (raised or _raised)(e), type(e).__name__
            print(f"Exercise {n}: correct." if hint is None else f"Exercise {n}: not yet. {hint}")
            _log_run(fn, n, name, hint is None, error)
        check.exercise = (n, name)
        return check
    return wrap


def _literal(node):
    return node.value if isinstance(node, ast.Constant) else None


_TS_TABLE = re.compile(r"^export\s+const\s+EXERCISES\b[^=]*=\s*\{([^}]*)\}", re.M)
_TS_PAIR = re.compile(r'\s*(\d+)\s*:\s*"([^"]*)"\s*')
_TS_FUNCTION = re.compile(r"^export\s+(?:async\s+)?function\s+(ex\d+)\s*[(<]", re.M)


def checks_file(nb_path: Path) -> Path:
    """The checks module beside a notebook: checksNN.py, or checksNN.ts for a TypeScript notebook."""
    nb_path = Path(nb_path)
    py, ts = (nb_path.parent / f"checks{nb_path.name[:2]}{ext}" for ext in (".py", ".ts"))
    return ts if ts.exists() and not py.exists() else py


def _typescript(path: Path, bad) -> tuple[list, list]:
    """(pairs, exN functions) of a checksNN.ts: its EXERCISES table and exported functions, read as text."""
    text = path.read_text()
    tables = _TS_TABLE.findall(text)
    if len(tables) > 1:
        raise bad("declares EXERCISES twice")
    pairs = []
    if tables:
        entries = [e for e in tables[0].split(",") if e.strip()]
        for entry in entries:
            m = _TS_PAIR.fullmatch(entry)
            if not m:
                raise bad("EXERCISES must be a plain {number: \"name\"} table")
            pairs.append((int(m.group(1)), m.group(2)))
    return pairs, [f for f in _TS_FUNCTION.findall(text) if _EX.fullmatch(f)]


def exercises(path: Path) -> list[tuple[int, str]]:
    """The (number, name) pairs a checks file declares, sorted by number. Nothing is imported or run."""
    path = Path(path)

    def bad(what):
        return ValueError(f"{path.name}: {what}")

    if path.suffix == ".ts":
        pairs, functions = _typescript(path, bad)
        return _checked(pairs, functions, bad)
    try:
        tree = ast.parse(path.read_text())
    except SyntaxError as e:
        raise bad(f"doesn't parse (line {e.lineno})") from None
    defs = (ast.FunctionDef, ast.AsyncFunctionDef)
    functions = [f.name for f in tree.body if isinstance(f, defs) and _EX.fullmatch(f.name)]
    table, decorated = None, []
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if any(isinstance(t, ast.Name) and t.id == "EXERCISES" for t in targets):
            d = node.value
            pairs = [(_literal(k), _literal(v)) for k, v in zip(d.keys, d.values)] if isinstance(d, ast.Dict) else None
            if pairs is None or not all(type(k) is int and type(v) is str for k, v in pairs):
                raise bad("EXERCISES must be a plain {number: name} table")
            table = pairs
        elif isinstance(node, defs):
            for dec in node.decorator_list:
                f = dec.func if isinstance(dec, ast.Call) else None
                if not (isinstance(f, ast.Name) and f.id == "exercise" or isinstance(f, ast.Attribute) and f.attr == "exercise"):
                    continue
                args = [_literal(a) for a in dec.args[:2]]
                if len(args) < 2 or type(args[0]) is not int or type(args[1]) is not str:
                    raise bad(f"{node.name}'s @exercise must give a number and a name")
                if node.name != f"ex{args[0]}":
                    raise bad(f"{node.name} is declared as exercise {args[0]}")
                decorated.append(tuple(args))
    if table is not None and decorated:
        raise bad("uses both a table and decorators")
    return _checked(table if table is not None else decorated, functions, bad)


def _checked(pairs: list, functions: list, bad) -> list[tuple[int, str]]:
    """The pairs sorted, once each number and name is unique and each matches an exN function."""
    numbers, names = [n for n, _ in pairs], [name for _, name in pairs]
    for n in numbers:
        if numbers.count(n) > 1:
            raise bad(f"number {n} is declared twice")
    for name in names:
        if not NAME.fullmatch(name):
            raise bad(f'"{name}" isn\'t a name (lowercase words joined by hyphens)')
        if names.count(name) > 1:
            raise bad(f'the name "{name}" is used twice')
    for fn in functions:
        if int(fn[2:]) not in numbers:
            raise bad(f"{fn} has no name")
    for n in numbers:
        if f"ex{n}" not in functions:
            raise bad(f"exercise {n} is named but there is no ex{n}")
    return sorted(pairs)
