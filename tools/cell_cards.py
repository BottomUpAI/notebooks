"""Cell cards: the %%submit front end of the drill, graded into Anki.

The rules of a review (how a grade is decided, what giving up and explaining do,
what is logged) are in tools/drill_core.py and are the same ones the input box
uses (tools/exec_cards.py). This module prints, takes %%submit cells, and holds the
grade until next_card().

It runs every kind (CELL_KINDS), one at a time or all mixed together (tools/drill.ipynb):
    code   one-line expressions (tools/exec_cards.py). A pass sends its grade and shows
           the next card at once; a cell holding `i` shows the inputs, and `= expr` tries
           an expression without answering.
    dsa    multi-line code cards on the `exec-cell-v1` note type (tag `exec::cell`):
           a prompt, plus hidden Setup, a reference Solution and Tests
           (blank-line-separated cases; see tools/code_checks.py).
    ml     the same note type in the deck Boot Camp::ML.
    lean   Natural Number Game steps and proofs (tools/lean_cards.py).
    shader WGSL shaders, rendered on the GPU and compared with the card's picture
           (tools/shader_cards.py).

In a notebook:
    %run bootstrap.py
    start()                        # DSA cards; start(new=5) pulls in new ones
    start(deck=ML_DECK)            # ML cards (the same as kinds=["ml"])
    start(kinds=["lean"])          # Lean cards
    start(new={"dsa": 5, "lean": 2}, kinds=["dsa", "lean"])
    start(new={"tensors": 3, "lean": 2, "dsa": 3}, kinds=ALL, mix=True)   # every kind, shuffled together

    %%submit
    def solve(...):      # your answer; checked against the hidden tests, or by lean
        ...

    give_up()            # Again, and shows the reference
    eli5()               # give_up() plus an ELI5 explanation; after a pass, explains and keeps the grade
    lower()              # after a pass: one step down (e.g. it wasn't idiomatic)
    skip()               # leave this card due and show the next; refused once it has a grade
    next_card()          # sends the grade to Anki and shows the next card

Grades: pass on the first submit -> Good, after a failed submit -> Again, gave up -> Again.
A submit that can't run as typed (it doesn't parse, or a name isn't defined) isn't counted: fix it and go on. You can lower a grade, never raise it. Nothing reaches Anki
until you move on, so you can still lower it after seeing the reference.
"""

from __future__ import annotations

import atexit
import json
import random
import re
from collections import Counter
from dataclasses import dataclass, field, replace

import card_links
import drill_core
import dsa_spec
import exec_cards
import family_log
import scale
from card_families import FAMILIES
from code_checks import check, mark, typo
from drill_core import Kind, Verdict, undecided_line
from exec_cards import AGAIN, GOOD, HARD, decode

CELL_MODEL = "exec-cell-v1"
CELL_TAG = "exec::cell"
CELL_FIELDS = ["Front", "Setup", "Solution", "Tests", "Notes", "Source", "Variants"]
CELL_DECK = "Boot Camp::Interview::Coding"
ML_DECK = "Boot Camp::ML"
LABEL = {GOOD: "Good", HARD: "Hard", AGAIN: "Again"}


@dataclass
class CellCard:
    card_id: int
    front: str
    # Hidden from repr: Jupyter displays return values, and these are the answer.
    setup: str = field(repr=False)
    solution: str = field(repr=False)
    tests: str = field(repr=False)
    notes: str = field(repr=False)
    # Rewordings, each {front, setup, tests}; one is picked per review so a card
    # can't be answered by recalling one solution string.
    variants: list = field(default_factory=list, repr=False)
    # Or a generated family (tools/card_families.py): each review asks a fresh instance.
    family: str = ""
    axes: dict = field(default_factory=dict, repr=False)  # what this instance varied
    rating: int | None = None   # difficulty, from the note's rating::N tag (tools/scale.py)


