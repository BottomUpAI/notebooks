"""The given block on DSA cards (tools/dsa_spec.py): it renders, it checks, and every card agrees with its tests."""

import glob
import json
from pathlib import Path

import pytest

import dsa_spec

ROOT = Path(__file__).resolve().parent.parent

SOL = "def total(xs):\n    t = 0\n    for x in xs:\n        t += x\n    return t"
SPEC = {"sig": "total(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": []}


def test_block_lines():
    assert dsa_spec.lines(SPEC) == ["total(xs: list[int]) -> int", "0 <= len(xs) <= 10",
                                    "-10 <= xs[i] <= 10", "xs is not modified"]


def test_in_place_and_several_kept():
    spec = {"sig": "f(xs: list[int], ys: list[int], zs: list[int], k: int) -> None",
            "where": [], "in_place": ["xs"]}
    assert dsa_spec.lines(spec)[1:] == ["xs is changed in place", "ys and zs are not modified"]


def test_text_lines_show_their_text():
    spec = {**SPEC, "where": [{"text": "xs is sorted", "check": "xs == sorted(xs)"}]}
    assert dsa_spec.lines(spec)[1] == "xs is sorted"


def test_front_puts_the_block_first():
    f = dsa_spec.front({"front": "Write `total(xs)`.", "spec": SPEC})
    assert f.startswith("```\ntotal(xs: list[int]) -> int\n") and f.endswith("```\n\nWrite `total(xs)`.")
    assert dsa_spec.front({"front": "plain"}) == "plain"
    assert "```" not in dsa_spec.strip_fences(f)


@pytest.mark.parametrize("value, hint, ok", [
    ([1, 2], "list[int]", True), ([1, "a"], "list[int]", False), ([True], "list[int]", False),
    (None, "int | None", True), (3, "float", True), ((1, 2), "tuple[int, int]", True),
    ((1, 2, 3), "tuple[int, ...]", True), ([[1], [2, 3]], "list[list[int]]", True), ("ab", "list[str]", False),
])
def test_fits(value, hint, ok):
    assert dsa_spec.fits(value, dsa_spec._hint(hint)) is ok


def test_agreeing_card_has_no_problems():
    tests = "assert total([1, 2]) == 3\n\nassert total([]) == 0\n\nassert total([-3]) == -3"
    assert dsa_spec.problems(SPEC, "", SOL, tests) == []


def test_a_test_outside_the_block_is_caught():
    spec = {**SPEC, "where": ["1 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]}
    probs = dsa_spec.problems(spec, "", SOL, "assert total([]) == 0\n\nassert total([-1]) == -1")
    assert any("breaks `1 <= len(xs) <= 10`" in p for p in probs)


def test_an_edge_no_test_tries_is_caught():
    probs = dsa_spec.problems(SPEC, "", SOL, "assert total([1, -2]) == -1")
    assert any("allows len(xs) == 0" in p for p in probs)


def test_negatives_promised_must_be_tried():
    probs = dsa_spec.problems(SPEC, "", SOL, "assert total([1, 2]) == 3\n\nassert total([]) == 0")
    assert any("allows negatives" in p for p in probs)


def test_wrong_return_type_and_mutation_are_caught():
    sol = "def total(xs):\n    xs.append(0)\n    return float(sum(xs))"
    probs = dsa_spec.problems(SPEC, "", sol, "assert total([]) == 0\n\nassert total([-1]) == -1")
    assert any("not int" in p for p in probs)
    assert any("changes xs" in p for p in probs)


def test_calls_through_against_and_unchanged_count():
    tests = "against(total, sum, lambda r: ([r.randint(-50, 50)],))"
    probs = dsa_spec.problems(SPEC, "", SOL, tests)
    assert any("breaks `-10 <= xs[i] <= 10`" in p for p in probs)


def test_every_parameter_needs_a_line():
    spec = {"sig": "total(xs: list[int]) -> int", "where": [], "in_place": []}
    assert any("anything about xs" in p for p in dsa_spec.problems(spec, "", SOL, "assert total([]) == 0"))


def test_recursion_records_only_the_outer_call():
    sol = "def total(xs):\n    return 0 if not xs else xs[0] + total(xs[1:])"
    rec = dsa_spec.record("", sol, "assert total([1, 2, 3]) == 6", "total")
    assert [c.args["xs"] for c in rec.calls] == [[1, 2, 3]]


def test_grid_and_next_item_lines():
    assert dsa_spec._expand("0 <= g[i][j] <= 1").startswith("all(")
    assert "range(len(xs) - 1)" in dsa_spec._expand("xs[i] <= xs[i + 1]")


def test_draft_reads_the_tests():
    d = dsa_spec.draft("", SOL, "assert total([1, 2]) == 3\n\nassert total([]) == 0\n\nassert total([-3]) == -3", "total")
    assert d == {"sig": "total(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 2", "-5 <= xs[i] <= 5"],
                 "in_place": []}


def test_variant_inherits_the_block_renamed():
    card = {"front": "Write `total(xs)`.", "solution": SOL, "setup": "", "tests": "", "spec": SPEC}
    v = {"front": "Write `total(laps)`.", "setup": "", "tests": "assert total([1]) == 1"}
    spec, solution = dsa_spec.renamed(card, v)
    assert spec["sig"] == "total(laps: list[int]) -> int" and "len(laps)" in spec["where"][0]
    assert "def total(laps)" in solution


DSA_CARDS = [(path, i, c) for path in sorted(glob.glob(str(ROOT / "arrays" / "cards*.json")))
             for i, c in enumerate(json.load(open(path))) if "solution" in c]


@pytest.mark.parametrize("path, i, card", DSA_CARDS,
                         ids=lambda x: Path(x).name if isinstance(x, str) else str(x) if isinstance(x, int) else "")
def test_every_dsa_card_has_a_block_that_agrees_with_its_tests(path, i, card):
    assert dsa_spec.all_problems(card) == []


def test_item_index_clashing_with_a_parameter_is_refused():
    spec = {"sig": "at(xs: list[int], i: int) -> int", "where": ["1 <= len(xs) <= 5", "0 <= xs[i] <= 9", "0 <= i < len(xs)"]}
    probs = dsa_spec.problems(spec, "", "def at(xs, i):\n    return xs[i]", "assert at([1], 0) == 1")
    assert any("ambiguous" in p for p in probs)
