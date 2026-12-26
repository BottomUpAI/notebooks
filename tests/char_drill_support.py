"""Helpers for tests/test_characterization_drill.py: a FakeAnki that also records each request's
timeout and can press Stop inside answerCards, synthetic notes in every kind's real field layout,
and readers for the drill logs (as tests/conftest.py redirects them) with the clock-dependent
values checked and taken out.

Everything here talks to the drill through the wire (anki_connect.request) only."""

from __future__ import annotations

import json
import re

import card_times
import drill_core
from code_checks import encode
from fake_anki import STEP, FakeAnki

CODE_FIELDS = ["Front", "Setup", "Answer", "Compare", "Notes", "Source", "Variants"]
CELL_FIELDS = ["Front", "Setup", "Solution", "Tests", "Notes", "Source", "Variants"]   # exec-cell-v1
LEAN_FIELDS = ["Front", "Kind", "Context", "Goal", "Target", "Answer", "After", "Notes", "Source", "Variants"]

DECKS = {"code": "Boot Camp::Tensors", "dsa": "Boot Camp::Interview::Coding", "ml": "Boot Camp::ML",
         "math": "Boot Camp::Math", "rust": "Boot Camp::Rust", "shader": "Boot Camp::Graphics",
         "lean": "Boot Camp::Formal"}
TAGS = {"code": "exec::python", "dsa": "exec::cell", "ml": "exec::cell", "math": "exec::math",
        "rust": "exec::rust", "shader": "exec::wgsl", "lean": "exec::lean"}
MODELS = {"code": "exec-python-v1", "lean": "exec-lean-v1"}


class Wire(FakeAnki):
    """FakeAnki plus: `timeouts` (one per request, in order), `stop` ("before"/"after" presses Stop
    on the next answerCards, before or after Anki took it), `refuse` (answerCards answers [False])."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.timeouts: list = []
        self.stop = ""
        self.refuse = False

    def request(self, action, params=None, timeout=None):
        self.timeouts.append(timeout)
        return super().request(action, params, timeout)

    def on_answerCards(self, answers):
        if self.stop == "before":
            self.stop = ""
            raise KeyboardInterrupt
        if self.refuse:
            return [False for _ in answers]
        took = super().on_answerCards(answers)
        if self.stop == "after":
            self.stop = ""
            raise KeyboardInterrupt
        return took

    # ----- seeding -----

    def note(self, key: str, fields: dict, tags=(), suspended=False) -> int:
        """Add one note of a kind in its real layout; returns its card id."""
        layout = CODE_FIELDS if key == "code" else LEAN_FIELDS if key == "lean" else CELL_FIELDS
        full = {f: fields.get(f, "") for f in layout}
        nid = self.add_note(MODELS.get(key, "exec-cell-v1"), DECKS[key], full, [TAGS[key], *tags], suspended)
        return self.notes[nid]["cards"][0]

    def make_review(self, cid: int, days_overdue: int = 0, ivl: int = 3):
        self.cards[cid].update(type=2, queue=2, ivl=ivl, factor=2500, reps=3, due=self.today() - days_overdue)

    def make_learning(self, cid: int, in_seconds: float):
        self.cards[cid].update(type=1, queue=1, reps=1, due=int(self.now + in_seconds))

    def actions(self) -> list[str]:
        return [a for a, _ in self.calls]


def code_fields(front="xs holds 0..5. As two rows of three.", setup="import numpy as np\nxs = np.arange(6)",
                answer="xs.reshape(2, 3)", notes="", variants=None, compare="") -> dict:
    return {"Front": encode(front), "Setup": encode(setup), "Answer": encode(answer), "Compare": compare,
            "Notes": encode(notes), "Variants": encode(json.dumps(variants)) if variants else ""}


CELL_SETUP = "nums = [3, 1, 4]"
CELL_TESTS = "assert total(nums) == 8\n\nassert total([]) == 0"
CELL_SOLUTION = "def total(xs):\n    return sum(xs)"
CELL_RIGHT = "def total(xs):\n    t = 0\n    for x in xs:\n        t += x\n    return t"
CELL_WRONG = "def total(xs):\n    return 0"
CELL_TYPO = "def total(xs):\n    return summ(xs)"


def cell_fields(front="Sum the list.", setup=CELL_SETUP, solution=CELL_SOLUTION, tests=CELL_TESTS,
                notes="", variants=None, source="") -> dict:
    return {"Front": encode(front), "Setup": encode(setup), "Solution": encode(solution), "Tests": encode(tests),
            "Notes": encode(notes), "Source": encode(source),
            "Variants": encode(json.dumps(variants)) if variants else ""}


# ----- the logs -----

ISO = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d([+-]\d\d:\d\d)?$")


def _clean(row: dict) -> dict:
    """The row with `at`, `seconds` and `session` checked for shape and replaced by markers."""
    row = dict(row)
    if "at" in row:
        assert ISO.match(row["at"]), row["at"]
        row["at"] = "<at>"
    if "seconds" in row:
        assert row["seconds"] is None or isinstance(row["seconds"], (int, float)), row["seconds"]
        row["seconds"] = "<s>" if row["seconds"] is not None else None
    if "session" in row:
        assert re.fullmatch(r"[0-9a-f]{12}", row["session"]), row["session"]
        row["session"] = "<session>"
    if row.get("host") == drill_core.HOST:
        row["host"] = "<host>"
    return row


def graded_rows() -> list[dict]:
    return [_clean(r) for r in card_times.read(card_times.LOG)]


def skip_rows() -> list[dict]:
    return [_clean(r) for r in card_times.read(card_times.SKIPS)]


def raw_graded() -> list[dict]:
    return card_times.read(card_times.LOG)


def raw_skips() -> list[dict]:
    return card_times.read(card_times.SKIPS)


def reader(lines):
    """A scripted `read` for exec_cards.input_round: each prompt takes the next line; it records
    the prompts it was given."""
    it = iter(lines)
    prompts = []

    def read(prompt=""):
        prompts.append(prompt)
        return next(it)
    read.prompts = prompts
    return read