def new_by_notebook(deck: str = CELL_DECK) -> list[tuple[str, list[int]]]:
    """The cards never shown, grouped by the notebook they come from (the Source field), in the
    order they are brought in: one notebook's cards are finished before the next one's start, the
    earliest notebook first, and cards that name no notebook last (his call, Dec 6: a notebook's
    cards arrive together, in the order the notebooks were done). Within a notebook, exercise cards
    come before drafted ones once `released_by_notebook` has applied `exercises_first`. If the notebooks can't be
    read, the cards come back as one group in Anki's own order. Suspended cards are left out.
    This is every new card; `released_by_notebook` keeps only those whose notebook is finished."""
    ids = exec_cards.anki("findCards", query=f'"deck:{deck}" note:{CELL_MODEL} tag:{CELL_TAG} is:new -is:suspended')
    if not ids:
        return []
    try:
        source = {c["cardId"]: re.sub(r"<[^>]+>", "", c["fields"].get("Source", {}).get("value", "")).strip()
                  for c in exec_cards.anki("cardsInfo", cards=ids)}
    except Exception:
        return [("", list(ids))]
    groups: dict[str, list[int]] = {}
    for c in sorted(ids, key=lambda c: (not source.get(c), source.get(c, ""), c)):
        groups.setdefault(source.get(c, ""), []).append(c)
    return list(groups.items())


def released_by_notebook(deck: str = CELL_DECK) -> tuple[list[tuple[str, list[int]]], Counter]:
    """The new cards that may be shown, grouped and ordered as in `new_by_notebook`, and how many
    wait on each notebook (Dec 5 rule, tools/card_hold.py: a never-shown card comes only once the
    notebook its `nb::` tag names is finished; during the DSA second pass, finished again)."""
    groups = new_by_notebook(deck)
    ids = [c for _, cs in groups for c in cs]
    if not ids:
        return [], Counter()
    free, held = exec_cards.hold(ids)
    free = set(free)
    groups = [(src, kept) for src, cs in groups if (kept := [c for c in cs if c in free])]
    groups, drafted = exercises_first(groups, deck)
    return groups, held + drafted


def exercises_first(groups: list, deck: str = CELL_DECK) -> tuple[list, Counter]:
    """The groups with each notebook's exercise cards first, and its drafted cards held until every
    exercise card of that notebook (suspended ones aside) has passed once, Good or Easy, in Anki's
    review log (tools/card_hold.py, Dec 19). If Anki can't say, the groups come back as they were."""
    import card_hold

    ids = [c for _, cs in groups for c in cs]
    if not ids:
        return groups, Counter()
    try:
        tags = exec_cards.tags_of(ids)

        def passed(key):
            ex = exec_cards.anki("findCards", query=f'"deck:{deck}" note:{CELL_MODEL} tag:{CELL_TAG} '
                                                    f'"tag:{card_hold.PREFIX}{key}" -is:suspended '
                                                    f'-tag:{card_hold.DRAFTED_SOURCE}*')
            if not ex:
                return True
            reviews = exec_cards.anki("getReviewsOfCards", cards=ex)
            return all(any(r.get("ease", 0) >= GOOD for r in reviews.get(str(c), reviews.get(c, []))) for c in ex)

        return card_hold.exercises_first(groups, lambda c: tags.get(c, []), passed)
    except Exception:          # an order inside a notebook is never worth a drill that won't start
        return groups, Counter()


def _kind_name(deck: str) -> str:
    return "ML" if deck == ML_DECK else "DSA"


def waiting_line(deck: str = CELL_DECK) -> str:
    """One line: the notebooks with new cards that may come, in the order they will come, then
    those waiting for their notebook to be finished."""
    import card_hold

    def name(src):
        m = re.search(r"([^/]+)/(\d\d)-[^/,]*?(?:,|$)", src) or re.search(r"([^/]+)/(\d\d)\b", src)
        return f"{m.group(1)} {m.group(2)}" if m else (src or "no notebook")
    groups, held = released_by_notebook(deck)
    on_notebook, on_exercises = card_hold.split_held(held)
    kind = _kind_name(deck)
    waits = " · ".join(f"{'no notebook yet' if why == card_hold.NO_NOTEBOOK else why.replace('/', ' ')} ({n})"
                       for why, n in sorted(on_notebook.items()))
    drafted = " · ".join(f"{key.replace('/', ' ')} ({n})" for key, n in sorted(on_exercises.items()))
    tail = ((f"Waiting for their notebook to be finished: {waits}" if waits else "")
            + ("; " if waits and drafted else "")
            + (f"Drafted cards waiting for each exercise card of their notebook to pass once: {drafted}" if drafted else ""))
    if groups:
        line = f"New {kind} cards come in this order: " + " · ".join(f"{name(s)} ({len(cs)})" for s, cs in groups)
        return line + (f". {tail}" if tail else "")
    return f"No new {kind} cards can come yet. {tail}" if tail else ""


