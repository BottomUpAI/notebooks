# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "einops", "matplotlib", "torch", "anthropic"]
# ///
"""The input-box drill: type an answer, see it checked, and the grade goes to Anki.

This is one of two front ends over the drill engine (tools/drill_core.py), which holds
the rules of a review. The other is the %%submit cell (tools/cell_cards.py). This one
runs two kinds, in this order (INPUT_KINDS):

  code    One-line Python on the `exec-python-v1` note type (tag `exec::python`). It
          runs the card's Setup, then your expression and the card's Answer in the
          same namespace, and compares the values (not the text). On a miss it shows
          the shape at each step of what you typed (tools/tensor_view.py), and in
          Jupyter draws those steps beside the target. "i" shows the card's inputs.
          A card may hold variants (rewordings with their own inputs and answer, in
          its Variants field): each review shows the card or one of them, and the
          stored card is the one graded. tools/add_code_cards.py adds these cards.
  lean    Natural Number Game steps and proofs (exec-lean-v1), checked by running your
          answer through lean (tools/lean_check.py). A step shows a goal and the goal
          to reach; type one tactic, and any tactic that gets there counts. A proof is
          typed over several lines, ended by a line with just ".". Only the game's
          tactics and the lemmas unlocked at that level are accepted. If lean isn't
          installed the cards are left due.

The same keys on both kinds:
  ?        give up: Again. It shows the answer, and you then type it.
  ??       "?" plus an explanation from Claude (Sonnet), in terms you already have; then the screen clears and
           you answer from memory, with a follow-up explanation per miss, until you get
           it right once (":skip" moves on; the grade is Again either way).
  s        skip: the card stays due and nothing is logged.
  i        code cards only: show the inputs the card's Setup built (shapes and values;
           grids in Jupyter). Free: nothing is checked or graded.
  = expr   code cards only: scratch. Runs the expression on the card's inputs and shows
           its steps, without checking it against the answer. Free, like "i".
These are commands at a card's first prompt. While you retype an answer ("Now type it", or
from memory after "??") they are checked as answers; there, ":skip" moves on.
  q        quit: the card in front of you stays due.
Right first try -> Good, right after a miss -> Again. An answer that can't run as typed (it
doesn't parse, or a name isn't defined) isn't counted: fix it and go on. `return <expression>` is read as the expression. A check that couldn't finish leaves
the card due. The API key for "??" comes from the environment or the private folder's .env.

Run in a terminal:   uv run tools/exec_cards.py [--kinds code,lean] [--new N | --new lean=2,code=5]
                                                [--dry-run] [--no-lean]
Run in Jupyter:      drill(new=5) or drill(new={"code": 3, "lean": 2}); adds the pictures and
                     rendered questions. The daily drill is tools/drill.ipynb (%%submit cells).

Card formats, and which kind runs where, are in docs/decks.md.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import uuid
from dataclasses import dataclass, field, replace

import random

import anki_connect
import card_markup
import card_times
import card_ticks
import explainer
import drill_core
import tensor_view
from drill_core import BrokenCard, Kind, Review, Verdict as Outcome, block, indented, undecided_line
from claude_client import GraderError

MODEL = "exec-python-v1"
TAG = "exec::python"
GOOD, HARD, AGAIN = 3, 2, 1
LEADING_RETURN = re.compile(r"^\s*return\s+(?=\S)")   # `return x @ W.T + b` on a one-line card


# ---------- Anki ----------


TIMEOUT = 30     # seconds: a hung Anki raises instead of needing Stop (a timed-out request is never resent)


def anki(action: str, **params):
    reply = anki_connect.request(action, params, timeout=TIMEOUT)
    if reply["error"]:
        raise RuntimeError(f"AnkiConnect {action}: {reply['error']}")
    return reply["result"]


def due_now(query: str) -> list:
    """The cards matching `query` that are due now, in Anki's order. Anki's `is:due` also matches
    learning cards due within its learn-ahead limit (20 minutes), so a rerun of the drill showed a
    card at its 10-minute step at once and a second pass graduated it (230 times before Dec 18).
    Those wait until their time."""
    ids = anki("findCards", query=f"{query} is:due")
    if not ids:
        return []
    now = time.time()
    early = {c["cardId"] for c in anki("cardsInfo", cards=ids) if _learning_later(c, now)}
    return [i for i in ids if i not in early]


def new_ids(query: str) -> list:
    """The never-shown cards matching `query`. Anki's `is:new` matches suspended cards too; those stay out."""
    return anki("findCards", query=f"{query} is:new -is:suspended")


def _learning_later(info: dict, now: float) -> bool:
    """A card in an intraday learning step that isn't due yet. For those Anki's `due` is epoch seconds."""
    due = info.get("due")
    return info.get("queue") == 1 and isinstance(due, (int, float)) and due > now


