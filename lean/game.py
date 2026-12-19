"""How a Lean lesson notebook checks a proof and shows the goals.

    import checks03 as check      # the notebook's own checks; importing it adds the two cell magics

    %%prove 1                     # exercise 1: the lines under it are the proof
    %%play (a : ℕ) : a + 0 = a      # any statement: run the lines under it and show the goals

Everything is run by tools/lean_check.py, the checker the Lean cards use, against lean/NNG.lean.
A check prints and never raises, so "Run All" still gets to the end. Each proof checked is one
line in the private run log (tools/lesson.py): passed or not, never the proof.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lean_check  # noqa: E402  (tools/lean_check.py: the one way Lean is run here)
import lesson  # noqa: E402  (tools/lesson.py: each checked proof is one line in the private run log)

NOT_CHECKED = "not-checked"   # Lean timed out, or the check itself failed: not a run of his
NO_LEAN = "Lean isn't installed here, so this can't be checked. It comes from elan: https://github.com/leanprover/elan"


@dataclass(frozen=True)
class Level:
    """One level of the game: the lemma it proves, and the last lemma he may already use."""
    name: str      # the lemma's name in the game, as in lean/NNG.lean; "" for a level that names none
    context: str   # "(m : ℕ)"
    goal: str      # "m * 1 = m"
    after: str     # the lemma just before this level, in the game's order
    forbid: frozenset[str] = frozenset()   # tactics or lemmas this exercise sets aside, though unlocked
    world: str = ""   # set only for an exercise after a world's last lemma that still belongs to that world


def statement(level: Level) -> str:
    """The level as a Lean theorem line."""
    head = f"theorem {level.name}" if level.name else "example"
    return " ".join(f"{head} {level.context}".split()) + f" : {level.goal}"


def _blank(proof) -> bool:
    if proof is ... or proof is None or not isinstance(proof, str):
        return True
    return not any(ln.split("--", 1)[0].strip() for ln in proof.split("\n"))


def _first(goals: str) -> tuple[list[str], str]:
    """The first goal as (its hypothesis lines, its `⊢` line); ([], "") when no goal is left."""
    blocks = [b for b in goals.split("\n\n") if "⊢" in b]
    if not blocks:
        return [], ""
    above, target = blocks[0].split("⊢", 1)
    hyps = [ln.strip() for ln in above.split("\n") if ln.strip() and not ln.startswith("case ")]
    return hyps, "⊢ " + " ".join(target.split())


def _named(hyps: list[str]) -> dict[str, str]:
    """Each name above the `⊢` with what it is: `a b : ℕ` gives a and b; a wrapped line joins the one above."""
    joined: list[str] = []
    for ln in hyps:
        if " : " in ln or not joined:
            joined.append(ln)
        else:
            joined[-1] += " " + ln
    out = {}
    for ln in joined:
        names, _, kind = ln.partition(" : ")
        out.update({name: kind for name in names.split()})
    return out


def _target(goals: str, before: str = "") -> str:
    """One line for the goals after a step: the first goal's `⊢` line, and how many more there are.

    When the step changed what stands above the `⊢` (`rw [h] at h2`, `intro h`, `apply f at h`),
    the lines that are new there are shown, and the `⊢` line only if it changed too.
    """
    hyps, target = _first(goals)
    if not target:
        return "no goals"
    more = sum("⊢" in b for b in goals.split("\n\n")) - 1
    was_hyps, was_target = _first(before)
    was = _named(was_hyps)
    fresh: dict[str, list[str]] = {}   # what each new or changed name is, grouped as Lean prints them
    for name, kind in _named(hyps).items():
        if was.get(name) != kind:
            fresh.setdefault(kind, []).append(name)
    new = [f"{' '.join(names)} : {kind}" for kind, names in fresh.items()] if before else []
    shown = "   ".join([*new, *([target] if target != was_target or not new else [])])
    return shown + (f"   (and {more} more goal{'s' if more > 1 else ''})" if more else "")


def _indented(text: str) -> str:
    return "\n".join("  " + ln if ln.strip() else "" for ln in text.split("\n"))


def _steps(trace: lean_check.Trace) -> str:
    """Each line that ran, with the goal it left."""
    before = [trace.start, *(s.goals for s in trace.steps)]
    shown = [(" ".join(s.line.split()), _target(s.goals, before[i])) for i, s in enumerate(trace.steps)]
    if not shown:
        return ""
    wide = max(len(line) for line, _ in shown)
    return "\n".join(f"  {line:<{wide}}   {goal}" for line, goal in shown)


def _report(trace: lean_check.Trace) -> tuple[str, str, str | None]:
    """(verdict, the rest, the run log's error) for a proof that was run. The error is None for a
    pass or for goals left, "locked" for a tactic not yet unlocked, "LeanError" where Lean stopped
    at a line, and NOT_CHECKED when nothing was checked."""
    r, steps = trace.result, _steps(trace)
    if r.ok:
        return "correct.", steps, None
    if r.timed_out:
        return "Lean took too long, so this wasn't checked. Run the cell again.", "", NOT_CHECKED
    if r.partial:
        n = r.message.count("⊢")
        left = "1 goal is left" if n == 1 else f"{n} goals are left"
        return f"not yet. Every line ran, and {left}.", f"{steps}\n\nGoals now:\n{_indented(r.message)}", None
    if not trace.failed and not trace.steps:   # refused before Lean ran: a tactic the game hasn't given him yet
        return f"not yet. {r.message}", "", "locked"
    before = trace.steps[-1].goals if trace.steps else trace.start
    parts = [steps] if steps else []
    parts.append(f"Lean says:\n{_indented(r.message)}")
    if before and "⊢" not in r.message:   # Lean's message for a failed rewrite already shows the goal
        parts.append(f"Goals before that line:\n{_indented(before)}")
    where = f"Lean stopped at `{' '.join(trace.failed.split())}`." if trace.failed else "Lean stopped."
    return f"not yet. {where}", "\n\n".join(parts), "LeanError"


def check(n: int, level: Level, proof=..., checks: str | None = None, table: dict | None = None) -> None:
    """Exercise n: run his proof of the level and print how it went, with the goal after each line.

    `checks` and `table` are the calling checks file's `__file__` and EXERCISES: with them the run
    is one line in the private run log (tools/lesson.py), passed or not and the error's name, never
    the proof. A timeout or a failure of the check itself is not his run and is not logged."""
    try:
        if not lean_check.available():
            print(f"Exercise {n}: {NO_LEAN}")
            return
        if _blank(proof):
            goal = lean_check.goal_text(level.context, level.goal, level.after, level.world)
            print(f"Exercise {n}: type your proof under the %%prove line, one tactic to a line.\n\nGoal:\n{_indented(goal)}")
            return
        verdict, rest, error = _report(lean_check.trace_proof(level.context, level.goal, proof, level.after, level.forbid, level.world))
    except Exception as e:  # the notebook must keep running whatever he typed
        verdict, rest, error = f"not yet. The check itself failed ({type(e).__name__}: {' '.join(str(e).split())[:160]}).", "", NOT_CHECKED
    print(f"Exercise {n}: {verdict}" + (f"\n\n{rest}" if rest else ""))
    if error != NOT_CHECKED:
        lesson.table_run(checks, table, n, verdict == "correct.", error)


def split_statement(text: str) -> tuple[str, str]:
    """`(a : ℕ) : a + 0 = a` as (context, goal): the first colon outside brackets divides them."""
    depth = 0
    for i, ch in enumerate(text):
        depth += ch in "([{"
        depth -= ch in ")]}"
        if ch == ":" and depth == 0 and text[i + 1: i + 2] != "=":
            return text[:i].strip(), text[i + 1:].strip()
    if text.strip():
        return "", text.strip()   # nothing to introduce: `(2 : ℕ) = succ 1`
    raise ValueError("write the statement as `(a b : ℕ) : a + b = b + a`")


def play(text: str, proof: str, after: str) -> None:
    """Run some tactics on any statement and print the goal after each line. Not an exercise: nothing is counted."""
    try:
        if not lean_check.available():
            print(NO_LEAN)
            return
        context, goal = split_statement(text)
        if _blank(proof):
            print(f"Goal:\n{_indented(lean_check.goal_text(context, goal, after))}")
            return
        trace = lean_check.trace_proof(context, goal, proof, after)
        verdict, rest, _ = _report(trace)
    except Exception as e:
        print(f"That didn't run ({type(e).__name__}: {' '.join(str(e).split())[:160]}).")
        return
    said = {"correct.": "Proved."}.get(verdict, verdict.removeprefix("not yet. "))
    print(said + (f"\n\n{rest}" if rest else ""))


def magics(exercises: dict, after: str) -> None:
    """Add %%prove and %%play to the running notebook. Outside a notebook this does nothing.

    `exercises` maps a number to its check (ex1, ex2, ...); `after` is the lemma %%play may use
    up to when its line doesn't say (`%%play --after mul_comm (a b : ℕ) : ...`).
    """
    try:
        ip = get_ipython()  # noqa: F821  (defined inside IPython only)
    except NameError:
        return

    def prove(line: str, cell: str) -> None:
        n = line.strip()
        if not n.isdigit() or int(n) not in exercises:
            print(f"%%prove takes an exercise number: {', '.join(str(k) for k in sorted(exercises))}.")
            return
        exercises[int(n)](cell)

    def play_magic(line: str, cell: str) -> None:
        text, upto = line.strip(), after
        if text.startswith("--after"):
            _, upto, text = (text.split(None, 2) + ["", ""])[:3]
        play(text, cell, upto)

    ip.register_magic_function(prove, magic_kind="cell", magic_name="prove")
    ip.register_magic_function(play_magic, magic_kind="cell", magic_name="play")
