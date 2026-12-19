"""Lean cards (exec-lean-v1): Natural Number Game steps and proofs, checked by lean.

A step card shows a goal and a target; he types one tactic, and any tactic that
leaves the target passes. A proof card states a lemma; he types the proof over
several lines (a line with just "." ends it). tools/lean_check.py runs the answer.
A proof can be built a line at a time, as in the game: lines that run and leave goals
show the goals left, and are neither a miss nor a grade. A line that fails is a miss.
Drilled in the input box by tools/exec_cards.py, after the Python code cards, and in
cells by tools/drill.ipynb.
"""

from __future__ import annotations

LEAN_MODEL = "exec-lean-v1"
LEAN_DECK = "Boot Camp::Formal"
LEAN_TAG = "exec::lean"
FIELDS = ["Front", "Kind", "Context", "Goal", "Target", "Answer", "After", "Notes", "Source", "Variants"]

import json
import random
import textwrap
from dataclasses import dataclass, replace

import exec_cards as ec
import lean_check
from code_checks import encode
from drill_core import Kind, Verdict, indented

KINDS = ("step", "proof")


@dataclass
class LeanCard:
    card_id: int
    front: str
    kind: str  # "step" | "proof"
    context: str
    goal: str
    targets: list[str]
    answer: str
    after: str
    notes: str
    variants: list[dict]


def due_lean_cards(new: int = 0) -> list[LeanCard]:
    base = f"note:{LEAN_MODEL}"
    ids = ec.due_now(base)
    if new:
        ids += ec.released(ec.new_ids(base), "lean")[:new]     # a new card waits for its notebook (tools/card_hold.py)
    if not ids:
        return []
    out = []
    for c in ec.anki("cardsInfo", cards=ids):
        f = {k: ec.decode(v["value"]) for k, v in c["fields"].items()}
        out.append(LeanCard(c["cardId"], f["Front"], f["Kind"], f["Context"], f["Goal"],
                            json.loads(f["Target"]) if f["Target"] else [], f["Answer"], f["After"], f["Notes"],
                            json.loads(f["Variants"]) if f.get("Variants") else []))
    return out


def pick(card: LeanCard, rng=random) -> LeanCard:
    """The card itself or one of its variants, so a review can't be passed from one memorized string."""
    v = rng.choice([None, *card.variants])
    if v is None:
        return card
    return replace(card, front=v["front"], context=v.get("context", ""), goal=v["goal"],
                   targets=v.get("target") or [], answer=v["answer"])


# ---------- Drafts ----------


def inventory_text(after: str, width: int = 96) -> str:
    """What this card accepts, under its question (his request, Dec 10, 2026): the tactics unlocked
    so far and the lemma names by world. The list only; what each one does stays in the notebooks."""
    tactics, lemmas = lean_check.inventory(after)

    def line(label: str, names: list[str]) -> str:
        return textwrap.fill(", ".join(names), width=width, initial_indent=f"{label:<{pad}}", subsequent_indent=" " * pad)

    labels = ["Tactics:"] + [f"{w.replace('_', ' ')}:" for w in lemmas]
    pad = max(map(len, labels)) + 1
    out = ["You have", line("Tactics:", tactics)]
    out += [line(f"{w.replace('_', ' ')}:", names) for w, names in lemmas.items()]
    return "\n".join(out)


def check(kind: str, context: str, goal: str, targets: list[str], typed: str, after: str) -> lean_check.Result:
    if kind == "step":
        return lean_check.check_step(context, goal, targets, typed, after)
    return lean_check.check_proof(context, goal, typed, after)


HERE = "← you are here"
STOPPED = "← Lean stopped here"
_PAD = " " * 4


def _parts(goals: str) -> tuple[list[str], list[str]]:
    """One goal as (its hypotheses, its target); several goals, or none, as ([], every line)."""
    lines = goals.strip("\n").split("\n")
    turnstiles = [i for i, ln in enumerate(lines) if ln.startswith("⊢")]
    if len(turnstiles) != 1:
        return [], lines
    return lines[:turnstiles[0]], lines[turnstiles[0]:]


def _same(a: str, b: str) -> bool:
    return [ln.rstrip() for ln in a.strip().split("\n")] == [ln.rstrip() for ln in b.strip().split("\n")]


