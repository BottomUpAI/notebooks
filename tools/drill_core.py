"""The drill engine: the rules of a card review, shared by every kind and front end.

Three layers (docs/superpowers/specs/2026-11-30-one-drill-engine-design.md):

  Kind      what is specific to one sort of card: where its due cards come from, how
            a card is shown, how an answer is checked, what the reference is.
            Kinds live beside their cards (exec_cards, lean_cards, cell_cards, shader_cards)
            and are looked up here by key.
  Review    one card being reviewed. Every rule lives here: how a grade is decided,
            what giving up and explaining do, what a miss is, when a card is left
            due, what is logged. It never reads input or prints a prompt.
  Session   the queue of cards and the tally.

A front end (the input box in exec_cards.drill, the %%submit cell in cell_cards)
reads answers, hands them to the review and prints what comes back. To add a kind:
subclass Kind, add its key to REGISTRY, and give it a rule in explainer.KIND_RULES.

Every kind is checked: a machine says pass or fail, and he may try again. First pass
is Good, a pass after any miss is Again, giving up is Again and a passing answer is owed.
An answer that can't run yet because of how it was typed (it doesn't parse, or it uses a name that
isn't defined) is a "typo": the message is shown, he fixes it, and it is neither a miss nor a grade
(his call, Dec 25, 2026; from Dec 18 it was Again). Typos are logged apart from misses.
A kind may also say "partial": the answer runs as far as it goes and isn't finished (a
Lean proof with goals left). That is neither a miss nor a grade; he goes on from it.
"""

from __future__ import annotations

import importlib
import random
import socket
import time
import uuid
from dataclasses import dataclass

import card_times

HOST = socket.gethostname().split(".")[0]   # asked once, at import: the drill never waits on it

GOOD, HARD, AGAIN = 3, 2, 1
LABEL = {GOOD: "Good", HARD: "Hard", AGAIN: "Again"}

ALIAS = {"tensors": "code"}   # the name to type for the one-line cards; "code" is the engine's own key and still works
KIND_TABLE = (  # one row per kind: its key, the day file's name for it, and the module and no-argument callable that returns it
    ("code", "Tensors", "exec_cards", "CodeKind"),
    ("lean", "Lean", "lean_cards", "LeanKind"),
    ("dsa", "DSA", "cell_cards", "dsa_kind"),
    ("ml", "ML", "cell_cards", "ml_kind"),
    ("shader", "Shaders", "shader_cards", "ShaderKind"),
    ("rust", "Rust", "rust_cards", "RustKind"),
    ("math", "Math", "math_cards", "MathKind"),
)
KEYS = tuple(row[0] for row in KIND_TABLE)
REGISTRY = {key: (module, factory) for key, _, module, factory in KIND_TABLE}   # key -> (module, callable)


def undecided_line(reason: str) -> str:
    """The one wording for a check that couldn't finish, on every kind and front end."""
    return f"Couldn't check it ({reason}); leaving this card due."


def indented(text: str, by: int = 2) -> str:
    return "\n".join(" " * by + line for line in text.split("\n"))


def block(label: str, text: str) -> str:
    """"  Label: text" on one line, or the label and then the text indented under it."""
    return f"  {label}: {text}" if "\n" not in text else f"  {label}:\n{indented(text, 4)}"


class BrokenCard(Exception):
    """The card itself can't be drilled (its setup or reference doesn't run)."""


@dataclass
class Verdict:
    state: str               # "passed" | "failed" | "undecided" | "partial" | "typo"
    message: str = ""        # failure text, why it is undecided, or what a partial answer leaves to do
    detail: object = None    # the kind's own account of a miss (code cards: the steps that ran)
    log: str | None = None   # what a miss or a typo is logged as; None means the message
    matched: str | None = None   # on a pass, which accepted answer it was, where the kind can tell
                                 # (code cards: "answer", "alt-N" or "other"); None for every other kind

    @property
    def passed(self) -> bool:
        return self.state == "passed"


