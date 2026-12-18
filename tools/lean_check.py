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
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

PRELUDE = Path(__file__).resolve().parent.parent / "lean" / "NNG.lean"
TIMEOUT = 30  # seconds for one lean run
_MARK = re.compile(r"^-- @lemma (\S+)\s*$", re.M)

_WORLD_MARK = re.compile(r"^-- @world (\S+)\s*$", re.M)

ORDER: list[str] = _MARK.findall(PRELUDE.read_text())

# Tactics each world unlocks, from the game's level files.
WORLD_TACTICS: dict[str, set[str]] = {
    "tutorial": {"rfl", "rw", "nth_rewrite", "repeat"},
    "addition": {"induction"},
    "multiplication": set(),
    "power": set(),
    "implication": {"exact", "apply", "intro", "symm"},
    "algorithm": {"simp", "simp_add", "trivial", "contrapose", "decide"},
    "advanced_addition": {"cases"},
    "le": {"use", "left", "right"},
    "advanced_multiplication": {"tauto", "have"},
}
# What a world's file must import, beyond plain Lean. These come from Mathlib, which lives
# outside this repository (tools/lean_mathlib.sh); the worlds with no entry run without it.
WORLD_IMPORTS: dict[str, tuple[str, ...]] = {
    "implication": ("Mathlib.Tactic.ApplyAt",),
    "algorithm": ("Mathlib.Tactic.Contrapose",),
    "advanced_multiplication": ("Mathlib.Tactic.Tauto", "Mathlib.Tactic.Have"),
}
NO_MATHLIB = "This world needs Mathlib, which isn't set up here. Run: sh tools/lean_mathlib.sh"
# The worlds each world stands on directly, from the imports of the game's level files. A level
# sees its own world's lemmas so far and every lemma of the worlds below it, and nothing else.
DEPENDS: dict[str, tuple[str, ...]] = {
    "tutorial": (),
    "addition": ("tutorial",),
    "multiplication": ("addition",),
    "power": ("multiplication",),
    "implication": ("addition",),
    "algorithm": ("implication",),
    "advanced_addition": ("algorithm",),
    "le": ("advanced_addition",),
    "advanced_multiplication": ("le", "multiplication"),
}


def _blocks(text: str) -> tuple[str, dict[str, str]]:
    """The file's header, and each world's text by name, in the file's order."""
    parts = _WORLD_MARK.split(text[: text.rindex("-- @end")])   # header, name, block, name, block, ...
    return parts[0], dict(zip(parts[1::2], parts[2::2]))


WORLDS: list[str] = list(_blocks(PRELUDE.read_text())[1])
WORLD_OF: dict[str, str] = {name: w for w, block in _blocks(PRELUDE.read_text())[1].items() for name in _MARK.findall(block)}


def below(world: str) -> list[str]:
    """Every world `world` stands on, directly or not, in the file's order."""
    seen: set[str] = set()
    todo = list(DEPENDS[world])
    while todo:
        w = todo.pop()
        if w not in seen:
            seen.add(w)
            todo += DEPENDS[w]
    return [w for w in WORLDS if w in seen]


def playing(after: str, world: str = "") -> str:
    """The world of the level played once `after` is the last lemma above it in the file.

    That is the world of the lemma after `after`. A level that comes after a world's last lemma
    and still belongs to that world (an extra exercise at the end of a world) says so with
    `world`, which may only be `after`'s own world or that next one.
    """
    if after not in ORDER:
        raise ValueError(f"unknown lemma: {after}")
    i = ORDER.index(after)
    nxt = WORLD_OF[ORDER[min(i + 1, len(ORDER) - 1)]]
    if world and world not in (WORLD_OF[after], nxt):
        raise ValueError(f"a level after {after} is in {WORLD_OF[after]} or {nxt} world, not {world}")
    return world or nxt


# Never part of a game answer, wherever they appear (`rw [by simp]`).
_NEVER = {"by", "fun", "show", "from", "sorry", "sorryAx", "λ"}
_WORD = re.compile(r"[A-Za-z_λ][A-Za-z_0-9']*")
_NAME = r"[A-Za-z_][A-Za-z_0-9']*"
# An argument to a lemma: a name, a numeral, or a bracketed sum or product of those (`(succ d)`, `(a * b + 0)`, `(a ^ d)`).
_ATOM = rf"(?:{_NAME}|\d+|\([A-Za-z_0-9'+*^\s()]*\))"
_RULE = re.compile(rf"(?:←\s*)?({_NAME})((?:\s+{_ATOM})*)")
_AT = rf"(?:\s+at\s+{_NAME}(?:\s+{_NAME})*(?:\s+⊢)?)?"
_REWRITE = re.compile(rf"(?:rw|nth_rewrite\s+\d+)\s*\[(.*)\]{_AT}")
_INDUCTION = re.compile(rf"induction\s+{_NAME}\s+with\s+{_NAME}\s+{_NAME}")
_GENERALIZING = re.compile(rf"induction\s+{_NAME}\s+with\s+{_NAME}\s+{_NAME}\s+generalizing\s+{_NAME}")


