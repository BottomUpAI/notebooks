"""Bring the notes already in Anki up to date with edits made to their card files.

    uv run tools/push_card_edits.py <cards.json> ... [--since REV] [--dry-run] [--unsuspend]
    uv run tools/push_card_edits.py --reconcile <cards.json> ... [--dry-run]

The adders skip a card whose front is already in Anki, so an edit to a card file never
reaches its note on its own.

**Since a revision** (the default): each file is compared with its version at REV (default
HEAD, the last commit), and for every card whose text changed:

- its note is found by the old front, as the adder wrote it;
- each changed field (Front, Setup, Solution or Answer, Tests, Notes, Source, Variants, and
  Lean's Goal, Context, Target and After) is written only where Anki still holds the old value,
  so an edit made in Anki wins and is reported instead of overwritten;
- the `nb::`, `ex::` and other tags the file now names are added, a tag the file dropped is
  removed, and a `rating::` tag whose rating changed is swapped.

Old and new cards are paired by their reference (solution or answer) where it is unique, then by
front, then by exercise name (`ex`). Never by position: an old card and a new card left over are
reported, not paired, since a rewritten card and a dropped one look alike. An old card left over
with no new one is dropped, and its note is suspended, never deleted.

**Reconcile** (`--reconcile`, Dec 18, 2026): for a file whose edits were committed before they were
pushed (the auto-commit job commits within minutes), each card's note is found by its current
front, then by its `ex::` tag, then by its reference, and every field that differs is written,
but only when Anki's value is one the file itself held at some commit (so it is a stale copy, not
his edit). A field he edited in Anki is reported and kept.

Both modes run each changed card's reference against its tests before pushing it, the way its adder
does, and refuse a card that fails. A card whose note is suspended (dropped earlier, now back) is
reported; `--unsuspend` brings it back. Nothing here touches review history or scheduling beyond a
suspension.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import card_hold
import card_tags
import paths
import scale

FIELDS = ("Front", "Setup", "Solution", "Answer", "Compare", "Tests", "Notes", "Source", "Variants",
          "Kind", "Context", "Goal", "Target", "After")
CHECKED = {"Setup", "Solution", "Answer", "Compare", "Tests", "Variants", "Context", "Goal", "Target", "After"}


@dataclass
class Plan:
    updates: list = field(default_factory=list)     # (note, fields, add_tags, remove_tags)
    suspend: list = field(default_factory=list)     # notes of dropped cards
    problems: list = field(default_factory=list)    # lines: what was left alone and why
    returning: list = field(default_factory=list)   # notes that are suspended and whose card is in the file


def _relative(path: str) -> Path:
    p = Path(path).resolve()
    try:
        return p.relative_to(paths.REPO)
    except ValueError:
        return Path(path)


def kind(path: str, card: dict) -> str:
    if "goal" in card and "ask" in card:
        return "lean"
    if "answer" in card:
        return "code"
    top = _relative(path).parts[0]
    return {"shaders": "shader", "rust": "rust", "math": "math"}.get(top, "cell")


def fields(path: str, card: dict) -> dict:
    """The fields the card's adder would write for it."""
    k = kind(path, card)
    if k == "lean":
        import lean_cards
        import lean_check
        if not hasattr(lean_check.goal_text, "cache_info"):     # Lean prints each goal once per run, not per version
            import functools
            lean_check.goal_text = functools.lru_cache(maxsize=None)(lean_check.goal_text)
        return lean_cards.to_note(card)["fields"]
    if k == "code":
        import add_code_cards
        return add_code_cards._fields(card, True)
    if k == "shader":
        import add_shader_cards
        return add_shader_cards._fields(card)
    if k == "rust":
        import add_rust_cards
        return add_rust_cards._fields(card)
    if k == "math":
        import add_math_cards
        return add_math_cards._fields(card)
    import dsa_spec
    from add_cell_cards import _solution, _variants_field
    from code_checks import encode
    return {"Front": encode(dsa_spec.front(card)), "Setup": encode(card["setup"]),
            "Solution": encode(_solution(card)), "Tests": encode(card["tests"]),
            "Notes": encode(card.get("notes", "")), "Source": encode(card.get("source", "")),
            "Variants": _variants_field(card)}