class Kind:
    key = ""            # what he types to choose it: code, lean, dsa, ml, shader
    log_name = ""       # the kind in drill/card-times.jsonl
    rules = ""          # the entry of explainer.KIND_RULES that explains it
    preformatted = False  # the front is shown as typed, not as Markdown

    def due(self, new: int = 0) -> list:
        raise NotImplementedError

    def unseen(self) -> int | None:
        """How many of this kind's cards have never been shown; None if it can't say."""
        return None

    def present(self, card, rng):
        """The card as shown this time (a variant, a generated instance). May raise BrokenCard.
        A kind with variants sets `variant` on what it returns (1 for the first), for the drill log."""
        return card

    def front(self, card) -> str:
        return card.front

    def is_multiline(self, card) -> bool:
        return False

    def check(self, card, answer: str) -> Verdict:
        raise NotImplementedError

    def reference(self, card) -> str:
        raise NotImplementedError

    def pass_line(self, v: Verdict) -> str:
        """A line printed after a pass, or "" for none (math cards: how his answer was read)."""
        return ""

    def unavailable(self) -> str:
        """Why this kind can't run right now, or "" when it can."""
        return ""

    def answer_text(self, card) -> str:
        return card.answer

    def reference_text(self, card) -> str:
        """The answer as shown after a pass or a give-up. Lean: the proof with the goal after each line."""
        return self.answer_text(card)

    def notes(self, card) -> str:
        return getattr(card, "notes", "")

    def explain_parts(self, card) -> tuple[str, str, str, str]:
        """What the explainer is told: (front, answer, notes, setup)."""
        return self.front(card), self.answer_text(card), self.notes(card), getattr(card, "setup", "")

    # ----- How the input box presents this kind. Each has a default. -----

    commands = "'?' shows the answer and has you type it, '??' explains it too (both Again), 's' skips, 'q' quits"
    strip_answer = True    # False keeps leading indentation (a Lean proof)

    def intro(self, n: int) -> str:
        return f"{n} {self.key} card(s). {self.commands}."

    def under_front(self, card) -> str:
        """Plain text printed under the question by both front ends, or "" (Lean: what the card accepts)."""
        return ""

    def show(self, head: str, card) -> None:
        """Print the question. `head` is the "[2/5]" counter."""
        print(f"{head} {self.front(card)}")

    def prompt(self, card) -> str:
        return "  > "

    def show_reference(self, card) -> None:
        print(block("Answer", self.reference_text(card)))
        self.show_notes(card)

    def show_notes(self, card, before: str = "") -> None:
        """Print the card's note: under the answer, or after `before` ("  Right.") on one line."""
        notes = self.notes(card)
        if before:
            print(before + (f"  ({notes})" if notes else ""))
        elif notes:
            print(f"  {notes}")

    def same_text(self, typed: str, card) -> bool:
        """Whether his passing answer is the card's own, so there is no "Card's version" to show."""
        return typed == self.answer_text(card)

    def miss_line(self, v: Verdict) -> str:
        return v.message

    def partial_line(self, v: Verdict) -> str:
        """What he sees for an answer that runs so far and isn't finished."""
        return v.message

    def typo_line(self, v: Verdict) -> str:
        """What he sees for an answer that can't run as typed."""
        return f"Typo, not counted: {v.message}"

    def on_miss(self, card, v: Verdict) -> None:
        pass

    def aside(self, card, typed: str) -> bool:
        """A free command of this kind's own at a card's first prompt (code cards: 'i' shows the
        inputs). True means it was one and has been handled: nothing is checked or graded."""
        return False


def variant_shown(card, shown) -> int | None:
    """Which variant is on screen, as the kind's `present` recorded it (`shown.variant`, 1 for the
    first variant): 0 for the card as stored, None when the kind doesn't say (a generated family
    instance, a kind without variants)."""
    if shown is card:
        return 0
    return getattr(shown, "variant", None)