def due_cell_cards(new: int = 0, deck: str = CELL_DECK) -> list[CellCard]:
    # The deck term is quoted whole: deck names hold spaces and colons.
    base = f'"deck:{deck}" note:{CELL_MODEL} tag:{CELL_TAG}'
    ids = exec_cards.due_now(base)
    if new:
        import card_hold
        groups, held = released_by_notebook(deck)
        if held:
            print(card_hold.held_line(_kind_name(deck), held))
        ids += [c for _, cards in groups for c in cards][:new]
    if not ids:
        return []
    out = []
    infos = exec_cards.anki("cardsInfo", cards=ids)
    ratings = _ratings([c["note"] for c in infos if "note" in c])
    for c in infos:
        f = {k: decode(v["value"]) for k, v in c["fields"].items()}
        raw = f.get("Variants", "")
        family = _family(raw)
        out.append(CellCard(c["cardId"], f["Front"], f["Setup"], f["Solution"], f["Tests"], f["Notes"],
                            [] if family else _variants(c["cardId"], raw), family, rating=ratings.get(c.get("note"))))
    return out


def _ratings(note_ids: list) -> dict:
    """Each note's rating, from its tags. Cards carry no tags, so this asks for the notes.
    Any failure means no ratings this session, never no drill."""
    if not note_ids:
        return {}
    try:
        return {n["noteId"]: scale.from_tags(n.get("tags", [])) for n in exec_cards.anki("notesInfo", notes=note_ids) if n}
    except Exception:      # a rating is a label: the drill starts without it
        return {}


def _family(raw: str) -> str:
    """A Variants field holding {"family": name} names a generated family instead of rewordings."""
    try:
        spec = json.loads(raw) if raw else None
    except ValueError:
        return ""
    return str(spec.get("family", "")) if isinstance(spec, dict) else ""


def _variants(card_id: int, raw: str) -> list:
    """Parse a Variants field; a bad one is ignored with a warning, never fatal."""
    if not raw:
        return []
    try:
        vs = json.loads(raw)
    except ValueError:
        print(f"Card {card_id}: its Variants field isn't valid JSON; drilling it without variants.")
        return []
    good = [v for v in vs if isinstance(v, dict) and {"front", "setup", "tests"} <= v.keys()] if isinstance(vs, list) else []
    if len(good) != (len(vs) if isinstance(vs, list) else 1):
        print(f"Card {card_id}: skipping variants without front, setup and tests.")
    return good


def _show_front(text: str) -> None:
    if exec_cards.in_jupyter():
        from IPython.display import Markdown, display
        display(Markdown(text))
    else:
        print(dsa_spec.strip_fences(text))


SIGNATURE = re.compile(r"`(\w+)\(([^)`]*)\)")
DEF = re.compile(r"def (\w+)\(([^)]*)\)")


def param_renames(solution: str, front: str) -> dict[str, str]:
    """A variant may name the inputs for its story (`running_min(temps)`); map the
    reference's parameter names onto those, so the reference reads like the prompt."""
    defs = {name: [a.split("=")[0].strip() for a in args.split(",") if a.strip()]
            for name, args in DEF.findall(solution)}
    names: dict[str, str] = {}
    for name, args in SIGNATURE.findall(front):
        wanted = [a.strip() for a in args.split(",") if a.strip()]
        if name not in defs or len(wanted) != len(defs[name]):
            continue
        for old, new in zip(defs[name], wanted):
            if old != new and new.isidentifier():
                names[old] = new
    # Skip a rename whose new name the reference already uses for something else.
    return {old: new for old, new in names.items()
            if new in names or not re.search(rf"\b{re.escape(new)}\b", solution)}


def rename(text: str, names: dict[str, str]) -> str:
    if not names or not text:
        return text
    pattern = re.compile(r"\b(" + "|".join(map(re.escape, names)) + r")\b")
    return pattern.sub(lambda m: names[m.group(1)], text)


def _hideable(text: str) -> None:
    """In Jupyter, show text with a button that hides it, so the answer is written from memory."""
    if exec_cards.in_jupyter():
        try:
            import ipywidgets as w
            from IPython.display import display
        except ImportError:
            pass
        else:
            out = w.Output()
            with out:
                print(text)
            button = w.Button(description="Hide it and answer from memory", layout=w.Layout(width="auto"))

            def hide(_):
                out.clear_output()
                button.close()
                with out:
                    print("(Hidden. Write it from memory in a %%submit cell.)")

            button.on_click(hide)
            display(w.VBox([out, button]))
            return
    print(text)


