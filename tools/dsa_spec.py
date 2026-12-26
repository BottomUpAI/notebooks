"""The given block on a DSA card: what the inputs are and what comes back, LeetCode style.

Every DSA card and exercise states its inputs the same way, in a fixed block above the task:

    first_dip(xs: list[int]) -> int | None
    0 <= len(xs) <= 10
    -10 <= xs[i] <= 10
    xs is not modified

so a test never passes something the front didn't promise, and an edge the front allows
(an empty list, a negative value) is always one the tests try (decided 2026-12-15).

A card or exercise holds it as `spec`:

    {"sig": "first_dip(xs: list[int]) -> int | None",
     "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10",
               {"text": "xs is sorted", "check": "xs == sorted(xs)"}],
     "in_place": []}

- `sig`: the call with Python type hints, and the return type.
- `where`: one fact per line. A plain line is a Python expression over the parameters,
  shown as written and checked on every call; `NAME[i]` means every item of NAME
  (`NAME[i][j]` every cell of a grid, `NAME[i + 1]` stops one early). A fact Python
  can't say plainly is {"text", "check"}: the text is shown, the check is run.
- `in_place`: the parameters the function changes. Every other list parameter gets
  "is not modified", and the reference is held to it.

`front(card)` is the text a card shows: the block as a fenced code block, then the prose.
`problems(spec, setup, solution, tests)` runs the tests against the reference and lists
what disagrees with the block; tests/test_dsa_spec.py runs it over every DSA card.
`draft(setup, solution, tests, name)` writes a first block from what the tests pass.

Run `uv run python tools/dsa_spec.py <cards.json> ...` to list each card's problems, and
`uv run python tools/dsa_spec.py draft <cards.json> ...` to print a first block for each card, and
`uv run python tools/dsa_spec.py push <cards.json> ... [--dry-run]` to put the blocks on the
notes already in Anki (Anki open; tools/add_cell_cards.py writes them on new notes).
"""

from __future__ import annotations

import ast
import copy
import json
import re
import sys
import types
import typing
from dataclasses import dataclass, field

import code_checks

FENCE = "```"


# ---------- the block ----------


@dataclass
class Sig:
    name: str
    params: list[str]
    hints: dict[str, str]     # param -> annotation source
    returns: str              # annotation source


def parse_sig(sig: str) -> Sig:
    tree = ast.parse(f"def {sig}: pass")
    fn = tree.body[0]
    assert isinstance(fn, ast.FunctionDef)
    a = fn.args
    if a.vararg or a.kwarg or a.kwonlyargs or a.defaults:
        raise ValueError(f"plain positional parameters only: {sig}")
    if fn.returns is None or any(p.annotation is None for p in a.args):
        raise ValueError(f"every parameter and the return need a type: {sig}")
    return Sig(fn.name, [p.arg for p in a.args],
               {p.arg: ast.unparse(p.annotation) for p in a.args}, ast.unparse(fn.returns))


def _text(line) -> str:
    return line["text"] if isinstance(line, dict) else line


def _check_src(line) -> str:
    return line["check"] if isinstance(line, dict) else line


def _mutable(hint: str) -> bool:
    return hint.startswith(("list", "dict", "set"))


def lines(spec: dict) -> list[str]:
    s = parse_sig(spec["sig"])
    out = [spec["sig"]] + [_text(w) for w in spec.get("where", [])]
    changed = [p for p in s.params if p in spec.get("in_place", [])]
    kept = [p for p in s.params if _mutable(s.hints[p]) and p not in changed]
    for names, what in ((changed, "changed in place"), (kept, "not modified")):
        if names:
            joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
            out.append(f"{joined} {'is' if len(names) == 1 else 'are'} {what}")
    return out


def block(spec: dict) -> str:
    return "\n".join([FENCE, *lines(spec), FENCE])


def _ml(card: dict) -> bool:
    """An ML card's block is tools/ml_spec.py's: shapes, classes and parameters."""
    return "ml" in card.get("tags", [])