def not_due_reason(card_id: int) -> str:
    """Why a card in the queue shouldn't be shown now, or "" when it may (or when Anki can't say).
    Asked just before a card is shown: it may have been graded since the queue was built."""
    try:
        (info,) = anki("cardsInfo", cards=[card_id])
        queue, due = info.get("queue"), info.get("due")
        if _learning_later(info, time.time()):
            return f"isn't due yet (back {when(-(due - time.time()))})"
        if isinstance(queue, int) and queue < 0:
            return "is suspended or buried now"
        if queue in (2, 3) and not anki("findCards", query=f"cid:{card_id} is:due"):
            return "isn't due anymore (it was reviewed since the drill started)"
    except Exception:      # can't ask: show it, as before
        return ""
    return ""


def add_notes(notes: list[dict]) -> list:
    """Add notes the way the adders do, one id per note (None for one not added). Anki's `addNotes`
    refuses the whole batch if any note is a duplicate of one already in Anki anywhere (same note
    type and first field), so a rerun of an adder failed outright. Each note is asked about first
    (`canAddNotesWithErrorDetail`); a duplicate, in Anki or earlier in this batch, is skipped with a
    line saying so, and the rest are added. Any other refusal (a missing note type, an empty first
    field) adds nothing and raises, as `addNotes` did. If Anki can't answer the question (an older
    AnkiConnect), the batch goes in as before; an unreachable Anki raises OSError as before."""
    def first(note):
        fields = note.get("fields", {})
        return fields.get("Front") or next(iter(fields.values()), "")

    try:
        verdicts = anki("canAddNotesWithErrorDetail", notes=notes)
        if len(verdicts) != len(notes):
            raise ValueError("one verdict per note")
    except OSError:
        raise
    except Exception:          # an older AnkiConnect, or a fake: add as before
        verdicts = [{"canAdd": True}] * len(notes)
    other = [(v.get("error") or "refused", first(n)) for n, v in zip(notes, verdicts)
             if not v.get("canAdd") and "duplicate" not in str(v.get("error", ""))]
    if other:
        raise RuntimeError("Anki refuses these notes, so nothing was added: "
                           + "; ".join(f"{why}: {decode(front)[:60]}" for why, front in other))
    ok, seen = [], set()
    for note, v in zip(notes, verdicts):
        key = (note.get("modelName"), first(note))
        why = (v.get("error") if not v.get("canAdd") else "it is a duplicate of a card earlier in this file" if key in seen else "")
        seen.add(key)
        ok.append(not why)
        if why:
            front = decode(first(note)).splitlines()
            print(f"Skipped, Anki says {why}: {(front or [''])[0][:90]}")
    keep = [n for n, can in zip(notes, ok) if can]
    added = iter(anki("addNotes", notes=keep) if keep else [])
    return [next(added, None) if can else None for can in ok]


def decode(field: str) -> str:
    """Anki stores fields as HTML; turn one back into plain source code."""
    s = re.sub(r"<br\s*/?>|</div>|</p>", "\n", field)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).replace("\xa0", " ").strip()


def unmath(text: str) -> str:
    """A question or note as plain text: \\(k\\) reads as k where nothing renders math."""
    return re.sub(r"\\\((.+?)\\\)", r"\1", text)


@dataclass
class Card:
    card_id: int
    front: str
    setup: str
    answer: str
    compare: str
    notes: str
    front_html: str = ""     # Front and Notes as Anki stores them, for the notebook to render
    notes_html: str = ""     # (written in the Markdown of tools/card_markup.py)
    # Rewordings, each {front, setup, answer} plus optional alts and compare; one review shows the
    # card or one of them (CodeKind.present). Hidden from repr: Jupyter displays return values.
    variants: list = field(default_factory=list, repr=False)
    alts: list = field(default_factory=list, repr=False)   # other right answers; only a variant carries them here


def due_cards(new: int = 0) -> list[Card]:
    ids = due_now(f'note:{MODEL} tag:{TAG}')
    if new:
        ids += released(new_ids(f'note:{MODEL} tag:{TAG}'), "code")[:new]
    if not ids:
        return []
    out = []
    for c in anki("cardsInfo", cards=ids):
        f = {k: decode(v["value"]) for k, v in c["fields"].items()}
        out.append(Card(c["cardId"], unmath(f["Front"]), f["Setup"], f["Answer"],
                        f["Compare"].lower(), unmath(f["Notes"]),
                        c["fields"]["Front"]["value"], c["fields"]["Notes"]["value"],
                        _variants(c["cardId"], f.get("Variants", ""))))
    return out


def _variants(card_id: int, raw: str) -> list:
    """Parse a Variants field (a JSON list of {front, setup, answer}, with optional alts and
    compare). A bad one is ignored with one warning line, never fatal."""
    if not raw:
        return []
    try:
        vs = json.loads(raw)
    except ValueError:
        print(f"Card {card_id}: its Variants field isn't valid JSON; drilling it without variants.")
        return []
    if not isinstance(vs, list) or not all(
            isinstance(v, dict) and all(isinstance(v.get(k), str) for k in ("front", "setup", "answer"))
            for v in vs):
        print(f"Card {card_id}: its Variants field isn't a list of {{front, setup, answer}}; "
              "drilling it without variants.")
        return []
    return vs