def reference_problems(path: str, card: dict) -> list[str]:
    """Why the card's reference doesn't pass its own checks, as its adder would say; [] when it does."""
    k = kind(path, card)
    nb = re.compile(r"no nb\b|in the file twice")
    if k == "lean":
        import lean_cards
        return lean_cards.validate([card])
    if k == "code":
        import add_code_cards
        return [p for p in add_code_cards.problems([card]) if not nb.search(p)]
    if k == "rust":
        import add_rust_cards
        return [p for p in add_rust_cards.problems([card]) if not nb.search(p)]
    if k == "math":
        import add_math_cards
        return [p for p in add_math_cards.problems([card]) if not nb.search(p)]
    if k == "shader":
        import shader_cards
        return [p for p in shader_cards.problems([card]) if not nb.search(p)]
    import dsa_spec
    from code_checks import check
    out = [f"the reference fails its own tests: {fail.splitlines()[0] if fail else ''}"
           for setup, tests in [(card["setup"], card["tests"])] + [(v["setup"], v["tests"]) for v in card.get("variants", [])]
           for form in (card["solution"], card.get("pythonic"))
           if form and (fail := check(setup, form, tests))]
    if card.get("spec"):
        out += [f"the given block and the tests disagree: {p}" for p in dsa_spec.all_problems(card)]
    return out


def tags(card: dict) -> set[str]:
    out = set(card.get("tags", []))
    if card.get("nb"):
        out.add(card_hold.PREFIX + card["nb"])
    if card.get("ex"):
        out.add(card_tags.EX + card["ex"])
    if card.get("rating") is not None:
        out.add(scale.tag(card["rating"]))
    return out