def front(card: dict) -> str:
    """The text a card shows: its block, then its prose. A card without a spec is its prose."""
    if _ml(card):
        import ml_spec
        return ml_spec.front(card)
    spec = card.get("spec")
    return f"{block(spec)}\n\n{card['front']}" if spec else card["front"]


def renamed(card: dict, v: dict) -> tuple[dict | None, str]:
    """A variant's block and reference: its own spec if it has one, else the card's with the
    parameters renamed the way the drill renames them for this variant (`last_argmin(laps)`)."""
    from cell_cards import param_renames, rename
    names = param_renames(card["solution"], v["front"])
    solution = rename(card["solution"], names)
    if v.get("spec") or not card.get("spec"):
        return v.get("spec"), solution
    s = card["spec"]
    where = [{"text": rename(w["text"], names), "check": rename(w["check"], names)} if isinstance(w, dict)
             else rename(w, names) for w in s.get("where", [])]
    return {"sig": rename(s["sig"], names), "where": where,
            "in_place": [names.get(p, p) for p in s.get("in_place", [])]}, solution


def variant_front(card: dict, v: dict) -> str:
    spec, _ = renamed(card, v)
    return front({"front": v["front"], "spec": spec})


def all_problems(card: dict) -> list[str]:
    """problems() for the card and for each of its variants (labelled)."""
    if _ml(card):
        import ml_spec
        return ml_spec.all_problems(card)
    if card.get("family") and not card.get("spec"):
        return []      # a generated family makes its own block each review (tests/test_card_families.py)
    if not card.get("spec"):
        return ["no spec"]
    out = list(problems(card["spec"], card["setup"], card["solution"], card["tests"]))
    for j, v in enumerate(card.get("variants", [])):
        spec, solution = renamed(card, v)
        out += [f"variant {j}: {p}" for p in problems(spec, v["setup"], solution, v["tests"])]
    return out


def leading_block(text: str) -> list[str]:
    """The lines of the block a front opens with; [] when it opens with prose."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != FENCE:
        return []
    for i, l in enumerate(lines[1:], 1):
        if l.strip() == FENCE:
            return lines[1:i]
    return []


def strip_fences(text: str) -> str:
    """For plain-text front ends: the block's lines without the fence markers."""
    return "\n".join(l for l in text.split("\n") if l.strip() != FENCE)


# ---------- checking a value against a type hint ----------

_TYPES = {"int": int, "float": float, "str": str, "bool": bool, "None": type(None),
          "list": list, "tuple": tuple, "dict": dict, "set": set, "Any": typing.Any}


def _hint(src: str):
    return eval(src, {"__builtins__": {}}, dict(_TYPES))


def fits(value, hint) -> bool:
    if hint is typing.Any:
        return True
    if hint is None or hint is type(None):
        return value is None
    origin, args = typing.get_origin(hint), typing.get_args(hint)
    if origin in (typing.Union, types.UnionType):
        return any(fits(value, a) for a in args)
    if origin is None:
        if hint is int:
            return isinstance(value, int) and not isinstance(value, bool)
        if hint is float:
            return isinstance(value, (int, float)) and not isinstance(value, bool)
        return isinstance(value, hint)
    if not isinstance(value, origin):
        return False
    if origin in (list, set):
        return not args or all(fits(v, args[0]) for v in value)
    if origin is tuple:
        if len(args) == 2 and args[1] is Ellipsis:
            return all(fits(v, args[0]) for v in value)
        return len(args) == len(value) and all(fits(v, a) for v, a in zip(value, args))
    if origin is dict:
        return all(fits(k, args[0]) and fits(v, args[1]) for k, v in value.items())
    return True


# ---------- checking a where line ----------

_IJ = re.compile(r"\b(\w+)\[i\]\[j\]")
_I = re.compile(r"\b(\w+)\[i\]")