def as_variant(card: Card, v: dict) -> Card:
    """The card as one of its variants: the variant's question, inputs, answer and compare mode,
    with the stored card's id (the one Anki grades) and notes."""
    front_html = card_markup.to_html(v["front"])
    return replace(card, front=unmath(decode(front_html)), front_html=front_html, setup=v["setup"],
                   answer=v["answer"], alts=list(v.get("alts") or []), compare=str(v.get("compare") or "").lower())


def released(new_ids: list, kind: str) -> list:
    """The new cards that may be shown: those whose notebook is finished and not stale (tools/card_hold.py).
    Says in one line what is held back."""
    if not new_ids:
        return []
    import card_hold

    free, held = hold(new_ids)
    if held:
        print(card_hold.held_line(kind, held))
    return free


def hold(new_ids: list) -> tuple[list, "Counter"]:
    """(the new cards that may be shown, in the order given; how many wait on each notebook), by the
    cards' `nb::` tags (tools/card_hold.py). A card Anki says nothing about has no notebook, and waits."""
    import card_hold

    tags = tags_of(new_ids)
    return card_hold.split(new_ids, lambda cid: tags.get(cid, []), card_hold.released)


def tags_of(card_ids: list) -> dict:
    """Each card's tags, by card id (tags live on notes). A card Anki says nothing about is left out."""
    note_of = {c["cardId"]: c["note"] for c in anki("cardsInfo", cards=card_ids) if "note" in c}
    notes = sorted(set(note_of.values()))
    tags = {n["noteId"]: n["tags"] for n in (anki("notesInfo", notes=notes) if notes else []) if n}
    return {cid: tags[note] for cid, note in note_of.items() if note in tags}


# ---------- Running and checking ----------


EINOPS = ("einsum", "rearrange", "reduce", "repeat")   # usable on every one-line card, imported by it or not


def namespace(card: Card) -> dict:
    """Run the card's setup. Torch answers to both `t` and `torch`, whichever the setup imported, and
    the einops functions are there on every card (his call, Dec 25, 2026). A name the card defines wins."""
    import einops
    ns: dict = {}
    exec(card.setup, ns)
    for name in EINOPS:
        ns.setdefault(name, getattr(einops, name))
    for have, want in (("t", "torch"), ("torch", "t")):
        if getattr(ns.get(have), "__name__", None) == "torch":
            ns.setdefault(want, ns[have])
    return ns


def evaluate(expr: str, ns: dict):
    """Evaluate an expression in a copy of the setup namespace."""
    return eval(expr, dict(ns))


def plain(x):
    """Torch tensors (even ones that need grad) as NumPy; everything else unchanged."""
    if hasattr(x, "detach") and hasattr(x, "cpu"):
        return x.detach().cpu().numpy()
    return x


def _kind_of(x) -> tuple:
    """What sort of value x is, for comparing answers: a tensor (on its device), an ndarray, a number
    (Python's or NumPy's), a bool, a tuple (a torch.Size is one), a list, or its type. A tensor's dtype
    is left to the "dtype" compare mode: several cards take an int and a float answer alike."""
    import numbers

    import numpy as np

    if hasattr(x, "detach") and hasattr(x, "dtype") and hasattr(x, "device"):
        return ("tensor", x.device.type)
    if isinstance(x, np.ndarray):
        return ("ndarray",)
    if isinstance(x, (bool, np.bool_)):
        return ("bool",)
    if isinstance(x, numbers.Number):
        return ("number",)
    if isinstance(x, tuple):
        return ("tuple",)
    if isinstance(x, list):
        return ("list",)
    return (type(x).__name__,)


def same_kind(mine, target) -> bool:
    """Whether two values are the same sort of thing, item by item inside tuples and lists. Without
    this, a card asking for a NumPy array, a list, a float or a tuple of tensors passed with its
    input handed back unchanged (8 cards until Dec 18, 2026)."""
    if _kind_of(mine) != _kind_of(target):
        return False
    if isinstance(target, (tuple, list)):
        return len(mine) == len(target) and all(same_kind(m, t) for m, t in zip(mine, target))
    return True


def _is_module(x) -> bool:
    return hasattr(x, "state_dict") and hasattr(x, "training") and hasattr(x, "modules")


def _same_module(mine, target) -> bool:
    """Two modules are the same when they have the same type, the same train/eval mode in every
    submodule, and the same parameters and buffers. They are never the same object: the card's
    answer and his run in different namespaces (card 1795012527526, model.eval(), until Dec 18)."""
    if not (_is_module(mine) and _is_module(target)) or type(mine) is not type(target):
        return False
    if [m.training for m in mine.modules()] != [m.training for m in target.modules()]:
        return False
    a, b = mine.state_dict(), target.state_dict()
    return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)


def same(mine, target, mode: str = "") -> bool:
    import numpy as np

    if _is_module(mine) or _is_module(target):
        return _same_module(mine, target)
    if mode == "unpack":     # `a, b, c = ___`: whatever unpacks into the same items is right
        try:
            mine, target = list(mine), list(target)
        except TypeError:
            return False
        return len(mine) == len(target) and all(same(m, t) for m, t in zip(mine, target))
    if mode in ("", "dtype") and not same_kind(mine, target):   # allclose and shape compare numbers and shapes only
        return False
    mine, target = plain(mine), plain(target)
    if mode == "shape":
        return np.shape(mine) == np.shape(target)
    try:
        a, b = np.asarray(mine), np.asarray(target)
    except Exception:
        return mine == target
    if a.shape != b.shape:
        return False
    if mode == "allclose":
        return bool(np.allclose(a, b))
    if mode == "dtype" and a.dtype != b.dtype:
        return False
    return bool(np.array_equal(a, b))