def transcript(trace: lean_check.Trace, left: str = "") -> str:
    """Where a proof stands, read top to bottom: the goal he started from, then each line that ran
    with the goal it left. Hypotheses are printed again only where a line changed them.

    left: the goals an unfinished proof leaves. The last line is marked as where he is when they
    are what it left; otherwise (cases still open elsewhere) they are listed under the lines.
    """
    out, known = [], None

    def state(goals: str, note: str = "") -> None:
        nonlocal known
        if not goals.strip():
            out.append(_PAD + "no goals left here" + (f"     {note}" if note else ""))
            return
        hyps, target = _parts(goals)
        lines = target if hyps and hyps == known else hyps + target
        known = hyps
        if note and goals.count("⊢") == 1:
            at = next(i for i, ln in enumerate(lines) if ln.startswith("⊢"))
            lines = [*lines[:at], f"{lines[at]}     {note}", *lines[at + 1:]]
        elif note:      # several goals: the mark goes on his line, above all of them
            out[-1] += f"     {note}"
        out.extend((_PAD + ln).rstrip() for ln in lines)

    if trace.start:
        out.append("Start")
        state(trace.start)
    here = bool(left) and bool(trace.steps) and _same(trace.steps[-1].goals, left)
    for i, s in enumerate(trace.steps, 1):
        out.append("")
        out.append(f"{f'{i}.':<4}{' '.join(s.line.split())}")
        state(s.goals, HERE if here and i == len(trace.steps) else "")
    if left and not here:
        out += ["", "Goals left:", *((_PAD + ln).rstrip() for ln in left.strip("\n").split("\n"))]
    return "\n".join(out)


def _forms(d: dict) -> list[tuple[str, dict]]:
    """The card and each variant, as (label, {context, goal, target, answer})."""
    return [("", d)] + [(f"variant {i}: ", v) for i, v in enumerate(d.get("variants") or [], 1)]


def validate(drafts: list[dict]) -> list[str]:
    """One line per problem; empty means every draft can be added."""
    problems = []
    for i, d in enumerate(drafts, 1):
        name = f"card {i} ({(d.get('goal') or '').strip() or 'no goal'})"
        shape = []
        kind = d.get("kind")
        if kind not in KINDS:
            shape.append(f"unknown kind {kind!r}")
        if d.get("after") not in lean_check.ORDER:
            shape.append(f"`after` isn't a lemma in lean/NNG.lean: {d.get('after')!r}")
        if not (d.get("ask") or "").strip():
            shape.append("no ask")
        if "\n" in (d.get("notes") or "").strip():
            shape.append("notes must be one line")
        for label, f in _forms(d):
            if not (f.get("goal") or "").strip():
                shape.append(f"{label}no goal")
            if not (f.get("answer") or "").strip():
                shape.append(f"{label}no answer")
            elif kind == "step" and "\n" in f["answer"].strip():
                shape.append(f"{label}a step's answer is one tactic on one line")
            if kind == "step" and not isinstance(f.get("target"), list):
                shape.append(f"{label}no target list (a step needs one; [] if the tactic finishes the goal)")
        problems += [f"{name}: {s}" for s in shape]
        if shape:
            continue
        if not lean_check.available():
            problems.append(f"{name}: lean isn't installed, so the reference can't be checked")
            continue
        for label, f in _forms(d):
            r = check(kind, f.get("context", ""), f["goal"], f.get("target") or [], f["answer"], d["after"])
            if not r.ok:
                problems.append(f"{name}: {label}reference fails its own check: " + r.message.replace("\n", " / "))
    return problems


def _front(ask: str, kind: str, f: dict, after: str) -> str:
    front = f"{ask.strip()}\n\n{lean_check.goal_text(f.get('context', ''), f['goal'], after)}"
    if kind == "step":
        front += "\n\nReach:\n" + ("\n".join(f["target"]) or "no goals left")
    return front


def front_for(d: dict) -> str:
    """What the card shows: the ask, then the goal as Lean prints it, then (steps) the goals to reach."""
    return _front(d["ask"], d["kind"], d, d["after"])