def _expand(expr: str) -> str:
    """`xs[i] ...` as a check over every item; `g[i][j]` over every cell."""
    m = _IJ.search(expr)
    if m:
        g = m.group(1)
        return f"all(({expr}) for i in range(len({g})) for j in range(len({g}[i])))"
    m = _I.search(expr)
    if m:
        xs = m.group(1)
        stop = f"len({xs}) - 1" if re.search(r"\[i \+ 1\]", expr) else f"len({xs})"
        return f"all(({expr}) for i in range({stop}))"
    return expr


# ---------- running the tests and recording each call ----------


@dataclass
class Call:
    args: dict           # param -> value before the call
    after: dict          # param -> value after it
    result: object


@dataclass
class Record:
    calls: list[Call] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)


def record(setup: str, solution: str, tests, name: str, timeout: float = 5.0) -> Record:
    """Run every case with the reference, recording each outermost call of `name`
    (its arguments before and after, and its result). Calls made through `against`
    and `unchanged` count; the function itself is never replaced, so tests that look
    at it (dis, inspect) still see it."""
    rec = Record()
    for case in code_checks.cases(tests):
        ns: dict = {}
        exec(setup, ns)
        exec(solution, ns)
        fn = ns.get(name)
        if not callable(fn):
            rec.failures.append(f"the reference defines no function {name}")
            return rec
        target = getattr(fn, "__code__", None)
        params = list(target.co_varnames[: target.co_argcount])
        stack: list = []

        def prof(frame, event, arg):
            if frame.f_code is not target:
                return
            if event == "call":
                stack.append({p: copy.deepcopy(frame.f_locals[p]) for p in params} if not stack else None)
            elif event == "return":
                before = stack.pop()
                if before is not None:
                    # A frame that raised still sends "return" (arg None): the call is recorded
                    # as returning None, and the test that made it reports the error.
                    rec.calls.append(Call(before, {p: copy.deepcopy(frame.f_locals.get(p)) for p in params}, arg))

        sys.setprofile(prof)
        try:
            fail = code_checks.run_case(ns, case, timeout)
        finally:
            sys.setprofile(None)
        if fail:
            rec.failures.append(fail)
    return rec


def _short(args: dict) -> str:
    return ", ".join(f"{k}={code_checks.short(v)}" for k, v in args.items())


def problems(spec: dict, setup: str, solution: str, tests, rename: dict | None = None) -> list[str]:
    """What the tests or the reference do that the block doesn't say, or what the block
    allows that no test tries. An empty list means they agree."""
    try:
        s = parse_sig(spec["sig"])
    except (SyntaxError, ValueError) as e:
        return [f"sig doesn't parse: {e}"]
    out: list[str] = []
    try:
        hints = {p: _hint(h) for p, h in s.hints.items()}
        ret = _hint(s.returns)
    except Exception as e:
        return [f"a type in the sig isn't one this checker knows: {e}"]
    unknown = [p for p in spec.get("in_place", []) if p not in s.params]
    if unknown:
        out.append(f"in_place names {unknown}, which aren't parameters")
    for w in spec.get("where", []):
        if not isinstance(w, dict) and ({"i", "j"} & set(s.params)) and re.search(r"\[[ij]\]", w):
            out.append(f"`{w}` is ambiguous: [i] means every item, but i is also a parameter; "
                       "write it as {\"text\", \"check\"} with another letter")
    for p in s.params:
        if not any(re.search(rf"\b{p}\b", _check_src(w)) for w in spec.get("where", [])):
            out.append(f"no where line says anything about {p}")

    rec = record(setup, solution, tests, s.name)
    out += [f"the reference fails a test: {f.splitlines()[0]}" for f in rec.failures]
    if not rec.calls:
        return out + [f"no test calls {s.name}"]
    got_params = list(rec.calls[0].args)
    if got_params != s.params:
        return out + [f"the reference's parameters are {got_params}, the sig says {s.params}"]

    checks = [(_text(w), compile(_expand(_check_src(w)), "<where>", "eval")) for w in spec.get("where", [])]
    seen_bad: set[str] = set()

    def once(msg: str) -> None:
        if msg not in seen_bad:
            seen_bad.add(msg)
            out.append(msg)

    for c in rec.calls:
        for p in s.params:
            if not fits(c.args[p], hints[p]):
                once(f"{p} is not {s.hints[p]} in {s.name}({_short(c.args)})")
        for text, code in checks:
            try:
                ok = eval(code, {"__builtins__": __builtins__, **c.args})   # globals: a generator sees them
            except Exception as e:
                ok = False
                text = f"{text} (raised {type(e).__name__}: {e})"
            if not ok:
                once(f"breaks `{text}`: {s.name}({_short(c.args)})")
        if not fits(c.result, ret):
            once(f"returns {code_checks.short(c.result)}, not {s.returns}, for {s.name}({_short(c.args)})")
        for p in s.params:
            if p not in spec.get("in_place", []) and _mutable(s.hints[p]) and c.after[p] != c.args[p]:
                once(f"the reference changes {p}, but the block says it is not modified")

    # Every edge the block allows is one the tests try.
    for w in spec.get("where", []):
        m = re.match(r"^\s*(\d+)\s*<=\s*len\((\w+)\)", _check_src(w))
        if m:
            lo, p = int(m.group(1)), m.group(2)
            if p in s.params and not any(len(c.args[p]) == lo for c in rec.calls):
                out.append(f"`{_text(w)}` allows len({p}) == {lo}, but no test passes one")
        m = re.match(r"^\s*-\s*\d+\s*<=\s*(\w+)(\[i\])?(\[j\])?\s*(<|$)", _check_src(w))
        if m:
            p = m.group(1)
            if p in s.params and not any(_has_negative(c.args[p]) for c in rec.calls):
                out.append(f"`{_text(w)}` allows negatives, but no test passes one in {p}")
    return out


