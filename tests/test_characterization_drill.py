"""Characterization of the drill as it is on Dec 26, 2026, bugs included (docs/card-code-design.md).

These pin what he sees and what reaches Anki, so the slow refactor of tools/ can be shown to change
nothing. They drive only public entry points (drill_core.Session/Review/plan/wip_cap/kind,
exec_cards.drill/input_round/due_cards, cell_cards.start/start_today/submit_cell/Session, the
kinds' public methods) against the in-memory AnkiConnect (tests/fake_anki.py, installed at
anki_connect.request), and assert on the exact stdout, the wire log, Anki's state after, and the
private log rows as tests/conftest.py redirects them.

A `# PINNED BUG:` comment marks an assertion that pins behavior which looks wrong; a `# NOTE:`
marks one that is surprising or differs between kinds or front ends. Neither is to be fixed here.

The zone is pinned to UTC by a fixture below.
"""

from __future__ import annotations

import os
import random
import sys
import time
from dataclasses import dataclass

import pytest

import card_hold
import cell_cards
import drill_core
import exec_cards
import explainer
import lean_cards
import math_cards
import paths
from char_drill_support import (CELL_RIGHT, CELL_TYPO, CELL_WRONG, Wire, cell_fields, code_fields,
                                graded_rows, reader, skip_rows)
from claude_client import GraderError
from code_checks import encode

MATH_DUE = math_cards.MathKind.due      # the real one: tests/conftest.py replaces it for every test

N1, C1, N2, C2 = (1_700_000_000_000 + i for i in range(4))  # the fake's first note and card ids
OK = "\x1b[1;32m✅ Passed\x1b[0m"
OK_AGAIN = "\x1b[1;32m✅ Passes.\x1b[0m"
NO = "\x1b[1;31m❌\x1b[0m"
RULE = "\n" + "─" * 60 + "\n\n"
CODE_COMMANDS = ("Type an expression; 'i' shows the inputs, '= expr' tries one without answering, "
                 "'?' shows the answer and has you type it, '??' explains it too (both Again), 's' skips, 'q' quits")
COMMANDS = "'?' shows the answer and has you type it, '??' explains it too (both Again), 's' skips, 'q' quits"
CODE_HEAD = f"1 code card(s). {CODE_COMMANDS}.\n\n[1/1] xs holds 0..5. As two rows of three.\n"
RESHAPE_MISS = "shape (3, 2), want (2, 3) (same number of elements, different layout)"
STEPS_23 = "    xs                (6,) int64\n    xs.reshape(2, 3)  (2, 3) int64\n"
STEPS_32 = "    xs                (6,) int64\n    xs.reshape(3, 2)  (3, 2) int64\n"
FACTS = {"host": "<host>", "wip_limit": 15, "session": "<session>"}

@pytest.fixture(autouse=True)
def _utc():
    """The fake clock reads as 2026-12-23 03:06 UTC; in New York that is still Dec 22. Pin the zone."""
    tz = os.environ.get("TZ")
    os.environ["TZ"] = "UTC"
    time.tzset()
    yield
    if tz is None:
        os.environ.pop("TZ", None)
    else:
        os.environ["TZ"] = tz
    time.tzset()


def row(card, kind, grade, *, outcome="passed", submits=1, misses=(), front_end="terminal", position=1, queue=1,
        matched=None, variant=0, **more):
    """A graded row in the drill log, keys in the order it writes them."""
    out = {"at": "<at>", "card": card, "kind": kind, "grade": grade, "seconds": "<s>", "misses": list(misses)}
    out.update({k: more.pop(k) for k in ("attempts", "typos", "typo_attempts") if k in more})
    out.update(outcome=outcome, submits=submits, variant=variant, host="<host>", wip_limit=15, matched=matched,
               session="<session>", position=position, queue=queue, front_end=front_end, **more)
    return out


def skip_row(card, kind, outcome, *, submits=0, front_end="terminal", position=1, queue=1, misses=(), **more):
    out = {"submits": submits, "variant": 0, "host": "<host>", "wip_limit": 15, "matched": None, "session": "<session>",
           "position": position, "queue": queue, "front_end": front_end, "at": "<at>", "card": card, "kind": kind,
           "outcome": outcome, "seconds": "<s>", "misses": list(misses)}
    out.update(more)
    return out


def assert_rows(rows, expected):
    """Equal as dicts and with the keys in the same order (the log is read as JSON lines)."""
    assert rows == expected
    assert [list(r) for r in rows] == [list(e) for e in expected]


@pytest.fixture(autouse=True)
def _keep_global_random():
    """start(mix=True) shuffles with the global random; a test that seeds it leaves it as it was."""
    state = random.getstate()
    yield
    random.setstate(state)


@pytest.fixture
def wire(monkeypatch):
    return Wire().install(monkeypatch)


@pytest.fixture
def no_explainer(monkeypatch):
    """The explainer's public hook, failing as it does without a key (tests never reach the API)."""
    def fail(*args):
        raise GraderError("no key in tests")
    monkeypatch.setattr(explainer, "explain", fail)


@pytest.fixture
def explains(monkeypatch):
    """The explainer's public hook answering with a fixed text; what it was asked is recorded."""
    asked = []

    def say(*args):
        asked.append(args)
        return "Because reshape." if len(asked) == 1 else "Rows first."
    monkeypatch.setattr(explainer, "explain", say)
    monkeypatch.setattr("builtins.input", lambda prompt="": "")   # "Enter when you're ready"
    return asked


# =====================================================================================
# The terminal front end (exec_cards.input_round), code kind
# =====================================================================================


def code_round(wire, lines, rng=None, n=1, **fields):
    for i in range(n):
        cid = wire.note("code", code_fields(**fields) if i == 0 else code_fields(front=f"Card {i}.", **fields))
        wire.make_review(cid)
    kind = exec_cards.CodeKind()
    cards = kind.due(0)
    wire.calls.clear()
    wire.timeouts.clear()
    tally = {3: 0, 2: 0, 1: 0}
    read = reader(lines)
    quit_ = exec_cards.input_round(kind, cards, False, tally, read=read, rng=rng or random.Random(0))
    return quit_, tally, read


def test_terminal_first_pass_is_good_and_sent_at_once(wire, capsys):
    quit_, tally, read = code_round(wire, ["xs.reshape(2, 3)"])
    assert capsys.readouterr().out == CODE_HEAD + "  Right.\n  → Good\n\n"
    assert (quit_, tally, read.prompts) == (False, {3: 1, 2: 0, 1: 0}, ["  > "])
    assert wire.calls == [("answerCards", {"answers": [{"cardId": C1, "ease": 3}]})]
    assert wire.timeouts == [30]
    assert [(r["cid"], r["ease"], r["ivl"]) for r in wire.revlog] == [(C1, 3, 8)]
    assert_rows(graded_rows(), [row(C1, "code", "good", matched="answer")])
    assert skip_rows() == []


def test_terminal_pass_in_other_words_shows_the_cards_version(wire, capsys):
    code_round(wire, ["xs.reshape(2, -1)"])
    assert capsys.readouterr().out == CODE_HEAD + "  Right.\n  Card's version: xs.reshape(2, 3)\n  → Good\n\n"
    assert_rows(graded_rows(), [row(C1, "code", "good", matched="other")])


def test_terminal_pass_after_a_miss_is_again(wire, capsys):
    code_round(wire, ["xs.reshape(3, 2)", "xs.reshape(2, 3)"])
    assert capsys.readouterr().out == CODE_HEAD + f"  Not quite: {RESHAPE_MISS}\n{STEPS_32}  Right.\n  → Again\n\n"
    assert wire.calls == [("answerCards", {"answers": [{"cardId": C1, "ease": 1}]})]
    card = wire.snapshot()["cards"][0]
    assert (card["type"], card["queue"], card["lapses"]) == (3, 1, 1)
    assert_rows(graded_rows(), [row(C1, "code", "again", outcome="missed", submits=2, misses=["value"],
                                    attempts=["xs.reshape(3, 2)"], matched="answer")])


def test_terminal_an_answer_that_raises_is_a_miss_named_by_its_error(wire, capsys):
    code_round(wire, ["xs.reshape(4, 4)", "xs.reshape(2, 3)"])
    assert capsys.readouterr().out == CODE_HEAD + (
        "  ValueError: cannot reshape array of size 6 into shape (4,4)\n    xs  (6,) int64\n  Right.\n  → Again\n\n")
    assert_rows(graded_rows(), [row(C1, "code", "again", outcome="missed", submits=2, misses=["ValueError"],
                                    attempts=["xs.reshape(4, 4)"], matched="answer")])


def test_terminal_typo_is_not_counted(wire, capsys):
    code_round(wire, ["xz.reshape(2, 3)", "xs.reshape(2, 3)"])
    assert capsys.readouterr().out == CODE_HEAD + (
        "  Typo, not counted: NameError: name 'xz' is not defined\n  Right.\n  → Good\n\n")
    assert wire.calls == [("answerCards", {"answers": [{"cardId": C1, "ease": 3}]})]
    assert_rows(graded_rows(), [row(C1, "code", "good", submits=2, typos=["NameError"],
                                    typo_attempts=["xz.reshape(2, 3)"], matched="answer")])


def test_terminal_give_up_shows_the_answer_and_he_types_it(wire, capsys):
    code_round(wire, ["?", "xs.reshape(3, 2)", "xs.reshape(2, 3)"])
    assert capsys.readouterr().out == CODE_HEAD + (
        f"  Answer: xs.reshape(2, 3)\n{STEPS_23}  Now type it.\n  Not yet: {RESHAPE_MISS}\n  → Again\n\n")
    assert wire.calls == [("answerCards", {"answers": [{"cardId": C1, "ease": 1}]})]
    # NOTE: the tries typed after '?' count as submits but are neither misses nor attempts.
    assert_rows(graded_rows(), [row(C1, "code", "again", outcome="gave-up", submits=2)])