def to_note(d: dict, deck: str = LEAN_DECK) -> dict:
    step = d["kind"] == "step"
    variants = [{"front": _front(d["ask"], d["kind"], v, d["after"]), "context": v.get("context", ""),
                 "goal": v["goal"], "target": v.get("target") or [], "answer": v["answer"]}
                for v in d.get("variants") or []]
    dump = lambda x: encode(json.dumps(x, ensure_ascii=False))  # noqa: E731
    return {
        "deckName": deck,
        "modelName": LEAN_MODEL,
        "fields": {
            "Front": encode(front_for(d)), "Kind": d["kind"], "Context": encode(d.get("context", "")),
            "Goal": encode(d["goal"]), "Target": dump(d["target"]) if step else "",
            "Answer": encode(d["answer"]), "After": d["after"],
            "Notes": encode(d.get("notes", "")), "Source": encode(d.get("source", "")),
            "Variants": dump(variants) if variants else "",
        },
        "tags": sorted({LEAN_TAG, *d.get("tags", [])}),
    }


# ---------- The kind ----------


def reference_trace(card) -> lean_check.Trace | None:
    """The card's own answer run through Lean with the goal after each line; None without Lean."""
    if not lean_check.available():
        return None
    return lean_check.trace_proof(card.context, card.goal, card.answer.strip("\n"), card.after)


class LeanKind(Kind):
    """Natural Number Game steps and proofs. The rules of the review are in tools/drill_core.py."""
    key = log_name = rules = "lean"
    preformatted = True      # the goal is laid out in lines, as Lean prints it
    strip_answer = False     # a proof's indentation is part of it
    commands = "'?' shows the answer and has you type it, '??' explains it too (both Again), 's' skips, 'q' quits"

    def due(self, new: int = 0) -> list:
        return ec.due_lean_cards(new)

    def unseen(self) -> int:
        return len(ec.new_ids(f"note:{LEAN_MODEL}"))

    def unavailable(self) -> str:
        return "" if lean_check.available() else "lean isn't installed"

    def intro(self, n: int) -> str:
        return (f"{n} Lean card(s). A step is one tactic; a proof is as many lines as you like, "
                f"ended by a line with just '.'. {self.commands}.")

    def present(self, card, rng):
        return pick(card, rng)

    def is_multiline(self, card) -> bool:
        return card.kind == "proof"

    def front(self, card) -> str:
        """The front as Lean prints goals now: fronts stored before the game's `ℕ` notation say `MyNat`."""
        return card.front.replace("MyNat", "ℕ")

    def show(self, head: str, card) -> None:
        print(f"{head} (lean, {card.kind})")
        print(indented(self.front(card)))
        print()
        print(indented(self.under_front(card)))

    def under_front(self, card) -> str:
        return inventory_text(card.after)

    def prompt(self, card) -> str:
        return "  > " if card.kind == "step" else "  | "

    def check(self, card, answer: str) -> Verdict:
        typed, trace = answer.strip("\n"), None
        if card.kind == "proof":      # the same check, with the goal after each line for the transcript
            trace = lean_check.trace_proof(card.context, card.goal, typed, card.after)
            r = trace.result
        else:
            r = check(card.kind, card.context, card.goal, card.targets, typed, card.after)
        if r.timed_out:
            return Verdict("undecided", "Lean took too long")
        if r.partial:
            return Verdict("partial", r.message, detail=trace)
        return Verdict("passed") if r.ok else Verdict("failed", r.message, detail=trace, log="")

    def partial_line(self, v: Verdict) -> str:
        trace = v.detail
        if not getattr(trace, "steps", None):
            return "Runs so far. Goals left:\n" + indented(v.message)
        return "Runs so far.\n\n" + transcript(trace, left=v.message)

    def miss_line(self, v: Verdict) -> str:
        """A line that failed, under the lines that ran before it."""
        trace = v.detail
        if not getattr(trace, "failed", "") or not trace.start:
            return v.message
        ran = transcript(trace)
        n = len(trace.steps) + 1
        return f"{ran}\n\n{f'{n}.':<4}{' '.join(trace.failed.split())}     {STOPPED}\n{indented(v.message, 4)}"

    def reference_text(self, card) -> str:
        """The card's proof read top to bottom, as a partial proof is shown: the goal it starts from,
        then each line with the goal it leaves (his request, Dec 12, 2026). The bare answer when
        Lean can't run it."""
        trace = reference_trace(card)
        if trace is None or trace.failed or not trace.steps or trace.result.timed_out:
            return card.answer
        return transcript(trace)

    def same_text(self, typed: str, card) -> bool:
        return " ".join(typed.split()) == " ".join(card.answer.split())

    def explain_parts(self, card) -> tuple[str, str, str, str]:
        return card.front, card.answer, card.notes, ""