def _has_negative(v) -> bool:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return v < 0
    if isinstance(v, (list, tuple)):
        return any(_has_negative(x) for x in v)
    return False


# ---------- drafting a block from the tests ----------


def _round_up(n: int) -> int:
    """A round bound at or above n: 1, 2, 5, 10, 20, 50, 100, ..."""
    b = 1
    while True:
        for m in (1, 2, 5):
            if b * m >= n:
                return b * m
        b *= 10


def _type_of(values: list) -> str:
    """The narrowest hint that fits every value seen."""
    vals = [v for v in values]
    kinds: list[str] = []

    def add(k):
        if k not in kinds:
            kinds.append(k)

    lists = [v for v in vals if isinstance(v, list)]
    tuples = [v for v in vals if isinstance(v, tuple)]
    for v in vals:
        if v is None:
            add("None")
        elif isinstance(v, bool):
            add("bool")
        elif isinstance(v, int):
            add("int")
        elif isinstance(v, float):
            add("float")
        elif isinstance(v, str):
            add("str")
    if lists:
        items = [x for l in lists for x in l]
        add(f"list[{_type_of(items)}]" if items else "list[int]")
    if tuples:
        lens = {len(t) for t in tuples}
        if len(lens) == 1:
            n = lens.pop()
            add(f"tuple[{', '.join(_type_of([t[i] for t in tuples]) for i in range(n))}]")
        else:
            add(f"tuple[{_type_of([x for t in tuples for x in t])}, ...]")
    if "int" in kinds and "float" in kinds:
        kinds.remove("int")
    if "None" in kinds and len(kinds) > 1:      # Optional last, the way it's usually written
        kinds.remove("None")
        kinds.append("None")
    return " | ".join(kinds) if kinds else "int"


def _numbers(v) -> list:
    if isinstance(v, bool):
        return []
    if isinstance(v, (int, float)):
        return [v]
    if isinstance(v, (list, tuple)):
        return [n for x in v for n in _numbers(x)]
    return []


def _range_line(name: str, nums: list) -> str | None:
    nums = [n for n in nums if n == n and abs(n) != float("inf")]   # no bound covers inf or nan
    if not nums:
        return None
    lo, hi = min(nums), max(nums)
    if lo < 0:
        b = _round_up(max(-lo, hi))
        return f"-{b} <= {name} <= {b}"
    return f"{lo if lo in (0, 1) else 0} <= {name} <= {_round_up(hi)}"


