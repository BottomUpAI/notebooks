"""How a Rust answer is checked: one set of rules for the Rust notebooks (rust/rustcell.py) and
the Rust cards (tools/rust_cards.py). rustc does the checking (tools/rust_run.py).

An answer is either a whole program (it must compile, run, and print what it should) or items
(functions, structs) that callers are put after: each `Pass` caller must compile and run
without a panic, and each `Fail` caller must be rejected by the compiler. A Fail caller is how
a check tells a signature that is too loose from a right one, so nothing ever asks which error
rustc gives. What the card or notebook gives (`setup`) goes after the answer, so rustc's line
numbers are the answer's own.

On a card the checks are written in the Tests field as text, one header line per part:

    // pass
    assert_eq!(last_word("a b"), "b");
    // fail: That would mean the result doesn't borrow from its argument.
    let w; { let s = String::from("a b"); w = last_word(&s); } println!("{w}");
    // stdout
    lantern
    // keep: fn longest<'a>(x: &'a str, y: &'a str) -> &'a str
    // forbid: clone, to_string

`// stdout` makes the answer a whole program, and what follows is what it must print.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import rust_run

SLIP_CODES = {"", "E0425", "E0433", "E0412", "E0423", "E0432"}   # a parse error, or a name typed wrong
COMMENT = re.compile(r"//[^\n]*")
HEADER = re.compile(r"^// (pass|fail|stdout|keep|forbid)(?::\s*(.*))?$")


@dataclass
class Pass:
    code: str                 # the body of fn main(), put after the answer


@dataclass
class Fail:
    code: str
    why: str                  # what it would mean if this compiled


@dataclass
class Spec:
    whole: bool = False                       # the answer is the whole program
    stdout: str | None = None                 # what a whole program must print
    cases: list = field(default_factory=list)
    keep: list = field(default_factory=list)  # text the answer must still contain (comments ignored)
    forbid: list = field(default_factory=list)


@dataclass
class Result:
    hint: str | None          # None when right
    slip: bool = False        # the miss was a parse error or a name typed wrong
    undecided: str = ""       # rustc couldn't finish (a timeout, or no rustc): no verdict either way


def plain(code: str) -> str:
    return " ".join(COMMENT.sub("", code).split())


def _indent(text: str) -> str:
    return "\n".join("    " + line for line in text.strip().splitlines())


def _slip(built: rust_run.Built) -> bool:
    return bool(built.errors) and all(d.code in SLIP_CODES for d in built.errors)


def check(spec: Spec, answer: str, setup: str = "") -> Result:
    """Whether `answer` (with `setup` after it) meets `spec`, and if not, what to look at."""
    words = plain(answer)
    if not words:
        return Result("Type your answer first.")
    for word in spec.forbid:
        if word in words:
            return Result(f"Do it without `{word}`.")
    for text in spec.keep:
        if plain(text) not in words:
            return Result(f"Keep `{text}` as it is; the change goes elsewhere.")
    given = f"\n\n{setup.strip()}\n" if setup.strip() else ""
    if spec.whole:
        built = rust_run.compile_and_run(answer + given)
        if built.note:
            return Result(None, undecided=built.note)
        if not built.compiled:
            return Result("It doesn't compile yet:\n\n" + rust_run.first_error(built), _slip(built))
        if not built.ok:
            return Result("It compiles, but the run fails:\n\n" + rust_run.first_error(built))
        if spec.stdout is not None and built.stdout != spec.stdout:
            return Result(f"It runs, but prints:\n\n{_indent(built.stdout) or '    (nothing)'}\n\n"
                          f"It should print:\n\n{_indent(spec.stdout)}")
        return Result(None)
    alone = rust_run.compile_only(f"{answer}{given}\n\nfn main() {{}}\n")
    if alone.note:
        return Result(None, undecided=alone.note)
    if not alone.compiled:
        return Result("It doesn't compile yet:\n\n" + rust_run.first_error(alone), _slip(alone))
    for case in spec.cases:
        program = f"{answer}{given}\n\nfn main() {{\n{case.code.strip()}\n}}\n"
        if isinstance(case, Pass):
            built = rust_run.compile_and_run(program)
            if built.note:
                return Result(None, undecided=built.note)
            if not built.compiled:
                return Result(f"This caller should compile, and doesn't:\n\n{_indent(case.code)}\n\n" + rust_run.first_error(built))
            if not built.ok:
                return Result(f"This caller compiles, but a check in it fails:\n\n{_indent(case.code)}\n\n" + rust_run.first_error(built))
        else:
            rejected = rust_run.compile_only(program)
            if rejected.note:        # a timeout is not a rejection
                return Result(None, undecided=rejected.note)
            if not rejected.compiled:
                continue
            return Result(f"This caller should be rejected, and it compiles:\n\n{_indent(case.code)}\n\n{case.why}")
    return Result(None)


def parse(tests: str) -> Spec:
    """A card's Tests field as a Spec. ValueError when it says nothing to check."""
    spec, part, why, lines = Spec(), None, "", []

    def close():
        body = "\n".join(lines).strip("\n")
        if part == "pass":
            spec.cases.append(Pass(body))
        elif part == "fail":
            spec.cases.append(Fail(body, why))
        elif part == "stdout":
            spec.whole, spec.stdout = True, body + "\n" if body else ""
    for line in tests.splitlines():
        m = HEADER.match(line.strip())
        if not m:
            lines.append(line)
            continue
        close()
        part, why, lines = m.group(1), (m.group(2) or "").strip(), []
        if part == "keep":
            spec.keep.append(why)
            part = None
        elif part == "forbid":
            spec.forbid += [w.strip() for w in why.split(",") if w.strip()]
            part = None
    close()
    if not spec.cases and not spec.whole:
        raise ValueError("no `// pass`, `// fail` or `// stdout` part: nothing to check")
    if spec.whole and spec.cases:
        raise ValueError("a whole program (`// stdout`) takes no callers")
    return spec
