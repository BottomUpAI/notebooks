"""Check a Natural Number Game answer by running it through lean.

Pure: no Anki and no printing. Each check writes one small file (the prelude
lean/NNG.lean, cut off after the last lemma the card allows, then the answer)
and runs `lean` on it. A step passes when the goals left read exactly as the
card's targets; a proof passes when Lean has no complaint. A proof whose lines all
run and leave goals is partial: unfinished, not wrong. `trace_proof` is `check_proof`
that also returns the goals after each line, for the lesson notebooks.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

PRELUDE = Path(__file__).resolve().parent.parent / "lean" / "NNG.lean"
TIMEOUT = 30  # seconds for one lean run
_MARK = re.compile(r"^-- @lemma (\S+)\s*$", re.M)

ORDER: list[str] = _MARK.findall(PRELUDE.read_text())

# Tactics each world unlocks, from the game's level files.
WORLD_TACTICS: dict[str, set[str]] = {
    "tutorial": {"rfl", "rw", "nth_rewrite", "repeat"},
    "addition": {"induction"},
    "multiplication": set(),
}
WORLDS = ["tutorial", "addition", "multiplication"]
_FIRST = {"tutorial": "one_eq_succ_zero", "addition": "zero_add", "multiplication": "mul_zero"}
WORLD_OF: dict[str, str] = {}
_w = "tutorial"
for _name in ORDER:
    _w = next((w for w, first in _FIRST.items() if first == _name), _w)
    WORLD_OF[_name] = _w

# Never part of a game answer, wherever they appear (`rw [by simp]`).
_NEVER = {"by", "fun", "show", "from", "sorry", "sorryAx", "λ"}
_WORD = re.compile(r"[A-Za-z_λ][A-Za-z_0-9']*")
_NAME = r"[A-Za-z_][A-Za-z_0-9']*"
# An argument to a lemma: a name, a numeral, or a bracketed sum or product of those (`(succ d)`, `(a * b + 0)`).
_ATOM = rf"(?:{_NAME}|\d+|\([A-Za-z_0-9'+*\s()]*\))"
_RULE = re.compile(rf"(?:←\s*)?({_NAME})((?:\s+{_ATOM})*)")
_AT = rf"(?:\s+at\s+{_NAME}(?:\s+{_NAME})*(?:\s+⊢)?)?"
_REWRITE = re.compile(rf"(?:rw|nth_rewrite\s+\d+)\s*\[(.*)\]{_AT}")
_INDUCTION = re.compile(rf"induction\s+{_NAME}\s+with\s+{_NAME}\s+{_NAME}")


@dataclass
class Result:
    ok: bool
    message: str  # "" when ok; otherwise what to show him
    timed_out: bool = False
    partial: bool = False  # a proof: every line ran and goals are left; the message is those goals


def available() -> bool:
    return shutil.which("lean") is not None


def prelude_upto(after: str) -> str:
    """The header and every lemma through `after`."""
    if after not in ORDER:
        raise ValueError(f"unknown lemma: {after}")
    text = PRELUDE.read_text()
    i = ORDER.index(after)
    end = f"-- @lemma {ORDER[i + 1]}\n" if i + 1 < len(ORDER) else "-- @end"
    return text[: text.rindex(end)]   # the last one: the file's opening comment also names `-- @end`


def allowed_tactics(after: str) -> set[str]:
    """Tactics unlocked on the level that comes after `after` (the one being played)."""
    if after not in ORDER:
        raise ValueError(f"unknown lemma: {after}")
    i = ORDER.index(after)
    playing = ORDER[min(i + 1, len(ORDER) - 1)]
    out: set[str] = set()
    for w in WORLDS[: WORLDS.index(WORLD_OF[playing]) + 1]:
        out |= WORLD_TACTICS[w]
    return out


def _segments(typed: str) -> list[str]:
    """His answer as single tactics: comments dropped, a rewrite list kept whole across lines."""
    text = "\n".join(ln.split("--", 1)[0] for ln in typed.replace("<-", "←").split("\n"))
    out, depth, cur = [], 0, ""
    for ch in text.replace("<;>", ";"):
        depth += ch == "["
        depth -= ch == "]"
        if ch in ";\n" and depth <= 0:
            out.append(cur)
            cur = ""
        else:
            cur += " " if ch == "\n" else ch
    out.append(cur)
    return [seg.strip().lstrip("·").strip() for seg in out if seg.strip().lstrip("·").strip()]


def _refused_tactic(seg: str, allowed: set[str]) -> str:
    m = _WORD.match(seg)
    word = m.group(0) if m else seg.split()[0]
    if word not in allowed:
        return f"`{word}` isn't in the game yet."
    odd = f"`{seg}` isn't a form the game uses."
    if word == "rfl":
        return "" if seg == "rfl" else odd
    if word == "repeat":
        rest = seg[len(word):].strip()
        return _refused_tactic(rest, allowed) if rest else odd
    if word == "induction":
        return "" if _INDUCTION.fullmatch(seg) else odd + " The game's form is `induction n with d hd`."
    m = _REWRITE.fullmatch(seg)
    if not m:
        return odd
    for rule in m.group(1).split(","):
        rule = rule.strip()
        r = _RULE.fullmatch(rule)
        if not r or (r.group(2).strip() and r.group(1) not in ORDER):
            return (f"`{rule}` isn't something the game's rw takes: use a lemma's name "
                    "(with arguments if you like) or a hypothesis.")
    return ""


def refused(typed: str, after: str) -> str:
    """Why this answer isn't the game's (a tactic not unlocked yet, or a form the game doesn't use), or ''.

    Runs before Lean does. Each tactic must be one of the game's, in the game's shape, and a
    rewrite list may hold only lemma names (with plain arguments) and hypotheses, so nothing
    else can ride along inside one.
    """
    allowed = allowed_tactics(after)
    segments = _segments(typed)
    for seg in segments:
        for w in _WORD.findall(seg):
            if w in _NEVER:
                return f"`{w}` isn't in the game yet."
    for seg in segments:
        why = _refused_tactic(seg, allowed)
        if why:
            return why
    return ""


def _body(typed: str) -> list[str]:
    """His lines, placed under `by`: tabs are two spaces, relative indentation kept.

    Lean wants bullets in the same column as the tactic before them, so bullets
    typed deeper than the first line are pulled back to it, with what's under them.
    Without bullets every line goes in one column.
    """
    lines = [ln.expandtabs(2).rstrip() for ln in typed.replace("<-", "←").split("\n")]
    lines = [ln for ln in lines if ln.strip()]
    if not lines:
        return []
    indent = lambda ln: len(ln) - len(ln.lstrip())  # noqa: E731
    base = min(indent(ln) for ln in lines)
    bullets = [indent(ln) for ln in lines if ln.lstrip().startswith("·")]
    if not bullets:  # the game has no indentation; cases indented under `induction` mean nothing to Lean
        return ["  " + ln.lstrip() for ln in lines]
    shift = min(bullets) - base
    out = []
    for ln in lines:
        n = indent(ln)
        n = n - shift if shift and n >= base + shift else n
        out.append("  " + " " * (n - base) + ln.lstrip())
    return out


_HEAD = re.compile(r"^(?:.*?):(\d+):(\d+): (error|warning|info)(?:\([^)]*\))?: ?(.*)$")


def _run(source: str) -> tuple[list[tuple[int, str, str]], str] | None:
    """Run lean; (messages as (line, kind, text), text printed before any message). None on timeout."""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "check.lean"
        f.write_text(source)
        try:
            p = subprocess.run(["lean", str(f)], capture_output=True, text=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            return None
        raw = (p.stdout + p.stderr).replace(str(f), "check").replace(d, "")
    msgs: list[tuple[int, str, str]] = []
    loose: list[str] = []
    for ln in raw.splitlines():
        m = _HEAD.match(ln)
        if m:
            msgs.append((int(m.group(1)), m.group(3), m.group(4)))
        elif msgs:
            line, kind, text = msgs[-1]
            msgs[-1] = (line, kind, text + "\n" + ln)
        else:
            loose.append(ln)
    return msgs, "\n".join(loose).strip()


def _statement(context: str, goal: str, after: str) -> list[str]:
    head = prelude_upto(after).rstrip("\n").split("\n")
    ctx = f"{context.strip()} " if context.strip() else ""
    return head + ["", f"example {ctx}: {goal.strip()} := by"]


def goal_text(context: str, goal: str, after: str) -> str:
    """The goal as Lean prints it, hypotheses included."""
    lines = _statement(context, goal, after) + ["  trace_state", "  sorry"]
    got = _run("\n".join(lines) + "\n")
    if got is None:
        raise ValueError("lean took too long")
    msgs, loose = got
    errors = [t for _, kind, t in msgs if kind == "error"]
    if errors or not loose:
        raise ValueError(f"lean can't state `{goal}`: {errors[0] if errors else 'no goal printed'}")
    return loose


def _timeout() -> Result:
    return Result(False, "Lean took too long.", timed_out=True)


def _goals(printed: str) -> list[str]:
    """The `⊢` line of each goal in what trace_state printed, spaces collapsed."""
    out = []
    for block in re.split(r"\n\s*\n", printed):
        if "⊢" in block:
            out.append(" ".join(block.split("⊢", 1)[1].split()))
    return out


def check_step(context: str, goal: str, targets: list[str], typed: str, after: str) -> Result:
    """One tactic; the goals left must read as `targets`, in order ([] means it finishes the goal).

    Goals are compared as printed, which is what the card shows him.
    """
    why = refused(typed, after)
    if why:
        return Result(False, why)
    lines = _statement(context, goal, after) + _body(typed)
    if targets:
        lines += ["  trace_state", "  all_goals sorry"]
    got = _run("\n".join(lines) + "\n")
    if got is None:
        return _timeout()
    msgs, printed = got
    for _line, kind, text in msgs:
        if kind == "error":
            return Result(False, text.strip())
    if not targets:
        return Result(True, "")
    wanted = [" ".join(t.split()) for t in targets]
    left = _goals(printed)
    if left == wanted:
        return Result(True, "")
    want = "\n".join(f"  {t}" for t in wanted)
    if not left:
        return Result(False, f"That finished the goal. The card wants the single step to:\n{want}")
    gives = "\n".join(f"  {g}" for g in left)
    return Result(False, f"That gives:\n{gives}\nThe card wants:\n{want}")


_UNSOLVED = "unsolved goals"


def check_proof(context: str, goal: str, typed: str, after: str) -> Result:
    """His lines as the proof: finished, wrong (a line fails), or partial (they run and goals are left).

    Lean's only complaint about a partial proof is "unsolved goals", once for the proof or once
    for each case left open, and under it the goals as the game would show them.
    """
    why = refused(typed, after)
    if why:
        return Result(False, why)
    got = _run("\n".join(_statement(context, goal, after) + _body(typed)) + "\n")
    if got is None:
        return _timeout()
    wrong = [text.strip() for _line, kind, text in got[0] if kind == "error" or "sorry" in text]
    if not wrong:
        return Result(True, "")
    if all(text.startswith(_UNSOLVED) for text in wrong):
        return Result(False, "\n\n".join(text[len(_UNSOLVED):].strip() for text in wrong), partial=True)
    return Result(False, wrong[0])


# ---------- A proof with the goals after each line (the lesson notebooks) ----------


@dataclass
class Step:
    line: str   # his line, as typed
    goals: str  # the goals after it, as Lean prints them; "" when none are left


@dataclass
class Trace:
    result: Result     # as check_proof gives it
    steps: list[Step]  # the lines that ran, in order
    failed: str = ""   # the line Lean stopped at, when one failed
    start: str = ""    # the goal before his first line


def _run_json(source: str) -> list[dict] | None:
    """Run lean --json; its messages in the order printed. None on timeout."""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "check.lean"
        f.write_text(source)
        try:
            p = subprocess.run(["lean", "--json", str(f)], capture_output=True, text=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            return None
        raw = (p.stdout + p.stderr).replace(str(f), "check").replace(d, "")
    out = []
    for ln in raw.splitlines():
        try:
            msg = json.loads(ln)
        except ValueError:
            continue
        if isinstance(msg, dict) and "severity" in msg:
            out.append(msg)
    return out


def trace_proof(context: str, goal: str, typed: str, after: str) -> Trace:
    """check_proof, and the goals after each of his lines.

    A `trace_state` goes in after every line that ends a tactic (not inside a rewrite list
    that runs over several lines), in that line's own column, so it changes nothing. Lean
    stops at the first line that fails; the lines before it still report.
    """
    why = refused(typed, after)
    if why:
        return Trace(Result(False, why), [])
    head = _statement(context, goal, after)
    source, at, lines = list(head), {}, []   # at: source line of a trace_state -> index into lines
    pending, depth = [], 0
    source.append("  trace_state")
    at[len(source)] = -1   # the goal he starts from
    for ln in _body(typed):
        source.append(ln)
        code = ln.split("--", 1)[0]
        if not code.strip().lstrip("·").strip():   # a comment, or a bullet alone on its line
            continue
        pending.append(code.strip())
        depth += code.count("[") - code.count("]")
        if depth > 0:   # inside a rewrite list that runs on to the next line
            continue
        lines.append("\n".join(pending))
        pending, depth = [], 0
        source.append(" " * (len(ln) - len(ln.lstrip(" ·"))) + "trace_state")
        at[len(source)] = len(lines) - 1
    got = _run_json("\n".join(source) + "\n")
    if got is None:
        return Trace(_timeout(), [])
    goals: dict[int, str] = {}
    wrong: list[tuple[int, str]] = []
    for msg in got:
        line, text = msg.get("pos", {}).get("line", 0), msg.get("data", "")
        if msg["severity"] == "error" or "sorry" in text:
            wrong.append((line, text.strip()))
        elif line in at:
            goals[at[line]] = text.strip()
    start = goals.pop(-1, "")
    steps = [Step(lines[i], goals[i]) for i in sorted(goals)]
    if not wrong:
        return Trace(Result(True, ""), steps, start=start)
    if all(text.startswith(_UNSOLVED) for _, text in wrong):
        left = "\n\n".join(text[len(_UNSOLVED):].strip() for _, text in wrong)
        return Trace(Result(False, left, partial=True), steps, start=start)
    line, text = next((w for w in wrong if not w[1].startswith(_UNSOLVED)), wrong[0])
    failed = ""
    for src, i in sorted(at.items()):   # the trace_state after a line sits just below it
        if i >= 0 and line < src:
            failed = lines[i]
            break
    return Trace(Result(False, text), steps, failed, start)