def draft(setup: str, solution: str, tests, name: str) -> dict:
    """A first block from what the tests pass the reference. To be read and edited:
    it says what the tests do, not what the problem means."""
    rec = record(setup, solution, tests, name)
    if not rec.calls:
        raise ValueError(f"no test calls {name}: {rec.failures[:1]}")
    params = list(rec.calls[0].args)
    hints, where, in_place = {}, [], []
    for p in params:
        vals = [c.args[p] for c in rec.calls]
        hints[p] = _type_of(vals)
        seqs = [v for v in vals if isinstance(v, (list, str, tuple))]
        if seqs and hints[p].startswith(("list", "str")):
            lens = [len(v) for v in seqs]
            where.append(f"{min(lens)} <= len({p}) <= {_round_up(max(lens))}")
            if hints[p].startswith("list[list"):
                where.append(f"len({p}[i]) == len({p}[0])")
            item = f"{p}[i][j]" if hints[p].startswith("list[list") else f"{p}[i]"
            line = _range_line(item, _numbers(vals)) if hints[p].startswith("list") else None
            if line:
                where.append(line)
        elif hints[p] in ("int", "float"):
            nums = [v for v in vals if isinstance(v, (int, float))]
            rel = _relation(p, params, rec.calls)
            where.append(rel or _range_line(p, nums) or f"{p} is any int")
        if any(c.after[p] != c.args[p] for c in rec.calls):
            in_place.append(p)
    ret = _type_of([c.result for c in rec.calls])
    sig = f"{name}({', '.join(f'{p}: {hints[p]}' for p in params)}) -> {ret}"
    return {"sig": sig, "where": where, "in_place": in_place}


def _relation(p: str, params: list[str], calls: list[Call]) -> str | None:
    """`0 <= k <= len(xs)` and the like, when every call keeps an int inside a list's bounds."""
    for q in params:
        if q == p or not all(isinstance(c.args[q], (list, str)) for c in calls):
            continue
        ks = [(c.args[p], len(c.args[q])) for c in calls if isinstance(c.args[p], int)]
        if not ks:
            continue
        lo = min(k for k, _ in ks)
        if lo not in (0, 1):
            continue
        if all(k < n for k, n in ks):
            return f"{lo} <= {p} < len({q})"
        if all(k <= n for k, n in ks):
            return f"{lo} <= {p} <= len({q})"
    return None


def variants_with_fronts(card: dict) -> list[dict]:
    """The Variants field's list: each variant as stored, its front with its block, its spec dropped."""
    if _ml(card):
        import ml_spec
        return ml_spec.variants_with_fronts(card)
    return [{**{k: x for k, x in v.items() if k != "spec"}, "front": variant_front(card, v)}
            for v in card.get("variants", [])]


def _history(path: str, depth: int = 30) -> list[list]:
    """The file's committed versions, newest first, so a card whose prose changed is still
    found by an earlier front at the same position (an autocommit may land before the push)."""
    import subprocess
    from pathlib import Path
    p = Path(path).resolve()
    revs = subprocess.run(["git", "log", f"-{depth}", "--format=%H", "--", p.name], cwd=p.parent,
                          capture_output=True, text=True).stdout.split()
    out = []
    for rev in revs:
        r = subprocess.run(["git", "show", f"{rev}:./{p.name}"], cwd=p.parent, capture_output=True, text=True)
        try:
            out.append(json.loads(r.stdout))
        except ValueError:
            pass
    return out


def _push_ex_tag(note: dict, ex: str, dry_run: bool) -> int:
    """Give the note the `ex::<name>` tag its card's `ex` field names (tools/card_links.py reads
    it to link the card to its exercise), dropping any other. 1 if the note changed, else 0."""
    import exec_cards
    import card_tags
    have = {t for t in note.get("tags", []) if t.startswith(card_tags.EX)}
    want = {card_tags.EX + ex} if ex else set()
    if not ex or have == want:          # a card without `ex` leaves the note's tags alone
        return 0
    if not dry_run:
        if have - want:
            exec_cards.anki("removeTags", notes=[note["noteId"]], tags=" ".join(sorted(have - want)))
        exec_cards.anki("addTags", notes=[note["noteId"]], tags=card_tags.EX + ex)
    return 1