def kind_name(x) -> str:
    """A value's sort in words: "a torch.float32 tensor on cpu", "a NumPy array", "a tuple"."""
    k = _kind_of(x)
    if k[0] == "tensor":
        return f"a {str(x.dtype).removeprefix('torch.')} tensor on {k[1]}"
    return {"ndarray": "a NumPy array", "number": "a number", "bool": "a bool", "tuple": "a tuple",
            "list": "a list"}.get(k[0], f"a {k[0]}")


def _kind_line(mine, target) -> str:
    """How two values' sorts differ, or "" when they are the same sort."""
    if _kind_of(mine) != _kind_of(target):
        return f"{kind_name(mine)}, want {kind_name(target)}"
    if isinstance(target, (tuple, list)) and len(mine) == len(target):
        for i, (m, t) in enumerate(zip(mine, target)):
            if not same_kind(m, t):
                return f"item {i} is {kind_name(m)}, want {kind_name(t)} (counting from 0)"
    return ""


def diagnose(mine, target) -> str:
    """One line on how a wrong value differs from the target."""
    import numpy as np

    if _is_module(mine) and _is_module(target):
        return "a different module (its type, its train/eval mode or its parameters)"
    said = _kind_line(mine, target)
    if said:
        return said

    try:
        a, b = np.asarray(plain(mine)), np.asarray(plain(target))
        if a.dtype == object or b.dtype == object:
            raise ValueError("not a plain array")
    except Exception:   # ragged or mixed, like (3, (2, 4)): compare it as the Python value it is
        return _diagnose_value(mine, target)
    if a.shape != b.shape:
        if a.size == b.size:
            return f"shape {a.shape}, want {b.shape} (same number of elements, different layout)"
        return f"shape {a.shape}, want {b.shape} ({a.size} elements, want {b.size})"
    if a.dtype != b.dtype and np.array_equal(a, b):
        return f"right values, but dtype {a.dtype}, want {b.dtype}"
    if a.size and np.array_equal(np.sort(a, axis=None), np.sort(b, axis=None)):
        return f"right shape {a.shape} and the same values, in the wrong places"
    return f"right shape {a.shape}, different values"


def _diagnose_value(mine, target) -> str:
    """How a wrong answer differs when the target isn't an array: its type, its length, or which items."""
    if type(mine) is not type(target):
        return f"a {type(mine).__name__}, want a {type(target).__name__}"
    if isinstance(target, (tuple, list)):
        if len(mine) != len(target):
            return f"{len(mine)} items, want {len(target)}"
        wrong = [str(i) for i, (m, t) in enumerate(zip(mine, target)) if not same(m, t)]
        return f"right length, but item {' and '.join(wrong)} is off (counting from 0)"
    return "a different value"


@dataclass
class Miss:
    """What a failed code answer leaves to show: the two values, and the steps that ran."""
    mine: object = None
    target: object = None
    steps: list = None        # tensor_view steps: all of them, or the ones before it raised
    wrong: bool = False       # it ran and gave the wrong value (not an error)


def indented_lines(lines: list[str], by: int = 4) -> list[str]:
    return [" " * by + line for line in lines]


def np_ndim(x) -> int:
    """Dimensions of a value, or 99 for what isn't a plain array (so nothing draws it as a grid)."""
    import numpy as np

    try:
        a = np.asarray(plain(x))
    except Exception:
        return 99
    return 99 if a.dtype == object else a.ndim


def in_jupyter() -> bool:
    return "ipykernel" in sys.modules


def show_html(markup: str) -> None:
    """Render a card's stored HTML (code, bold, italic, \\( math \\)) in the notebook."""
    from IPython.display import HTML, display

    display(HTML(f'<div style="font-size: 1.1em; line-height: 1.6">{markup}</div>'))


def show_pair(mine, target) -> None:
    """In Jupyter, draw yours beside the target as images or heatmaps."""
    if not in_jupyter():
        return
    import numpy as np
    import matplotlib.pyplot as plt

    def as_image(x):
        x = np.asarray(plain(x), dtype=float)
        if x.ndim == 3 and x.shape[-1] in (3, 4):      # h w c
            pass
        elif x.ndim == 3 and x.shape[0] in (3, 4):     # c h w
            x = np.moveaxis(x, 0, -1)
        elif x.ndim == 1:
            x = x[None, :]
        elif x.ndim == 0 or x.ndim > 2:   # a scalar or a big tensor: nothing to draw
            return None
        lo, hi = np.nanmin(x), np.nanmax(x)
        return (x - lo) / (hi - lo) if hi > lo else x * 0

    try:
        pair = [as_image(mine), as_image(target)]
    except (TypeError, ValueError):   # not numeric, or ragged
        return
    if any(p is None or p.size == 0 for p in pair):
        return
    fig, axes = plt.subplots(1, 2, figsize=(9, 3))
    for ax, img, title in zip(axes, pair, ["yours", "target"]):
        ax.imshow(img, cmap=None if img.ndim == 3 else "viridis", interpolation="nearest")
        ax.set_title(f"{title} {np.shape(img)}")
        ax.set_xticks([]); ax.set_yticks([])
    plt.show()