def test_terminal_quit_while_typing_the_answer_still_sends_the_again(wire, capsys):
    quit_, tally, _ = code_round(wire, ["?", "q"])
    assert quit_ is True and tally == {3: 0, 2: 0, 1: 1}
    assert capsys.readouterr().out == CODE_HEAD + f"  Answer: xs.reshape(2, 3)\n{STEPS_23}  Now type it.\n  → Again\n\n"
    assert_rows(graded_rows(), [row(C1, "code", "again", outcome="gave-up", submits=0)])
    assert skip_rows() == []


def test_terminal_explain_without_an_explainer_is_again_and_moves_on(wire, capsys, no_explainer):
    quit_, tally, _ = code_round(wire, ["??"])
    assert quit_ is False and tally == {3: 0, 2: 0, 1: 1}
    assert capsys.readouterr().out == CODE_HEAD + (
        f"  Answer: xs.reshape(2, 3)\n{STEPS_23}  → Again\n\n  Explaining…\n  Couldn't explain (no key in tests).\n")
    assert wire.calls == [("answerCards", {"answers": [{"cardId": C1, "ease": 1}]})]
    assert_rows(graded_rows(), [row(C1, "code", "again", outcome="explained", submits=0)])


def test_terminal_explain_then_relearn_from_memory(wire, capsys, explains):
    quit_, tally, _ = code_round(wire, ["??", "xs.reshape(3, 2)", "xs.reshape(2, 3)"])
    clear = "\033[2J\033[H"
    again = f"{clear}[1/1] xs holds 0..5. As two rows of three.\n  From memory now (:skip to move on).\n"
    assert capsys.readouterr().out == CODE_HEAD + (
        f"  Answer: xs.reshape(2, 3)\n{STEPS_23}  → Again\n\n"
        "  Explaining…\n  Because reshape.\n\n" + again + f"  Not yet: {RESHAPE_MISS}\n"
        "  Explaining…\n  Rows first.\n\n" + again + "  Right. That one's back in your head.\n\n")
    front, setup = "xs holds 0..5. As two rows of three.", "import numpy as np\nxs = np.arange(6)"
    assert explains == [
        ("code", front, "xs.reshape(2, 3)", "", "", setup, ()),
        ("code", front, "xs.reshape(2, 3)", "", "", setup, (("Because reshape.", "xs.reshape(3, 2)", RESHAPE_MISS),)),
    ]
    # NOTE: the tries while relearning go to the explainer, never to the review: one grade, no misses logged.
    assert wire.calls == [("answerCards", {"answers": [{"cardId": C1, "ease": 1}]})]
    assert_rows(graded_rows(), [row(C1, "code", "again", outcome="explained", submits=0)])


def test_terminal_skip_leaves_the_card_due_with_a_skip_row(wire, capsys):
    quit_, tally, _ = code_round(wire, ["s"])
    assert quit_ is False and tally == {3: 0, 2: 0, 1: 0}
    assert capsys.readouterr().out == CODE_HEAD + "\n"
    assert wire.calls == [] and wire.revlog == []
    assert graded_rows() == []
    assert_rows(skip_rows(), [skip_row(C1, "code", "skipped")])


def test_terminal_quit_abandons_the_card_in_front_of_him(wire, capsys):
    quit_, _, _ = code_round(wire, ["q"], n=2)
    assert quit_ is True
    assert capsys.readouterr().out == (f"2 code card(s). {CODE_COMMANDS}.\n\n"
                                       "[1/2] xs holds 0..5. As two rows of three.\n")
    assert wire.calls == []
    assert_rows(skip_rows(), [skip_row(C1, "code", "abandoned", queue=2)])


def test_terminal_asides_are_free(wire, capsys):
    """'i' shows the inputs, '= expr' is scratch, ':' lists the commands, a blank line is nothing,
    and `return <expr>` is read as the expression."""
    code_round(wire, ["i", "= xs + 1", ":", "", "return xs.reshape(2, 3)"])
    assert capsys.readouterr().out == CODE_HEAD + (
        "    xs  (6,) int64\n        [0 1 2 3 4 5]\n"
        "    xs      (6,) int64\n        [0 1 2 3 4 5]\n    xs + 1  (6,) int64\n        [1 2 3 4 5 6]\n"
        f"  Commands: {CODE_COMMANDS}\n"
        "(Read as the expression after `return`: these cards take the bare expression.)\n"
        "  Right.\n"
        "  Card's version: xs.reshape(2, 3)\n"   # NOTE: shown although the log says it matched the card's answer
        "  → Good\n\n")
    assert_rows(graded_rows(), [row(C1, "code", "good", matched="answer")])


def test_terminal_variant_and_alt_are_logged(wire, capsys):
    variant = {"front": "ys: As three rows of two.", "setup": "import numpy as np\nys = np.arange(6)",
               "answer": "ys.reshape(3, 2)", "alts": ["ys.reshape(3, -1)"]}
    code_round(wire, ["ys.reshape(3, -1)"], variants=[variant])    # Random(0) shows variant 1
    assert capsys.readouterr().out == (f"1 code card(s). {CODE_COMMANDS}.\n\n[1/1] ys: As three rows of two.\n"
                                       "  Right.\n  Card's version: ys.reshape(3, 2)\n  → Good\n\n")
    assert_rows(graded_rows(), [row(C1, "code", "good", matched="alt-1", variant=1)])


def test_terminal_a_card_whose_setup_breaks_is_skipped(wire, capsys):
    code_round(wire, ["unused"], setup="import numpy as np\nxs = np.arange(", answer="xs")
    out = capsys.readouterr().out
    assert out.startswith(CODE_HEAD + "  This card's Setup or Answer doesn't run (SyntaxError(")
    assert out.endswith("; skipping it.\n\n")
    assert wire.calls == [] and graded_rows() == [] and skip_rows() == []


# ----- a kind with partial and undecided answers, through the public Kind interface -----


@dataclass
class Plain:
    card_id: int
    front: str
    answer: str = "ok"


class Steps(drill_core.Kind):
    """A plug-in kind (drill_core's documented extension point) whose check answers by keyword."""
    key = log_name = "steps"
    rules = "code"

    def check(self, card, answer):
        return {"part": drill_core.Verdict("partial", "goal left: b"),
                "slow": drill_core.Verdict("undecided", "too slow"),
                "tpyo": drill_core.Verdict("typo", "unknown name: tpyo", log="NameError"),
                "ok": drill_core.Verdict("passed")}.get(answer, drill_core.Verdict("failed", "wrong"))


def steps_cards(wire, n=1):
    out = []
    for i in range(n):
        cid = wire.note("code", code_fields(front=f"Step {i}."))
        wire.make_review(cid)
        out.append(Plain(cid, f"Step {i}."))
    wire.calls.clear()
    return out


def test_terminal_partial_is_neither_a_miss_nor_a_grade(wire, capsys):
    tally = {3: 0, 2: 0, 1: 0}
    exec_cards.input_round(Steps(), steps_cards(wire), False, tally, read=reader(["part", "ok"]))
    assert capsys.readouterr().out == (f"1 steps card(s). {COMMANDS}.\n\n[1/1] Step 0.\n"
                                       "  goal left: b\n  Right.\n  → Good\n\n")
    assert wire.calls == [("answerCards", {"answers": [{"cardId": C1, "ease": 3}]})]
    # NOTE: a plug-in kind's key has no day-file name, so its limit is the default.
    assert_rows(graded_rows(), [row(C1, "steps", "good", submits=2)])


def test_terminal_undecided_leaves_the_card_due_and_goes_on(wire, capsys):
    tally = {3: 0, 2: 0, 1: 0}
    quit_ = exec_cards.input_round(Steps(), steps_cards(wire, 2), False, tally, read=reader(["slow", "ok"]))
    assert quit_ is False
    assert capsys.readouterr().out == (
        f"2 steps card(s). {COMMANDS}.\n\n[1/2] Step 0.\n"
        "  Couldn't check it (too slow); leaving this card due.\n\n"
        "[2/2] Step 1.\n  Right.\n  → Good\n\n")
    assert wire.calls == [("answerCards", {"answers": [{"cardId": C2, "ease": 3}]})]
    assert_rows(graded_rows(), [row(C2, "steps", "good", position=2, queue=2)])
    # NOTE: in the terminal an undecided card gets no skip-log row; the notebook logs it "abandoned" at finish().
    assert skip_rows() == []


def test_terminal_math_undecided(wire, capsys, monkeypatch):
    monkeypatch.setattr(math_cards.MathKind, "due", MATH_DUE)
    cid = wire.note("math", cell_fields(front="What is sec(pi/3)?", setup="", solution="((",
                                        tests='{"check": "value", "ask": "sec(pi/3)"}'))
    wire.make_review(cid)
    kind = drill_core.kind("math")
    exec_cards.input_round(kind, kind.due(0), False, {3: 0, 2: 0, 1: 0}, read=reader(["2"]))
    assert capsys.readouterr().out == (
        f"1 math card(s). {COMMANDS}.\n\n[1/1] What is sec(pi/3)?\n"
        "  Couldn't check it (the check broke on this one (MathParseError): it isn't graded); leaving this card due.\n\n")
    assert graded_rows() == [] and skip_rows() == []