def push(paths: list[str], dry_run: bool = False) -> int:
    """Bring the Anki notes of these cards up to date with their blocks (Anki open).
    A note is found by its Front: the prose alone (before it had a block) or with any block,
    and by the file's earlier committed versions (same position) when the prose has changed."""
    import exec_cards
    from cell_cards import CELL_MODEL
    from code_checks import encode
    ids = exec_cards.anki("findNotes", query=f"note:{CELL_MODEL}")
    by_prose: dict[str, list] = {}
    for n in exec_cards.anki("notesInfo", notes=ids):
        text = exec_cards.decode(n["fields"]["Front"]["value"])
        prose = text.split(FENCE + "\n\n", 1)[1] if text.startswith(FENCE) and FENCE + "\n\n" in text else text
        by_prose.setdefault(prose, []).append(n)
    changed = missing = tagged = 0
    for path in paths:
        history = _history(path)
        for i, c in enumerate(json.load(open(path))):
            if "solution" not in c or not c.get("spec"):
                continue
            notes = by_prose.get(c["front"], [])
            for old in history:                       # its prose was reworded: an earlier front
                if notes:
                    break
                if i < len(old):
                    notes = by_prose.get(old[i].get("front"), [])
            if len(notes) != 1:
                print(f"{path}#{i}: {len(notes)} notes with this front; left alone: {c['front'][:70]}")
                missing += 1
                continue
            n = notes[0]
            tagged += _push_ex_tag(n, c.get("ex", ""), dry_run)
            fields = {"Front": encode(front(c))}
            if c.get("variants"):
                fields["Variants"] = encode(json.dumps(variants_with_fronts(c)))
            if all(n["fields"][k]["value"] == v for k, v in fields.items()):
                continue
            changed += 1
            if not dry_run:
                exec_cards.anki("updateNoteFields", note={"id": n["noteId"], "fields": fields})
    print(f"{'Would update' if dry_run else 'Updated'} {changed} note(s), {'would tag' if dry_run else 'tagged'} "
          f"{tagged} with their exercise; {missing} not found.")
    return 1 if missing else 0


def main_name(card: dict) -> str | None:
    """The function a card asks for: the first `name(` in its front that its reference defines."""
    defs = re.findall(r"^def (\w+)\(", card["solution"], re.M)
    for n in re.findall(r"`(\w+)\(", card["front"]):
        if n in defs:
            return n
    return defs[-1] if defs else None


def print_drafts(paths: list[str]) -> None:
    for path in paths:
        for i, c in enumerate(json.load(open(path))):
            if "solution" not in c:
                continue
            n = main_name(c)
            print(f"--- {path}#{i}: {c['front'][:100]}")
            try:
                print(json.dumps(draft(c["setup"], c["solution"], c["tests"], n), ensure_ascii=False))
                for j, v in enumerate(c.get("variants", [])):
                    _, sol = renamed({**c, "spec": None}, v)
                    print(f"  variant {j}: " + json.dumps(draft(v["setup"], sol, v["tests"], n), ensure_ascii=False))
            except Exception as e:
                print(f"  can't draft: {e}")


def main(argv: list[str]) -> int:
    if argv[:1] == ["draft"]:
        print_drafts(argv[1:])
        return 0
    if argv[:1] == ["push"]:
        dry = "--dry-run" in argv
        return push([a for a in argv[1:] if a != "--dry-run"], dry)
    bad = 0
    for path in argv:
        cards = json.load(open(path))
        for i, c in enumerate(cards):
            if "solution" not in c:
                continue
            for p in all_problems(c):
                print(f"{path}#{i}: {p}")
                bad += 1
    print(f"{bad} problem(s)" if bad else "Every block agrees with its tests.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