class CellKind(Kind):
    """Multi-line code cards (exec-cell-v1): one note type in two decks, DSA and ML."""
    log_name = "cell"

    def __init__(self, key: str, rules: str, deck: str):
        self.key, self.rules, self.deck = key, rules, deck
        if key == "ml":
            self.log_name = "ml-cell"     # the log tells the two decks apart (tools/card_load.py, card_ticks.py)

    def due(self, new: int = 0) -> list:
        return due_cell_cards(new, deck=self.deck)

    def unseen(self) -> int:
        return len(exec_cards.new_ids(f'"deck:{self.deck}" note:{CELL_MODEL} tag:{CELL_TAG}'))

    def present(self, card, rng):
        """A generated family instance, or the card or one of its variants."""
        if card.family in FAMILIES:
            return replace(card, **{k: v for k, v in FAMILIES[card.family](rng).items() if k != "spec"})
        if card.family:
            print(f"Card {card.card_id}: no family named {card.family!r}; drilling it as stored.")
            return card
        v = rng.choice([None, *card.variants])
        if v is None:
            return card
        names = param_renames(card.solution, v["front"])
        shown = replace(card, front=v["front"], setup=v["setup"], tests=v["tests"],
                        solution=rename(card.solution, names), notes=rename(card.notes, names))
        shown.variant = card.variants.index(v) + 1    # for the drill log (drill_core.Review)
        return shown

    def check(self, card, answer: str) -> Verdict:
        fail = check(card.setup, answer, card.tests)
        if not fail:
            return Verdict("passed")
        name = typo(fail)
        return Verdict("typo", fail, log=name) if name else Verdict("failed", fail)

    def answer_text(self, card) -> str:
        return card.solution


def dsa_kind() -> CellKind:
    return CellKind("dsa", "dsa", CELL_DECK)


def ml_kind() -> CellKind:
    return CellKind("ml", "ml", ML_DECK)


CELL_KINDS = ALL = ("code", "lean", "dsa", "ml", "shader", "rust", "math")   # the kinds the cell drill runs: all of them
ONE_LINE = ("code",)   # these show their own reference after a pass: the note, and the card's version if his differs


def _show(kind: Kind, shown) -> None:
    """A card's question: rendered from its stored markup where it has some, else as Markdown or as typed."""
    if exec_cards.in_jupyter() and getattr(shown, "front_html", ""):
        exec_cards.show_html(shown.front_html)
    elif kind.preformatted:
        print(kind.front(shown))
    else:
        _show_front(kind.front(shown))
    under = kind.under_front(shown)
    if under:
        print("\n" + under)
    if getattr(shown, "card_id", None):
        card_links.show(shown.card_id)  # the notebook and exercise it came from (his ask, Dec 17)