class Review:
    """One card being reviewed. `card` is as stored (its id is graded); `shown` is what he sees.

    `facts` is what the drill knows about the review without asking him anything (the session, the
    card's place in the queue, the variant shown, the host, which accepted answer a pass matched
    where the kind can tell: Verdict.matched); with the outcome and the number of
    submits they go into the drill log's row when the grade is sent, or into the skip log."""

    def __init__(self, kind: Kind, card, shown=None, *, dry_run: bool = False, tally: dict | None = None):
        self.kind, self.card = kind, card
        self.shown = card if shown is None else shown
        self.dry_run = dry_run
        self.tally = tally if tally is not None else {GOOD: 0, HARD: 0, AGAIN: 0}
        self.misses = 0
        self.pending: int | None = None
        self.owed = False
        self.sent = False
        self.in_flight: float | None = None   # when a send began that was cut off (Stop), so its fate is unknown
        self.last = ""
        self.submits = 0
        self.ended = ""           # "gave-up" or "explained" when one of those decided the grade
        self.left = False         # skipped or abandoned: its line is in the skip log
        self.facts = {"variant": variant_shown(card, self.shown), "host": HOST, "wip_limit": _wip_limit(kind),
                      "matched": None}
        card_times.shown(card.card_id)

    def outcome(self) -> str:
        """passed (first try), missed (passed after a miss), gave-up or explained."""
        return self.ended or ("missed" if self.misses else "passed")

    def _note(self, **more) -> None:
        card_times.note(self.card.card_id, outcome=self.outcome(), submits=self.submits, **self.facts, **more)

    def answer(self, text: str) -> Verdict:
        self.last = text
        self.submits += 1
        v = self.kind.check(self.shown, text)
        if v.state == "partial":          # unfinished, not wrong: no miss, no grade, nothing settled
            return v
        if v.state == "typo":             # can't run as typed: told, logged, not counted (his call, Dec 25)
            if self.pending is None:
                card_times.typo(self.card.card_id, v.message if v.log is None else v.log, text)
            return v
        if v.state == "undecided":
            if self.pending is not None:
                self.owed = False     # the check can't finish, so he isn't held on this card for it
            return v
        if self.pending is not None:      # already graded: a retry can settle what is owed, never the grade
            if v.passed:
                self.owed = False
            return v
        if v.passed:
            self.facts["matched"] = v.matched     # the pass that decides the grade
        if v.state == "failed":
            self.misses += 1
            logged = v.message if v.log is None else v.log
            card_times.miss(self.card.card_id, logged, text)
        elif self.misses == 0:
            self.pending = GOOD
        else:
            # Right after any miss: Again. A typo never gets here: it isn't a miss.
            self.pending = AGAIN
        return v

    def give_up(self) -> None:
        if self.pending is None:
            self.ended = "gave-up"
        self.pending = AGAIN
        self.owed = True

    def explain(self) -> bool:
        """True if this came before any grade, which makes the grade Again."""
        before = self.pending is None
        if before:
            self.pending = AGAIN
            self.ended = "explained"
        return before

    def lower(self) -> bool:
        if self.pending is None:
            return False
        self.pending = max(AGAIN, self.pending - 1)
        return True

    def skip(self) -> bool:
        """Leave the card due, with a line in the skip log and no grade. Refused once a grade is decided."""
        return self._leave("skipped")

    def abandon(self) -> bool:
        """The drill ended with this card up and no grade decided: the skip log's line says
        "abandoned". Called by the front ends as they close, never by him. False if there was nothing to log."""
        return self._leave("abandoned")

    def _leave(self, outcome: str) -> bool:
        if self.pending is not None or self.left:
            return False
        self.left = True
        if not self.dry_run:      # a dry run records nothing, as it sends no grade
            card_times.skipped(self.card, self.kind.log_name, outcome=outcome, submits=self.submits, **self.facts)
        return True

    def send(self, quiet: bool = False) -> bool:
        """Send the decided grade to Anki, once. False if there was nothing to send."""
        if self.sent or self.pending is None:
            return False
        import exec_cards   # looked up at call time: tests and front ends patch its Anki functions
        before = dict(self.tally)
        try:
            if self.in_flight is not None and not self.dry_run:
                # An earlier send was cut off (Stop pressed while Anki hung). It may have arrived, so
                # Anki is asked before it goes again: a grade is never lost and never sent twice.
                landed = exec_cards.landed(self.card, self.in_flight)
                if landed is not False:
                    self._note(interrupted=True)
                    exec_cards.settle_interrupted(self.card, self.pending, landed, self.tally, kind=self.kind.log_name)
                    self.sent, self.in_flight = True, None
                    return True
            self.in_flight = None if self.dry_run else time.time()     # the intent, recorded before it goes
            self._note()
            exec_cards._grade(self.card, self.pending, self.dry_run, self.tally, kind=self.kind.log_name,
                              **({"quiet": True} if quiet else {}))
        except BaseException:     # interrupted mid-send: on the next send Anki is asked whether it arrived
            self.tally.update(before)
            raise
        self.sent, self.in_flight = True, None
        return True