@dataclass
class Result:
    ok: bool
    message: str  # "" when ok; otherwise what to show him
    timed_out: bool = False
    partial: bool = False  # a proof: every line ran and goals are left; the message is those goals


def available() -> bool:
    return shutil.which("lean") is not None


def mathlib_home() -> Path:
    """The Lake project that holds Mathlib: $LEAN_MATHLIB_HOME, or lean-mathlib beside this repository."""
    return Path(os.environ.get("LEAN_MATHLIB_HOME") or PRELUDE.parent.parent.parent / "lean-mathlib")


def _lean_path() -> str:
    """LEAN_PATH for Mathlib and what it stands on, or "" when it isn't set up."""
    libs = sorted(mathlib_home().glob(".lake/packages/*/.lake/build/lib/lean"))
    return os.pathsep.join(str(p) for p in libs) if any(p.parts[-5] == "mathlib" for p in libs) else ""


def imports_for(after: str, world: str = "") -> list[str]:
    """The imports the level after `after` runs with: its world's and those of the worlds below it."""
    world = playing(after, world)
    return [m for w in [*below(world), world] for m in WORLD_IMPORTS.get(w, ())]


def _env(source: str) -> dict | None:
    """The environment for one lean run: with Mathlib on the path when the file imports anything.

    Mathlib's prebuilt files only load in the Lean they were built with, so such a run uses the
    Mathlib project's toolchain rather than elan's default (which moves when `stable` does).
    """
    if not source.startswith("import "):
        return None
    env = {**os.environ, "LEAN_PATH": _lean_path()}
    toolchain = mathlib_home() / "lean-toolchain"
    if toolchain.is_file():
        env["ELAN_TOOLCHAIN"] = toolchain.read_text().strip()
    return env


def prelude_upto(after: str, world: str = "") -> str:
    """What a level sees: the header, the worlds its world stands on, and its own world through `after`.

    `after` is the lemma just above the level in the file. For a world's first level that is the
    last lemma of the world before it in the file, which the level sees only if its world stands
    on that one. `world` is as in `playing`.
    """
    world = playing(after, world)
    header, blocks = _blocks(PRELUDE.read_text())
    out = "".join(f"import {m}\n" for m in imports_for(after, world)) + header + "".join(f"-- @world {w}\n{blocks[w]}" for w in below(world))
    if WORLD_OF[after] == world:
        own = blocks[world]
        start = own.index(f"-- @lemma {after}\n")
        end = own.find("-- @lemma ", start + 1)
        out += f"-- @world {world}\n" + (own if end < 0 else own[:end])
    else:   # the world's first level: what the world opens with (its definitions and tactics)
        out += f"-- @world {world}\n" + blocks[world][: blocks[world].index("-- @lemma ")]
    return out


def allowed_tactics(after: str, world: str = "") -> set[str]:
    """Tactics unlocked on the level that comes after `after` (the one being played)."""
    world = playing(after, world)
    out: set[str] = set()
    for w in [*below(world), world]:
        out |= WORLD_TACTICS[w]
    return out


# The order the game introduces its tactics in, for the inventory.
_GAME_ORDER = ["rfl", "rw", "repeat", "nth_rewrite", "induction", "exact", "apply", "intro", "symm", "simp", "simp_add",
               "trivial", "contrapose", "decide", "cases", "use", "left", "right", "have", "tauto"]


def inventory(after: str) -> tuple[list[str], dict[str, list[str]]]:
    """What the level after `after` may use, as the game's inventory lists it: the tactics, in the
    order the worlds unlock them, and the lemma names by world, in the file's order. Names only."""
    world = playing(after)
    tactics = [t for w in [*below(world), world] for t in sorted(WORLD_TACTICS[w], key=_GAME_ORDER.index)]
    lemmas: dict[str, list[str]] = {}
    for name in _MARK.findall(prelude_upto(after)):
        lemmas.setdefault(WORLD_OF[name], []).append(name)
    return tactics, lemmas