class Session:
    """The cell front end: it prints and takes %%submit cells. The rules are the review's
    (tools/drill_core.py). A pass on any kind shows the reference and then the next card; the
    passed card's grade is held until the next thing he does that isn't lower(), so it can
    still be lowered."""

    def __init__(self, cards: list, dry_run: bool = False, kind: Kind | None = None, ratings: bool = True):
        kind = kind or dsa_kind()
        self.ratings = ratings     # show a rated card's rating above its question
        queue = [c if isinstance(c, tuple) else (kind, c) for c in cards]   # cards of one kind, or (kind, card) pairs
        self._core = drill_core.Session(queue, dry_run, front_end="notebook")
        self._kinds = {k.log_name for k, _ in queue}      # ticked in the day file if the queue runs out
        self.review: drill_core.Review | None = None
        self.relearning = False
        self.said = ""
        self.followups: list = []
        self._passed: drill_core.Review | None = None   # the card just passed; eli5() straight after explains it

    # What the notebook and the tests read; all of it lives in the engine.
    dry_run = property(lambda self: self._core.dry_run)
    tally = property(lambda self: self._core.tally)
    current = property(lambda self: self.review.shown if self.review else None)
    pending = property(lambda self: self.review.pending if self.review else None)
    owed = property(lambda self: bool(self.review and self.review.owed))
    misses = property(lambda self: self.review.misses if self.review else 0)
    last_code = property(lambda self: self.review.last if self.review else "")

    @property
    def rng(self):
        return self._core.rng

    @rng.setter
    def rng(self, value) -> None:
        self._core.rng = value

    def _no_card(self) -> bool:
        if self.review is None:
            print("No card — run start() or next_card().")
        return self.review is None

    def _sent(self, r) -> None:
        axes = getattr(r.shown, "axes", None)
        if axes and not self.dry_run:
            family_log.record(r.card.card_id, r.shown.family, axes, LABEL[r.pending].lower(), r.misses)

    def _graded(self, r) -> str:
        """The grade a review has and when Anki will bring the card back for it: "Good, back in 2 days"."""
        back = "" if self.dry_run else exec_cards.next_due(r.card, r.pending)
        return LABEL[r.pending] + (f", back {back}" if back else "")

    def _settle(self) -> None:
        """Send the grade of the card he passed and moved on from. It can't be lowered after this."""
        r = self._core.settle()
        if r is not None:
            self._sent(r)

    def _send_pending(self) -> None:
        self._settle()
        r = self.review
        if r is None:
            return
        if r.send():
            self._sent(r)
        elif r.pending is None:
            r.abandon()
            print("  (left due)")

    def close(self) -> None:
        """Send what this session still owes Anki before another replaces it: the held grade of the
        card passed last, and the decided grade of the card in front of him (an Again after a give-up).
        A card in front of him with no grade is logged as abandoned (drill_core.Review.abandon)."""
        self._settle()
        r = self.review
        if r is not None and r.send():
            self._sent(r)
        elif r is not None:
            r.abandon()     # no grade: one line in the skip log, "abandoned"

    def _reference(self, open_: bool = True) -> None:
        """The card's answer and note. In Jupyter it sits under a disclosure triangle, open after a
        miss or a give-up and closed after a first-try pass, which he rarely reads and which pushed
        the next card down the page (his ask, Dec 17, 2026)."""
        kind, shown = self.review.kind, self.review.shown
        if kind.key in ONE_LINE:          # the kind's own: the answer, its note, and its steps drawn
            kind.show_reference(shown)
            return
        text = kind.reference_text(shown) + (f"\n\n# {kind.notes(shown)}" if kind.notes(shown) else "")
        if exec_cards.in_jupyter():
            import html
            from IPython.display import HTML, display
            display(HTML(f"<details{' open' if open_ else ''}><summary>Reference</summary>"
                         f"<pre style='margin: 0.4em 0 0 0'>{html.escape(text)}</pre></details>"))
            return
        print("\nReference:\n" + text)

    def _show_next(self, hold: bool = False):
        self.relearning, self.said, self.followups = False, "", []
        try:
            self.review = self._core.next(hold=hold)
        except drill_core.BrokenCard as e:
            print(f"{e}; skipping it.")
            return self._show_next(hold)
        if self.review is None:
            self.finish()
            return None
        kind, shown = self.review.kind, self.review.shown
        if self.ratings and getattr(shown, "rating", None) is not None:
            print(scale.line(shown.rating))
        _show(kind, shown)
        print(f"({self._core.left()} more after this. Write it in a %%submit cell.)")
        return shown

    def next_card(self):
        if self.owed:
            print("Write a passing version in a %%submit cell first. The grade stays Again; finish() ends the session.")
            return self.current
        self._send_pending()
        return self._show_next()

    def skip(self) -> None:
        """Leave this card due and go on. Refused once it has a grade."""
        if self._no_card():
            return
        self._settle()
        if not self.review.skip():
            print("The grade stands; next_card() to go on.")
            return
        print("  (skipped; left due)")
        self._core.current = None
        self._show_next()

    def submit(self, code: str) -> bool:
        if self._no_card():
            return False
        if is_blank(code):
            # The prefilled cell run again by accident (a double Shift-Enter after a pass): not an
            # attempt, so not a miss, and the held grade stays held.
            print("Nothing to check yet: write the answer under the comments, then %%submit.")
            return False
        self._settle()
        self._passed = None
        r = self.review
        graded, owed = r.pending is not None, r.owed
        one_line = r.kind.key in ONE_LINE
        if r.kind.strip_answer:
            code = code.strip()
        v = r.answer(code)
        if v.state == "undecided":
            print(undecided_line(v.message) if not graded else
                  f"Couldn't check it ({v.message})." + (" next_card() to go on." if owed else ""))
            return False
        if v.state == "partial":
            print(r.kind.partial_line(v))
            print(f"Add the next line and resubmit. The grade stays {LABEL[r.pending]}." if graded else
                  "Add the next line and resubmit, or give_up() / eli5() (here or in its own cell).")
            return False
        if v.state == "typo":
            print(r.kind.typo_line(v))
            print(f"Fix it and resubmit. The grade stays {LABEL[r.pending]}." if graded else "Fix it and resubmit.")
            return False
        fail = "" if v.passed else r.kind.miss_line(v)
        if graded:
            print(mark(True, "Passes.") if not fail else f"{mark(False)}\n{fail}")
            if not fail and r.kind.pass_line(v):
                print(r.kind.pass_line(v))
            print(f"grade stays {LABEL[r.pending] if fail else self._graded(r)}")
            if self.relearning:
                self._relearn_step(code, fail)
            elif not fail:
                self._go_on()
            return not fail
        if fail:
            print(f"{mark(False)}\n{fail}\nFix and resubmit, or give_up() / eli5() (here or in its own cell).")
            r.kind.on_miss(r.shown, v)
            return False
        if one_line:
            print(f"{mark(True, 'Passed')} → {self._graded(r)}")
            if r.kind.pass_line(v):
                print(r.kind.pass_line(v))
            r.kind.show_notes(r.shown)
            if not r.kind.same_text(code, r.shown):
                print(drill_core.block("Card's version", r.kind.answer_text(r.shown)))
        else:
            print(f"{mark(True, 'Passed')} → {self._graded(r)}")   # lower() still works; the reminder was dropped (his call, Dec 17)
            if r.kind.pass_line(v):
                print(r.kind.pass_line(v))
            self._reference(open_=r.misses > 0)
        self._go_on()
        return True

    def _go_on(self) -> None:
        """After a pass, on every kind: the next card, under a rule. The passed card's grade is held."""
        print("\n" + "─" * 60 + "\n")
        self._passed = self.review
        self._show_next(hold=True)

    def aside(self, cell: str) -> bool:
        """A kind's own free command in a %%submit cell (code cards: `i`, `= expr`). Never graded."""
        return self.review is not None and self.review.kind.aside(self.review.shown, cell.strip())

    def give_up(self) -> None:
        if self._no_card():
            return
        self._settle()
        self.review.give_up()
        print("→ Again")
        self._reference()
        print("\nNow write it: fix your cell or type it out, and %%submit until it passes.")

    def means_passed_card(self) -> bool:
        """Whether eli5() now would be about the card he just passed: straight after a pass,
        before anything is tried on the new card."""
        untouched = self.review is None or (not self.review.last and self.review.pending is None)
        return self._passed is not None and untouched

    def show_again(self) -> None:
        """The question of the card in front of him, once more."""
        if self.review is not None:
            _show(self.review.kind, self.review.shown)

    def eli5(self) -> None:
        """Explain the card and its reference.

        Before a pass it's Again, and then he writes it from memory: each failed
        resubmit gets a follow-up explanation until one passes. After a pass it
        only explains, and the grade stands.
        """
        held = self._passed
        if self.means_passed_card():
            # Straight after a pass, before anything is tried on the new card: he means the card he passed.
            self._settle()
            self._passed = None
            print("Explaining the card you just passed (its grade stands). eli5() again is for the card above." if self.review else
                  "Explaining the card you just passed (its grade stands).")
            said = self._explain(review=held)
            ref = "Reference:\n" + held.kind.answer_text(held.shown) + (f"\n\n# {held.kind.notes(held.shown)}" if held.kind.notes(held.shown) else "")
            _hideable(ref + ("\n\n" + said if said else ""))
            return
        if self._no_card():
            return
        self._settle()
        before = self.review.explain()
        if before:
            print("→ Again")
        said = self._explain()
        kind, shown = self.review.kind, self.review.shown
        ref = "Reference:\n" + kind.answer_text(shown) + (f"\n\n# {kind.notes(shown)}" if kind.notes(shown) else "")
        _hideable(ref + ("\n\n" + said if said else ""))
        if before and said:
            self.relearning, self.said, self.followups = True, said, []
            print("Hide it, then write it from memory in a %%submit cell. Each miss gets a follow-up; a pass or next_card() moves on.")

    def _explain(self, followups=(), review=None) -> str | None:
        review = review or self.review
        kind = review.kind
        front, answer, notes, setup = kind.explain_parts(review.shown)
        print("Explaining…", flush=True)
        try:
            return exec_cards.explainer.explain(kind.rules, front, answer, notes, review.last, setup,
                                                tuple(followups))
        except exec_cards.GraderError as e:
            print(f"Couldn't explain ({e}).")
            return None

    def _relearn_step(self, code: str, fail: str) -> None:
        if not fail:
            print("Right. That one's back in your head.")
            self.relearning = False
            self._go_on()
            return
        self.followups.append((self.said, code, fail))
        said = self._explain(self.followups)
        if said is None:
            self.relearning = False
            return
        self.said = said
        _hideable(said)

    def lower(self) -> None:
        """Lower the grade of the card in front of him, or, straight after a pass, of the card he passed."""
        held = self._core.held
        if self.review is not None and self.review.lower():
            print(f"→ {self._graded(self.review)} (sent when you move on)")
        elif held is not None and held.lower():
            print(f"→ {self._graded(held)} for the card you just passed (sent with your next submit)")
        else:
            print("Nothing to lower yet.")

    def finish(self) -> None:
        self._settle()
        if self.review is not None:
            self._send_pending()
            self.review = self._core.current = None
        if not self._core.queue and not self.dry_run:
            exec_cards.card_ticks.update(exhausted=self._kinds)
        print(self._core.summary())
        if not self.dry_run and exec_cards.in_jupyter():
            try:
                import drill_still
                drill_still.show()      # the last 14 days of today's cards; shows nothing if it can't
            except (Exception, KeyboardInterrupt):
                pass


