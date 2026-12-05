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

`exercise` is the one place that knows how a check reports: one printed line, never an
exception. `exercises(path)` lists a file's (number, name) pairs from its source, without
importing it. Standard library only, so any notebook environment can import this file.
"""

from __future__ import annotations

import ast
import functools
import re
from pathlib import Path

NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_EX = re.compile(r"ex(\d+)")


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
            try:
                hint = fn(*answers, **named)
            except Exception as e:  # his code may raise anything; the notebook must keep running
                hint = (raised or _raised)(e)
            print(f"Exercise {n}: correct." if hint is None else f"Exercise {n}: not yet. {hint}")
        check.exercise = (n, name)
        return check
    return wrap


def _literal(node):
    return node.value if isinstance(node, ast.Constant) else None


def exercises(path: Path) -> list[tuple[int, str]]:
    """The (number, name) pairs a checks file declares, sorted by number. Nothing is imported or run."""
    path = Path(path)

    def bad(what):
        return ValueError(f"{path.name}: {what}")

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
    pairs = table if table is not None else decorated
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
