"""Rust cards: he writes Rust, and rustc checks it (tools/rust_checks.py, the same rules as the
Rust notebooks' %%rust cells).

The cards use the cell cards' note type (exec-cell-v1), with their own tag and deck:

    Front      the task, in the small Markdown the cell cards use; any code to fix is in it.
    Setup      Rust the card gives (types, helpers), or nothing. Shown under the question and
               put after his answer.
    Solution   the reference.
    Tests      what is checked, in the text form tools/rust_checks.py reads: `// pass` and
               `// fail: why` callers, or `// stdout` for a whole program, plus optional
               `// keep:` and `// forbid:` lines.
    Variants   optional JSON list of {front, setup, solution, tests}: other instances, each
               with its own reference.

Drilled in cells (tools/drill.ipynb), the `rust` kind. A miss that is only a parse error or a
name typed wrong is logged as a typing slip, as on the Python cards; a borrow or lifetime error
is a real miss. No card asks what a program prints or which error rustc gives.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace

import exec_cards
import rust_checks
import rust_run
import scale
from drill_core import BrokenCard, Kind, Verdict

MODEL = "exec-cell-v1"
RUST_TAG = "exec::rust"
RUST_DECK = "Boot Camp::Rust"
SLIP = "SyntaxError"
VARIANT_NEEDS = {"front", "solution", "tests"}
BASE = f'"deck:{RUST_DECK}" note:{MODEL} tag:{RUST_TAG}'


@dataclass
class RustCard:
    card_id: int
    front: str
    setup: str = field(repr=False)
    solution: str = field(repr=False)
    tests: str = field(repr=False)
    notes: str = field(repr=False)
    variants: list = field(default_factory=list, repr=False)
    rating: int | None = None


def check(card, answer: str) -> Verdict:
    try:
        spec = rust_checks.parse(card.tests)
    except ValueError as e:
        return Verdict("undecided", f"Card {card.card_id}: {e}")
    r = rust_checks.check(spec, answer, card.setup)
    if r.undecided:
        return Verdict("undecided", r.undecided)
    if r.hint is None:
        return Verdict("passed")
    return Verdict("failed", r.hint, log=SLIP if r.slip else None)


def reference_problem(d: dict) -> str:
    """Why a card's (or variant's) reference doesn't pass its own checks, or ""."""
    try:
        spec = rust_checks.parse(d.get("tests") or "")
    except ValueError as e:
        return str(e)
    r = rust_checks.check(spec, d.get("solution") or "", d.get("setup") or "")
    if r.undecided:
        return f"the reference couldn't be checked ({r.undecided})"
    return "" if r.hint is None else f"the reference fails: {r.hint}"


def _variants(card_id: int, raw: str) -> list:
    if not raw:
        return []
    try:
        vs = json.loads(raw)
    except ValueError:
        print(f"Card {card_id}: its Variants field isn't valid JSON; drilling it without variants.")
        return []
    return [v for v in vs if isinstance(v, dict) and VARIANT_NEEDS <= v.keys()] if isinstance(vs, list) else []


def _ratings(infos: list) -> dict:
    notes = [c["note"] for c in infos if "note" in c]
    if not notes:
        return {}
    try:
        return {n["noteId"]: scale.from_tags(n.get("tags", [])) for n in exec_cards.anki("notesInfo", notes=notes) if n}
    except Exception:
        return {}


class RustKind(Kind):
    """Rust cards, checked by rustc."""
    key = log_name = rules = "rust"

    def due(self, new: int = 0) -> list:
        ids = exec_cards.due_now(BASE)
        if new:
            ids += exec_cards.released(exec_cards.new_ids(BASE), self.key)[:new]
        if not ids:
            return []
        infos = exec_cards.anki("cardsInfo", cards=ids)
        ratings = _ratings(infos)
        out = []
        for c in infos:
            f = {k: exec_cards.decode(v["value"]) for k, v in c["fields"].items()}
            out.append(RustCard(c["cardId"], f["Front"], f.get("Setup", ""), f["Solution"], f["Tests"], f.get("Notes", ""),
                                _variants(c["cardId"], f.get("Variants", "")), ratings.get(c.get("note"))))
        return out

    def unseen(self) -> int:
        return len(exec_cards.new_ids(BASE))

    def unavailable(self) -> str:
        return "" if rust_run.rustc() else "rustc isn't installed or can't be found"

    def present(self, card, rng):
        v = rng.choice([None, *card.variants])
        shown = card if v is None else replace(card, front=v["front"], setup=v.get("setup", ""),
                                               solution=v["solution"], tests=v["tests"])
        try:
            rust_checks.parse(shown.tests)
        except ValueError as e:
            raise BrokenCard(f"Card {card.card_id}: {e}") from None
        return shown

    def front(self, card) -> str:
        given = card.setup.strip()
        return card.front if not given else f"{card.front}\n\nGiven, already in your file:\n\n```rust\n{given}\n```"

    def is_multiline(self, card) -> bool:
        return True

    def check(self, card, answer: str) -> Verdict:
        return check(card, answer)

    def answer_text(self, card) -> str:
        return card.solution

    def explain_parts(self, card) -> tuple[str, str, str, str]:
        return card.front, card.solution, card.notes, card.setup