SESSION = Session([])


def _kernel_closing() -> None:
    """The kernel is shutting down: a card still up with no grade is logged as abandoned."""
    r = SESSION.review
    if r is not None:
        r.abandon()


if exec_cards.in_jupyter():     # in the drill notebook only; tests and scripts close nothing here
    atexit.register(_kernel_closing)

COMMENT = re.compile(r"^\s*(#|--|//)")    # Python, Lean, Rust and WGSL comment lines


def is_blank(code: str) -> bool:
    """Nothing but blank lines and comment lines."""
    return all(not line.strip() or COMMENT.match(line) for line in code.splitlines())


# The notebook-facing functions return None: Jupyter would display a return value.


def unseen(kinds=None) -> None:
    """Print how many cards of each kind have never been shown. The default is every kind."""
    line = drill_core.unseen_line([drill_core.kind(k) for k in (kinds if kinds is not None else drill_core.KEYS)])
    print(line or "Anki isn't reachable — is it open with AnkiConnect?")
    if line and (kinds is None or "dsa" in kinds):
        try:
            print(waiting_line())
        except Exception:
            pass


def start(new=0, dry_run: bool = False, deck: str | None = None, kinds=None, mix: bool = False, ratings: bool = True) -> None:
    """Start a cell drill.

    kinds   which kinds to run, from CELL_KINDS; the default is ["dsa"].
    deck    the older way to choose: start(deck=ML_DECK) means kinds=["ml"].
    new     how many new cards to pull in: a number, or a mapping such as {"dsa": 5, "lean": 2}.
    mix     shuffle the kinds together, so the next card can be any of them.
    ratings show each rated card's difficulty above its question; False hides it for this session.
    """
    global SESSION

    def make(key: str) -> Kind:
        if kinds is None and deck is not None:
            return CellKind(key, key, deck)
        return drill_core.kind(key)

    keys = kinds if kinds is not None else (["ml"] if deck == ML_DECK else ["dsa"])
    try:
        wanted = drill_core.plan(keys, new, make=lambda key: key)
    except ValueError as e:
        print(e)
        return
    # A refused start has returned by now and left the running session, and any grade it holds, alone.
    # Otherwise the session being replaced sends what it still owes first, to the Anki it came from
    # (a rerun dropped a held Good or an owed Again until Dec 18). Interrupted, it stays the session.
    SESSION.close()
    try:
        exec_cards.anki_connect.pin()             # this session's Anki, for its whole life
    except OSError:
        print("Anki isn't reachable — is it open with AnkiConnect?")
        SESSION = Session([], dry_run, ratings=ratings)
        return
    wanted, capped = drill_core.wip_cap(wanted)   # the work-in-progress limit (tools/wip.py)
    if capped:
        print("\n".join(capped) + "\n")
    queue, skipped, made = [], False, []
    try:
        for key, n in wanted:
            kind = make(key)
            made.append(kind)
            cards = kind.due(n)
            why = kind.unavailable() if cards else ""
            if why:
                print(f"{key.capitalize()} cards skipped: {why} ({len(cards)} left due).")
                skipped = True
            else:
                queue += [(kind, c) for c in cards]
    except OSError:
        print("Anki isn't reachable — is it open with AnkiConnect?")
        SESSION = Session([], dry_run, ratings=ratings)
        return
    line = drill_core.unseen_line(made)
    if line:
        print(line + "\n")
    if mix:
        random.shuffle(queue)
    SESSION = Session(queue, dry_run, ratings=ratings)
    if queue:
        SESSION.next_card()
    elif not skipped:
        names = [key for key, _ in wanted]
        how = "start(new=5)" if names == ["dsa"] else f"start(new=5, kinds={json.dumps(names)})"
        print(f"No {' or '.join(names)} cards due. {how} pulls in new ones.")