def test_terminal_math_reading_miss_typo_and_variant(wire, capsys, monkeypatch):
    monkeypatch.setattr(math_cards.MathKind, "due", MATH_DUE)
    cid = wire.note("math", cell_fields(front="What is sec(pi/3)?", setup="", solution="2",
                                        tests='{"check": "value", "ask": "sec(pi/3)"}',
                                        variants=[{"front": "What is csc(pi/6)?", "solution": "2",
                                                   "tests": '{"check": "value", "ask": "csc(pi/6)"}'}]))
    wire.make_review(cid)
    kind = drill_core.kind("math")
    cards = kind.due(0)
    wire.calls.clear()
    exec_cards.input_round(kind, cards, False, {3: 0, 2: 0, 1: 0}, read=reader(["sinn(x)", "3", "2"]),
                           rng=random.Random(0))
    assert capsys.readouterr().out == (
        f"1 math card(s). {COMMANDS}.\n\n[1/1] What is csc(pi/6)?\n"
        "  Typo, not counted: unknown name: sinn\n  read as: 3\n  Right.\n  read as: 2\n  → Again\n\n")
    assert wire.calls == [("answerCards", {"answers": [{"cardId": cid, "ease": 1}]})]
    # PINNED BUG: a math variant was shown, but MathKind.present sets no `variant`, so the log says null
    # (code and cell cards say which; rust, shader and lean don't either).
    assert_rows(graded_rows(), [row(cid, "math", "again", outcome="missed", submits=3, misses=["value"],
                                    attempts=["3"], typos=["SyntaxError"], typo_attempts=["sinn(x)"], variant=None)])


# ----- exec_cards.drill, the whole terminal sitting -----


def test_terminal_drill_refusals_and_nothing_due(wire, capsys):
    exec_cards.drill(kinds=["dsa"])
    exec_cards.drill(kinds=["nope"])
    exec_cards.drill()
    assert capsys.readouterr().out == (
        "dsa cards run in tools/drill.ipynb.\n"
        "No card kind named 'nope'. The kinds are: tensors, lean, dsa, ml, shader, rust, math.\n"
        "Nothing due. Pass new=N to pull in new cards.\n")
    assert wire.calls == [("findCards", {"query": "note:exec-python-v1 tag:exec::python is:due"})]


def test_terminal_drill_of_a_cell_only_kind_says_where_it_runs(wire, capsys):
    # Changed: rust and shader used to raise ValueError from INPUT_KINDS.index; now one plain line.
    exec_cards.drill(kinds=["rust"])
    exec_cards.drill(kinds=["shader"])
    assert capsys.readouterr().out == (
        "rust cards aren't drilled in the input box; use the notebook drill.\n"
        "shader cards aren't drilled in the input box; use the notebook drill.\n")
    assert wire.calls == []     # nothing fetched, nothing pinned


def test_terminal_drill_of_a_mix_with_a_cell_only_kind_runs_nothing(wire, capsys):
    # Like dsa and ml today: any kind that runs elsewhere stops the whole drill, the code cards too.
    exec_cards.drill(kinds=["code", "rust"])
    assert capsys.readouterr().out == "rust cards aren't drilled in the input box; use the notebook drill.\n"
    assert wire.calls == []