def matched(typed: str, card) -> str:
    """Which accepted answer a passing expression is, by its text with the spaces taken out: "answer"
    (the card's or the variant's own), "alt-N" (the variant's Nth alt, from 1) or "other" (right by
    value, in his own words). The stored card keeps no alts (add_code_cards.py checks them and drops
    them), so on the card as stored an alt counts as "other"."""
    def bare(text: str) -> str:
        return "".join(text.split())
    if bare(typed) == bare(card.answer):
        return "answer"
    for i, alt in enumerate(card.alts, 1):
        if bare(typed) == bare(alt):
            return f"alt-{i}"
    return "other"


class CodeKind(Kind):
    """One-line Python expressions (einops, torch, numpy), compared by value."""
    key = log_name = rules = "code"
    commands = ("Type an expression; 'i' shows the inputs, '= expr' tries one without answering, "
                "'?' shows the answer and has you type it, '??' explains it too (both Again), 's' skips, 'q' quits")

    def due(self, new: int = 0) -> list:
        return due_cards(new)

    def unseen(self) -> int:
        return len(new_ids(f"note:{MODEL} tag:{TAG}"))

    def intro(self, n: int) -> str:
        return f"{n} code card(s). {self.commands}."

    def show(self, head: str, card) -> None:
        """In the notebook the question is rendered (bold, italic, code, math); elsewhere, plain."""
        if in_jupyter() and card.front_html:
            show_html(f"<b>{head}</b> {card.front_html}")
        else:
            super().show(head, card)

    def show_notes(self, card, before: str = "") -> None:
        if in_jupyter() and card.notes_html:
            if before:
                print(before)
            show_html(card.notes_html)
        else:
            super().show_notes(card, before)

    def present(self, card, rng):
        """The card or one of its variants, with the value its answer gives."""
        v = rng.choice([None, *card.variants]) if card.variants else None
        shown = replace(card) if v is None else as_variant(card, v)
        shown.variant = 0 if v is None else card.variants.index(v) + 1    # for the drill log (drill_core.Review)
        try:
            target = evaluate(shown.answer, namespace(shown))
        except Exception as e:
            raise BrokenCard(f"This card's Setup or Answer doesn't run ({e!r})") from e
        shown.target = target
        return shown

    def check(self, card, answer: str) -> Outcome:
        # A cell card's last line is `return <expression>`, and in a mixed drill that habit
        # carries over. It is the right answer in the wrong wrapper, so it is read as the
        # expression, and a line says so (his call, Dec 6).
        bare = LEADING_RETURN.sub("", answer, count=1)
        if bare != answer:
            print("(Read as the expression after `return`: these cards take the bare expression.)")
            answer = bare
        try:
            mine = evaluate(answer, namespace(card))  # fresh inputs each try
        except Exception as e:
            name = type(e).__name__
            if name in card_times.SLIPS:
                return Outcome("typo", f"{name}: {e}", log=name)
            return Outcome("failed", f"{name}: {e}", detail=Miss(steps=self._steps(card, answer)), log=name)
        if same(mine, card.target, card.compare):
            return Outcome("passed", matched=matched(answer, card))
        return Outcome("failed", diagnose(mine, card.target),
                       detail=Miss(mine, card.target, self._steps(card, answer), wrong=True), log="")

    def _steps(self, card, expr: str) -> list:
        """The shape at each step of an expression, on the card's inputs; if it raises, the steps
        that ran first. Never raises itself: a trace that can't be made is no trace."""
        try:
            return tensor_view.trace(expr, namespace(card))[0]
        except Exception:
            return []

    def miss_line(self, v: Outcome) -> str:
        m = v.detail
        line = f"Not quite: {v.message}" if m.wrong else v.message
        if len(m.steps) < (2 if m.wrong else 1):       # one step is the result, which the line names
            return line
        return "\n".join([line] + indented_lines(tensor_view.lines(m.steps), 2))

    def on_miss(self, card, v: Outcome) -> None:
        if not in_jupyter():
            return
        m = v.detail
        if not m.wrong:                                           # it raised: the steps that ran
            tensor_view.draw(m.steps)
        elif all(np_ndim(x) <= 2 for x in (m.mine, m.target)):    # his steps, then the target
            tensor_view.draw(m.steps + [tensor_view.Step("target", m.target)])
        else:                                                     # image-shaped: the pair as images
            tensor_view.draw(m.steps[:-1])
            show_pair(m.mine, m.target)

    def aside(self, card, typed: str) -> bool:
        """'i' shows the inputs, unless the card has an input called i. '= expr' is scratch: it
        runs the expression and shows its steps, and never says whether it matches."""
        if typed.startswith("="):
            steps, error = tensor_view.trace(typed[1:], namespace(card))
            print("\n".join(indented_lines(tensor_view.lines(steps, values=not in_jupyter()))
                            + ([f"    {error}"] if error else [])))
            if in_jupyter():
                tensor_view.draw(steps)
            return True
        if typed != "i":
            return False
        ns = namespace(card)
        if "i" in ns:
            return False
        steps = tensor_view.inputs(ns)
        if not steps:
            print("    This card's Setup builds no inputs: everything it gives you is in the question.")
            return True
        print("\n".join(indented_lines(tensor_view.lines(steps, values=not in_jupyter()))))
        if in_jupyter():
            tensor_view.draw(steps)
        return True

    def show_reference(self, card) -> None:
        super().show_reference(card)
        steps = self._steps(card, card.answer)
        if len(steps) > 1:
            print("\n".join(indented_lines(tensor_view.lines(steps))))
            if in_jupyter():
                tensor_view.draw(steps)