def today_numbers(day=None) -> dict | None:
    """How many new cards of each kind today's day file asks for (the `+ N` on its Anki lines,
    tools/day_cards.py), or None when there is no day file or no numbers in it."""
    from datetime import date

    import day_cards
    import paths

    day = day or date.today()
    path = paths.day_file_root() / f"{day.year}" / f"{day.month:02d}" / f"{day.day:02d}.md"
    try:
        return day_cards.numbers(path.read_text())
    except OSError:
        return None


def start_today(dry_run: bool = False, ratings: bool = True) -> None:
    """Start the day's drill: every kind, mixed, with the new cards today's day file asks for (his call, Dec 16:
    no call to copy). Without numbers for today, only due cards come up."""
    new = today_numbers()
    if new is None:
        print("No card numbers in today's day file (standup writes them), so only due cards come up.\n")
        new = 0
    start(new=new, dry_run=dry_run, kinds=ALL, mix=True, ratings=ratings)


def next_card() -> None:
    SESSION.next_card()


def give_up() -> None:
    SESSION.give_up()


def eli5() -> None:
    SESSION.eli5()


def lower() -> None:
    SESSION.lower()


def skip() -> None:
    SESSION.skip()


def finish() -> None:
    SESSION.finish()


COMMANDS = {"give_up": give_up, "eli5": eli5, "next_card": next_card, "lower": lower, "skip": skip, "finish": finish}