# Tactics that take a term (Implication World on). A term here is names, numerals, brackets and
# the arithmetic signs: no dots, so no `Nat.rec` or `h.symm`; and the words in _NEVER are refused
# anywhere in an answer, so no `by`, `fun` or `sorry` can ride along inside one.
_TERM = r"[A-Za-z_0-9'()+*^=≠\s]+?"
_TERM_TACTICS = {
    "exact": re.compile(rf"exact\s+{_TERM}"),
    "apply": re.compile(rf"apply\s+{_TERM}(?:\s+at\s+{_NAME})?"),
    "intro": re.compile(rf"intro(?:\s+{_NAME})*"),
    "symm": re.compile(rf"symm(?:\s+at\s+{_NAME})?"),
}
# A statement, for `have h : ...`: a term, with the signs of the later worlds.
_PROP = r"[A-Za-z_0-9'()+*^=≠≤∨∧∃¬→,\s]+?"
_TERM_TACTICS |= {
    "use": re.compile(rf"use\s+{_TERM}"),
    "cases": re.compile(rf"cases\s+{_NAME}(?:\s+with\s+{_NAME}(?:\s+{_NAME})?)?"),
    "have": re.compile(rf"have\s+{_NAME}\s*(?::\s*{_PROP}|:=\s*{_TERM})"),
    "simp": re.compile(rf"simp\s+only\s*\[\s*{_NAME}(?:\s*,\s*{_NAME})*\s*\]"),
    "contrapose": re.compile(rf"contrapose!\s+{_NAME}"),
}
_FORM = {"exact": "exact h", "apply": "apply h` or `apply h at h2", "intro": "intro h", "symm": "symm` or `symm at h",
         "use": "use c", "cases": "cases n with d`, `cases h with a b` or `cases h",
         "have": "have h : statement` or `have h := lemma a b", "simp": "simp only [lemma, lemma]",
         "contrapose": "contrapose! h"}
# Tactics typed as one word and nothing else.
_BARE = {"rfl", "trivial", "decide", "left", "right", "tauto", "simp_add"}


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
    if word in _BARE:
        return "" if seg == word else odd + f" It is typed alone: `{word}`."
    if word == "repeat":
        rest = seg[len(word):].strip()
        return _refused_tactic(rest, allowed) if rest else odd
    if word in _TERM_TACTICS:
        return "" if _TERM_TACTICS[word].fullmatch(seg) else odd + f" The game's form is `{_FORM[word]}`."
    if word == "induction":
        if "have" in allowed and _GENERALIZING.fullmatch(seg):   # Advanced Multiplication World on
            return ""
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


def refused(typed: str, after: str, forbid: frozenset[str] = frozenset(), world: str = "") -> str:
    """Why this answer isn't the game's (a tactic not unlocked yet, or a form the game doesn't use), or ''.

    Runs before Lean does. Each tactic must be one of the game's, in the game's shape, and a
    rewrite list may hold only lemma names (with plain arguments) and hypotheses, so nothing
    else can ride along inside one. `forbid` names tactics or lemmas that one exercise sets
    aside, though the game has unlocked them (a lesson notebook's "without simp_add"). `world`
    is as in `playing`.
    """
    if imports_for(after, world) and not _lean_path():
        return NO_MATHLIB
    allowed = allowed_tactics(after, world)
    segments = _segments(typed)
    for seg in segments:
        for w in _WORD.findall(seg):
            if w in _NEVER:
                return f"`{w}` isn't in the game yet."
            if w in forbid:
                return f"`{w}` is set aside in this exercise. Do it without `{w}`."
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
            p = subprocess.run(["lean", str(f)], capture_output=True, text=True, timeout=TIMEOUT, env=_env(source))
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


def _statement(context: str, goal: str, after: str, world: str = "") -> list[str]:
    head = prelude_upto(after, world).rstrip("\n").split("\n")
    ctx = f"{context.strip()} " if context.strip() else ""
    return head + ["", f"example {ctx}: {goal.strip()} := by"]


def goal_text(context: str, goal: str, after: str, world: str = "") -> str:
    """The goal as Lean prints it, hypotheses included."""
    if imports_for(after, world) and not _lean_path():
        raise ValueError(NO_MATHLIB)
    lines = _statement(context, goal, after, world) + ["  trace_state", "  sorry"]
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
            p = subprocess.run(["lean", "--json", str(f)], capture_output=True, text=True, timeout=TIMEOUT,
                               env=_env(source))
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


def trace_proof(context: str, goal: str, typed: str, after: str, forbid: frozenset[str] = frozenset(),
                world: str = "") -> Trace:
    """check_proof, and the goals after each of his lines.

    A `trace_state` goes in after every line that ends a tactic (not inside a rewrite list
    that runs over several lines), in that line's own column, so it changes nothing. Lean
    stops at the first line that fails; the lines before it still report.
    """
    why = refused(typed, after, forbid, world)
    if why:
        return Trace(Result(False, why), [])
    head = _statement(context, goal, after, world)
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
    failed, stop = "", len(lines)
    for src, i in sorted(at.items()):   # the trace_state after a line sits just below it
        if i >= 0 and line < src:
            failed, stop = lines[i], i
            break
    # Lean carries on past some errors (a wrong term given to `exact`); what it printed from the
    # failed line on describes a proof that isn't one, so it isn't shown.
    return Trace(Result(False, text), [Step(lines[i], goals[i]) for i in sorted(goals) if i < stop], failed, start)
