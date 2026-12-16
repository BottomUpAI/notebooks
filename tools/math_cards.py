"""Math cards: he types one expression in plain math notation, and tools/math_check.py checks it
(equal to the reference, then in the form the card asks for).

The cards use the cell cards' note type (exec-cell-v1), with their own tag and deck:

    Front      the question, in the small Markdown the cell cards use.
    Solution   the reference expression.
    Tests      the spec, as JSON (see math_check.Spec): the check, the question's `ask`, form rules.
    Variants   optional JSON list of {front, solution, tests}: other instances. Or
               {"family": "<name>"}: a generated family (tools/math_families.py), each showing a
               fresh instance of it, built when the card is presented.

Drilled in cells (tools/drill.ipynb) and in the terminal, the `math` kind. A parse error is logged
as a typing slip; a misreading (`1/2x` for `1/(2x)`) is a real miss, and the answer says how it was read.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field, replace

import exec_cards
import math_check
import scale
from drill_core import BrokenCard, Kind, Verdict

MODEL = "exec-cell-v1"
MATH_TAG = "exec::math"
MATH_DECK = "Boot Camp::Math"
SLIP = "SyntaxError"
VARIANT_NEEDS = {"front", "solution", "tests"}
BASE = f'"deck:{MATH_DECK}" note:{MODEL} tag:{MATH_TAG}'
TIME_LIMIT = 5.0   # seconds a check may take; past it the answer is undecided, never a frozen drill


@dataclass
class MathCard:
    card_id: int
    front: str
    solution: str = field(repr=False)
    tests: str = field(repr=False)
    notes: str = field(repr=False)
    variants: list = field(default_factory=list, repr=False)
    family: str = ""
    rating: int | None = None
    axes: dict = field(default_factory=dict, repr=False)   # what a family instance varied, for family_log
    plain: str = field(default="", repr=False)   # a family instance's front without LaTeX, for the terminal


def _timed(spec, answer: str, expected: str):
    """math_check.check in a worker thread (a signal alarm only works in the main thread, and a
    Jupyter kernel isn't one). A check that overruns is abandoned; None means it timed out."""
    box: dict = {}

    def work():
        try:
            box["result"] = math_check.check(spec, answer, expected)
        except BaseException as e:   # reported below, not lost in the thread
            box["error"] = e

    t = threading.Thread(target=work, daemon=True)
    t.start()
    t.join(TIME_LIMIT)
    if t.is_alive():
        return None
    if "error" in box:
        raise box["error"]
    return box["result"]


def check(card, answer: str) -> Verdict:
    try:
        spec = math_check.spec_from_json(card.tests)
    except ValueError as e:
        return Verdict("undecided", f"Card {card.card_id}: {e}")
    try:
        r = _timed(spec, answer, card.solution)
    except Exception as e:   # SymPy overflowing on e^(e^(e^(e^10))), a reference that doesn't parse
        return Verdict("undecided", f"the check broke on this one ({type(e).__name__}): it isn't graded")
    if r is None:
        return Verdict("undecided", f"checking took longer than {TIME_LIMIT:g} seconds")
    if r.undecided:
        return Verdict("undecided", r.hint or "")
    reading = f"read as: {r.read}" if r.read else ""
    if r.ok:
        return Verdict("passed", reading)
    message = "\n".join(p for p in (reading, r.hint) if p)
    return Verdict("failed", message, log=SLIP if r.slip else None)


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


def _family(raw: str) -> str:
    """A Variants field holding {"family": name} names a generated family instead of rewordings."""
    try:
        spec = json.loads(raw) if raw else None
    except ValueError:
        return ""
    return str(spec.get("family", "")) if isinstance(spec, dict) else ""


class MathKind(Kind):
    """Math cards, checked by tools/math_check.py."""
    key = log_name = rules = "math"
    lowerable = False   # the form rules already judged the answer's form

    def due(self, new: int = 0) -> list:
        ids = exec_cards.anki("findCards", query=f"{BASE} is:due")
        if new:
            ids += exec_cards.released(exec_cards.anki("findCards", query=f"{BASE} is:new"), self.key)[:new]
        if not ids:
            return []
        infos = exec_cards.anki("cardsInfo", cards=ids)
        ratings = _ratings(infos)
        out = []
        for c in infos:
            f = {k: exec_cards.decode(v["value"]) for k, v in c["fields"].items()}
            raw = f.get("Variants", "")
            family = _family(raw)
            out.append(MathCard(c["cardId"], f["Front"], f["Solution"], f["Tests"], f.get("Notes", ""),
                                [] if family else _variants(c["cardId"], raw), family, ratings.get(c.get("note"))))
        return out

    def unseen(self) -> int:
        return len(exec_cards.anki("findCards", query=f"{BASE} is:new"))

    def present(self, card, rng):
        if card.family:
            import math_families   # only a family card needs it
            try:
                inst = math_families.instance(card.family, rng)
            except Exception as e:
                raise BrokenCard(f"Card {card.card_id}: family {card.family!r}: {e}") from None
            shown = replace(card, front=inst["front"], solution=inst["solution"], tests=inst["tests"],
                            axes=inst["axes"], plain=inst.get("plain", ""))
        else:
            v = rng.choice([None, *card.variants])
            shown = card if v is None else replace(card, front=v["front"], solution=v["solution"], tests=v["tests"])
        try:
            math_check.spec_from_json(shown.tests)
        except ValueError as e:
            raise BrokenCard(f"Card {card.card_id}: {e}") from None
        return shown

    def show(self, head: str, card) -> None:
        """The terminal's question: a family's plain front, since LaTeX isn't typeset there."""
        print(f"{head} {card.plain or card.front}")

    def is_multiline(self, card) -> bool:
        return False

    def check(self, card, answer: str) -> Verdict:
        return check(card, answer)

    def answer_text(self, card) -> str:
        return card.solution

    def pass_line(self, v: Verdict) -> str:
        return v.message

    def explain_parts(self, card) -> tuple[str, str, str, str]:
        return card.front, card.solution, card.notes, ""