# ---------- The input box ----------


def read_answer(kind: Kind, card, read) -> str | None:
    """One line, or for a multi-line card lines until one that is just ".". None means quit.
    A first line of ?, ??, s or :command comes back as typed."""
    prompt = kind.prompt(card)
    first = read(prompt).rstrip()
    word = first.strip()
    if word == "q":
        return None
    if not kind.is_multiline(card) or word in ("?", "??", "s") or word.startswith(":"):
        return word
    lines = [first]
    while lines[-1].strip() != ".":
        lines.append(read(prompt).rstrip())
    text = "\n".join(lines[:-1])
    return text.strip() if kind.strip_answer else text


def not_yet(message: str) -> str:
    return block("Not yet", message)


def _type_it_out(kind: Kind, review: Review, read) -> str:
    """After '?' shows the answer, he types a right answer before the card moves on (his call, Nov 19:
    typing it is more engagement than reading it). Any answer that passes counts. The grade is Again
    whatever happens here, and tries here aren't logged as misses. Returns "done", or "quit" on 'q'."""
    print("  Now type it.")
    while True:
        typed = read_answer(kind, review.shown, read)
        if typed is None:
            return "quit"
        if not typed.strip():
            continue
        v = review.answer(typed)
        if v.state == "partial":
            print(indented(kind.partial_line(v)))
            continue
        if v.state == "typo":
            print(indented(kind.typo_line(v)))
            continue
        if v.state != "failed":      # passed, or a check that couldn't finish
            return "done"
        print(not_yet(v.message))


def _relearn(kind: Kind, review: Review, head: str, read) -> str:
    front, answer, notes, setup = kind.explain_parts(review.shown)

    def check(typed: str) -> tuple[bool, str]:
        v = kind.check(review.shown, typed)
        if v.state == "undecided":
            raise GraderError(v.message)
        return v.passed, kind.partial_line(v) if v.state == "partial" else v.message

    return explainer.relearn(kind.rules, front, answer, notes, review.last, setup,
                             read=lambda: read_answer(kind, review.shown, read), check=check,
                             show_front=lambda: kind.show(head, review.shown))


def input_round(kind: Kind, cards: list, dry_run: bool, tally: dict, *, read=None, rng=random) -> bool:
    """Drill one kind's cards in the input box. Returns True if he quit.

    The rules are the review's (tools/drill_core.py); this reads lines and prints. '?' gives up,
    '??' explains, 's' skips, 'q' quits. A grade is sent as soon as it is decided.
    """
    read = read or (lambda prompt="": input(prompt))   # looked up now: tests replace builtins.input
    print(kind.intro(len(cards)) + "\n")
    session = uuid.uuid4().hex[:12]
    for i, card in enumerate(cards, 1):
        head = f"[{i}/{len(cards)}]"
        try:
            shown = kind.present(card, rng)
        except BrokenCard as e:
            kind.show(head, card)
            print(f"  {e}; skipping it.\n")
            continue
        kind.show(head, shown)
        review = Review(kind, card, shown, dry_run=dry_run, tally=tally)
        review.facts.update(session=session, position=i, queue=len(cards), front_end="terminal")
        while True:
            typed = read_answer(kind, shown, read)
            if typed is None:
                review.abandon()     # quit with no grade: one line in the skip log, "abandoned"
                return True
            if typed == "s":
                review.skip()
                print()
                break
            if typed.startswith(":"):
                print(f"  Commands: {kind.commands}")
                continue
            if kind.aside(shown, typed):
                continue
            if typed in ("?", "??"):
                kind.show_reference(shown)
                if typed == "??":
                    review.explain()
                else:
                    review.give_up()
                quit_ = typed == "?" and review.owed and _type_it_out(kind, review, read) == "quit"
                review.send()
                if quit_ or (typed == "??" and _relearn(kind, review, head, read) == "quit"):
                    return True
                break
            if not typed.strip():
                continue
            v = review.answer(typed)
            if v.state == "undecided":
                print(f"  {undecided_line(v.message)}\n")
                break
            if v.state == "partial":
                print(indented(kind.partial_line(v)))
                continue
            if v.state == "typo":
                print(indented(kind.typo_line(v)))
                continue
            if v.passed:
                kind.show_notes(shown, "  Right.")
                if kind.pass_line(v):
                    print(indented(kind.pass_line(v)))
                if not kind.same_text(typed, shown):
                    print(block("Card's version", kind.reference_text(shown)))
                review.send()
                break
            print(indented(kind.miss_line(v)))
            kind.on_miss(shown, v)
    return False