def fresh_cell(kind: Kind, shown) -> str:
    """The %%submit cell for a card that has just come up: the magic, then the card's block as
    comments, so the given lines stay in front of him while he types."""
    given = dsa_spec.leading_block(kind.front(shown)) if not kind.preformatted else []
    return "\n".join(["%%submit", *(f"# {l}".rstrip() for l in given), ""])


def _prefill(text: str) -> None:
    """Ask the front end to replace the running cell's text when the run ends (JupyterLab does).
    Outside a kernel there is nothing to replace."""
    try:
        from IPython import get_ipython
        ip = get_ipython()
        if ip is not None:
            ip.set_next_input(text, replace=True)
    except Exception:
        pass


def _question_again():
    """Show the question this run is about. In Jupyter it goes in an output box, returned so a pass
    can empty it: after a pass that question is the previous card's, and it only pushed the next
    one down (his ask, Dec 17, 2026). Elsewhere it's printed and None comes back."""
    if exec_cards.in_jupyter():
        try:
            import ipywidgets as w
            from IPython.display import display
        except ImportError:
            pass
        else:
            box = w.Output()
            display(box)
            with box:
                SESSION.show_again()
                print()
            return box
    SESSION.show_again()
    print()
    return None


def submit_cell(cell: str) -> None:
    """A %%submit cell whose last line is a command (`give_up()`, `eli5()`, ...) runs it, and the
    code above it (left there by a miss) is not checked; anything else is checked."""
    lines = [l.strip() for l in cell.strip().splitlines() if l.strip()]
    last = lines[-1] if lines else ""
    command = COMMANDS.get(last.removesuffix("()")) if last.endswith("()") else None
    # Running the cell replaces what it showed before, and that is where the question was (it came
    # under the rule after the last pass). So the output opens with the question this run is about.
    # The commands that bring up another card show that one themselves; an eli5() for the card
    # just passed is about that card, so the question in front of him goes after it instead.
    before = SESSION.review
    moves_on = command in (next_card, skip, finish)
    after = command is eli5 and SESSION.means_passed_card()
    box = _question_again() if not moves_on and not after and SESSION.review is not None else None
    passed = False
    if command is not None:
        command()
    elif not SESSION.aside(cell):
        passed = SESSION.submit(cell)
    if passed and box is not None and SESSION.review is not before:
        box.clear_output()      # the card he passed: the output is the pass, its reference and the next card
    if after:
        SESSION.show_again()
    # A new card came up: the cell starts over for it. A miss leaves his code where it is.
    if SESSION.review is not None and SESSION.review is not before:
        _prefill(fresh_cell(SESSION.review.kind, SESSION.review.shown))


def load_ipython_extension(ip) -> None:
    def submit_magic(line: str, cell: str) -> None:
        submit_cell(cell)

    ip.register_magic_function(submit_magic, magic_kind="cell", magic_name="submit")
    ip.push({"start": start, "start_today": start_today, "ALL": ALL, **COMMANDS})