def _wip_limit(kind: Kind) -> int | None:
    import wip
    return wip.limit(SHOWN_AS.get(kind.key, kind.key)) if kind.key else None


def _not_due(card) -> str:
    """Why the card shouldn't be shown now (graded since the queue was built, or a learning step not
    yet reached), or "". Asked of Anki just before the card comes up."""
    import exec_cards   # looked up at call time, like the grade: tests patch its Anki functions
    card_id = getattr(card, "card_id", None)
    return exec_cards.not_due_reason(card_id) if isinstance(card_id, int) else ""


class Session:
    def __init__(self, queue: list, dry_run: bool = False, rng=None, front_end: str = ""):
        self.queue = list(queue)          # (kind, card) pairs
        self.id = uuid.uuid4().hex[:12]   # one drill sitting, in the log rows of its reviews
        self.size = len(self.queue)
        self.front_end = front_end        # "notebook" (the %%submit cell) or "terminal"
        self.dry_run = dry_run
        self.rng = rng if rng is not None else random.Random()
        self.tally = {GOOD: 0, HARD: 0, AGAIN: 0}
        self.current: Review | None = None
        self.held: Review | None = None   # passed and moved on from; its grade can still be lowered

    def next(self, hold: bool = False) -> Review | None:
        """Send the current review's grade, if it has one, and start the next card's review.

        hold: keep the current review's grade back instead (see settle), so it can still be
        lowered while the next card is up. Its time stops now.

        BrokenCard from the kind passes through with that card already dropped; call again.
        """
        if self.current is not None or not hold:
            self.settle()
        if self.current is not None:
            if hold and self.current.pending is not None:
                self.held = self.current
                card_times.stop(self.current.card.card_id)
            else:
                self.current.send()
            self.current = None
        while self.queue:
            kind, card = self.queue.pop(0)
            why = _not_due(card)
            if not why:
                break
            print(f"(Card {card.card_id} {why}; it stays for a later drill.)")
        else:
            return None
        shown = kind.present(card, self.rng)
        self.current = Review(kind, card, shown, dry_run=self.dry_run, tally=self.tally)
        self.current.facts.update(session=self.id, position=self.size - len(self.queue), queue=self.size,
                                  front_end=self.front_end)
        return self.current

    def settle(self) -> Review | None:
        """Send the held grade, quietly. The review it belonged to, if a grade went out."""
        held, self.held = self.held, None
        try:
            return held if held is not None and held.send(quiet=True) else None
        except BaseException:     # interrupted mid-send: keep it, so the next settle sends it
            self.held = held
            raise

    def left(self) -> int:
        return len(self.queue)

    def summary(self) -> str:
        t = self.tally
        return f"Done: {t[GOOD]} good, {t[HARD]} hard, {t[AGAIN]} again."