# ---------- The drill ----------


def due_lean_cards(new: int = 0) -> list:
    import lean_cards
    return lean_cards.due_lean_cards(new)


INPUT_KINDS = ("code", "lean", "math")   # the kinds the input box runs, in the order it runs them
CELL_NOTEBOOKS = {"dsa": "tools/drill.ipynb", "ml": "tools/drill.ipynb"}


def drill(new=0, dry_run: bool = False, lean: bool = True, *, kinds=None) -> None:
    """Drill the due cards in the input box.

    kinds   which kinds to run, from INPUT_KINDS; None means all of them, minus Lean if
            the older lean= switch turns it off.
    new     how many new cards to pull in: a number (that many of each kind) or a mapping
            such as {"code": 5, "lean": 2} (a kind left out gets none).
    """
    if kinds is None:
        kinds = [k for k in INPUT_KINDS if lean or k != "lean"]
    try:
        wanted = drill_core.plan(kinds, new, make=lambda key: key)
    except ValueError as e:
        print(e)
        return
    elsewhere = [f"{key} cards run in {CELL_NOTEBOOKS[key]}." for key, _ in wanted if key in CELL_NOTEBOOKS]
    if elsewhere:
        print("\n".join(elsewhere))
        return
    try:
        anki_connect.pin()                        # one Anki for the whole drill
    except OSError:
        print("Anki isn't reachable — is it open with AnkiConnect?")
        return
    wanted, capped = drill_core.wip_cap(wanted)   # the work-in-progress limit (tools/wip.py)
    if capped:
        print("\n".join(capped) + "\n")

    def make(key: str) -> Kind:
        if key == "code":
            return CodeKind()
        if key == "math":
            import math_cards
            return math_cards.MathKind()
        import lean_cards
        return lean_cards.LeanKind()

    rounds, skipped = [], False
    for key, n in sorted(wanted, key=lambda pair: INPUT_KINDS.index(pair[0])):
        kind = make(key)
        cards = kind.due(n)
        why = kind.unavailable() if cards else ""
        if why:
            print(f"{key.capitalize()} cards skipped: {why} ({len(cards)} left due).\n")
            skipped = True
        elif cards:
            rounds.append((kind, cards))
    if not rounds:
        if not skipped:
            print("Nothing due. Pass new=N to pull in new cards.")
        return
    tally = {GOOD: 0, HARD: 0, AGAIN: 0}
    for kind, cards in rounds:
        if input_round(kind, cards, dry_run, tally):
            break
    _finish(tally)


def _grade(card, ease: int, dry_run: bool, tally: dict, kind: str = "code", quiet: bool = False) -> None:
    """quiet: say nothing when it works (the cell drill sends a held grade while the next card is up;
    it said when the card comes back at the pass, from next_due)."""
    tally[ease] += 1
    label = {GOOD: "Good", HARD: "Hard", AGAIN: "Again"}[ease]
    if not dry_run:
        try:
            _send_answer(card, ease)
        except (RuntimeError, OSError) as e:  # OSError: Anki closed (URLError)
            if "full-sync direction" in str(e):     # lefford halted: a grade made elsewhere now could be lost
                print(f"  → {label}, not recorded: Anki on lefford is waiting for a full-sync decision. The card "
                      "stays due and comes up again; please don't grade it on the Mac or the phone meanwhile.\n")
            elif _timed_out(e):
                print(f"  → {label}, but Anki didn't answer within {TIMEOUT} s, so it may have reached Anki. "
                      f"Check card {card.card_id} there before grading it by hand.\n")
            else:
                print(f"  → {label}, but not recorded in Anki ({e}). Grade it there by hand.\n")
            return
        _record(card, ease, kind)
    if quiet:
        return
    back = "" if dry_run else when(_interval(card))
    print(f"  → {label}{', back ' + back if back else ''}{' (dry run, not sent)' if dry_run else ''}\n")


def _record(card, ease: int, kind: str) -> None:
    """Log a grade Anki has taken and tick the day file. Never raises: the grade is in Anki, and an
    error here must not make it look unsent (it would be sent again)."""
    try:
        card_times.graded(card, ease, kind)
        card_ticks.update()
    except Exception as e:
        print(f"  (The grade is in Anki, but the drill log or the day file wasn't updated: {e!r}.)")


def _timed_out(e: BaseException) -> bool:
    return isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError)


def landed(card, since: float) -> bool | None:
    """Whether Anki holds a review of the card made since `since` (epoch seconds, when an interrupted
    send began): True, False, or None when Anki can't be asked. A few seconds' slack covers the two
    machines' clocks; the card's review before this one is at least a learning step older (due_now)."""
    try:
        reviews = anki("getReviewsOfCards", cards=[card.card_id])
        rows = reviews.get(str(card.card_id), reviews.get(card.card_id, []))
        return any(r["id"] / 1000 >= since - 5 for r in rows)
    except Exception:
        return None