def test_terminal_drill_with_new_cards_asks_the_limits_first(wire, capsys, monkeypatch):
    cid = wire.note("code", code_fields())
    wire.make_review(cid)
    typed = iter(["xs.reshape(2, 3)"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(typed))
    exec_cards.drill(new=2)
    assert capsys.readouterr().out == CODE_HEAD + "  Right.\n  → Good\n\nDone: 1 good, 0 hard, 0 again.\n"
    assert wire.calls == [
        ("findCards", {"query": 'deck:"Boot Camp" note:exec-python-v1 introduced:1'}),
        ("findCards", {"query": 'deck:"Boot Camp" note:exec-python-v1 -is:new -is:suspended prop:ivl<7'}),
        ("findCards", {"query": 'deck:"Boot Camp::Formal" note:exec-lean-v1 introduced:1'}),
        ("findCards", {"query": 'deck:"Boot Camp::Formal" note:exec-lean-v1 -is:new -is:suspended prop:ivl<7'}),
        ("findCards", {"query": 'deck:"Boot Camp::Math" note:exec-cell-v1 introduced:1'}),
        ("findCards", {"query": 'deck:"Boot Camp::Math" note:exec-cell-v1 -is:new -is:suspended prop:ivl<7'}),
        ("findCards", {"query": "note:exec-python-v1 tag:exec::python is:due"}),
        ("cardsInfo", {"cards": [C1]}),
        ("findCards", {"query": "note:exec-python-v1 tag:exec::python is:new -is:suspended"}),
        ("cardsInfo", {"cards": [C1]}),
        ("answerCards", {"answers": [{"cardId": C1, "ease": 3}]}),
    ]
    assert set(wire.timeouts) == {30}


# =====================================================================================
# The notebook front end (cell_cards), dsa and ml
# =====================================================================================

CELL_KINDS = {"dsa": ("Boot Camp::Interview::Coding", "cell", "DSA"), "ml": ("Boot Camp::ML", "ml-cell", "ML")}
REFERENCE = "\nReference:\ndef total(xs):\n    return sum(xs)\n"
NEXT = "Sum list 1.\n(0 more after this. Write it in a %%submit cell.)\n"


def q(i):
    """The question again, as submit_cell opens its output with it."""
    return f"Sum list {i}.\n\n"


def cell_start(wire, capsys, key, n=2):
    ids = []
    for i in range(n):
        cid = wire.note(key, cell_fields(front=f"Sum list {i}."))
        wire.make_review(cid)
        ids.append(cid)
    cell_cards.start(kinds=[key])
    capsys.readouterr()
    wire.calls.clear()
    return ids


def run(*cells):
    for cell in cells:
        cell_cards.submit_cell(cell)


def revlog(wire):
    return [(r["cid"], r["ease"]) for r in wire.revlog]


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_start_shows_the_first_card(wire, capsys, key):
    deck, _, label = CELL_KINDS[key]
    for i in range(2):
        wire.make_review(wire.note(key, cell_fields(front=f"Sum list {i}.")))
    cell_cards.start(kinds=[key])
    assert capsys.readouterr().out == (f"Not yet seen: {label} 0 (today's new cards included).\n\n"
                                       "Sum list 0.\n(1 more after this. Write it in a %%submit cell.)\n")
    base = f'"deck:{deck}" note:exec-cell-v1 tag:exec::cell'
    assert wire.calls == [
        ("findCards", {"query": f"{base} is:due"}),
        ("cardsInfo", {"cards": [C1, C2]}),          # learning cards not yet due are dropped
        ("cardsInfo", {"cards": [C1, C2]}),          # the fields
        ("notesInfo", {"notes": [N1, N2]}),          # the ratings
        ("findCards", {"query": f"{base} is:new -is:suspended"}),    # the not-yet-seen line
        ("cardsInfo", {"cards": [C1]}),              # still due? (not_due_reason)
        ("findCards", {"query": f"cid:{C1} is:due"}),
        ("cardsInfo", {"cards": [C1]}),              # its notebook link (card_links)
        ("notesInfo", {"notes": [N1]}),
    ]
    assert set(wire.timeouts) == {30}


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_first_pass_is_good_and_held(wire, capsys, key):
    _, log, _ = CELL_KINDS[key]
    cell_start(wire, capsys, key)
    run(CELL_RIGHT)
    assert capsys.readouterr().out == q(0) + f"{OK} → Good\n" + REFERENCE + RULE + NEXT
    assert "answerCards" not in wire.actions() and wire.revlog == []      # held while the next card is up
    assert cell_cards.SESSION._core.held.card.card_id == C1
    run(CELL_RIGHT)
    assert capsys.readouterr().out == q(1) + f"{OK} → Good\n" + REFERENCE + RULE + "Done: 2 good, 0 hard, 0 again.\n"
    assert [c for c in wire.calls if c[0] == "answerCards"] == [
        ("answerCards", {"answers": [{"cardId": C1, "ease": 3}]}),
        ("answerCards", {"answers": [{"cardId": C2, "ease": 3}]})]
    assert_rows(graded_rows(), [row(C1, log, "good", front_end="notebook", queue=2),
                                row(C2, log, "good", front_end="notebook", position=2, queue=2)])


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_pass_after_a_miss_is_again(wire, capsys, key):
    _, log, _ = CELL_KINDS[key]
    cell_start(wire, capsys, key)
    run(CELL_WRONG, CELL_RIGHT, "finish()")
    assert capsys.readouterr().out == (
        q(0) + f"{NO}\nassert total(nums) == 8\n  got 0, expected 8\n"
        "Fix and resubmit, or give_up() / eli5() (here or in its own cell).\n"
        + q(0) + f"{OK} → Again\n" + REFERENCE + RULE + NEXT + "  (left due)\nDone: 0 good, 0 hard, 1 again.\n")
    assert revlog(wire) == [(C1, 1)]
    assert_rows(graded_rows(), [row(C1, log, "again", outcome="missed", submits=2, misses=["value"],
                                    attempts=[CELL_WRONG], front_end="notebook", queue=2)])
    assert_rows(skip_rows(), [skip_row(C2, log, "abandoned", front_end="notebook", position=2, queue=2)])


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_typo_is_not_counted(wire, capsys, key):
    _, log, _ = CELL_KINDS[key]
    cell_start(wire, capsys, key)
    run(CELL_TYPO, CELL_RIGHT)
    assert capsys.readouterr().out == (
        q(0) + "Typo, not counted: assert total(nums) == 8\n  raised NameError: name 'summ' is not defined\n"
        "Fix it and resubmit.\n" + q(0) + f"{OK} → Good\n" + REFERENCE + RULE + NEXT)
    run("finish()")
    assert_rows(graded_rows(), [row(C1, log, "good", submits=2, typos=["NameError"], typo_attempts=[CELL_TYPO],
                                    front_end="notebook", queue=2)])


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_give_up_holds_the_card_until_a_version_passes(wire, capsys, key):
    _, log, _ = CELL_KINDS[key]
    cell_start(wire, capsys, key)
    run("give_up()", CELL_WRONG, "next_card()", "skip()", CELL_RIGHT)
    assert capsys.readouterr().out == (
        q(0) + "→ Again\n" + REFERENCE + "\nNow write it: fix your cell or type it out, and %%submit until it passes.\n"
        + q(0) + f"{NO}\nassert total(nums) == 8\n  got 0, expected 8\ngrade stays Again\n"
        "Write a passing version in a %%submit cell first. The grade stays Again; finish() ends the session.\n"
        "The grade stands; next_card() to go on.\n"
        + q(0) + f"{OK_AGAIN}\ngrade stays Again\n" + RULE + NEXT)
    assert wire.revlog == []           # the Again is held like a pass
    run("finish()")
    assert revlog(wire) == [(C1, 1)]
    # NOTE: the tries after give_up() are submits, but not misses or attempts (as in the terminal).
    assert_rows(graded_rows(), [row(C1, log, "again", outcome="gave-up", submits=2, front_end="notebook", queue=2)])


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_eli5_without_an_explainer(wire, capsys, key, no_explainer):
    _, log, _ = CELL_KINDS[key]
    cell_start(wire, capsys, key)
    run("eli5()", CELL_RIGHT)
    assert capsys.readouterr().out == (
        q(0) + "→ Again\nExplaining…\nCouldn't explain (no key in tests).\nReference:\ndef total(xs):\n    return sum(xs)\n"
        + q(0) + f"{OK_AGAIN}\ngrade stays Again\n" + RULE + NEXT)
    run("finish()")
    assert_rows(graded_rows(), [row(C1, log, "again", outcome="explained", submits=1, front_end="notebook", queue=2)])


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_eli5_then_relearn(wire, capsys, key, explains):
    cell_start(wire, capsys, key)
    run("eli5()", CELL_WRONG, CELL_RIGHT)
    assert capsys.readouterr().out == (
        q(0) + "→ Again\nExplaining…\nReference:\ndef total(xs):\n    return sum(xs)\n\nBecause reshape.\n"
        "Hide it, then write it from memory in a %%submit cell. Each miss gets a follow-up; a pass or next_card() moves on.\n"
        + q(0) + f"{NO}\nassert total(nums) == 8\n  got 0, expected 8\ngrade stays Again\nExplaining…\nRows first.\n"
        + q(0) + f"{OK_AGAIN}\ngrade stays Again\nRight. That one's back in your head.\n" + RULE + NEXT)
    fail = "assert total(nums) == 8\n  got 0, expected 8"
    # NOTE: the notebook's follow-up sends his latest try as "His attempt" too; the terminal's keeps
    # the attempt from before '??' (test_terminal_explain_then_relearn_from_memory).
    assert explains == [
        (key, "Sum list 0.", "def total(xs):\n    return sum(xs)", "", "", "nums = [3, 1, 4]", ()),
        (key, "Sum list 0.", "def total(xs):\n    return sum(xs)", "", CELL_WRONG, "nums = [3, 1, 4]",
         (("Because reshape.", CELL_WRONG, fail),)),
    ]


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_eli5_straight_after_a_pass_explains_the_passed_card(wire, capsys, key, no_explainer):
    _, log, _ = CELL_KINDS[key]
    cell_start(wire, capsys, key)
    run(CELL_RIGHT)
    capsys.readouterr()
    run("eli5()")
    assert capsys.readouterr().out == (
        "Explaining the card you just passed (its grade stands). eli5() again is for the card above.\n"
        "Explaining…\nCouldn't explain (no key in tests).\nReference:\ndef total(xs):\n    return sum(xs)\n"
        "Sum list 1.\n")
    assert revlog(wire) == [(C1, 3)]       # eli5() settles the held grade
    assert_rows(graded_rows(), [row(C1, log, "good", front_end="notebook", queue=2)])


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_skip_leaves_the_card_due(wire, capsys, key):
    _, log, _ = CELL_KINDS[key]
    cell_start(wire, capsys, key)
    run("skip()")
    assert capsys.readouterr().out == "  (skipped; left due)\n" + NEXT
    assert wire.revlog == [] and graded_rows() == []
    assert_rows(skip_rows(), [skip_row(C1, log, "skipped", front_end="notebook", queue=2)])


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_skip_after_a_pass_sends_the_held_grade(wire, capsys, key):
    _, log, _ = CELL_KINDS[key]
    cell_start(wire, capsys, key)
    run(CELL_RIGHT, "skip()")
    assert capsys.readouterr().out == (q(0) + f"{OK} → Good\n" + REFERENCE + RULE + NEXT
                                       + "  (skipped; left due)\nDone: 1 good, 0 hard, 0 again.\n")
    assert revlog(wire) == [(C1, 3)]
    assert_rows(skip_rows(), [skip_row(C2, log, "skipped", front_end="notebook", position=2, queue=2)])


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_finish_abandons_the_card_up(wire, capsys, key):
    _, log, _ = CELL_KINDS[key]
    cell_start(wire, capsys, key)
    run("finish()")
    assert capsys.readouterr().out == "  (left due)\nDone: 0 good, 0 hard, 0 again.\n"
    assert_rows(skip_rows(), [skip_row(C1, log, "abandoned", front_end="notebook", queue=2)])


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_blank_cell_is_not_an_attempt(wire, capsys, key):
    cell_start(wire, capsys, key)
    run("# nothing yet\n")
    assert capsys.readouterr().out == q(0) + "Nothing to check yet: write the answer under the comments, then %%submit.\n"
    assert cell_cards.SESSION.review.submits == 0


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_lower_reaches_the_held_grade(wire, capsys, key):
    _, log, _ = CELL_KINDS[key]
    cell_start(wire, capsys, key)
    run(CELL_RIGHT)
    capsys.readouterr()
    run("lower()", "lower()", "lower()", CELL_RIGHT)
    assert capsys.readouterr().out == (
        q(1) + "→ Hard for the card you just passed (sent with your next submit)\n"
        + q(1) + "→ Again for the card you just passed (sent with your next submit)\n"
        + q(1) + "→ Again for the card you just passed (sent with your next submit)\n"
        + q(1) + f"{OK} → Good\n" + REFERENCE + RULE + "Done: 1 good, 0 hard, 1 again.\n")
    assert revlog(wire) == [(C1, 1), (C2, 3)]
    # NOTE: a lowered pass is logged with outcome "passed" and grade "again".
    assert_rows(graded_rows(), [row(C1, log, "again", front_end="notebook", queue=2),
                                row(C2, log, "good", front_end="notebook", position=2, queue=2)])


@pytest.mark.parametrize("key", CELL_KINDS)
def test_notebook_lower_before_any_grade_does_nothing(wire, capsys, key):
    cell_start(wire, capsys, key)
    run("lower()", CELL_WRONG, "lower()")
    assert capsys.readouterr().out == (
        q(0) + "Nothing to lower yet.\n" + q(0) + f"{NO}\nassert total(nums) == 8\n  got 0, expected 8\n"
        "Fix and resubmit, or give_up() / eli5() (here or in its own cell).\n" + q(0) + "Nothing to lower yet.\n")


def test_notebook_lower_after_give_up_on_the_card_up(wire, capsys):
    cell_start(wire, capsys, "dsa")
    run("give_up()")
    capsys.readouterr()
    run("lower()")
    assert capsys.readouterr().out == q(0) + "→ Again (sent when you move on)\n"


def test_notebook_partial_and_undecided(wire, capsys):
    cards = steps_cards(wire, 2)
    s = cell_cards.Session(cards, kind=Steps())
    s.next_card()
    s.submit("part")
    s.submit("slow")
    s.give_up()
    s.submit("part")
    s.submit("slow")       # a check that can't finish frees him from the owed version
    s.next_card()
    s.submit("ok")
    assert capsys.readouterr().out == (
        "Step 0.\n(1 more after this. Write it in a %%submit cell.)\n"
        "goal left: b\nAdd the next line and resubmit, or give_up() / eli5() (here or in its own cell).\n"
        "Couldn't check it (too slow); leaving this card due.\n"
        "→ Again\n\nReference:\nok\n\nNow write it: fix your cell or type it out, and %%submit until it passes.\n"
        "goal left: b\nAdd the next line and resubmit. The grade stays Again.\n"
        "Couldn't check it (too slow). next_card() to go on.\n"
        "  → Again\n\n"
        "Step 1.\n(0 more after this. Write it in a %%submit cell.)\n"
        f"{OK} → Good\n\nReference:\nok\n" + RULE + "Done: 1 good, 0 hard, 1 again.\n")
    assert revlog(wire) == [(C1, 1), (C2, 3)]
    assert_rows(graded_rows(), [row(C1, "steps", "again", outcome="gave-up", submits=4, front_end="notebook", queue=2),
                                row(C2, "steps", "good", front_end="notebook", position=2, queue=2)])


def test_notebook_math_undecided_stays_up_and_is_abandoned_at_finish(wire, capsys, monkeypatch):
    monkeypatch.setattr(math_cards.MathKind, "due", MATH_DUE)
    wire.make_review(wire.note("math", cell_fields(front="What is sec(pi/3)?", setup="", solution="((",
                                                   tests='{"check": "value", "ask": "sec(pi/3)"}')))
    cell_cards.start(kinds=["math"])
    capsys.readouterr()
    run("2", "2", "finish()")
    line = "Couldn't check it (the check broke on this one (MathParseError): it isn't graded); leaving this card due.\n"
    assert capsys.readouterr().out == (f"What is sec(pi/3)?\n\n{line}" * 2) + "  (left due)\nDone: 0 good, 0 hard, 0 again.\n"
    assert_rows(skip_rows(), [skip_row(C1, "math", "abandoned", submits=2, front_end="notebook")])


def test_notebook_out_of_order_calls(capsys):
    s = cell_cards.Session([])
    s.give_up()
    s.skip()
    s.eli5()
    s.lower()
    assert s.submit("x = 1") is False
    assert capsys.readouterr().out == ("No card — run start() or next_card().\n" * 3 + "Nothing to lower yet.\n"
                                       "No card — run start() or next_card().\n")


# =====================================================================================
# The engine directly: Session.next(hold=True), settle(), Review
# =====================================================================================


def test_session_hold_lower_and_settle(wire, capsys):
    for i in range(2):
        wire.make_review(wire.note("code", code_fields(front=f"Q{i}.")))
    kind = exec_cards.CodeKind()
    s = drill_core.Session([(kind, c) for c in kind.due()], rng=random.Random(1), front_end="test")
    wire.calls.clear()
    first = s.next()
    assert first.answer("xs.reshape(2, 3)").passed and first.pending == drill_core.GOOD
    second = s.next(hold=True)
    assert s.held is first and second.card.card_id == C2
    assert "answerCards" not in wire.actions()
    assert first.lower() is True and first.pending == drill_core.HARD
    assert s.settle() is first and s.held is None
    assert s.settle() is None
    assert s.next() is None      # the second card had no grade: nothing sent, and no skip row
    assert capsys.readouterr().out == ""        # a held grade goes quietly
    assert [c for c in wire.calls if c[0] == "answerCards"] == [("answerCards", {"answers": [{"cardId": C1, "ease": 2}]})]
    assert s.tally == {3: 0, 2: 1, 1: 0} and s.summary() == "Done: 0 good, 1 hard, 0 again."
    assert_rows(graded_rows(), [row(C1, "code", "hard", front_end="test", queue=2, matched="answer")])
    # NOTE: Session.next() drops an ungraded current card without a skip row; the front ends call abandon().
    assert skip_rows() == []


def test_a_second_hold_sends_the_first_held_grade(wire, capsys):
    for i in range(3):
        wire.make_review(wire.note("code", code_fields(front=f"Q{i}.")))
    kind = exec_cards.CodeKind()
    s = drill_core.Session([(kind, c) for c in kind.due()], rng=random.Random(1))
    s.next().answer("xs.reshape(2, 3)")
    s.next(hold=True).answer("xs.reshape(3, 2)")
    s.current.answer("xs.reshape(2, 3)")
    third = s.next(hold=True)                 # the first held grade goes now, the second is held
    assert [c for c in wire.calls if c[0] == "answerCards"] == [("answerCards", {"answers": [{"cardId": C1, "ease": 3}]})]
    assert s.held.card.card_id == C2 and third.card.card_id == C2 + 2
    s.settle()
    assert [p["answers"][0]["ease"] for a, p in wire.calls if a == "answerCards"] == [3, 1]
    assert capsys.readouterr().out == ""


def test_notebook_a_broken_card_is_skipped_with_a_line(wire, capsys):
    wire.make_review(wire.note("code", code_fields(front="Broken.", setup="xs = (", answer="xs")))
    wire.make_review(wire.note("code", code_fields()))
    cell_cards.start(kinds=["tensors"])
    out = capsys.readouterr().out
    assert out.startswith("Not yet seen: Tensors 0 (today's new cards included).\n\n"
                          "This card's Setup or Answer doesn't run (SyntaxError(")
    assert out.endswith("; skipping it.\nxs holds 0..5. As two rows of three.\n(0 more after this. Write it in a %%submit cell.)\n")
    run("xs.reshape(2, 3)")
    # NOTE: a code card in the notebook shows no reference after a first-try pass, only the grade.
    assert capsys.readouterr().out == ("xs holds 0..5. As two rows of three.\n\n" f"{OK} → Good\n" + RULE
                                       + "Done: 1 good, 0 hard, 0 again.\n")
    assert graded_rows()[0]["position"] == 2 and skip_rows() == []   # NOTE: the broken card leaves no row


def test_finish_after_the_queue_ran_out_says_done_again(wire, capsys):
    cell_start(wire, capsys, "dsa", n=1)
    run(CELL_RIGHT)
    capsys.readouterr()
    run("finish()")
    # PINNED BUG (minor): the summary is printed a second time, with nothing new sent.
    assert capsys.readouterr().out == "Done: 1 good, 0 hard, 0 again.\n"
    assert revlog(wire) == [(C1, 3)]


def test_the_two_logs_write_their_times_differently(wire):
    import re

    import card_times
    code_round(wire, ["s", "xs.reshape(2, 3)"], n=2)
    (graded,) = card_times.read(card_times.LOG)
    (skipped,) = card_times.read(card_times.SKIPS)
    # NOTE: a graded row's time is local and naive; a skip row's carries its UTC offset.
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", graded["at"])
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d", skipped["at"])
    assert (skipped["card"], graded["card"]) == (C1, C2)


def test_review_grade_rules(wire):
    wire.make_review(wire.note("code", code_fields()))
    (card,) = exec_cards.CodeKind().due()
    kind = exec_cards.CodeKind()

    def review():
        return drill_core.Review(kind, kind.present(card, random.Random(0)), dry_run=True)
    r = review()
    assert r.explain() is True and r.pending == drill_core.AGAIN and r.outcome() == "explained"
    assert r.explain() is False
    r = review()
    r.answer("xs.reshape(2, 3)")
    assert r.explain() is False and r.pending == drill_core.GOOD and r.outcome() == "passed"   # after a pass, explains only
    r.give_up()
    assert r.pending == drill_core.AGAIN and r.owed and r.outcome() == "passed"
    assert r.skip() is False
    r = review()
    assert r.lower() is False and r.skip() is True and r.skip() is False


# =====================================================================================
# Grade sending
# =====================================================================================


def test_stop_after_the_grade_reached_anki_asks_before_resending(wire, capsys):
    cell_start(wire, capsys, "dsa")
    run(CELL_RIGHT)
    wire.calls.clear()
    capsys.readouterr()
    wire.stop = "after"
    with pytest.raises(KeyboardInterrupt):
        run(CELL_WRONG)              # the held grade goes first, and Stop is pressed inside answerCards
    assert cell_cards.SESSION._core.held.card.card_id == C1
    wire.advance(5)
    run(CELL_RIGHT)
    assert capsys.readouterr().out == (q(1) + q(1) + "  → Good (it reached Anki before the Stop)\n\n"
                                       + f"{OK} → Good\n" + REFERENCE + RULE + "Done: 2 good, 0 hard, 0 again.\n")
    assert wire.calls == [
        ("cardsInfo", {"cards": [C2]}), ("notesInfo", {"notes": [N2]}),
        ("answerCards", {"answers": [{"cardId": C1, "ease": 3}]}),
        ("cardsInfo", {"cards": [C2]}), ("notesInfo", {"notes": [N2]}),
        ("getReviewsOfCards", {"cards": [C1]}),
        ("answerCards", {"answers": [{"cardId": C2, "ease": 3}]}),
    ]
    assert revlog(wire) == [(C1, 3), (C2, 3)]
    assert_rows(graded_rows(), [row(C1, "cell", "good", front_end="notebook", queue=2, interrupted=True),
                                row(C2, "cell", "good", front_end="notebook", position=2, queue=2)])


def test_stop_before_the_grade_reached_anki_sends_it_once(wire, capsys):
    cell_start(wire, capsys, "dsa")
    run(CELL_RIGHT)
    wire.calls.clear()
    capsys.readouterr()
    wire.stop = "before"
    with pytest.raises(KeyboardInterrupt):
        run(CELL_WRONG)
    wire.advance(5)
    run(CELL_RIGHT)
    assert capsys.readouterr().out == q(1) + q(1) + f"{OK} → Good\n" + REFERENCE + RULE + "Done: 2 good, 0 hard, 0 again.\n"
    assert [c for c in wire.calls if c[0] in ("answerCards", "getReviewsOfCards")] == [
        ("answerCards", {"answers": [{"cardId": C1, "ease": 3}]}),
        ("getReviewsOfCards", {"cards": [C1]}),
        ("answerCards", {"answers": [{"cardId": C1, "ease": 3}]}),
        ("answerCards", {"answers": [{"cardId": C2, "ease": 3}]}),
    ]
    assert revlog(wire) == [(C1, 3), (C2, 3)]
    assert [r.get("interrupted") for r in graded_rows()] == [None, None]


def test_a_grade_anki_refuses_is_not_logged(wire, capsys):
    cell_start(wire, capsys, "dsa")
    wire.refuse = True
    run(CELL_RIGHT, CELL_RIGHT)
    refused = "  → Good, but not recorded in Anki (card {} isn't in this Anki's collection). Grade it there by hand.\n\n"
    assert capsys.readouterr().out == (
        q(0) + f"{OK} → Good\n" + REFERENCE + RULE + NEXT
        + q(1) + refused.format(C1) + f"{OK} → Good\n" + REFERENCE + RULE + refused.format(C2)
        # Changed: a grade Anki refused is not counted (it used to say "Done: 2 good").
        + "Done: 0 good, 0 hard, 0 again.\n")
    assert wire.revlog == [] and graded_rows() == []


def test_a_grade_anki_refuses_in_the_terminal(wire, capsys):
    wire.refuse = True
    _, tally, _ = code_round(wire, ["xs.reshape(2, 3)"])
    assert capsys.readouterr().out == CODE_HEAD + (
        f"  Right.\n  → Good, but not recorded in Anki (card {C1} isn't in this Anki's collection). Grade it there by hand.\n\n")
    assert tally == {3: 0, 2: 0, 1: 0}     # changed: a grade Anki refused is not counted
    assert graded_rows() == []


def test_a_rerun_of_start_sends_the_held_grade_first(wire, capsys):
    cell_start(wire, capsys, "dsa")
    run(CELL_RIGHT)
    wire.calls.clear()
    capsys.readouterr()
    cell_cards.start(kinds=["dsa"])
    assert capsys.readouterr().out == "Not yet seen: DSA 0 (today's new cards included).\n\n" + NEXT
    assert wire.calls[0] == ("answerCards", {"answers": [{"cardId": C1, "ease": 3}]})
    assert wire.calls[1] == ("findCards", {"query": '"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell is:due'})
    assert_rows(graded_rows(), [row(C1, "cell", "good", front_end="notebook", queue=2)])
    # the card up in the replaced session, never answered, is abandoned
    assert_rows(skip_rows(), [skip_row(C2, "cell", "abandoned", front_end="notebook", position=2, queue=2)])


def test_a_rerun_of_start_sends_the_owed_again_first(wire, capsys):
    cell_start(wire, capsys, "dsa")
    run("give_up()")
    wire.calls.clear()
    capsys.readouterr()
    cell_cards.start(kinds=["dsa"])
    # NOTE: the owed Again says so out loud; a held Good goes quietly.
    assert capsys.readouterr().out == "  → Again\n\nNot yet seen: DSA 0 (today's new cards included).\n\n" + NEXT
    assert wire.calls[0] == ("answerCards", {"answers": [{"cardId": C1, "ease": 1}]})
    assert_rows(graded_rows(), [row(C1, "cell", "again", outcome="gave-up", submits=0, front_end="notebook", queue=2)])


def test_a_refused_start_leaves_the_running_session_alone(wire, capsys):
    cell_start(wire, capsys, "dsa")
    run(CELL_RIGHT)
    wire.calls.clear()
    capsys.readouterr()
    cell_cards.start(kinds=["nope"])
    assert capsys.readouterr().out == "No card kind named 'nope'. The kinds are: tensors, lean, dsa, ml, shader, rust, math.\n"
    assert wire.calls == [] and cell_cards.SESSION._core.held.card.card_id == C1


# =====================================================================================
# What is due
# =====================================================================================


def test_due_drops_learning_cards_not_yet_due(wire):
    ids = [wire.note("code", code_fields(front=f"Q{i}.")) for i in range(6)]
    wire.make_learning(ids[0], 1500)     # past the learn-ahead: is:due doesn't match it
    wire.make_learning(ids[1], 480)      # within the 20-minute learn-ahead: matched, then dropped
    wire.make_learning(ids[2], -60)      # due a minute ago
    wire.make_review(ids[3])             # due today
    wire.make_review(ids[4])
    wire.cards[ids[4]]["due"] = wire.today() + 1      # due tomorrow
    assert [c.card_id for c in exec_cards.due_cards()] == [ids[2], ids[3]]
    assert wire.calls == [
        ("findCards", {"query": "note:exec-python-v1 tag:exec::python is:due"}),
        ("cardsInfo", {"cards": [ids[1], ids[2], ids[3]]}),
        ("cardsInfo", {"cards": [ids[2], ids[3]]}),
    ]


def test_not_due_reasons_just_before_a_card_is_shown(wire, capsys):
    ids = [wire.note("code", code_fields(front=f"Q{i}.")) for i in range(4)]
    for cid in ids:
        wire.make_review(cid)
    kind = exec_cards.CodeKind()
    s = drill_core.Session([(kind, c) for c in kind.due()], rng=random.Random(0))
    wire.review(ids[0], 3)            # graded elsewhere since the queue was built
    wire.on_suspend([ids[1]])
    wire.make_learning(ids[2], 480)
    wire.calls.clear()
    assert s.next().card.card_id == ids[3] and s.left() == 0
    assert capsys.readouterr().out == (
        f"(Card {ids[0]} isn't due anymore (it was reviewed since the drill started); it stays for a later drill.)\n"
        f"(Card {ids[1]} is suspended or buried now; it stays for a later drill.)\n"
        f"(Card {ids[2]} isn't due yet (back in 8 minutes); it stays for a later drill.)\n")
    assert wire.calls == [
        ("cardsInfo", {"cards": [ids[0]]}), ("findCards", {"query": f"cid:{ids[0]} is:due"}),
        ("cardsInfo", {"cards": [ids[1]]}),
        ("cardsInfo", {"cards": [ids[2]]}),
        ("cardsInfo", {"cards": [ids[3]]}), ("findCards", {"query": f"cid:{ids[3]} is:due"}),
    ]


def test_new_cards_leave_out_suspended_ones_and_wait_for_their_notebook(wire, capsys, monkeypatch):
    a = wire.note("code", code_fields(front="A."), tags=["nb::char-test/01"])
    b = wire.note("code", code_fields(front="B."), tags=["nb::char-test/02"])
    wire.note("code", code_fields(front="C."), tags=["nb::char-test/01"], suspended=True)
    d = wire.note("code", code_fields(front="D."))
    monkeypatch.setattr(card_hold, "released", lambda key: key == "char-test/01")
    assert [c.card_id for c in exec_cards.due_cards(new=5)] == [a]
    assert capsys.readouterr().out == (
        "Held back: 2 new code card(s) waiting for their notebooks (1 on char-test/02, 1 with no notebook yet).\n")
    assert wire.calls == [
        ("findCards", {"query": "note:exec-python-v1 tag:exec::python is:due"}),
        ("findCards", {"query": "note:exec-python-v1 tag:exec::python is:new -is:suspended"}),
        ("cardsInfo", {"cards": [a, b, d]}),
        ("notesInfo", {"notes": [a - 1, b - 1, d - 1]}),
        ("cardsInfo", {"cards": [a]}),
    ]
    assert exec_cards.CodeKind().unseen() == 3


def test_new_lean_cards_wait_for_their_notebook(wire, capsys, monkeypatch):
    a = wire.note("lean", LEAN, tags=["nb::char-test/01"])
    b = wire.note("lean", {**LEAN, "Front": "Another."}, tags=["nb::char-test/02"])
    wire.note("lean", {**LEAN, "Front": "Suspended."}, tags=["nb::char-test/01"], suspended=True)
    monkeypatch.setattr(card_hold, "released", lambda key: key == "char-test/01")
    assert [c.card_id for c in lean_cards.due_lean_cards(new=2)] == [a]
    assert capsys.readouterr().out == "Held back: 1 new lean card(s) waiting for their notebooks (1 on char-test/02).\n"
    assert wire.calls == [
        ("findCards", {"query": "note:exec-lean-v1 is:due"}),
        ("findCards", {"query": "note:exec-lean-v1 is:new -is:suspended"}),
        ("cardsInfo", {"cards": [a, b]}),
        ("notesInfo", {"notes": [a - 1, b - 1]}),
        ("cardsInfo", {"cards": [a]}),
    ]


def test_the_days_new_count_takes_off_what_was_shown_today(wire, capsys, monkeypatch):
    seen = wire.note("dsa", cell_fields(front="Seen today."), tags=["nb::char-test/01"])
    wire.review(seen, 1)        # first shown today, now at its 10-minute step
    news = [wire.note("dsa", cell_fields(front=f"New {i}."), tags=["nb::char-test/01"]) for i in range(3)]
    monkeypatch.setattr(card_hold, "released", lambda key: key == "char-test/01")
    wire.calls.clear()
    cell_cards.start(new={"dsa": 2}, kinds=["dsa"])
    assert capsys.readouterr().out == (
        "DSA: 1 new to come today (1 of 2 already shown)\n\n"
        "Not yet seen: DSA 3 (today's new cards included).\n\n"
        "New 0.\n(0 more after this. Write it in a %%submit cell.)\n")
    base = '"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell'
    assert wire.calls == [
        ("findCards", {"query": 'deck:"Boot Camp::Interview::Coding" note:exec-cell-v1 introduced:1'}),
        ("findCards", {"query": 'deck:"Boot Camp::Interview::Coding" note:exec-cell-v1 -is:new -is:suspended prop:ivl<7'}),
        ("findCards", {"query": f"{base} is:due"}),
        ("cardsInfo", {"cards": [seen]}),                  # its learning step is not due yet
        ("findCards", {"query": f"{base} is:new -is:suspended"}),
        ("cardsInfo", {"cards": news}),                    # their Source (the order of notebooks)
        ("cardsInfo", {"cards": news}), ("notesInfo", {"notes": [n - 1 for n in news]}),   # the hold
        ("cardsInfo", {"cards": news}), ("notesInfo", {"notes": [n - 1 for n in news]}),   # exercises first
        ("cardsInfo", {"cards": [news[0]]}), ("notesInfo", {"notes": [news[0] - 1]}),
        ("findCards", {"query": f"{base} is:new -is:suspended"}),
        ("cardsInfo", {"cards": [news[0]]}),
        ("cardsInfo", {"cards": [news[0]]}), ("notesInfo", {"notes": [news[0] - 1]}),
    ]


def test_the_wip_limit_stops_new_cards(wire, capsys, monkeypatch):
    for i in range(15):
        cid = wire.note("dsa", cell_fields(front=f"Old {i}."))
        wire.make_review(cid)
        wire.cards[cid]["due"] = wire.today() + 2
    for i in range(3):
        wire.note("dsa", cell_fields(front=f"New {i}."), tags=["nb::char-test/01"])
    monkeypatch.setattr(card_hold, "released", lambda key: True)
    cell_cards.start(new={"dsa": 2}, kinds=["dsa"])
    assert capsys.readouterr().out == (
        "DSA: no new to come today (15 still settling, limit 15)\n\n"
        "Not yet seen: DSA 3 (today's new cards included).\n\n"
        "No dsa cards due. start(new=5) pulls in new ones.\n")


def test_wip_cap_lines():
    unsettled = {"DSA": 14, "ML": 0, "Lean": 20}
    shown = {"DSA": 2, "ML": 3, "Lean": 0}
    assert drill_core.wip_cap([("dsa", 5), ("code", 0), ("ml", 3), ("lean", 4)],
                              unsettled=unsettled.__getitem__, shown_today=shown.__getitem__) == (
        [("dsa", 1), ("code", 0), ("ml", 0), ("lean", 0)],
        ["DSA: 1 new to come today (2 of 5 already shown; 14 still settling, limit 15)",
         "ML: no new to come today (3 of 3 already shown)",
         "Lean: no new to come today (20 still settling, limit 15)"])

    def down(name):
        raise OSError("down")
    assert drill_core.wip_cap([("dsa", 5)], unsettled=down, shown_today=down) == ([("dsa", 5)], [])


def day_file(wire, tmp_path, monkeypatch, text):
    """Today's day file, where today is the fake clock's day (date.today() reads time.time)."""
    import datetime
    monkeypatch.setattr(paths, "day_file_root", lambda: tmp_path)
    d = datetime.date.today()
    assert d == datetime.date(2026, 12, 23)
    path = tmp_path / f"{d.year}" / f"{d.month:02d}" / f"{d.day:02d}.md"
    path.parent.mkdir(parents=True)
    path.write_text(text)
    return path


def test_start_today_takes_the_day_files_numbers(wire, capsys, monkeypatch, tmp_path):
    day_file(wire, tmp_path, monkeypatch,
             "## Givens\n\n- [ ] Anki review:\n  - [ ] Tensors: 1 + 0\n  - [ ] DSA: 1 + 1\n  - [ ] ML: 0 + 0\n")
    due_dsa = wire.note("dsa", cell_fields(front="Due DSA."))
    wire.make_review(due_dsa)
    due_code = wire.note("code", code_fields(front="Due code."))
    wire.make_review(due_code)
    new_dsa = wire.note("dsa", cell_fields(front="New DSA."), tags=["nb::char-test/01"])
    monkeypatch.setattr(card_hold, "released", lambda key: True)
    random.seed(7)
    cell_cards.start_today()
    assert capsys.readouterr().out == (
        "Not yet seen: Tensors 0 · Lean 0 · DSA 1 · ML 0 · Shaders 0 · Rust 0 · Math 0 (today's new cards included).\n\n"
        "New DSA.\n(2 more after this. Write it in a %%submit cell.)\n")
    assert [c.card_id for _, c in cell_cards.SESSION._core.queue] == [due_code, due_dsa]
    finds = [p["query"] for a, p in wire.calls if a == "findCards"]
    assert finds == [
        'deck:"Boot Camp::Interview::Coding" note:exec-cell-v1 introduced:1',
        'deck:"Boot Camp::Interview::Coding" note:exec-cell-v1 -is:new -is:suspended prop:ivl<7',
        "note:exec-python-v1 tag:exec::python is:due",
        '"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell is:due',
        '"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell is:new -is:suspended',
        '"deck:Boot Camp::ML" note:exec-cell-v1 tag:exec::cell is:due',
        '"deck:Boot Camp::Graphics" note:exec-cell-v1 tag:exec::wgsl is:due',
        '"deck:Boot Camp::Rust" note:exec-cell-v1 tag:exec::rust is:due',
        "note:exec-python-v1 tag:exec::python is:new -is:suspended",
        "note:exec-lean-v1 is:new -is:suspended",
        '"deck:Boot Camp::Interview::Coding" note:exec-cell-v1 tag:exec::cell is:new -is:suspended',
        '"deck:Boot Camp::ML" note:exec-cell-v1 tag:exec::cell is:new -is:suspended',
        '"deck:Boot Camp::Graphics" note:exec-cell-v1 tag:exec::wgsl is:new -is:suspended',
        '"deck:Boot Camp::Rust" note:exec-cell-v1 tag:exec::rust is:new -is:suspended',
        '"deck:Boot Camp::Math" note:exec-cell-v1 tag:exec::math is:new -is:suspended',
    ]
    assert new_dsa == cell_cards.SESSION.review.card.card_id


def test_start_today_without_numbers(wire, capsys, monkeypatch, tmp_path):
    monkeypatch.setattr(paths, "day_file_root", lambda: tmp_path)
    cell_cards.start_today()
    assert capsys.readouterr().out == (
        "No card numbers in today's day file (standup writes them), so only due cards come up.\n\n"
        "Not yet seen: Tensors 0 · Lean 0 · DSA 0 · ML 0 · Shaders 0 · Rust 0 · Math 0 (today's new cards included).\n\n"
        # NOTE: the hint names "code", the engine's key, where he types "tensors".
        'No code or lean or dsa or ml or shader or rust or math cards due. '
        'start(new=5, kinds=["code", "lean", "dsa", "ml", "shader", "rust", "math"]) pulls in new ones.\n')


def test_a_pass_ticks_the_day_file(capsys, monkeypatch, tmp_path):
    import datetime
    import time
    # The log's `at` reads the real clock and the day file's date the fake one: here they agree.
    wire = Wire(now=float(int(time.time()))).install(monkeypatch)
    d = datetime.date.today()
    path = tmp_path / f"{d.year}" / f"{d.month:02d}" / f"{d.day:02d}.md"   # card_ticks.ROOT is tmp_path (conftest)
    path.parent.mkdir(parents=True)
    path.write_text("## Givens\n\n- [ ] Anki review:\n  - [ ] DSA: 1 + 0\n")
    cell_start(wire, capsys, "dsa", n=1)
    run(CELL_RIGHT)
    assert path.read_text() == "## Givens\n\n- [x] Anki review:\n  - [x] DSA: 1 + 0, 1 done\n"


# =====================================================================================
# The kinds' public surface
# =====================================================================================

LEAN = {"Front": encode("Prove it.\n\nn : MyNat\n⊢ n + 0 = n"), "Kind": "step", "Context": encode("n : ℕ"),
        "Goal": encode("n + 0 = n"), "Target": encode("[]"), "Answer": encode("rw [add_zero]"), "After": "add_zero",
        "Notes": encode("A note."),
        "Variants": encode('[{"front": "Lean V1.", "context": "m : ℕ", "goal": "m + 0 = m", "target": [], "answer": "rw [add_zero]"}]')}
RUST = cell_fields(front="Write `first`.", setup="struct S;", solution="fn first(v: &[i32]) -> i32 { v[0] }",
                   tests="// pass\nfn main() { assert_eq!(first(&[1, 2]), 1); }", notes="Borrow.",
                   variants=[{"front": "Rust V1.", "setup": "", "solution": "fn a() {}", "tests": "// pass\nfn main() { a(); }"}])
SHADER = cell_fields(front="Paint it red.", setup="", solution="fn shade(pos: vec2f) -> vec3f { return vec3f(1.0, 0.0, 0.0); }",
                     tests="4 4", notes="Red.")
MATH = cell_fields(front="What is sec(pi/3)?", setup="", solution="2", tests='{"check": "value", "ask": "sec(pi/3)"}',
                   notes="Cosine.", variants=[{"front": "What is csc(pi/6)?", "solution": "2",
                                               "tests": '{"check": "value", "ask": "csc(pi/6)"}'}])
CELL = cell_fields(front="Sum the list.", notes="Use sum.",
                   variants=[{"front": "Total `total(temps)` of temps.", "setup": "temps = [1, 2]", "tests": "assert total(temps) == 3"}])
CODE = code_fields(notes="Two rows.", variants=[{"front": "ys: As three rows of two.", "setup": "import numpy as np\nys = np.arange(6)",
                                                 "answer": "ys.reshape(3, 2)"}])
FIELDS = {"code": CODE, "dsa": CELL, "ml": CELL, "math": MATH, "rust": RUST, "shader": SHADER, "lean": LEAN}

SURFACE = {   # key: (class, log_name, rules, preformatted, strip_answer, intro(3))
    "code": ("CodeKind", "code", "code", False, True, f"3 code card(s). {CODE_COMMANDS}."),
    "lean": ("LeanKind", "lean", "lean", True, False,
             f"3 Lean card(s). A step is one tactic; a proof is as many lines as you like, ended by a line with just '.'. {COMMANDS}."),
    "dsa": ("CellKind", "cell", "dsa", False, True, f"3 dsa card(s). {COMMANDS}."),
    "ml": ("CellKind", "ml-cell", "ml", False, True, f"3 ml card(s). {COMMANDS}."),
    "shader": ("ShaderKind", "shader", "shader", False, True, f"3 shader card(s). {COMMANDS}."),
    "rust": ("RustKind", "rust", "rust", False, True, f"3 rust card(s). {COMMANDS}."),
    "math": ("MathKind", "math", "math", False, True, f"3 math card(s). {COMMANDS}."),
}


def test_the_kinds_in_order():
    assert drill_core.KEYS == ("code", "lean", "dsa", "ml", "shader", "rust", "math")
    assert drill_core.SHOWN_KEYS == ("tensors", "lean", "dsa", "ml", "shader", "rust", "math")
    assert drill_core.ALIAS == {"tensors": "code"}
    assert exec_cards.INPUT_KINDS == ("code", "lean", "math")
    assert cell_cards.ALL == drill_core.KEYS


@pytest.mark.parametrize("key", drill_core.KEYS)
def test_kind_surface(key, wire):
    k = drill_core.kind(key)
    cls, log_name, rules, pre, strip, intro = SURFACE[key]
    assert (type(k).__name__, k.key, k.log_name, k.rules, k.preformatted, k.strip_answer) == (cls, key, log_name, rules, pre, strip)
    assert k.commands == (CODE_COMMANDS if key == "code" else COMMANDS)
    # NOTE: Lean's intro names the kind "Lean"; every other kind uses its lowercase key ("dsa card(s)").
    assert k.intro(3) == intro
    wire.make_review(wire.note(key, FIELDS[key]))
    wire.note(key, {**FIELDS[key], "Front": "New."})
    wire.note(key, {**FIELDS[key], "Front": "Suspended."}, suspended=True)
    wire.calls.clear()
    assert k.unseen() == 1
    assert wire.calls[-1][0] == "findCards" and wire.calls[-1][1]["query"].endswith(" is:new -is:suspended")


@pytest.fixture
def no_toolchains(monkeypatch, tmp_path):
    """No lean, no rustc and no wgpu, whatever this machine has (nothing is faked to be there)."""
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("RUSTC", raising=False)
    monkeypatch.setitem(sys.modules, "wgpu", None)
    monkeypatch.delitem(sys.modules, "gpu", raising=False)


def test_unavailable_texts(no_toolchains):
    assert {key: drill_core.kind(key).unavailable() for key in drill_core.KEYS} == {
        "code": "", "dsa": "", "ml": "", "math": "",
        "lean": "lean isn't installed",
        "rust": "rustc isn't installed or can't be found",
        "shader": "wgpu isn't installed (wgpu)",
    }


@pytest.mark.parametrize("key,line", [
    ("rust", "Rust cards skipped: rustc isn't installed or can't be found (1 left due)."),
    ("shader", "Shader cards skipped: wgpu isn't installed (wgpu) (1 left due)."),
    ("lean", "Lean cards skipped: lean isn't installed (1 left due)."),
])
def test_an_unavailable_kind_is_skipped_and_left_due(wire, capsys, monkeypatch, no_toolchains, key, line):
    # conftest keeps Lean cards out of the drill; this one asks the fake Anki for them as the drill does.
    monkeypatch.setattr(exec_cards, "due_lean_cards", lambda new=0: lean_cards.due_lean_cards(new))
    wire.make_review(wire.note(key, FIELDS[key]))
    cell_cards.start(kinds=[key])
    label = {"rust": "Rust", "shader": "Shaders", "lean": "Lean"}[key]
    assert capsys.readouterr().out == f"{line}\nNot yet seen: {label} 0 (today's new cards included).\n\n"
    assert cell_cards.SESSION.review is None and "answerCards" not in wire.actions()


def built(wire, monkeypatch, key):
    monkeypatch.setattr(math_cards.MathKind, "due", MATH_DUE)
    wire.make_review(wire.note(key, FIELDS[key]))
    k = drill_core.kind(key)
    (card,) = lean_cards.due_lean_cards() if key == "lean" else k.due()
    return k, card


TEXTS = {   # key: (front, answer_text == reference_text, explain_parts)
    "code": ("xs holds 0..5. As two rows of three.", "xs.reshape(2, 3)",
             ("xs holds 0..5. As two rows of three.", "xs.reshape(2, 3)", "Two rows.", "import numpy as np\nxs = np.arange(6)")),
    "dsa": ("Sum the list.", "def total(xs):\n    return sum(xs)",
            ("Sum the list.", "def total(xs):\n    return sum(xs)", "Use sum.", "nums = [3, 1, 4]")),
    "ml": ("Sum the list.", "def total(xs):\n    return sum(xs)",
           ("Sum the list.", "def total(xs):\n    return sum(xs)", "Use sum.", "nums = [3, 1, 4]")),
    "math": ("What is sec(pi/3)?", "2", ("What is sec(pi/3)?", "2", "Cosine.", "")),
    "rust": ("Write `first`.\n\nGiven, already in your file:\n\n```rust\nstruct S;\n```", "fn first(v: &[i32]) -> i32 { v[0] }",
             ("Write `first`.", "fn first(v: &[i32]) -> i32 { v[0] }", "Borrow.", "struct S;")),
    "shader": ("Paint it red.", "fn shade(pos: vec2f) -> vec3f { return vec3f(1.0, 0.0, 0.0); }",
               ("Paint it red.", "fn shade(pos: vec2f) -> vec3f { return vec3f(1.0, 0.0, 0.0); }", "Red.", "")),
    # NOTE: Lean's front() says ℕ for MyNat, but explain_parts gives the explainer the stored front.
    "lean": ("Prove it.\n\nn : ℕ\n⊢ n + 0 = n", "rw [add_zero]", ("Prove it.\n\nn : MyNat\n⊢ n + 0 = n", "rw [add_zero]", "A note.", "")),
}


@pytest.mark.parametrize("key", drill_core.KEYS)
def test_kind_texts_of_a_card_from_anki(wire, monkeypatch, key):
    k, card = built(wire, monkeypatch, key)
    front, answer, parts = TEXTS[key]
    assert card.card_id == C1
    assert k.front(card) == front
    assert k.answer_text(card) == answer and k.reference_text(card) == answer
    assert k.explain_parts(card) == parts
    assert k.is_multiline(card) is (key in ("rust", "shader"))
    assert k.prompt(card) == "  > " and k.pass_line(drill_core.Verdict("passed", "read as: 2")) == ("read as: 2" if key == "math" else "")


PRESENTED = {   # key: (front shown for seeds 0..3, the `variant` attribute it carries, the log's variant)
    "code": (["ys: As three rows of two.", *["xs holds 0..5. As two rows of three."] * 3], [1, 0, 0, 0], [1, 0, 0, 0]),
    "dsa": (["Total `total(temps)` of temps.", *["Sum the list."] * 3], [1, None, None, None], [1, 0, 0, 0]),
    "ml": (["Total `total(temps)` of temps.", *["Sum the list."] * 3], [1, None, None, None], [1, 0, 0, 0]),
    # PINNED BUG: math, rust and lean variants carry no `variant`, so the log says null for them.
    "math": (["What is csc(pi/6)?", *["What is sec(pi/3)?"] * 3], [None] * 4, [None, 0, 0, 0]),
    "rust": (["Rust V1.", *[TEXTS["rust"][0]] * 3], [None] * 4, [None, 0, 0, 0]),
    "lean": (["Lean V1.", *[TEXTS["lean"][0]] * 3], [None] * 4, [None, 0, 0, 0]),
}


@pytest.mark.parametrize("key", list(PRESENTED))
def test_present_with_a_seeded_rng(wire, monkeypatch, key):
    k, card = built(wire, monkeypatch, key)
    shown = [k.present(card, random.Random(seed)) for seed in range(4)]
    fronts, attrs, logged = PRESENTED[key]
    assert [k.front(s) for s in shown] == fronts
    assert [getattr(s, "variant", None) for s in shown] == attrs
    assert [drill_core.variant_shown(card, s) for s in shown] == logged


def test_present_of_a_cell_variant_renames_the_reference(wire, monkeypatch):
    k, card = built(wire, monkeypatch, "dsa")
    shown = k.present(card, random.Random(0))
    assert (shown.setup, shown.tests, shown.solution) == ("temps = [1, 2]", "assert total(temps) == 3",
                                                          "def total(temps):\n    return sum(temps)")


def test_present_of_a_shader_without_a_gpu_is_a_broken_card(wire, monkeypatch, no_toolchains):
    k, card = built(wire, monkeypatch, "shader")
    with pytest.raises(drill_core.BrokenCard) as e:
        k.present(card, random.Random(0))
    assert str(e.value) == f"Card {C1}: its reference shader doesn't render (import of wgpu halted; None in sys.modules)"


def test_lean_under_front_and_prompts(wire, monkeypatch):
    k, card = built(wire, monkeypatch, "lean")
    assert k.under_front(card).startswith("You have\nTactics:  rfl, rw, repeat, nth_rewrite\n")
    assert k.prompt(card) == "  > " and k.is_multiline(card) is False
    assert k.same_text("rw  [add_zero] ", card) is True and k.same_text("rw [add_succ]", card) is False


# =====================================================================================
# plan() and kind(): names and errors
# =====================================================================================


def test_plan_takes_the_alias_once_each_and_a_mapping():
    assert drill_core.plan("tensors", 2, make=lambda k: k) == [("code", 2)]
    assert drill_core.plan(["dsa", "dsa", "ml"], {"dsa": 1}, make=lambda k: k) == [("dsa", 1), ("ml", 0)]
    # NOTE: a count for a kind not asked for is accepted and dropped without a word.
    assert drill_core.plan(["dsa"], {"tensors": 3}, make=lambda k: k) == [("dsa", 0)]
    assert [type(k).__name__ for k, _ in drill_core.plan(["tensors", "math"])] == ["CodeKind", "MathKind"]


def test_the_two_unknown_kind_errors():
    with pytest.raises(ValueError) as e:
        drill_core.plan(["nope"])
    assert str(e.value) == "No card kind named 'nope'. The kinds are: tensors, lean, dsa, ml, shader, rust, math."
    with pytest.raises(ValueError) as e:
        drill_core.plan("dsa", {"bogus": 1})
    assert str(e.value) == "No card kind named 'bogus'. The kinds are: tensors, lean, dsa, ml, shader, rust, math."
    # NOTE: kind() refuses the alias plan() takes, and lists the engine's keys ("code") instead of "tensors".
    with pytest.raises(ValueError) as e:
        drill_core.kind("tensors")
    assert str(e.value) == "No card kind named 'tensors'. The kinds are: code, lean, dsa, ml, shader, rust, math."