SHOWN_KEYS = tuple({code: typed for typed, code in ALIAS.items()}.get(key, key) for key in KEYS)   # the kinds as they are typed in start(new={...})
SHOWN_AS = {key: name for key, name, _, _ in KIND_TABLE}   # the day file's names for the kinds


def unseen_line(kinds) -> str:
    """One line saying how many cards of each kind have never been shown, "" if none can say.
    Asked before the session's new cards are answered, so those are still in the counts."""
    parts = []
    for k in kinds:
        try:
            n = k.unseen()
        except Exception:      # a courtesy line: never a reason for the drill not to start
            n = None
        if n is not None:
            parts.append(f"{SHOWN_AS.get(k.key, k.key)} {n}")
    return f"Not yet seen: {' · '.join(parts)} (today's new cards included)." if parts else ""


def wip_cap(wanted: list, unsettled=None, shown_today=None) -> tuple[list, list[str]]:
    """`wanted` ([(key, new)], from plan) with each kind's new cards cut to what is left of the day's
    number and to the room under its work-in-progress limit (tools/wip.py), with a line for each
    kind it cut.

    A kind's `new` is a total for the day, not "this many more": the cards of that kind already
    first shown today are taken off, so starting the drill again brings only due cards and what is
    left of the number (his point, Dec 18). Then the limit (his call, Dec 18): never more than
    limit - unsettled. The hold has its say when the kind picks which new cards (tools/card_hold.py);
    this only lowers how many. `unsettled(name)` and `shown_today(name)` count from Anki by default;
    a kind whose counts can't be read keeps its number."""
    import wip
    count_u = unsettled or wip.unsettled
    count_s = shown_today or wip.shown_today
    out, lines = [], []
    for key, n in wanted:
        name = SHOWN_AS.get(key, key)
        if n > 0:
            try:
                shown, u = count_s(name), count_u(name)
            except Exception:      # Anki down: the drill says so itself when it asks for cards
                shown = u = None
            if shown is not None:
                left = wip.left_today(n, shown)
                final = wip.cap(name, left, u)
                said = new_line(name, n, shown, final < left and u, final)
                if said:
                    lines.append(said)
                n = final
        out.append((key, n))
    return out, lines


def new_line(name: str, asked: int, shown: int, unsettled, final: int) -> str:
    """One line per kind about today's new cards (his ask, Dec 18: two lines for one kind read as
    a contradiction), or "" when nothing cut the number. `unsettled` is given only when the
    work-in-progress limit is what cut it. For example:
    DSA: no new to come today (4 of 5 already shown; 35 still settling, limit 15)"""
    import wip
    why = []
    if shown:
        why.append(f"{min(shown, asked)} of {asked} already shown")
    if unsettled:
        why.append(f"{unsettled} still settling, limit {wip.limit(name)}")
    if not why:
        return ""
    head = f"{final} new to come today" if final else "no new to come today"
    return f"{name}: {head} ({'; '.join(why)})"


def kind(key: str) -> Kind:
    if key not in REGISTRY:
        raise ValueError(f"No card kind named {key!r}. The kinds are: {', '.join(KEYS)}.")
    module, name = REGISTRY[key]
    return getattr(importlib.import_module(module), name)()


def plan(kinds, new=0, make=kind) -> list:
    """(Kind, how many new cards) for each key, in the order given, each kind once. `new` is a
    number for every kind or a {key: number} mapping; a kind the mapping leaves out gets 0."""
    keys = list(dict.fromkeys(ALIAS.get(k, k) for k in ([kinds] if isinstance(kinds, str) else kinds)))   # one name, or several; each once
    wanted = {ALIAS.get(k, k): n for k, n in new.items()} if isinstance(new, dict) else {k: new for k in keys}
    for k in [*keys, *wanted]:
        if k not in KEYS:
            raise ValueError(f"No card kind named {k!r}. The kinds are: {', '.join(SHOWN_KEYS)}.")
    return [(make(k), int(wanted.get(k, 0))) for k in keys]