def settle_interrupted(card, ease: int, landed: bool | None, tally: dict, kind: str = "code") -> None:
    """An interrupted send that reached Anki is counted and logged as graded; one whose fate Anki
    can't tell is never sent again, and he is told to look."""
    label = {GOOD: "Good", HARD: "Hard", AGAIN: "Again"}[ease]
    if landed:
        tally[ease] += 1
        _record(card, ease, kind)
        print(f"  → {label} (it reached Anki before the Stop)\n")
    else:
        print(f"  → {label}: can't tell whether it reached Anki before the Stop, so it isn't sent again. "
              f"Please check card {card.card_id} in Anki.\n")


def when(interval) -> str:
    """Anki's interval for a card as words: "in 10 minutes", "tomorrow", "in 4 days". Anki gives
    days as a positive number and a learning step as negative seconds; "" when there is none."""
    if not isinstance(interval, (int, float)) or interval == 0:
        return ""
    if interval > 0:
        return "tomorrow" if interval == 1 else f"in {int(interval)} days"
    seconds = -interval
    if seconds < 2 * 3600:
        minutes = max(1, round(seconds / 60))
        return f"in {minutes} minute{'' if minutes == 1 else 's'}"
    return f"in {round(seconds / 3600)} hours"


def interval_from_anki(card):
    """The interval Anki has just given a card, or None if it can't be asked."""
    try:
        return anki("getIntervals", cards=[card.card_id])[0]
    except Exception:      # a courtesy line: never a reason for a grade to look unsent
        return None


_interval = interval_from_anki     # tests replace this, so a suite run never asks Anki

_UNITS = {"s": "second", "m": "minute", "h": "hour", "d": "day", "mo": "month", "y": "year"}
_BUTTON = re.compile(r"(<?)([\d.]+)(mo|[smhdy])$")


def when_button(text: str) -> str:
    """What Anki writes over an answer button ("<10m", "1d", "25d", "1.1mo") as words: "in under
    10 minutes", "tomorrow", "in 25 days", "in 1.1 months". "" for anything else."""
    text = "".join(ch for ch in text if ch not in "\u2068\u2069" and not ch.isspace())   # Anki wraps the number in direction marks
    m = _BUTTON.match(text)
    if not m:
        return ""
    under, n, unit = m.groups()
    if (n, unit, under) == ("1", "d", ""):
        return "tomorrow"
    return f"in {'under ' if under else ''}{n} {_UNITS[unit]}{'' if n == '1' else 's'}"


def next_due_from_anki(card, ease: int) -> str:
    """When Anki would bring the card back for this grade, asked before the grade is sent; "" if it can't say."""
    try:
        return when_button(anki("cardsInfo", cards=[card.card_id])[0]["nextReviews"][ease - 1])
    except Exception:      # a courtesy: never a reason for a pass to look like anything else
        return ""


next_due = next_due_from_anki      # tests replace this too


def _send_answer(card: Card, ease: int) -> None:
    answer = [{"cardId": card.card_id, "ease": ease}]
    try:
        took = anki("answerCards", answers=answer)
    except RuntimeError as e:
        # While Anki's own review screen is open it holds the study queue and
        # refuses answers for any card but its current one. Leave the reviewer
        # for the deck list, then try once more.
        if "not at top of queue" not in str(e):
            raise
        anki("guiDeckBrowser")
        took = anki("answerCards", answers=answer)
    # AnkiConnect answers [False], with no error, for a card this collection doesn't hold.
    if not (isinstance(took, list) and took and all(took)):
        raise RuntimeError(f"card {card.card_id} isn't in this Anki's collection")


def _finish(tally: dict) -> None:
    print(f"Done: {tally[GOOD]} good, {tally[HARD]} hard, {tally[AGAIN]} again.")


def parse_new(text: str):
    """--new 5 (that many of each kind) or --new lean=2,code=5 (per kind)."""
    if text.strip().isdigit():
        return int(text)
    out = {}
    for part in text.split(","):
        key, sep, n = part.partition("=")
        if not sep or not n.strip().isdigit():
            raise ValueError(f"--new wants a number, or kind=number pairs like lean=2,code=5 (got {text!r})")
        out[key.strip()] = int(n)
    return out


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--new", type=parse_new, default=0, metavar="N",
                   help="also pull in up to N new cards of each kind, or per kind: lean=2,code=5")
    p.add_argument("--kinds", type=lambda text: [k.strip() for k in text.split(",") if k.strip()],
                   help=f"which kinds to drill, comma-separated, from: {', '.join(INPUT_KINDS)} (default: all)")
    p.add_argument("--dry-run", action="store_true", help="don't send grades to Anki")
    p.add_argument("--no-lean", action="store_true", help="skip Lean cards")
    return p.parse_args(argv)


if __name__ == "__main__":
    a = parse_args()
    drill(a.new, a.dry_run, lean=not a.no_lean, kinds=a.kinds)
