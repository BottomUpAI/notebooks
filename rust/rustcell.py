"""Plumbing for the Rust notebooks: the %%rust cell magic and the checks it runs.

    import checks01 as check      # importing a checks module adds %%rust to the notebook

    %%rust            compile and run the cell; print its output, or rustc's first errors
    %%rust 3          the cell is the answer to exercise 3: check it and print one line

An exercise is either a whole program (`whole=True`: it must compile, run and print what it
should) or items (functions, structs) that callers are put after: each `Pass` caller must
compile and run without a panic, and each `Fail` caller must be rejected by the compiler. A Fail
caller is how a check tells a signature that is too loose from a right one, so no check ever
asks which error rustc gives. The cell comes first in the file, so rustc's line numbers are the
cell's own.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import rust_run  # noqa: E402  (tools/rust_run.py: the one way rustc is run here)
from lesson import exercise  # noqa: E402


@dataclass
class Pass:
    code: str                 # the body of fn main(), put after the cell


@dataclass
class Fail:
    code: str
    why: str                  # what it would mean if this compiled


@dataclass
class Spec:
    whole: bool = False                       # the cell is the whole program
    stdout: str | None = None                 # what a whole program must print
    cases: list = field(default_factory=list)
    keep: list = field(default_factory=list)  # text the answer must still contain (comments ignored)
    forbid: list = field(default_factory=list)


COMMENT = re.compile(r"//[^\n]*")


def _plain(code: str) -> str:
    return " ".join(COMMENT.sub("", code).split())


def _indent(text: str) -> str:
    return "\n".join("    " + line for line in text.strip().splitlines())


def hint(spec: Spec, cell: str) -> str | None:
    """None when the cell answers the exercise, else what to look at."""
    plain = _plain(cell)
    for word in spec.forbid:
        if word in plain:
            return f"Do it without `{word}`."
    for text in spec.keep:
        if _plain(text) not in plain:
            return f"Keep `{text}` as it is; the change goes elsewhere."
    if spec.whole:
        built = rust_run.compile_and_run(cell)
        if not built.compiled:
            return "It doesn't compile yet:\n\n" + rust_run.first_error(built)
        if not built.ok:
            return "It compiles, but the run fails:\n\n" + rust_run.first_error(built)
        if spec.stdout is not None and built.stdout != spec.stdout:
            return f"It runs, but prints:\n\n{_indent(built.stdout) or '    (nothing)'}\n\nIt should print:\n\n{_indent(spec.stdout)}"
        return None
    alone = rust_run.compile_only(cell + "\n\nfn main() {}\n")
    if not alone.compiled:
        return "It doesn't compile yet:\n\n" + rust_run.first_error(alone)
    for case in spec.cases:
        program = f"{cell}\n\nfn main() {{\n{case.code.strip()}\n}}\n"
        if isinstance(case, Pass):
            built = rust_run.compile_and_run(program)
            if not built.compiled:
                return f"This caller should compile, and doesn't:\n\n{_indent(case.code)}\n\n" + rust_run.first_error(built)
            if not built.ok:
                return f"This caller compiles, but a check in it fails:\n\n{_indent(case.code)}\n\n" + rust_run.first_error(built)
        else:
            built = rust_run.compile_only(program)
            if built.compiled:
                return f"This caller should be rejected, and it compiles:\n\n{_indent(case.code)}\n\n{case.why}"
    return None


def checks(specs: dict[int, Spec], names: dict[int, str]) -> dict:
    """ex1, ex2, ... for a checks module: each takes the cell's text and prints one line."""
    out = {}
    for n, spec in specs.items():
        def check(cell, spec=spec):
            if not _plain(cell):
                return "Type your answer under the %%rust line."
            return hint(spec, cell)
        out[f"ex{n}"] = exercise(n, names[n], raised=lambda e: f"The check itself failed: {e}")(check)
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