def old_version(path: str, rev: str) -> list:
    p = Path(path).resolve()
    r = subprocess.run(["git", "show", f"{rev}:./{p.name}"], cwd=p.parent, capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else []


def history(path: str) -> list[list]:
    """Every committed version of the file, oldest first."""
    p = Path(path).resolve()
    revs = subprocess.run(["git", "log", "--format=%H", "--", p.name], cwd=p.parent, capture_output=True,
                          text=True).stdout.split()
    out = []
    for rev in reversed(revs):
        try:
            out.append(old_version(path, rev))
        except ValueError:
            continue
    return out


def _trim(x: str) -> str:
    return re.sub(r"(<br\s*/?>|\s)+$", "", x or "")


def _same(a: str, b: str) -> bool:
    """Equal as Anki keeps them: Anki's editor drops a trailing line break."""
    return _trim(a) == _trim(b)


def held_values(path: str, versions: list[list]) -> dict[str, set]:
    """For each field, every value (trimmed) some card of the file had at some commit."""
    out: dict[str, set] = {}
    for cards in versions:
        for c in cards if isinstance(cards, list) else []:
            try:
                fs = fields(path, c)
            except Exception:      # an old version in a format the adder no longer reads
                continue
            for f, v in fs.items():
                out.setdefault(f, set()).add(_trim(v))
    return out


def _key(card: dict) -> str:
    return card.get("solution") or card.get("answer") or ""


def _front_key(card: dict) -> str:
    return card.get("front") or (f"{card.get('ask', '')}\n{card.get('goal', '')}" if "ask" in card else "")


def _ex_key(card: dict) -> str:
    return card.get("ex") or ""


def pair(old: list, new: list) -> tuple[list[tuple[dict, dict]], list[dict], list[dict], list[dict]]:
    """(old, new) pairs; the old cards dropped; and, when old and new cards are both left over, those
    old ones and new ones, which are reported instead of guessed at."""
    pairs, rest_o, rest_n = [], list(old), list(new)
    for key in (_key, _front_key, _ex_key):
        def unique(cards):
            keys = [key(c) for c in cards]
            return {k: c for k, c in zip(keys, cards) if k and keys.count(k) == 1}
        uo, un = unique(rest_o), unique(rest_n)
        matched = [(uo[k], un[k]) for k in uo if k in un]
        pairs += matched
        taken_o, taken_n = {id(o) for o, _ in matched}, {id(n) for _, n in matched}
        rest_o = [c for c in rest_o if id(c) not in taken_o]
        rest_n = [c for c in rest_n if id(c) not in taken_n]
    if rest_n:
        return pairs, [], rest_o, rest_n
    return pairs, rest_o, [], []


def _field_updates(path: str, note: dict, after: dict, stale, label: str, plan: Plan) -> dict:
    """The fields to write: those that differ, where `stale(field, anki_value)` says Anki holds an old
    file value. Anything else differing is his edit, reported and kept."""
    want = {}
    for f in FIELDS:
        if f not in after or f not in note["fields"]:
            continue
        have = note["fields"][f]["value"]
        if _same(have, after[f]):
            continue
        if not stale(f, have):
            plan.problems.append(f"{path}: {f} was edited in Anki; kept Anki's: {label}")
            continue
        want[f] = after[f]
    return want


def _tag_changes(note: dict, now: set, gone: set, rated: bool) -> tuple[list, list]:
    add = sorted(now - set(note["tags"]))
    remove = sorted(t for t in note["tags"] if t in gone or (t.startswith(scale.PREFIX) and t not in now and rated))
    return add, remove


def _refused(path: str, card: dict, want: dict, label: str, plan: Plan, check: bool) -> bool:
    if not check or not (CHECKED & want.keys()):
        return False
    bad = reference_problems(path, card)
    for p in bad:
        plan.problems.append(f"{path}: not pushed, {p}: {label}")
    return bool(bad)


def _label(card: dict) -> str:
    return (card.get("front") or card.get("ask") or card.get("goal") or "")[:70]


def plan(path: str, old: list, new: list, notes_by_front: dict, suspended=frozenset(), check: bool = True) -> Plan:
    """What to change in Anki for the edits between `old` and `new` (one file's two versions)."""
    out = Plan()
    pairs, dropped, left_old, left_new = pair(old, new)
    for o, n in pairs:
        if o == n:
            continue
        before, after = fields(path, o), fields(path, n)
        hits = notes_by_front.get(before["Front"], [])
        if len(hits) != 1:
            out.problems.append(f"{path}: {len(hits)} notes hold the old front; left alone: {_label(o)}")
            continue
        note = hits[0]
        want = _field_updates(path, note, after, lambda f, have: f in before and _same(have, before[f]),
                              _label(o), out)
        if _refused(path, n, want, _label(n), out, check):
            continue
        add, remove = _tag_changes(note, tags(n), tags(o) - tags(n), n.get("rating") is not None)
        if want or add or remove:
            out.updates.append((note, want, add, remove))
    for o in dropped:
        hits = notes_by_front.get(fields(path, o)["Front"], [])
        if len(hits) != 1:
            out.problems.append(f"{path}: dropped card has {len(hits)} notes; nothing suspended: {_label(o)}")
            continue
        out.suspend.append(hits[0])
    for o in left_old:
        out.problems.append(f"{path}: rewritten or dropped? Its front and reference both changed, so "
                            f"nothing was paired or suspended: {_label(o)}")
    for n in new:
        hits = notes_by_front.get(fields(path, n)["Front"], [])
        if len(hits) == 1 and set(hits[0].get("cards", [])) & set(suspended):
            out.returning.append(hits[0])
    return out


def reconcile(path: str, cards: list, notes: list, held: dict, suspended=frozenset(), check: bool = True) -> Plan:
    """What to change in Anki so each note holds its card's current text, where Anki's text is only
    an older version of the file's (`held`, from held_values)."""
    out = Plan()
    by_front, by_ex, by_ref = {}, {}, {}
    for n in notes:
        by_front.setdefault(n["fields"]["Front"]["value"], []).append(n)
        for t in n["tags"]:
            if t.startswith(card_tags.EX):
                by_ex.setdefault(t[len(card_tags.EX):], []).append(n)
        for f in ("Solution", "Answer"):
            if f in n["fields"]:
                by_ref.setdefault(_trim(n["fields"][f]["value"]), []).append(n)
    seen = set()
    for c in cards:
        after = fields(path, c)
        hits = by_front.get(after["Front"]) or (by_ex.get(c["ex"]) if c.get("ex") else None) or \
            by_ref.get(_trim(after.get("Solution") or after.get("Answer") or "")) or []
        if len(hits) != 1:
            if hits:
                out.problems.append(f"{path}: {len(hits)} notes match; left alone: {_label(c)}")
            continue
        note = hits[0]
        seen.add(note["noteId"])
        if set(note.get("cards", [])) & set(suspended):
            out.returning.append(note)
        want = _field_updates(path, note, after, lambda f, have: _trim(have) in held.get(f, set()), _label(c), out)
        if _refused(path, c, want, _label(c), out, check):
            continue
        add, remove = _tag_changes(note, tags(c), set(), c.get("rating") is not None)
        if want or add or remove:
            out.updates.append((note, want, add, remove))
    return out


def _front_line(note: dict) -> str:
    import exec_cards
    lines = exec_cards.decode(note["fields"]["Front"]["value"]).splitlines()
    return (lines[-1] if lines else "")[:70]


def _apply(path: str, p: Plan, dry_run: bool, unsuspend: bool) -> None:
    import exec_cards
    for msg in p.problems:
        print(msg)
    for note, want, add, remove in p.updates:
        print(f"{path}: {', '.join(want) or 'tags'}{' +' + ' +'.join(add) if add else ''}"
              f"{' -' + ' -'.join(remove) if remove else ''}: {_front_line(note)}")
        if dry_run:
            continue
        if want:
            exec_cards.anki("updateNoteFields", note={"id": note["noteId"], "fields": want})
        if add:
            exec_cards.anki("addTags", notes=[note["noteId"]], tags=" ".join(add))
        if remove:
            exec_cards.anki("removeTags", notes=[note["noteId"]], tags=" ".join(remove))
    for note in p.suspend:
        print(f"{path}: suspend: {_front_line(note)}")
        if not dry_run:
            exec_cards.anki("suspend", cards=note["cards"])
    for note in p.returning:
        if unsuspend:
            print(f"{path}: unsuspend (back in the file): {_front_line(note)}")
            if not dry_run:
                exec_cards.anki("unsuspend", cards=note["cards"])
        else:
            print(f"{path}: suspended in Anki but in the file (--unsuspend brings it back): {_front_line(note)}")


def main(argv: list[str] | None = None) -> int:
    import exec_cards
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("paths", nargs="+")
    p.add_argument("--since", default="HEAD")
    p.add_argument("--reconcile", action="store_true",
                   help="push each card's current text wherever Anki holds an older version of it")
    p.add_argument("--unsuspend", action="store_true", help="unsuspend a note whose card is back in its file")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    ids = exec_cards.anki("findNotes", query='deck:"Boot Camp"')
    notes = exec_cards.anki("notesInfo", notes=ids)
    suspended = set(exec_cards.anki("findCards", query='deck:"Boot Camp" is:suspended'))
    by_front: dict[str, list] = {}
    for n in notes:
        by_front.setdefault(n["fields"]["Front"]["value"], []).append(n)
    total_u = total_s = bad = 0
    for path in a.paths:
        new = json.loads(Path(path).read_text()) if Path(path).exists() else []
        if a.reconcile:
            result = reconcile(path, new, notes, held_values(path, history(path)), suspended)
        else:
            result = plan(path, old_version(path, a.since), new, by_front, suspended)
        _apply(path, result, a.dry_run, a.unsuspend)
        bad += len(result.problems)
        total_u += len(result.updates)
        total_s += len(result.suspend)
    verb = "Would update" if a.dry_run else "Updated"
    print(f"{verb} {total_u} note(s), {'would suspend' if a.dry_run else 'suspended'} {total_s}; {bad} left alone.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
