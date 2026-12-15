"""Plumbing for the Rust notebooks: the %%rust cell magic and the checks it runs.

    import checks01 as check      # importing a checks module adds %%rust to the notebook

    %%rust            compile and run the cell; print its output, or rustc's first errors
    %%rust 3          the cell is the answer to exercise 3: check it and print one line

The rules of a check are in tools/rust_checks.py, shared with the Rust cards: a whole program
must compile, run and print what it should; items get callers put after them, and each `Pass`
caller must compile and run while each `Fail` caller must be rejected.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import rust_run  # noqa: E402  (tools/rust_run.py: the one way rustc is run here)
from lesson import exercise  # noqa: E402
from rust_checks import Fail, Pass, Spec, check  # noqa: E402,F401  (the checks modules import these from here)


def hint(spec: Spec, cell: str) -> str | None:
    """None when the cell answers the exercise, else what to look at."""
    return check(spec, cell).hint


def checks(specs: dict[int, Spec], names: dict[int, str]) -> dict:
    """ex1, ex2, ... for a checks module: each takes the cell's text and prints one line."""
    out = {}
    for n, spec in specs.items():
        def one(cell, spec=spec):
            if not cell.strip():
                return "Type your answer under the %%rust line."
            return hint(spec, cell)
        out[f"ex{n}"] = exercise(n, names[n], raised=lambda e: f"The check itself failed: {e}")(one)
    return out


def playground(cell: str) -> None:
    """%%rust with no number: compile and run, and show what happened."""
    built = rust_run.compile_and_run(cell)
    if built.note:
        print(built.note)
    elif not built.compiled:
        print("\n\n".join(d.rendered for d in built.errors[:2]))
    else:
        print(built.stdout, end="")
        if not built.ok:
            print(built.stderr.strip())


def magics(exercises: dict) -> None:
    """Add %%rust to the running notebook. Outside a notebook this does nothing."""
    try:
        ip = get_ipython()  # noqa: F821  (defined inside IPython only)
    except NameError:
        return

    def rust(line: str, cell: str) -> None:
        n = line.strip()
        if not n:
            playground(cell)
        elif not n.isdigit() or f"ex{n}" not in exercises:
            print(f"%%rust takes an exercise number: {', '.join(k[2:] for k in sorted(exercises, key=lambda k: int(k[2:])))}.")
        else:
            exercises[f"ex{n}"](cell)

    ip.register_magic_function(rust, magic_kind="cell", magic_name="rust")
