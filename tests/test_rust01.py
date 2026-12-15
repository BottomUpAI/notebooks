"""Rust 1: every demo does what its text says, every starting cell is not yet right, every solution is.
Skipped when rustc isn't installed."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "rust"))

import rust_run  # noqa: E402

pytestmark = pytest.mark.skipif(rust_run.rustc() is None, reason="rustc not installed")
NB = ROOT / "rust" / "01-a-reference-and-what-it-points-to.ipynb"
SOLUTION = re.compile(r"Solution to exercise (\d+)</summary>\n\n```rust\n(.*?)\n```", re.S)
SAYS = re.compile(r"\b(E\d{4})\b|As expected, `([^`]+)`|We expect `([^`]+)`")


def cells():
    return [("".join(c["source"]), c["cell_type"]) for c in json.loads(NB.read_text())["cells"]]


def rust_cells():
    for text, kind in cells():
        if kind == "code" and text.startswith("%%rust"):
            head, body = text.split("\n", 1)
            yield head[len("%%rust"):].strip(), body


def test_each_demo_compiles_or_fails_as_the_next_text_says():
    seq = cells()
    for i, (text, kind) in enumerate(seq):
        if kind != "code" or not text.startswith("%%rust\n"):
            continue
        built = rust_run.compile_and_run(text.split("\n", 1)[1])
        after = seq[i + 1][0]
        said = re.search(r"Rejected(?: again)?, (?:now )?(?:with )?(?:error )?(E\d{4})", after)
        if said:
            assert [d.code for d in built.errors][:1] == [said.group(1)], text
        else:
            assert built.ok, text


def test_starting_cells_are_not_yet_and_solutions_are_correct(capsys):
    import checks01 as check
    solutions = {int(n): s for text, _ in cells() for n, s in SOLUTION.findall(text)}
    numbered = [(int(n), body) for n, body in rust_cells() if n]
    assert sorted(n for n, _ in numbered) == sorted(solutions) == sorted(check.EXERCISES)
    for n, body in numbered:
        getattr(check, f"ex{n}")(body)
        assert "not yet" in capsys.readouterr().out, n
        getattr(check, f"ex{n}")(solutions[n])
        assert capsys.readouterr().out.strip() == f"Exercise {n}: correct.", n


def test_a_signature_tied_to_both_arguments_is_caught():
    import checks01 as check
    assert "should compile" in (check.rustcell.hint(check.SPECS[4], "fn after<'a>(prefix: &'a str, text: &'a str) -> &'a str {\n"
                                                    "    text.strip_prefix(prefix).unwrap_or(text)\n}") or "")
    assert "should be rejected" in (check.rustcell.hint(check.SPECS[3], "fn last_word(s: &str) -> String {\n"
                                                        "    s.rsplit(' ').next().unwrap().to_string()\n}") or "")
