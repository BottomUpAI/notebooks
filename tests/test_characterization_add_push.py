"""Characterization tests: what the adders and push_card_edits do today, bugs included.

Step 1 of the card-code refactor (docs/card-code-design.md): these pin the observable behavior of
tools/add_*_cards.py, push_card_edits.py, tag_ratings.py, card_drift.py, card_duplicates.py,
exercise_cards.py and card_rewrites.py through their public entry points, against the in-memory
AnkiConnect (tests/fake_anki.py) and synthetic card files under tmp_path. A refactor with no
behavior change leaves every assertion here true. A `# PINNED BUG:` comment marks behavior that
looks wrong and is pinned as it is (also listed in docs/card-code-found.md by the lead).

The zone is pinned to UTC by a fixture below. Never touches a real Anki, the real card files or the private folder.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

import char_add_support as S

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"

@pytest.fixture(autouse=True)
def _utc():
    """The fake Anki's day starts at 04:00 UTC and push_card_edits and the adders read dates: pin the zone."""
    tz = os.environ.get("TZ")
    os.environ["TZ"] = "UTC"
    time.tzset()
    yield
    if tz is None:
        os.environ.pop("TZ", None)
    else:
        os.environ["TZ"] = tz
    time.tzset()


# =====================================================================================
# Synthetic cards
# =====================================================================================

AGAINST = ("against(tally_over, lambda xs, t: sum(x > t for x in xs), "
           "lambda r: ([r.randint(0, 12) for _ in range(r.randint(0, 10))], r.randint(0, 12)))")


def tally(**kw) -> dict:
    """A cell card with every optional part: spec, pythonic, a variant, ex, rating, tags."""
    d = {
        "front": "Write `tally_over(marks, k)`, the number of marks above `k`.",
        "setup": "marks = [61, 64, 59, 70, 72, 68]",
        "solution": "def tally_over(marks, k):\n    n = 0\n    for x in marks:\n        if x > k:\n            n += 1\n    return n",
        "pythonic": "def tally_over(marks, k):\n    return sum(x > k for x in marks)",
        "tests": ("assert tally_over(marks, 65) == 3\n\nassert tally_over(marks, 64) == 3\n\n"
                  "assert tally_over(marks, 100) == 0\n\nassert tally_over([], 0) == 0\n\n" + AGAINST),
        "notes": "A count is a sum of comparisons: `x > k` & `True` is 1 < 2.",
        "source": "arrays/01-synth, *Synth 1*, Bottom-Up Labs notebooks",
        "ex": "tally-over",
        "rating": 2,
        "tags": ["dsa", "atom::by-value", "nb::arrays/01"],
        "spec": {"sig": "tally_over(marks: list[int], k: int) -> int",
                 "where": ["0 <= len(marks) <= 10", "0 <= marks[i] <= 100", "0 <= k <= 100"]},
        "variants": [{"front": "Write `tally_over(scores, k)`: how many scores are above `k`.", "setup": "scores = [5, 9]",
                      "tests": "assert tally_over(scores, 6) == 1\n\nassert tally_over([], 0) == 0\n\n" + AGAINST}],
    }
    d.update(kw)
    return d


def plain_cell(**kw) -> dict:
    """A cell card with nothing optional."""
    d = {"front": "Write `first_neg(xs)`: the first negative item, or None.", "setup": "",
         "solution": "def first_neg(xs):\n    for x in xs:\n        if x < 0:\n            return x\n    return None",
         "tests": "assert first_neg([1, -2, -3]) == -2\nassert first_neg([]) is None"}
    d.update(kw)
    return d


def family_cell(**kw) -> dict:
    d = {"front": "Write `tally_over(marks, k)` (a family card).", "setup": "marks = [1, 9]",
         "solution": "def tally_over(marks, k):\n    return sum(x > k for x in marks)",
         "tests": "assert tally_over(marks, 5) == 1", "family": "by-value", "tags": ["dsa"]}
    d.update(kw)
    return d


SPEC_FRONT = ("```\ntally_over(marks: list[int], k: int) -> int\n0 <= len(marks) <= 10\n0 <= marks[i] <= 100\n"
              "0 <= k <= 100\nmarks is not modified\n```\n\nWrite `tally_over(marks, k)`, the number of marks above `k`.")
VARIANT_FRONT = ("```\ntally_over(scores: list[int], k: int) -> int\n0 <= len(scores) <= 10\n0 <= scores[i] <= 100\n"
                 "0 <= k <= 100\nscores is not modified\n```\n\nWrite `tally_over(scores, k)`: how many scores are above `k`.")


def enc(s: str) -> str:
    """code_checks.encode, spelled out here so a change to it shows: escape &, <, >; newline to <br>."""
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")


def tally_fields(d=None) -> dict:
    d = d or tally()
    variants = [{"front": VARIANT_FRONT, "setup": "scores = [5, 9]", "tests": d["variants"][0]["tests"]}]
    return {
        "Front": enc(SPEC_FRONT), "Setup": enc(d["setup"]),
        "Solution": enc(f"# Loop\n{d['solution']}\n\n# Pythonic\n{d['pythonic']}"), "Tests": enc(d["tests"]),
        "Notes": enc(d["notes"]), "Source": enc(d["source"]),
        "Variants": enc(json.dumps(variants)),
    }


def plain_fields(d=None) -> dict:
    d = d or plain_cell()
    return {"Front": enc(d["front"]), "Setup": "", "Solution": enc(d["solution"]), "Tests": enc(d["tests"]),
            "Notes": "", "Source": "", "Variants": ""}


# =====================================================================================
# add_cell_cards
# =====================================================================================

import add_cell_cards  # noqa: E402


def test_cell_adder_real_add_writes_every_field_and_tag(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "arrays/cards01.json", [tally(), plain_cell(), family_cell()])
    rc, out = S.run(add_cell_cards.main, [p], capsys)
    assert (rc, out) == (0, "Added 3 of 3 cards to Boot Camp::Interview::Coding.\n")
    assert S.actions(f) == ["modelFieldNames", "createDeck", "canAddNotesWithErrorDetail", "addNotes"]
    assert f.calls[0] == ("modelFieldNames", {"modelName": "exec-cell-v1"})
    assert f.calls[1] == ("createDeck", {"deck": "Boot Camp::Interview::Coding"})
    fam = family_cell()
    assert S.sent_notes(f) == [
        {"deckName": "Boot Camp::Interview::Coding", "modelName": "exec-cell-v1", "fields": tally_fields(),
         "tags": ["atom::by-value", "dsa", "ex::tally-over", "exec::cell", "nb::arrays/01", "rating::2"]},
        {"deckName": "Boot Camp::Interview::Coding", "modelName": "exec-cell-v1", "fields": plain_fields(),
         "tags": ["exec::cell"]},
        {"deckName": "Boot Camp::Interview::Coding", "modelName": "exec-cell-v1",
         "fields": {"Front": enc(fam["front"]), "Setup": "marks = [1, 9]", "Solution": enc(fam["solution"]),
                    "Tests": enc(fam["tests"]), "Notes": "", "Source": "",
                    "Variants": enc('{"family": "by-value"}')},
         "tags": ["dsa", "exec::cell"]},
    ]
    assert [(n["model"], n["deck"], n["tags"]) for n in S.notes(f)] == [
        ("exec-cell-v1", "Boot Camp::Interview::Coding", ["atom::by-value", "dsa", "ex::tally-over", "exec::cell", "nb::arrays/01", "rating::2"]),
        ("exec-cell-v1", "Boot Camp::Interview::Coding", ["exec::cell"]),
        ("exec-cell-v1", "Boot Camp::Interview::Coding", ["dsa", "exec::cell"]),
    ]
    assert f.unsupported == []


def test_cell_adder_deck_flag_and_dry_run(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "c.json", [plain_cell()])
    before = f.snapshot()
    rc, out = S.run(add_cell_cards.main, [p, "--dry-run", "--deck", "Boot Camp::Elsewhere"], capsys)
    assert (rc, out) == (0, "All 1 references pass. Dry run: nothing added.\n")
    # A card with no variants and no family never asks Anki anything in a dry run.
    assert f.calls == [] and f.snapshot() == before
    rc, out = S.run(add_cell_cards.main, [p, "--deck", "Boot Camp::Elsewhere"], capsys)
    assert (rc, out) == (0, "Added 1 of 1 cards to Boot Camp::Elsewhere.\n")
    assert S.notes(f)[0]["deck"] == "Boot Camp::Elsewhere"


def test_cell_adder_dry_run_with_variants_asks_for_the_field_names(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "c.json", [tally()])
    rc, out = S.run(add_cell_cards.main, [p, "--dry-run"], capsys)
    assert (rc, out) == (0, "All 1 references pass. Dry run: nothing added.\n")
    assert f.calls == [("modelFieldNames", {"modelName": "exec-cell-v1"})]


def test_cell_adder_rerun_skips_duplicates(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "c.json", [plain_cell(), tally()])
    assert S.run(add_cell_cards.main, [p], capsys)[0] == 0
    once = f.snapshot()
    f.calls.clear()
    rc, out = S.run(add_cell_cards.main, [p], capsys)
    # No front check of its own: the duplicates are found by add_notes asking Anki first.
    assert (rc, out) == (0, "Skipped, Anki says cannot create note because it is a duplicate: Write `first_neg(xs)`: the first negative item, or None.\n"
                            "Skipped, Anki says cannot create note because it is a duplicate: ```\n"
                            "Added 0 of 2 cards to Boot Camp::Interview::Coding.\n")
    assert S.actions(f) == ["modelFieldNames", "createDeck", "canAddNotesWithErrorDetail"]
    assert f.snapshot() == once


def test_cell_adder_refuses_a_failing_reference_with_its_message(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    bad = plain_cell(pythonic="def first_neg(xs):\n    return 0")
    p = S.write(tmp_path, "c.json", [tally(), bad])
    rc, out = S.run(add_cell_cards.main, [p], capsys)
    assert rc == 1
    assert out.startswith("❌ reference fails its own tests: Write `first_neg(xs)`: the first negative item, or None.\n")
    assert out.endswith("\n\nNothing added (1 broken of 2).\n")
    assert f.calls == []


def test_cell_adder_refuses_a_spec_that_disagrees(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    d = tally(variants=[], spec={"sig": "tally_over(marks: list[int], k: int) -> str", "where": []})
    p = S.write(tmp_path, "c.json", [d])
    rc, out = S.run(add_cell_cards.main, [p], capsys)
    assert rc == 1
    assert out.startswith("❌ the given block and the tests disagree: Write `tally_over(marks, k)`, the number of marks above `k`.\n  ")
    assert out.endswith("\n\nNothing added (tools/dsa_spec.py says what each block promises).\n")
    assert f.calls == []


def test_cell_adder_refuses_unknown_family_and_family_with_variants(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    both = family_cell(front="Both.", variants=[{"front": "v", "setup": "marks = [9]", "tests": "assert tally_over(marks, 1) == 1"}])
    p = S.write(tmp_path, "c.json", [family_cell(family="no-such"), both])
    rc, out = S.run(add_cell_cards.main, [p], capsys)
    assert (rc, out) == (1, "No family named 'no-such' in tools/card_families.py.\n"
                            "A card takes variants or a family, not both: Both.\nNothing added.\n")
    assert f.calls == []


def test_cell_adder_refuses_variants_without_the_field(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1", fields={"exec-cell-v1": S.CELL_FIELDS[:-1]})
    p = S.write(tmp_path, "c.json", [tally()])
    rc, out = S.run(add_cell_cards.main, [p], capsys)
    assert (rc, out) == (1, "These cards have variants, but the note type has no Variants field yet: "
                            "run uv run tools/make_cell_model.py first.\n")
    assert S.actions(f) == ["modelFieldNames"]


# =====================================================================================
# add_code_cards
# =====================================================================================

import add_code_cards  # noqa: E402

CODE_VARIANT = {"front": "`ys: list`. Its items **reversed**.", "setup": "ys = [1, 2]", "answer": "ys[::-1]",
                "alts": ["list(reversed(ys))"], "compare": "", "notes": "dropped: not a variant key"}


def code(**kw) -> dict:
    d = {"front": "`xs: list`. Its items **sorted**, so `xs[0] < xs[-1]` & more.", "setup": "xs = [3, 1, 2]",
         "answer": "sorted(xs)", "alts": ["list(sorted(xs))"], "compare": "Exact",
         "notes": "A *new* list; `xs` is left alone.", "nb": "tensors/01", "tags": ["topic::sorting"],
         "source": "Tensors 1, <a href='x'>here</a>", "variants": [CODE_VARIANT],
         "ex": "sort-items", "rating": 3}      # ex and rating: the code adder writes neither tag
    d.update(kw)
    return d


def plain_code(**kw) -> dict:
    d = {"front": "The sum of `xs`.", "setup": "xs = [1, 2]", "answer": "sum(xs)", "nb": "tensors/02"}
    d.update(kw)
    return d


CODE_FIELDS_SENT = {
    "Front": "<code>xs: list</code>. Its items <b>sorted</b>, so <code>xs[0] &lt; xs[-1]</code> &amp; more.",
    "Setup": "xs = [3, 1, 2]", "Answer": "sorted(xs)", "Compare": "exact",
    "Notes": "A <i>new</i> list; <code>xs</code> is left alone.",
    "Source": "Tensors 1, <a href='x'>here</a>",
    "Variants": enc(json.dumps([{k: CODE_VARIANT[k] for k in ("front", "setup", "answer", "alts", "compare")}])),
}
PLAIN_CODE_FIELDS = {"Front": "The sum of <code>xs</code>.", "Setup": "xs = [1, 2]", "Answer": "sum(xs)",
                     "Compare": "", "Notes": "", "Source": "", "Variants": ""}
CODE_QUERY = '"deck:Boot Camp::Tensors" note:exec-python-v1'


def test_code_adder_real_add_writes_every_field_and_tag(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-python-v1")
    p = S.write(tmp_path, "tensors/cards01.json", [code(), plain_code()])
    rc, out = S.run(add_code_cards.main, [p], capsys)
    assert (rc, out) == (0, "Added 2 of 2 cards to Boot Camp::Tensors.\n")
    assert f.calls[:3] == [("modelFieldNames", {"modelName": "exec-python-v1"}),
                           ("findNotes", {"query": CODE_QUERY}), ("createDeck", {"deck": "Boot Camp::Tensors"})]
    assert S.actions(f)[3:] == ["canAddNotesWithErrorDetail", "addNotes"]
    assert S.sent_notes(f) == [
        {"deckName": "Boot Camp::Tensors", "modelName": "exec-python-v1", "fields": CODE_FIELDS_SENT,
         "tags": ["exec::python", "nb::tensors/01", "topic::sorting"]},
        {"deckName": "Boot Camp::Tensors", "modelName": "exec-python-v1", "fields": PLAIN_CODE_FIELDS,
         "tags": ["exec::python", "nb::tensors/02"]},
    ]
    # PINNED BUG (or disagreement): the code adder ignores a card's `ex` and `rating`; only
    # push_card_edits writes ex:: and rating:: tags for a code card (see the push tests below).
    assert all(not t.startswith(("ex::", "rating::")) for n in S.notes(f) for t in n["tags"])


def test_code_adder_dry_run_lists_add_and_skip(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-python-v1")
    f.add_note("exec-python-v1", "Boot Camp::Tensors", {"Front": "The sum of <code>xs</code>.", "Answer": "sum(xs)"})
    p = S.write(tmp_path, "c.json", [code(), plain_code()])
    before = f.snapshot()
    rc, out = S.run(add_code_cards.main, [p, "--dry-run"], capsys)
    assert (rc, out) == (0, "add     tensors/01  1 variant, 1 alt  xs: list. Its items sorted, so xs[0] < xs[-1] & more.\n"
                            "skip    tensors/02  0 variants, 0 alts  The sum of xs.\n"
                            "Dry run: all 2 cards pass, and 1 of 2 would be added to Boot Camp::Tensors; "
                            "1 already in Boot Camp::Tensors. Nothing added.\n")
    assert S.actions(f) == ["modelFieldNames", "findNotes", "notesInfo"] and f.snapshot() == before


def test_code_adder_rerun_skips_duplicates(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-python-v1")
    p = S.write(tmp_path, "c.json", [code(), plain_code()])
    assert S.run(add_code_cards.main, [p], capsys)[0] == 0
    once = f.snapshot()
    f.calls.clear()
    rc, out = S.run(add_code_cards.main, [p], capsys)
    assert (rc, out) == (0, "Skipped, already in Boot Camp::Tensors: xs: list. Its items sorted, so xs[0] < xs[-1] & more.\n"
                            "Skipped, already in Boot Camp::Tensors: The sum of xs.\n"
                            "Added 0 of 2 cards to Boot Camp::Tensors.\n")
    assert S.actions(f) == ["modelFieldNames", "findNotes", "notesInfo"] and f.snapshot() == once


def test_code_adder_problems_refuse_the_file(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-python-v1")
    cards = [plain_code(nb=""), plain_code(front="Bad alt.", alts=["sum(xs) + 1"]), plain_code(front="The sum of `xs`.", nb="t/1"),
             plain_code(front="Broken.", answer="nope(xs)")]
    p = S.write(tmp_path, "c.json", cards)
    rc, out = S.run(add_code_cards.main, [p], capsys)
    assert rc == 1
    assert out.splitlines() == [
        "❌ The sum of xs.: no nb (the notebook that introduces it, like tensors/01)",
        "❌ Bad alt.: the alt sum(xs) + 1 doesn't give the answer's value (right shape (), different values)",
        "❌ Broken.: its setup or answer doesn't run (NameError(\"name 'nope' is not defined\"))",
        "❌ The sum of xs.: this front is in the file twice",
        "Nothing added (4 problem(s) in 4 card(s)).",
    ]
    assert f.calls == []


def test_code_adder_without_the_variants_field(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-python-v1", fields={"exec-python-v1": S.CODE_FIELDS[:-1]})
    p = S.write(tmp_path, "c.json", [code()])
    rc, out = S.run(add_code_cards.main, [p], capsys)
    assert (rc, out) == (1, "These cards have variants, but the note type has no Variants field yet. Add it: "
                            "Anki > Tools > Manage Note Types > exec-python-v1 > Fields > Add \"Variants\".\nNothing added.\n")
    # Without the field and without variants, the note goes in with no Variants key at all.
    p = S.write(tmp_path, "d.json", [plain_code()])
    assert S.run(add_code_cards.main, [p], capsys) == (0, "Added 1 of 1 cards to Boot Camp::Tensors.\n")
    assert "Variants" not in S.sent_notes(f)[0]["fields"]


# =====================================================================================
# add_lean_cards
# =====================================================================================

import add_lean_cards  # noqa: E402
import lean_check  # noqa: E402


def lean_step(**kw) -> dict:
    d = {"kind": "step", "ask": "One tactic.", "context": "(p r : MyNat) (h : p = r)", "goal": "p + p = r + r",
         "target": ["r + r = r + r"], "answer": "rw [h]", "after": "one_eq_succ_zero",
         "notes": "rw [h] rewrites p as r & keeps < going.", "source": "*Synthetic game*, level 2",
         "tags": ["nb::lean/01", "topic::lean"], "ex": "rw-both", "rating": 1,
         "variants": [{"context": "(m n : MyNat) (h : m = n)", "goal": "m * 2 = n * 2", "target": ["n * 2 = n * 2"],
                       "answer": "rw [h]"}]}
    d.update(kw)
    return d


def lean_proof(**kw) -> dict:
    d = {"kind": "proof", "ask": "Prove it.", "goal": "q = q", "answer": "rfl", "after": "one_eq_succ_zero"}
    d.update(kw)
    return d


@pytest.fixture
def fake_lean(monkeypatch):
    """Lean isn't installed here. The lean_check functions lean_cards looks up by module attribute
    (lean_check.available, .check_step, .check_proof, .goal_text) are patched by name in lean_check:
    every reference passes, and a goal prints as its context line, then ⊢ and the goal."""
    ran = []
    monkeypatch.setattr(lean_check, "available", lambda: True)
    monkeypatch.setattr(lean_check, "check_step", lambda c, g, t, typed, a: ran.append(("step", g, typed)) or lean_check.Result(True, ""))
    monkeypatch.setattr(lean_check, "check_proof", lambda c, g, typed, a: ran.append(("proof", g, typed)) or lean_check.Result(True, ""))
    monkeypatch.setattr(lean_check, "goal_text", lambda c, g, a, world="": (f"{c}\n" if c else "") + f"⊢ {g}")
    return ran


LEAN_STEP_FIELDS = {
    "Front": "One tactic.<br><br>(p r : MyNat) (h : p = r)<br>⊢ p + p = r + r<br><br>Reach:<br>r + r = r + r",
    "Kind": "step", "Context": "(p r : MyNat) (h : p = r)", "Goal": "p + p = r + r", "Target": '["r + r = r + r"]',
    "Answer": "rw [h]", "After": "one_eq_succ_zero", "Notes": "rw [h] rewrites p as r &amp; keeps &lt; going.",
    "Source": "*Synthetic game*, level 2",
    "Variants": enc(json.dumps([{"front": "One tactic.\n\n(m n : MyNat) (h : m = n)\n⊢ m * 2 = n * 2\n\nReach:\nn * 2 = n * 2",
                                 "context": "(m n : MyNat) (h : m = n)", "goal": "m * 2 = n * 2",
                                 "target": ["n * 2 = n * 2"], "answer": "rw [h]"}], ensure_ascii=False)),
}
LEAN_PROOF_FIELDS = {"Front": "Prove it.<br><br>⊢ q = q", "Kind": "proof", "Context": "", "Goal": "q = q", "Target": "",
                     "Answer": "rfl", "After": "one_eq_succ_zero", "Notes": "", "Source": "", "Variants": ""}


def test_lean_adder_real_add_writes_every_field_and_tag(tmp_path, monkeypatch, capsys, fake_lean):
    f = S.fake(monkeypatch, "exec-lean-v1")
    p = S.write(tmp_path, "lean/cards01.json", [lean_step(), lean_proof()])
    rc, out = S.run(add_lean_cards.main, [p], capsys)
    assert (rc, out) == (0, "Added 2 of 2 cards to Boot Camp::Formal.\n")
    assert fake_lean == [("step", "p + p = r + r", "rw [h]"), ("step", "m * 2 = n * 2", "rw [h]"), ("proof", "q = q", "rfl")]
    assert f.calls[:2] == [("modelNames", {}), ("createDeck", {"deck": "Boot Camp::Formal"})]
    assert S.actions(f)[2:] == ["canAddNotesWithErrorDetail", "addNotes"]
    # PINNED BUG (or disagreement): the Lean adder writes the file's tags and exec::lean only; the
    # card's `ex` and `rating` never become tags here (push_card_edits adds them later).
    assert S.sent_notes(f) == [
        {"deckName": "Boot Camp::Formal", "modelName": "exec-lean-v1", "fields": LEAN_STEP_FIELDS,
         "tags": ["exec::lean", "nb::lean/01", "topic::lean"]},
        {"deckName": "Boot Camp::Formal", "modelName": "exec-lean-v1", "fields": LEAN_PROOF_FIELDS, "tags": ["exec::lean"]},
    ]


def test_lean_adder_dry_run_runs_no_anki(tmp_path, monkeypatch, capsys, fake_lean):
    f = S.fake(monkeypatch, "exec-lean-v1")
    p = S.write(tmp_path, "c.json", [lean_step(), lean_proof()])
    assert S.run(add_lean_cards.main, [p, "--dry-run"], capsys) == (0, "All 2 references pass. Dry run: nothing added.\n")
    assert f.calls == []


def test_lean_adder_rerun_skips_duplicates(tmp_path, monkeypatch, capsys, fake_lean):
    f = S.fake(monkeypatch, "exec-lean-v1")
    p = S.write(tmp_path, "c.json", [lean_step(), lean_proof()])
    assert S.run(add_lean_cards.main, [p], capsys)[0] == 0
    once = f.snapshot()
    f.calls.clear()
    rc, out = S.run(add_lean_cards.main, [p], capsys)
    assert (rc, out) == (0, "Skipped, Anki says cannot create note because it is a duplicate: One tactic.\n"
                            "Skipped, Anki says cannot create note because it is a duplicate: Prove it.\n"
                            "Added 0 of 2 cards to Boot Camp::Formal.\n")
    assert S.actions(f) == ["modelNames", "createDeck", "canAddNotesWithErrorDetail"] and f.snapshot() == once


def test_lean_adder_without_the_note_type(tmp_path, monkeypatch, capsys, fake_lean):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "c.json", [lean_proof()])
    assert S.run(add_lean_cards.main, [p], capsys) == (1, "No exec-lean-v1 note type yet: run uv run tools/make_lean_model.py first.\n")
    assert f.calls == [("modelNames", {})]


def test_lean_adder_shape_problems(tmp_path, monkeypatch, capsys, fake_lean):
    S.fake(monkeypatch)
    bad = [lean_step(kind="tactic", after="nope", ask=" ", notes="a\nb"),
           lean_step(answer="rw [h]\nrfl", target=None, variants=[{"goal": "", "answer": ""}])]
    p = S.write(tmp_path, "c.json", bad)
    rc, out = S.run(add_lean_cards.main, [p], capsys)
    assert rc == 1
    assert out.splitlines() == [
        "❌ card 1 (p + p = r + r): unknown kind 'tactic'",
        "❌ card 1 (p + p = r + r): `after` isn't a lemma in lean/NNG.lean: 'nope'",
        "❌ card 1 (p + p = r + r): no ask",
        "❌ card 1 (p + p = r + r): notes must be one line",
        "❌ card 2 (p + p = r + r): a step's answer is one tactic on one line",
        "❌ card 2 (p + p = r + r): no target list (a step needs one; [] if the tactic finishes the goal)",
        "❌ card 2 (p + p = r + r): variant 1: no goal",
        "❌ card 2 (p + p = r + r): variant 1: no answer",
        "❌ card 2 (p + p = r + r): variant 1: no target list (a step needs one; [] if the tactic finishes the goal)",
        "Nothing added (9 problem(s) in 2 cards).",
    ]


@pytest.mark.skipif(shutil.which("lean") is not None, reason="pins the machine without Lean")
def test_lean_adder_without_lean_refuses_every_card(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch)
    p = S.write(tmp_path, "c.json", [lean_step(), lean_proof()])
    assert S.run(add_lean_cards.main, [p, "--dry-run"], capsys) == (1,
        "❌ card 1 (p + p = r + r): lean isn't installed, so the reference can't be checked\n"
        "❌ card 2 (q = q): lean isn't installed, so the reference can't be checked\n"
        "Nothing added (2 problem(s) in 2 cards).\n")
    assert f.calls == []


# =====================================================================================
# add_math_cards
# =====================================================================================

import add_math_cards  # noqa: E402

SEC = '{"check": "value", "ask": "sec(pi/3)"}'


def math_card(**kw) -> dict:
    d = {"front": "Evaluate sec(pi/3) & say why < 3.", "solution": "2", "tests": SEC, "nb": "math/01",
         "notes": "sec is 1/cos.", "source": "Math 1", "tags": ["topic::trig"], "rating": 1, "ex": "sec-third",
         "variants": [{"front": "Evaluate sec(-pi/3).", "solution": "2", "tests": '{"check": "value", "ask": "sec(-pi/3)"}', "extra": 1}]}
    d.update(kw)
    return d


def math_family(**kw) -> dict:
    d = {"front": "A unit-circle value.", "family": "unit-circle-value", "nb": "math/02"}
    d.update(kw)
    return d


MATH_FIELDS = {
    "Front": "Evaluate sec(pi/3) &amp; say why &lt; 3.", "Setup": "", "Solution": "2", "Tests": SEC,
    "Notes": "sec is 1/cos.", "Source": "Math 1",
    "Variants": enc(json.dumps([{"front": "Evaluate sec(-pi/3).", "solution": "2", "tests": '{"check": "value", "ask": "sec(-pi/3)"}'}])),
}
MATH_FAMILY_FIELDS = {"Front": "A unit-circle value.", "Setup": "", "Solution": "", "Tests": "", "Notes": "", "Source": "",
                      "Variants": enc('{"family": "unit-circle-value"}')}
MATH_QUERY = '"deck:Boot Camp::Math" note:exec-cell-v1 tag:exec::math'


def test_math_adder_real_add_writes_every_field_and_tag(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "math/cards01.json", [math_card(), math_family()])
    rc, out = S.run(add_math_cards.main, [p], capsys)
    assert (rc, out) == (0, "Added 2 of 2 cards to Boot Camp::Math (0 already there).\n")
    assert f.calls[:2] == [("findNotes", {"query": MATH_QUERY}), ("createDeck", {"deck": "Boot Camp::Math"})]
    assert S.actions(f)[2:] == ["canAddNotesWithErrorDetail", "addNotes"]
    # The math adder writes rating:: but not ex:: (push adds ex:: later).
    assert S.sent_notes(f) == [
        {"deckName": "Boot Camp::Math", "modelName": "exec-cell-v1", "fields": MATH_FIELDS,
         "tags": ["exec::math", "nb::math/01", "rating::1", "topic::trig"]},
        {"deckName": "Boot Camp::Math", "modelName": "exec-cell-v1", "fields": MATH_FAMILY_FIELDS,
         "tags": ["exec::math", "nb::math/02"]},
    ]


def test_math_adder_dry_run(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "c.json", [math_card(front="  Two lines\nof front."), math_family()])
    assert S.run(add_math_cards.main, [p, "--dry-run"], capsys) == (0,
        "✓ math/01  Two lines\n✓ math/02  A unit-circle value.\nAll 2 references pass. Dry run: nothing added.\n")
    assert f.calls == []


def test_math_adder_rerun_skips_duplicates(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "c.json", [math_card(), math_family()])
    assert S.run(add_math_cards.main, [p], capsys)[0] == 0
    once = f.snapshot()
    f.calls.clear()
    assert S.run(add_math_cards.main, [p], capsys) == (0, "Added 0 of 2 cards to Boot Camp::Math (2 already there).\n")
    assert S.actions(f) == ["findNotes", "notesInfo"] and f.snapshot() == once


def test_math_adder_front_with_trailing_space_is_found_on_rerun(tmp_path, monkeypatch, capsys):
    """The dedup compares decode(Front) (stripped) with the draft's front.strip()."""
    S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "c.json", [math_card(front="Evaluate sec(pi/3).\n\n  ", variants=[])])
    assert S.run(add_math_cards.main, [p], capsys)[1] == "Added 1 of 1 cards to Boot Camp::Math (0 already there).\n"
    assert S.run(add_math_cards.main, [p], capsys)[1] == "Added 0 of 1 cards to Boot Camp::Math (1 already there).\n"


def test_math_adder_problems(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    cards = [math_card(solution="3", nb=""), math_card(front="Two.", notes="a\nb", variants=[{"front": "v"}]),
             math_family(front="F", family="nope"), math_card(front="Two.")]
    p = S.write(tmp_path, "c.json", cards)
    rc, out = S.run(add_math_cards.main, [p], capsys)
    assert rc == 1
    assert out.splitlines() == [
        "❌ card 1 (Evaluate sec(pi/3) & say why < 3.): no nb (the notebook that introduces it, like math/01)",
        "❌ card 1 (Evaluate sec(pi/3) & say why < 3.): the reference fails: sec(pi/3) is 2, not 3",
        "❌ card 2 (Two.): notes must be one line",
        "❌ card 2 (Two.): variant 1 needs front, solution and tests",
        "❌ card 3 (F): unknown family 'nope' (use one of unit-circle-value)",
        "❌ card 4 (Two.): same front as card 2",
        "Nothing added (6 problem(s) in 4 card(s)).",
    ]
    assert f.calls == []


# =====================================================================================
# add_rust_cards
# =====================================================================================

import add_rust_cards  # noqa: E402
import rust_run  # noqa: E402


def rust_card(**kw) -> dict:
    d = {"front": "Write `double(x: i32) -> i32` & keep it < 10 lines.", "setup": "const K: i32 = 2;",
         "solution": "fn double(x: i32) -> i32 { x * K }", "tests": "// pass\nassert_eq!(double(2), 4);",
         "nb": "rust/01", "notes": "Multiply.", "source": "Rust 1", "tags": ["topic::rust"], "rating": 2, "ex": "double",
         "variants": [{"front": "Write `triple(x: i32) -> i32`.", "solution": "fn triple(x: i32) -> i32 { x * 3 }",
                       "tests": "// pass\nassert_eq!(triple(1), 3);"}]}
    d.update(kw)
    return d


needs_rustc = pytest.mark.skipif(rust_run.rustc() is None, reason="rustc not installed")


@pytest.fixture
def no_rustc(monkeypatch, tmp_path):
    """rust_run.rustc() looks at $RUSTC, PATH, ~/.cargo/bin and Homebrew: with HOME moved to an empty
    folder and $RUSTC unset, it finds none (unless one is on PATH)."""
    monkeypatch.delenv("RUSTC", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    if rust_run.rustc():
        pytest.skip("a rustc on PATH")


RUST_FIELDS = {
    "Front": "Write `double(x: i32) -&gt; i32` &amp; keep it &lt; 10 lines.", "Setup": "const K: i32 = 2;",
    "Solution": "fn double(x: i32) -&gt; i32 { x * K }", "Tests": "// pass<br>assert_eq!(double(2), 4);",
    "Notes": "Multiply.", "Source": "Rust 1",
    "Variants": enc(json.dumps([{"front": "Write `triple(x: i32) -> i32`.", "setup": "",
                                 "solution": "fn triple(x: i32) -> i32 { x * 3 }", "tests": "// pass\nassert_eq!(triple(1), 3);"}])),
}
RUST_QUERY = '"deck:Boot Camp::Rust" note:exec-cell-v1 tag:exec::rust'


def test_rust_adder_without_rustc(tmp_path, monkeypatch, capsys, no_rustc):
    f = S.fake(monkeypatch)
    p = S.write(tmp_path, "c.json", [rust_card()])
    for flags in ([], ["--dry-run"]):
        assert S.run(add_rust_cards.main, [p, *flags], capsys) == (1, "rustc can't be found, so the references can't be checked. Nothing added.\n")
    assert f.calls == []


@needs_rustc
def test_rust_adder_real_add_writes_every_field_and_tag(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "rust/cards01.json", [rust_card()])
    rc, out = S.run(add_rust_cards.main, [p], capsys)
    assert (rc, out) == (0, "Added 1 of 1 cards to Boot Camp::Rust (0 already there).\n")
    assert f.calls[:2] == [("findNotes", {"query": RUST_QUERY}), ("createDeck", {"deck": "Boot Camp::Rust"})]
    assert S.sent_notes(f) == [{"deckName": "Boot Camp::Rust", "modelName": "exec-cell-v1", "fields": RUST_FIELDS,
                                "tags": ["exec::rust", "nb::rust/01", "rating::2", "topic::rust"]}]


@needs_rustc
def test_rust_adder_dry_run_and_rerun(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "c.json", [rust_card(), rust_card(front="Two\nlines.", variants=[])])
    assert S.run(add_rust_cards.main, [p, "--dry-run"], capsys) == (0,
        "✓ rust/01  1 variant  Write `double(x: i32) -> i32` & keep it < 10 lines.\n✓ rust/01  0 variants  Two\n"
        "All 2 references pass. Dry run: nothing added.\n")
    assert f.calls == []
    assert S.run(add_rust_cards.main, [p], capsys)[1] == "Added 2 of 2 cards to Boot Camp::Rust (0 already there).\n"
    f.calls.clear()
    assert S.run(add_rust_cards.main, [p], capsys) == (0, "Added 0 of 2 cards to Boot Camp::Rust (2 already there).\n")
    assert S.actions(f) == ["findNotes", "notesInfo"]


@needs_rustc
def test_rust_adder_problems(tmp_path, monkeypatch, capsys):
    S.fake(monkeypatch)
    cards = [rust_card(nb="", notes="a\nb"), rust_card(front="Broken.", solution="fn f() { BROKEN }", variants=[{"front": "v"}]),
             rust_card(front="No tests.", tests="", variants=[]), rust_card(front="Broken.")]
    p = S.write(tmp_path, "c.json", cards)
    rc, out = S.run(add_rust_cards.main, [p], capsys)
    assert rc == 1
    lines = out.splitlines()
    assert lines[:3] == ["❌ card 1 (Write `double(x: i32) -> i32` & keep it < 10 lines): no nb (the notebook that introduces it, like rust/01)",
                         "❌ card 1 (Write `double(x: i32) -> i32` & keep it < 10 lines): notes must be one line",
                         "❌ card 2 (Broken.): the reference fails: It doesn't compile yet:"]
    assert lines[-4:] == ["❌ card 2 (Broken.): variant 1 needs front, solution and tests",
                          "❌ card 3 (No tests.): no `// pass`, `// fail` or `// stdout` part: nothing to check",
                          "❌ card 4 (Broken.): same front as card 2",
                          "Nothing added (6 problem(s) in 4 card(s))."]


# =====================================================================================
# add_shader_cards
# =====================================================================================

import add_shader_cards  # noqa: E402
import numpy as np  # noqa: E402
import shader_cards  # noqa: E402

COLORS = {"ORANGE": (1.0, 0.6, 0.1), "TEAL": (0.0, 0.5, 0.5)}


@pytest.fixture
def fake_gpu(monkeypatch):
    """No GPU (and no wgpu) here: shader_cards._gpu_problem and shader_cards._render are patched by name
    in shader_cards, where add_shader_cards and shader_cards.problems look them up (as
    tests/test_shader_cards.py does). The code's last line names a color."""
    rendered = []

    def render(code, height, width, time=0.0):
        rendered.append((code, height, width, time))
        name = code.strip().split("\n")[-1]
        if name == "BROKEN":
            raise RuntimeError("Validation Error\n\nShader '' parsing error: expected ','")
        pic = np.zeros((height, width, 3))
        pic[:] = COLORS[name]
        return pic
    monkeypatch.setattr(shader_cards, "_render", render)
    monkeypatch.setattr(shader_cards, "_gpu_problem", lambda: "")
    return rendered


def shader_card(**kw) -> dict:
    d = {"front": "Every pixel orange & bright, r < 1.1.", "setup": "fn a() -> bool { return 1.0 < 2.0; }",
         "solution": "ORANGE", "tests": "3 5", "nb": "shaders/02", "notes": "One color.", "source": "Shaders 2",
         "tags": ["topic::shaders"], "rating": 2, "ex": "orange",
         "variants": [{"front": "Every pixel teal.", "solution": "TEAL", "tests": "3 5"}]}
    d.update(kw)
    return d


SHADER_FIELDS = {
    "Front": "Every pixel orange &amp; bright, r &lt; 1.1.", "Setup": "fn a() -&gt; bool { return 1.0 &lt; 2.0; }",
    "Solution": "ORANGE", "Tests": "3 5", "Notes": "One color.", "Source": "Shaders 2",
    "Variants": enc(json.dumps([{"front": "Every pixel teal.", "setup": "", "solution": "TEAL", "tests": "3 5"}])),
}
SHADER_QUERY = '"deck:Boot Camp::Graphics" note:exec-cell-v1 tag:exec::wgsl'


def test_shader_adder_without_a_gpu(tmp_path, monkeypatch, capsys):
    why = shader_cards._gpu_problem()
    if why != "wgpu isn't installed (wgpu)":
        pytest.skip("pins the machine without wgpu")
    f = S.fake(monkeypatch)
    p = S.write(tmp_path, "c.json", [shader_card()])
    for flags in ([], ["--dry-run"]):
        assert S.run(add_shader_cards.main, [p, *flags], capsys) == (1,
            "The references can't be rendered here: wgpu isn't installed (wgpu). Nothing added.\n")
    assert f.calls == []


def test_shader_adder_real_add_writes_every_field_and_tag(tmp_path, monkeypatch, capsys, fake_gpu):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "shaders/cards02.json", [shader_card()])
    rc, out = S.run(add_shader_cards.main, [p], capsys)
    assert (rc, out) == (0, "Added 1 of 1 cards to Boot Camp::Graphics.\n")
    assert f.calls[:2] == [("findNotes", {"query": SHADER_QUERY}), ("createDeck", {"deck": "Boot Camp::Graphics"})]
    assert S.sent_notes(f) == [{"deckName": "Boot Camp::Graphics", "modelName": "exec-cell-v1", "fields": SHADER_FIELDS,
                                "tags": ["exec::wgsl", "nb::shaders/02", "rating::2", "topic::shaders"]}]


def test_shader_adder_dry_run_and_rerun(tmp_path, monkeypatch, capsys, fake_gpu):
    f = S.fake(monkeypatch, "exec-cell-v1")
    p = S.write(tmp_path, "c.json", [shader_card(), shader_card(front="Teal\nall over.", solution="TEAL", variants=[])])
    assert S.run(add_shader_cards.main, [p, "--dry-run"], capsys) == (0,
        "✓ shaders/02  1 variant  Every pixel orange & bright, r < 1.1.\n✓ shaders/02  0 variants  Teal\n"
        "All 2 references render. Dry run: nothing added.\n")
    assert f.calls == []
    assert S.run(add_shader_cards.main, [p], capsys)[1] == "Added 2 of 2 cards to Boot Camp::Graphics.\n"
    f.calls.clear()
    # PINNED (disagreement): unlike the rust and math adders, which always print "(N already there)",
    # the shader adder prints it only when something was skipped.
    assert S.run(add_shader_cards.main, [p], capsys) == (0, "Added 0 of 2 cards to Boot Camp::Graphics (2 already there).\n")
    assert S.actions(f) == ["findNotes", "notesInfo"]


def test_shader_adder_problems(tmp_path, monkeypatch, capsys, fake_gpu):
    S.fake(monkeypatch)
    cards = [shader_card(nb=""), shader_card(front="Broken.", solution="BROKEN", variants=[]),
             shader_card(front="Same.", variants=[{"front": "Again.", "solution": "ORANGE", "tests": "3 5"}])]
    p = S.write(tmp_path, "c.json", cards)
    rc, out = S.run(add_shader_cards.main, [p], capsys)
    assert rc == 1
    lines = out.splitlines()
    assert lines[0] == "❌ card 1 (Every pixel orange & bright, r < 1.1.): no nb (the notebook that introduces it, like shaders/02)"
    assert lines[1] == "❌ card 2 (Broken.): reference does not render: expected ','"
    assert lines[-2:] == ["❌ card 3 (Same.): variant 1 draws the same picture as the card, so it asks nothing new",
                          "Nothing added (3 problem(s) in 3 card(s))."]


# =====================================================================================
# push_card_edits
# =====================================================================================

import push_card_edits  # noqa: E402

PUSH_READS = [("findNotes", {"query": 'deck:"Boot Camp"'}), ("notesInfo", None),
              ("findCards", {"query": 'deck:"Boot Camp" is:suspended'})]


def reads_ok(f, n: int = 3) -> list:
    """The three reads push starts with (notesInfo's ids vary); returns the calls after them."""
    got = f.calls[:n]
    assert [(a, p if want is not None else None) for (a, p), (_, want) in zip(got, PUSH_READS)] == PUSH_READS
    return f.calls[n:]


def cellc(front: str, solution: str, **kw) -> dict:
    """A small cell card whose reference passes `assert True`."""
    return {"front": front, "setup": "", "solution": solution, "tests": "assert True", **kw}


@pytest.fixture
def push_repo(tmp_path, monkeypatch):
    """A git repository under tmp_path, the working directory, so a card path like
    arrays/cards01.json is read relative to it (push_card_edits.kind reads the path's top folder)."""
    root = S.repo(tmp_path / "repo", monkeypatch)
    monkeypatch.chdir(root)
    return root


def seed(root, rel, cards, adder, capsys, *flags):
    """Write the file, add it with its adder (into the installed fake), and commit it."""
    S.write(root, rel, cards)
    rc, out = S.run(adder.main, [rel, *flags], capsys)
    assert rc == 0, out
    S.commit(root)


def push(argv, capsys):
    return S.run(push_card_edits.main, argv, capsys)


def by_front(f) -> dict:
    return {n["fields"]["Front"]: n for n in S.notes(f)}


def test_push_cell_edit_dry_run_then_real_writes_what_the_adder_writes(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [tally(), plain_cell()], add_cell_cards, capsys)
    v2 = [tally(notes="Now with a new note.", rating=3, tags=["dsa", "atom::by-value", "nb::arrays/01", "topic::new"]),
          plain_cell(front="Write `first_neg(xs)`, the first item below 0 (None if none).")]
    S.write(push_repo, rel, v2)
    before = f.snapshot()
    f.calls.clear()
    rc, out = push([rel, "--dry-run"], capsys)
    assert (rc, out) == (0,
        "arrays/cards01.json: Notes +rating::3 +topic::new -rating::2: Write `tally_over(marks, k)`, the number of marks above `k`.\n"
        "arrays/cards01.json: Front: Write `first_neg(xs)`: the first negative item, or None.\n"
        "Would update 2 note(s), would suspend 0; 0 left alone.\n")
    assert len(reads_ok(f)) == 0 and f.snapshot() == before
    f.calls.clear()
    rc, out = push([rel], capsys)
    assert (rc, out) == (0,
        "arrays/cards01.json: Notes +rating::3 +topic::new -rating::2: Write `tally_over(marks, k)`, the number of marks above `k`.\n"
        "arrays/cards01.json: Front: Write `first_neg(xs)`: the first negative item, or None.\n"
        "Updated 2 note(s), suspended 0; 0 left alone.\n")
    n1, n2 = sorted(f.notes)
    assert reads_ok(f) == [
        ("updateNoteFields", {"note": {"id": n1, "fields": {"Notes": "Now with a new note."}}}),
        ("addTags", {"notes": [n1], "tags": "rating::3 topic::new"}),
        ("removeTags", {"notes": [n1], "tags": "rating::2"}),
        ("updateNoteFields", {"note": {"id": n2, "fields": {"Front": enc(v2[1]["front"])}}}),
    ]
    # What push left in Anki is what the adder writes for the new file (fields and tags), card for card.
    pushed = [(n["fields"], n["tags"]) for n in S.notes(f)]
    fresh = S.fake(monkeypatch, "exec-cell-v1")
    S.write(push_repo, "fresh/cards.json", v2)
    assert S.run(add_cell_cards.main, ["fresh/cards.json"], capsys)[0] == 0
    assert [(n["fields"], n["tags"]) for n in S.notes(fresh)] == pushed


def test_push_code_card_adds_ex_and_rating_tags_the_code_adder_never_wrote(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-python-v1")
    rel = "tensors/cards01.json"
    seed(push_repo, rel, [code()], add_code_cards, capsys)
    assert S.notes(f)[0]["tags"] == ["exec::python", "nb::tensors/01", "topic::sorting"]
    S.write(push_repo, rel, [code(notes="A **new** list.")])
    f.calls.clear()
    rc, out = push([rel], capsys)
    # PINNED BUG (or disagreement): push's tags() adds ex:: and rating:: for every kind, while
    # add_code_cards writes neither; so the first push of any edit grows the code note's tags.
    assert (rc, out) == (0, "tensors/cards01.json: Notes +ex::sort-items +rating::3: xs: list. Its items sorted, so xs[0] < xs[-1] & more.\n"
                            "Updated 1 note(s), suspended 0; 0 left alone.\n")
    (nid,) = f.notes
    assert reads_ok(f) == [("updateNoteFields", {"note": {"id": nid, "fields": {"Notes": "A <b>new</b> list."}}}),
                           ("addTags", {"notes": [nid], "tags": "ex::sort-items rating::3"})]
    n = S.notes(f)[0]
    assert n["fields"] == {**CODE_FIELDS_SENT, "Notes": "A <b>new</b> list."}       # the code adder's fields
    assert n["tags"] == ["ex::sort-items", "exec::python", "nb::tensors/01", "rating::3", "topic::sorting"]


@pytest.mark.parametrize("kind", ["code", "lean", "math", "cell", "shader", "rust"])
def test_reconcile_on_freshly_added_cards_differs_from_the_adders_tags(kind, push_repo, monkeypatch, capsys, fake_lean, fake_gpu):
    """Each adder's tag set against push --reconcile's for the same unchanged card: where they differ,
    reconcile adds tags to a note its adder has just written."""
    if kind == "rust" and rust_run.rustc() is None:
        pytest.skip("rustc not installed")
    f = S.fake(monkeypatch)
    rel, card, adder = {
        "code": ("tensors/cards01.json", code(), add_code_cards),
        "lean": ("lean/cards01.json", lean_step(), add_lean_cards),
        "math": ("math/cards01.json", math_card(), add_math_cards),
        "cell": ("arrays/cards01.json", tally(), add_cell_cards),
        "shader": ("shaders/cards02.json", shader_card(), add_shader_cards),
        "rust": ("rust/cards01.json", rust_card(), add_rust_cards),
    }[kind]
    seed(push_repo, rel, [card], adder, capsys)
    added = S.notes(f)[0]["tags"]
    f.calls.clear()
    rc, out = push(["--reconcile", rel], capsys)
    front_line = {"code": "xs: list. Its items sorted, so xs[0] < xs[-1] & more.", "lean": "Reach:\nr + r = r + r",
                  "math": "Evaluate sec(pi/3) & say why < 3.", "cell": "", "shader": "Every pixel orange & bright, r < 1.1.",
                  "rust": "Write `double(x: i32) -> i32` & keep it < 10 lines."}[kind].splitlines()
    want = {"code": ["ex::sort-items", "rating::3"], "lean": ["ex::rw-both", "rating::1"], "math": ["ex::sec-third"],
            "cell": [], "shader": ["ex::orange"], "rust": ["ex::double"]}[kind]
    if want:
        assert (rc, out) == (0, f"{rel}: tags +{' +'.join(want)}: {front_line[-1]}\nUpdated 1 note(s), suspended 0; 0 left alone.\n")
    else:
        assert (rc, out) == (0, "Updated 0 note(s), suspended 0; 0 left alone.\n")
    assert S.notes(f)[0]["tags"] == sorted({*added, *want}, key=str.lower)


def test_pairing_prefers_the_reference_over_the_front(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass"), cellc("Front B.", "def b(): pass")], add_cell_cards, capsys)
    # Fronts swapped between the two references: paired by reference, each note takes the other front.
    S.write(push_repo, rel, [cellc("Front B.", "def a(): pass"), cellc("Front A.", "def b(): pass")])
    rc, out = push([rel], capsys)
    assert (rc, out) == (0, "arrays/cards01.json: Front: Front A.\narrays/cards01.json: Front: Front B.\n"
                            "Updated 2 note(s), suspended 0; 0 left alone.\n")
    assert [(n["fields"]["Front"], n["fields"]["Solution"]) for n in S.notes(f)] == [
        ("Front B.", "def a(): pass"), ("Front A.", "def b(): pass")]


def test_pairing_prefers_the_front_over_the_exercise_name(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass", ex="e1"), cellc("Front B.", "def b(): pass", ex="e2")],
         add_cell_cards, capsys)
    S.write(push_repo, rel, [cellc("Front A.", "def a(): return 1", ex="e2"), cellc("Front B.", "def b(): return 2", ex="e1")])
    rc, out = push([rel], capsys)
    assert (rc, out) == (0, "arrays/cards01.json: Solution +ex::e2 -ex::e1: Front A.\n"
                            "arrays/cards01.json: Solution +ex::e1 -ex::e2: Front B.\n"
                            "Updated 2 note(s), suspended 0; 0 left alone.\n")
    assert [(n["fields"]["Front"], n["tags"]) for n in S.notes(f)] == [
        ("Front A.", ["ex::e2", "exec::cell"]), ("Front B.", ["ex::e1", "exec::cell"])]


def test_pairing_falls_back_to_the_exercise_name(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Old words.", "def f(): pass", ex="f-loop")], add_cell_cards, capsys)
    S.write(push_repo, rel, [cellc("New words.", "def f(): return 1", ex="f-loop")])
    assert push([rel], capsys) == (0, "arrays/cards01.json: Front, Solution: Old words.\nUpdated 1 note(s), suspended 0; 0 left alone.\n")
    assert S.notes(f)[0]["fields"]["Front"] == "New words."


def test_a_rewritten_card_is_reported_not_paired(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Old words.", "def f(): pass")], add_cell_cards, capsys)
    before = f.snapshot()
    S.write(push_repo, rel, [cellc("New words.", "def f(): return 1")])
    assert push([rel], capsys) == (1, "arrays/cards01.json: rewritten or dropped? Its front and reference both changed, so "
                                      "nothing was paired or suspended: Old words.\nUpdated 0 note(s), suspended 0; 1 left alone.\n")
    assert f.snapshot() == before


def test_a_dropped_card_is_suspended_and_a_returning_one_reported_or_unsuspended(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    a, b = cellc("Front A.", "def a(): pass"), cellc("Front B.", "def b(): pass")
    seed(push_repo, rel, [a, b], add_cell_cards, capsys)
    S.write(push_repo, rel, [a])
    f.calls.clear()
    assert push([rel, "--dry-run"], capsys) == (0, "arrays/cards01.json: suspend: Front B.\nWould update 0 note(s), would suspend 1; 0 left alone.\n")
    assert [n["suspended"] for n in S.notes(f)] == [False, False]
    assert push([rel], capsys) == (0, "arrays/cards01.json: suspend: Front B.\nUpdated 0 note(s), suspended 1; 0 left alone.\n")
    nb = sorted(f.notes)[1]
    assert f.calls[-1] == ("suspend", {"cards": f.notes[nb]["cards"]})
    assert [n["suspended"] for n in S.notes(f)] == [False, True]
    S.commit(push_repo)
    S.write(push_repo, rel, [a, b])          # B is back
    assert push([rel], capsys) == (0, "arrays/cards01.json: suspended in Anki but in the file (--unsuspend brings it back): Front B.\n"
                                      "Updated 0 note(s), suspended 0; 0 left alone.\n")
    assert S.notes(f)[1]["suspended"]
    assert push([rel, "--unsuspend", "--dry-run"], capsys)[1] == ("arrays/cards01.json: unsuspend (back in the file): Front B.\n"
                                                               "Would update 0 note(s), would suspend 0; 0 left alone.\n")
    assert S.notes(f)[1]["suspended"]
    f.calls.clear()
    assert push([rel, "--unsuspend"], capsys) == (0, "arrays/cards01.json: unsuspend (back in the file): Front B.\n"
                                                     "Updated 0 note(s), suspended 0; 0 left alone.\n")
    assert reads_ok(f) == [("unsuspend", {"cards": f.notes[nb]["cards"]})]
    assert not S.notes(f)[1]["suspended"]


def test_push_refuses_a_card_whose_reference_fails(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="old")], add_cell_cards, capsys)
    before = f.snapshot()
    S.write(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="new", tests="assert a() == 1")])
    assert push([rel], capsys) == (1, "arrays/cards01.json: not pushed, the reference fails its own tests: assert a() == 1: Front A.\n"
                                      "Updated 0 note(s), suspended 0; 1 left alone.\n")
    assert f.snapshot() == before


def test_an_edit_made_in_anki_wins_and_is_counted_left_alone(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="old"), cellc("Front B.", "def b(): pass")], add_cell_cards, capsys)
    na = sorted(f.notes)[0]
    f.notes[na]["fields"]["Notes"] = "his own words<br>"
    S.write(push_repo, rel, [cellc("Front A.", "def a(): return 0", notes="new"), cellc("Front B.", "def b(): pass")])
    rc, out = push([rel], capsys)
    assert (rc, out) == (1, "arrays/cards01.json: Notes was edited in Anki; kept Anki's: Front A.\n"
                            "arrays/cards01.json: Solution: Front A.\n"
                            "Updated 1 note(s), suspended 0; 1 left alone.\n")
    assert S.notes(f)[0]["fields"]["Notes"] == "his own words<br>" and S.notes(f)[0]["fields"]["Solution"] == "def a(): return 0"


def test_an_edit_whose_note_is_missing_is_left_alone(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    S.write(push_repo, rel, [cellc("Front A.", "def a(): pass")])
    S.commit(push_repo)
    S.write(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="new")])
    assert push([rel, "--dry-run"], capsys) == (1, "arrays/cards01.json: 0 notes hold the old front; left alone: Front A.\n"
                                                   "Would update 0 note(s), would suspend 0; 1 left alone.\n")
    # A file with no committed version: every card is new, nothing is paired or dropped.
    S.write(push_repo, "arrays/cards02.json", [cellc("Front Z.", "def z(): pass")])
    assert push(["arrays/cards02.json"], capsys) == (0, "Updated 0 note(s), suspended 0; 0 left alone.\n")
    assert f.notes == {}


def test_a_deleted_card_file_is_refused_and_nothing_is_sent(push_repo, monkeypatch, capsys):
    # Changed from a pinned bug: a missing file used to read as [] and suspend every note it held.
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass"), cellc("Front B.", "def b(): pass")], add_cell_cards, capsys)
    (push_repo / rel).unlink()
    f.calls.clear()
    assert push([rel], capsys) == (1, "arrays/cards01.json: not pushed, there is no such file; nothing was changed in Anki.\n"
                                      "Updated 0 note(s), suspended 0; 1 left alone.\n")
    assert [n["suspended"] for n in S.notes(f)] == [False, False]
    assert [c[0] for c in f.calls if c[0] in ("suspend", "unsuspend", "updateNoteFields", "addTags", "removeTags")] == []


def test_a_card_file_in_a_deleted_folder_is_refused_not_a_crash(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass")], add_cell_cards, capsys)
    shutil.rmtree(push_repo / "arrays")
    assert push([rel], capsys) == (1, "arrays/cards01.json: not pushed, there is no such file; nothing was changed in Anki.\n"
                                      "Updated 0 note(s), suspended 0; 1 left alone.\n")
    assert [n["suspended"] for n in S.notes(f)] == [False]


def test_an_empty_card_file_still_suspends_every_note_it_held(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass")], add_cell_cards, capsys)
    S.write(push_repo, rel, [])
    assert push([rel], capsys) == (0, "arrays/cards01.json: suspend: Front A.\nUpdated 0 note(s), suspended 1; 0 left alone.\n")
    assert [n["suspended"] for n in S.notes(f)] == [True]


def test_since_compares_with_the_named_revision(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="one")], add_cell_cards, capsys)
    S.write(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="two")])
    S.commit(push_repo)                                    # committed before it was pushed
    assert push([rel], capsys) == (0, "Updated 0 note(s), suspended 0; 0 left alone.\n")
    assert push([rel, "--since", "HEAD~1"], capsys) == (0, "arrays/cards01.json: Notes: Front A.\nUpdated 1 note(s), suspended 0; 0 left alone.\n")
    assert S.notes(f)[0]["fields"]["Notes"] == "two"
    # An unknown revision reads as no old version at all.
    assert push([rel, "--since", "no-such-rev"], capsys) == (0, "Updated 0 note(s), suspended 0; 0 left alone.\n")


def test_reconcile_pushes_stale_copies_and_keeps_his_edits(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="one", ex="a-ex"), cellc("Front B.", "def b(): pass", notes="b1"),
                          cellc("Front C.", "def c(): pass")], add_cell_cards, capsys)
    na, nb, nc = sorted(f.notes)
    f.notes[nb]["fields"]["Notes"] = "his"
    f.notes[nc]["tags"].append("ex::c-ex")
    # The edits were committed (the auto-commit job) before anything was pushed.
    S.write(push_repo, rel, [cellc("Front A, reworded.", "def a(): pass", notes="two", ex="a-ex"),
                             cellc("Front B.", "def b(): pass", notes="b2"),
                             cellc("Front C.", "def c(): return 3", ex="c-ex"),
                             cellc("Front D.", "def d(): pass")])
    S.commit(push_repo)
    assert push([rel], capsys) == (0, "Updated 0 note(s), suspended 0; 0 left alone.\n")
    f.calls.clear()
    rc, out = push(["--reconcile", rel, "--dry-run"], capsys)
    # A is found by its ex:: tag (the front changed); C by its front; D has no note and is not reported.
    assert (rc, out) == (1, "arrays/cards01.json: Notes was edited in Anki; kept Anki's: Front B.\n"
                            "arrays/cards01.json: Front, Notes: Front A.\n"
                            "arrays/cards01.json: Solution: Front C.\n"
                            "Would update 2 note(s), would suspend 0; 1 left alone.\n")
    assert len(reads_ok(f)) == 0
    rc, out = push(["--reconcile", rel], capsys)
    assert rc == 1 and out.endswith("Updated 2 note(s), suspended 0; 1 left alone.\n")
    assert [(n["fields"]["Front"], n["fields"]["Solution"], n["fields"]["Notes"]) for n in S.notes(f)] == [
        ("Front A, reworded.", "def a(): pass", "two"), ("Front B.", "def b(): pass", "his"), ("Front C.", "def c(): return 3", "")]


def test_reconcile_finds_a_note_by_its_reference(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Old front.", "def a(): pass")], add_cell_cards, capsys)
    S.write(push_repo, rel, [cellc("New front.", "def a(): pass")])
    S.commit(push_repo)
    assert push(["--reconcile", rel], capsys) == (0, "arrays/cards01.json: Front: Old front.\nUpdated 1 note(s), suspended 0; 0 left alone.\n")
    assert S.notes(f)[0]["fields"]["Front"] == "New front."


def test_push_a_lean_edit(push_repo, monkeypatch, capsys, fake_lean):
    f = S.fake(monkeypatch, "exec-lean-v1")
    rel = "lean/cards01.json"
    seed(push_repo, rel, [lean_step(), lean_proof()], add_lean_cards, capsys)
    S.write(push_repo, rel, [lean_step(notes="A new note.", answer="rw [h, h]", variants=[]), lean_proof()])
    fake_lean.clear()
    f.calls.clear()
    rc, out = push([rel], capsys)
    assert (rc, out) == (0, "lean/cards01.json: Answer, Notes, Variants +ex::rw-both +rating::1: r + r = r + r\n"
                            "Updated 1 note(s), suspended 0; 0 left alone.\n")
    assert fake_lean == [("step", "p + p = r + r", "rw [h, h]")]
    # PINNED BUG (side effect): push_card_edits.fields replaces lean_check.goal_text, process-wide,
    # with an lru_cache wrapper the first time it meets a Lean card (monkeypatch undoes it here).
    assert hasattr(lean_check.goal_text, "cache_info")
    n1 = sorted(f.notes)[0]
    assert reads_ok(f)[0] == ("updateNoteFields", {"note": {"id": n1, "fields": {"Answer": "rw [h, h]", "Notes": "A new note.", "Variants": ""}}})
    assert S.notes(f)[0]["fields"] == {**LEAN_STEP_FIELDS, "Answer": "rw [h, h]", "Notes": "A new note.", "Variants": ""}
    # Lean missing: a checked field (the answer) is refused, a note-only edit still goes.
    monkeypatch.setattr(lean_check, "available", lambda: False)
    S.commit(push_repo)
    S.write(push_repo, rel, [lean_step(notes="Third.", answer="rw [h]", variants=[]), lean_proof(notes="Proof note.")])
    assert push([rel], capsys) == (1, "lean/cards01.json: not pushed, card 1 (p + p = r + r): lean isn't installed, so the reference "
                                      "can't be checked: One tactic.\n"
                                      "lean/cards01.json: Notes: ⊢ q = q\n"
                                      "Updated 1 note(s), suspended 0; 1 left alone.\n")


@needs_rustc
def test_push_math_shader_and_rust_fields_are_their_adders(push_repo, monkeypatch, capsys, fake_gpu):
    f = S.fake(monkeypatch, "exec-cell-v1")
    for rel, card, adder in (("math/cards01.json", math_card(), add_math_cards), ("shaders/cards02.json", shader_card(), add_shader_cards),
                             ("rust/cards01.json", rust_card(), add_rust_cards)):
        seed(push_repo, rel, [card], adder, capsys)
    S.write(push_repo, "math/cards01.json", [math_card(notes="Math note.")])
    S.write(push_repo, "shaders/cards02.json", [shader_card(notes="Shader note.", rating=4)])
    S.write(push_repo, "rust/cards01.json", [rust_card(notes="Rust note.", tags=[])])
    rc, out = push(["math/cards01.json", "shaders/cards02.json", "rust/cards01.json"], capsys)
    assert (rc, out) == (0, "math/cards01.json: Notes +ex::sec-third: Evaluate sec(pi/3) & say why < 3.\n"
                            "shaders/cards02.json: Notes +ex::orange +rating::4 -rating::2: Every pixel orange & bright, r < 1.1.\n"
                            "rust/cards01.json: Notes +ex::double -topic::rust: Write `double(x: i32) -> i32` & keep it < 10 lines.\n"
                            "Updated 3 note(s), suspended 0; 0 left alone.\n")
    assert [n["fields"] for n in S.notes(f)] == [{**MATH_FIELDS, "Notes": "Math note."}, {**SHADER_FIELDS, "Notes": "Shader note."},
                                                 {**RUST_FIELDS, "Notes": "Rust note."}]
    assert [n["tags"] for n in S.notes(f)] == [["ex::sec-third", "exec::math", "nb::math/01", "rating::1", "topic::trig"],
                                               ["ex::orange", "exec::wgsl", "nb::shaders/02", "rating::4", "topic::shaders"],
                                               ["ex::double", "exec::rust", "nb::rust/01", "rating::2"]]


def test_push_kind_is_read_from_the_paths_top_folder(push_repo, monkeypatch, capsys):
    """A math card outside math/ is read as a cell card. PINNED BUG: the cell field builder needs
    `setup`, so a math card (which has none) in such a file raises KeyError out of main."""
    S.fake(monkeypatch, "exec-cell-v1")
    assert push_card_edits.kind("cards/x/cards.json", math_card()) == "cell"
    assert push_card_edits.kind("math/cards01.json", math_card()) == "math"
    assert push_card_edits.kind(str(push_card_edits.paths.REPO / "rust" / "c.json"), rust_card()) == "rust"
    assert push_card_edits.kind("x/c.json", code()) == "code"
    assert push_card_edits.kind("x/c.json", lean_proof()) == "lean"
    assert push_card_edits.kind("lean/c.json", {"goal": "a = a", "answer": "rfl"}) == "code"   # no ask: the answer makes it code
    assert push_card_edits.kind("x/c.json", lean_step()) == "lean"
    S.write(push_repo, "elsewhere/cards.json", [math_card()])
    S.commit(push_repo)
    S.write(push_repo, "elsewhere/cards.json", [math_card(notes="x")])
    with pytest.raises(KeyError):
        push(["elsewhere/cards.json"], capsys)


# =====================================================================================
# tag_ratings
# =====================================================================================

import tag_ratings  # noqa: E402


def test_tag_ratings_dry_run_then_real(tmp_path, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1", "exec-python-v1")
    seed_file = S.write(tmp_path, "seed.json", [tally(), plain_cell(), cellc("Rated one.", "def r(): pass", rating=1),
                                                cellc("Unrated.", "def u(): pass")])
    assert S.run(add_cell_cards.main, [seed_file], capsys)[0] == 0
    # A code note with the same front is not a cell note: never matched.
    f.add_note("exec-python-v1", "Boot Camp::Tensors", {"Front": "Missing.", "Answer": "1"})
    n1, n2, n3, n4, _ = sorted(f.notes)
    drafts = S.write(tmp_path, "a.json", [tally(rating=3), plain_cell(rating=4)])
    more = S.write(tmp_path, "b.json", [cellc("Rated one.", "def r(): pass", rating=1), cellc("Missing.", "def m(): pass", rating=0),
                                        cellc("Unrated.", "def u(): pass")])
    before = f.snapshot()
    rc, out = S.run(tag_ratings.main, [drafts, more, "--dry-run"], capsys)
    assert (rc, out) == (0, f"{n1}: rating::3 (was rating::2)\n{n2}: rating::4\nNo note for: Missing.\n"
                            "4 rated drafts; 2 notes to change; 1 with no note.\n")
    assert f.calls[-2:] == [("findNotes", {"query": "note:exec-cell-v1 tag:exec::cell"}), ("notesInfo", {"notes": [n1, n2, n3, n4]})]
    assert f.snapshot() == before
    f.calls.clear()
    rc, out = S.run(tag_ratings.main, [drafts, more], capsys)
    assert (rc, out) == (0, f"{n1}: rating::3 (was rating::2)\n{n2}: rating::4\nNo note for: Missing.\n"
                            "4 rated drafts; 2 notes changed; 1 with no note.\n")
    assert f.calls[2:] == [("removeTags", {"notes": [n1], "tags": "rating::2"}), ("addTags", {"notes": [n1], "tags": "rating::3"}),
                           ("addTags", {"notes": [n2], "tags": "rating::4"})]
    assert [n["tags"] for n in S.notes(f)[:4]] == [["atom::by-value", "dsa", "ex::tally-over", "exec::cell", "nb::arrays/01", "rating::3"],
                                                    ["exec::cell", "rating::4"], ["exec::cell", "rating::1"], ["exec::cell"]]
    f.calls.clear()
    assert S.run(tag_ratings.main, [drafts, more], capsys) == (0, "No note for: Missing.\n4 rated drafts; 0 notes changed; 1 with no note.\n")


def test_tag_ratings_without_anki(tmp_path, capsys):
    p = S.write(tmp_path, "a.json", [tally()])
    assert S.run(tag_ratings.main, [p], capsys) == (1, "Anki isn't reachable — is it open with AnkiConnect?\n")


# =====================================================================================
# card_drift
# =====================================================================================

import card_drift  # noqa: E402
import fake_anki  # noqa: E402
import paths  # noqa: E402


@pytest.fixture
def drift_tree(tmp_path, monkeypatch):
    """card_drift reads every card file under paths.REPO: main() calls card_files() and
    known_unlinked() with their defaults, bound to the real repository when the module loaded. Both
    public functions are wrapped by name in card_drift to read the temporary tree instead, and
    paths.REPO points there too (push_card_edits.kind and the report's relative paths read it)."""
    root = tmp_path / "tree"
    root.mkdir()
    files, unlinked = card_drift.card_files, card_drift.known_unlinked
    monkeypatch.setattr(paths, "REPO", root)
    monkeypatch.setattr(card_drift, "card_files", lambda: files(root))
    monkeypatch.setattr(card_drift, "known_unlinked", lambda: unlinked(root / "docs" / "tensors.md"))
    return root


def test_card_drift_lists_strays_and_missing(drift_tree, monkeypatch, capsys, fake_lean):
    f = S.fake(monkeypatch)
    a, b, d = cellc("Card A.", "def a(): pass"), cellc("Card B, never added.", "def b(): pass"), cellc("Card D.", "def d(): pass")
    S.write(drift_tree, "arrays/cards01.json", [a, b])
    S.write(drift_tree, "tensors/cards01.json", [plain_code()])
    S.write(drift_tree, "lean/cards01.json", [lean_proof(notes="Lean.")])
    S.write(drift_tree, "cards/set-one/drafts.json", [d])
    S.write(drift_tree, "notes/cards.md", "not a card file")
    cell = lambda c: push_card_edits.fields("arrays/cards01.json", c)  # noqa: E731
    ids = {
        "a": f.add_note("exec-cell-v1", "Boot Camp::Interview::Coding", cell(a)),
        "code": f.add_note("exec-python-v1", "Boot Camp::Tensors", PLAIN_CODE_FIELDS),
        "lean": f.add_note("exec-lean-v1", "Boot Camp::Formal", {"Front": "printed by Lean, differently", "Goal": "q = q", "Answer": "rfl"}),
        "d": f.add_note("exec-cell-v1", "Boot Camp::Interview::Coding", cell(d)),
        "stray": f.add_note("exec-cell-v1", "Boot Camp::Interview::Coding", {"Front": "A stray.<br><br>Its last line."}, tags=["nb::arrays/01"]),
        "gone": f.add_note("exec-cell-v1", "Boot Camp::Interview::Coding", {"Front": "Suspended stray."}, suspended=True),
        "waiting": f.add_note("exec-python-v1", "Boot Camp::Tensors", {"Front": "Waiting for a notebook."}),
        "linked": f.add_note("exec-python-v1", "Boot Camp::Tensors", {"Front": "Listed, but linked since."}, tags=["nb::tensors/09"]),
        "default": f.add_note("exec-cell-v1", "Default", {"Front": "Not in Boot Camp."}),
    }
    (drift_tree / "docs").mkdir()
    (drift_tree / "docs" / "tensors.md").write_text(f"# T\n\n## Coverage: every unlinked code card\n\n- {ids['waiting']}\n- {ids['linked']}\n\n## Next\n\n- {ids['stray']}\n")
    rc, out = S.run(card_drift.main, [], capsys)
    assert (rc, out) == (1,
        f"In Anki, active, in no card file: note {ids['stray']} (exec-cell-v1): Its last line.\n"
        f"In Anki, active, in no card file: note {ids['linked']} (exec-python-v1): Listed, but linked since.\n"
        "In arrays/cards01.json, no note in Anki: Card B, never added.\n"
        "8 notes, 5 cards: 2 active note(s) in no file, 1 card(s) with no note; 1 unlinked code card(s) docs/tensors.md accounts for.\n")
    assert f.calls == [("findNotes", {"query": '"deck:Boot Camp*"'}), ("notesInfo", {"notes": sorted(v for k, v in ids.items() if k != "default")}),
                       ("findCards", {"query": '"deck:Boot Camp*" is:suspended'})]


def test_card_drift_clean_and_twins_and_refusal(drift_tree, monkeypatch, capsys):
    f = S.fake(monkeypatch)
    a = cellc("Card A.", "def a(): pass")
    S.write(drift_tree, "arrays/cards01.json", [a])
    S.write(drift_tree, "cards/set/x.json", [a])
    f.add_note("exec-cell-v1", "Boot Camp::Interview::Coding", push_card_edits.fields("arrays/cards01.json", a))
    rc, out = S.run(card_drift.main, [], capsys)
    p1, p2 = drift_tree / "arrays" / "cards01.json", drift_tree / "cards" / "set" / "x.json"
    assert (rc, out) == (0, f"Two cards look alike to this check ({p1} and {p2}); the second is not compared.\n"
                            "1 notes, 2 cards: 0 active note(s) in no file, 0 card(s) with no note; "
                            "0 unlinked code card(s) docs/tensors.md accounts for.\n")

    def refuse(query):
        raise fake_anki.AnkiError("collection is not available")
    monkeypatch.setattr(f, "on_findNotes", refuse)
    assert S.run(card_drift.main, [], capsys) == (2, "Anki isn't reachable or refused (AnkiConnect findNotes: collection is not available). "
                                                     "Nothing compared.\n")


# =====================================================================================
# card_duplicates
# =====================================================================================

import card_duplicates  # noqa: E402


def test_card_duplicates_reports_same_and_inside(tmp_path, capsys):
    one = S.write(tmp_path, "one/cards01.json", [
        cellc("Count the items of `xs`.", "def count(xs):\n    n = 0\n    for _ in xs:\n        n += 1\n    return n",
              tests="assert count([1, 2]) == 2\nassert count([]) == 0"),
        cellc("The first item.", "def first(xs):\n    return xs[0]", tests="assert first([4, 5]) == 4"),
        cellc("Double each.", "def doubled(xs):\n    return [2 * x for x in xs]", tests="assert doubled([1]) == [2]"),
        cellc("No function.", "x = 1", tests="assert x == 1"),
    ])
    two = S.write(tmp_path, "two/cards02.json", [
        cellc("How many items.", "def size(ys):\n    return len(ys)", tests="assert size([7]) == 1"),
        cellc("The first, or None.", "def first_or_none(xs):\n    return xs[0] if xs else None",
              tests="assert first_or_none([]) is None\nassert first_or_none([7, 8]) == 7"),
    ])
    rc, out = S.run(card_duplicates.main, [one, two], capsys)
    assert (rc, out) == (1, "5 function cards compared: 1 pair(s) behave the same, 1 where one card's reference also answers the other.\n"
                            "\n  cards01.json#0  count  =\n  cards02.json#0  size\n"
                            "    Count the items of `xs`.\n    How many items.\n"
                            "\n  cards01.json#1  first  is answered by\n  cards02.json#1  first_or_none\n"
                            "    The first item.\n    The first, or None.\n")
    # PINNED BUG: a card with no `solution` (a one-line code card) in a named file raises KeyError
    # (dsa_spec.main_name reads card["solution"] before _load checks for it), though the docstring
    # says a card with no function is left out.
    mixed = S.write(tmp_path, "mixed/c.json", [{"front": "A code card.", "setup": "", "answer": "1"}])
    with pytest.raises(KeyError):
        card_duplicates.main([str(mixed)])
    alone = S.write(tmp_path, "three/c.json", [cellc("Double each.", "def doubled(xs):\n    return [2 * x for x in xs]", tests="assert doubled([1]) == [2]")])
    assert S.run(card_duplicates.main, [alone], capsys) == (0, "1 function cards compared: 0 pair(s) behave the same, "
                                                               "0 where one card's reference also answers the other.\n")


# =====================================================================================
# card_rewrites (retired one-shot; still imported by exercise_cards)
# =====================================================================================

import card_rewrites  # noqa: E402


def test_card_rewrites_main_is_retired_and_apply_rewords_notes(capsys):
    assert S.run(card_rewrites.main, [], capsys) == (1,
        "This one-shot ran on Nov 23, 2026 and is retired: rerun, it would overwrite uncommitted card edits\n"
        "and the notes in Anki. Card edits go to Anki through tools/push_card_edits.py.\n")
    c = cellc("Write `f(xs)`.", "# meaning: old\ndef f(xs): pass", notes="The meaning line says it.")
    out = card_rewrites.apply(c, "99-exercises@nothing")
    assert out == {**c, "notes": "The definition line says it."} and c["notes"] == "The meaning line says it."
    assert card_rewrites.apply(cellc("F.", "def f(): pass"), "99#0") == cellc("F.", "def f(): pass")
    assert card_rewrites.leftovers(c) == ["The meaning line says it.", "# meaning: old"]
    assert card_rewrites.leftovers(out) == ["# meaning: old"]


# =====================================================================================
# exercise_cards (a script: run in a temporary copy, with that copy as its working directory)
# =====================================================================================


def _tools_copy(dest: Path) -> None:
    shutil.copytree(TOOLS, dest / "tools", ignore=shutil.ignore_patterns("__pycache__", "*.ipynb"))


def _exercise_cards(root: Path, *args: str, tmp: Path) -> tuple[int, str]:
    env = {"PATH": "/usr/bin:/bin", "OMP_NUM_THREADS": "1", "TZ": "UTC", "BOOT_CAMP_HOME": str(tmp / "private"),
           "PYTHONDONTWRITEBYTECODE": "1", "HOME": str(tmp / "home")}
    r = subprocess.run([sys.executable, "tools/exercise_cards.py", *args], cwd=root, capture_output=True, text=True,
                       env=env, timeout=300)
    assert r.stderr == "", r.stderr
    return r.returncode, r.stdout


def _tree(root: Path) -> dict:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def test_exercise_cards_regenerates_the_repositorys_files_byte_for_byte(tmp_path):
    """Run on a copy of tools/, arrays/ and docs/dsa-atoms.md: every cardsNN-exercises.json it writes
    is the committed one, byte for byte, and the count it prints is that file's length. --force
    rewrites the notebooks it skips as unfinished, also unchanged; --check writes nothing."""
    root = tmp_path / "copy"
    _tools_copy(root)
    shutil.copytree(ROOT / "arrays", root / "arrays", ignore=shutil.ignore_patterns("__pycache__"))
    (root / "docs").mkdir()
    shutil.copy(ROOT / "docs" / "dsa-atoms.md", root / "docs")
    real = {p.name: p.read_bytes() for p in (ROOT / "arrays").glob("cards*-exercises.json")}
    for name in real:
        (root / "arrays" / name).unlink()
    rc, out = _exercise_cards(root, tmp=tmp_path)
    assert rc == 0
    skipped = []
    for line in out.splitlines():
        if line.startswith("CHECK "):
            continue
        nn, rest = line.split(" ", 1)
        if rest == "skipped: not finished":
            skipped.append(nn)
            continue
        written = (root / "arrays" / f"cards{nn}-exercises.json").read_bytes()
        assert written == real[f"cards{nn}-exercises.json"], nn
        assert int(rest) == len(json.loads(written))
    forced = [nn for nn in skipped if f"cards{nn}-exercises.json" in real]   # drafted, but their cards were forced out
    if forced:
        rc, out = _exercise_cards(root, "--force", *forced, tmp=tmp_path)
        assert rc == 0
        assert [ln for ln in out.splitlines() if not ln.startswith("CHECK ")] == [
            f"{nn} {len(json.loads(real[f'cards{nn}-exercises.json']))}" for nn in forced]
    assert {p.name: p.read_bytes() for p in (root / "arrays").glob("cards*-exercises.json")} == real
    before = _tree(root)
    rc, out = _exercise_cards(root, "--check", *sorted(n[5:7] for n in real), tmp=tmp_path)
    assert rc == 0 and all(ln.startswith("CHECK ") for ln in out.splitlines())   # no block disagrees with its tests
    assert _tree(root) == before


SYNTH_EX = '''
from teach import Exercise

S = ["1. Runs", "2. Counting"]
ATOMS = ("runs", "counting")
EXERCISES = {
    "run-end": Exercise(section=S[0], setup="", prompt="Write `run_end(xs, i)`.",
        solution="# j: the first index past the run\\ndef run_end(xs, i):\\n    j = i\\n    while j < len(xs) and xs[j] == xs[i]:\\n        j += 1\\n    return j",
        tests="assert run_end([1, 1, 2], 0) == 2"),
    "compress": Exercise(section=S[0], setup="", requires=("run-end",), prompt="Replaced by OVR.", rating=3,
        solution="def compress(xs):\\n    out, i = [], 0\\n    while i < len(xs):\\n        j = run_end(xs, i)\\n        out.append((xs[i], j - i))\\n        i = j\\n    return out",
        tests="assert compress([4, 4, 9]) == [(4, 2), (9, 1)]"),
    "count-runs": Exercise(section=S[1], requires=("run-end",), setup="xs = [1, 1, 2]",
        prompt="Write `count_runs(xs)`, with the loop above. Count again.", notes="The meaning line holds.",
        solution="def count_runs(xs):\\n    n, i = 0, 0\\n    while i < len(xs):\\n        i = run_end(xs, i)\\n        n += 1\\n    return n",
        pythonic="def count_runs(xs):\\n    return sum(1 for i in range(len(xs)) if i == 0 or xs[i] != xs[i - 1])",
        tests="assert count_runs(xs) == 2\\nassert count_runs([]) == 0",
        spec={"sig": "count_runs(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10"]}),
}
'''
LATER_EX = '''
from teach import Exercise

ATOMS = ("later",)
EXERCISES = {"later-one": Exercise(section="1. Later", setup="", prompt="Write `one()`.", solution="def one():\\n    return 1",
                                   tests="assert one() == 1")}
'''


def _notebook(title: str) -> str:
    return json.dumps({"cells": [{"cell_type": "markdown", "metadata": {}, "source": [f"# {title}\n", "Prose."]}],
                       "metadata": {}, "nbformat": 4, "nbformat_minor": 5})


@pytest.fixture
def synth_tree(tmp_path):
    root = tmp_path / "synth"
    _tools_copy(root)
    (root / "arrays").mkdir()
    (root / "docs").mkdir()
    (root / "arrays" / "ex02_synth.py").write_text(SYNTH_EX)
    (root / "arrays" / "02-synth.ipynb").write_text(_notebook("Arrays 2: synth"))
    (root / "arrays" / "ex03_later.py").write_text(LATER_EX)
    (root / "arrays" / "03-later.ipynb").write_text(_notebook("Arrays 3: later"))
    (root / "docs" / "dsa-atoms.md").write_text("| Atom | Taught in | Status |\n|---|---|---|\n"
                                                "| Runs | `arrays/02-synth` | done |\n| Later | `arrays/03-later` | drafted |\n")
    return root


RUN_END = "def run_end(xs, i):\n    j = i\n    while j < len(xs) and xs[j] == xs[i]:\n        j += 1\n    return j"
SYNTH_CARDS = [
    {"front": ("`run_end(xs, i)` is given: the first index at or after `i` where the value differs from `xs[i]`, or `len(xs)` "
               "if the run goes to the end. Write `compress(xs)`: a list of `(value, count)` pairs, one per run, in order. "
               "For `[4, 4, 4, 9, 4]` that's `[(4, 3), (9, 1), (4, 1)]`. Approach: jump `i` to `run_end(xs, i)`."),
     "setup": RUN_END,
     "solution": "def compress(xs):\n    out, i = [], 0\n    while i < len(xs):\n        j = run_end(xs, i)\n        out.append((xs[i], j - i))\n        i = j\n    return out",
     "tests": "assert compress([4, 4, 9]) == [(4, 2), (9, 1)]", "notes": "",
     "source": "arrays/02-synth, *Arrays 2: synth*, Bottom-Up Labs notebooks", "ex": "compress",
     "tags": ["dsa", "arrays", "synth", "atom::runs", "src::notebook-exercise", "nb::arrays/02"], "rating": 3},
    {"front": ("`run_end(xs, i)` is given: the first index at or after `i` where the value differs from `xs[i]`, or `len(xs)` "
               "if the run goes to the end. Write `count_runs(xs)`. Count again."),
     "setup": RUN_END + "\n\nxs = [1, 1, 2]",
     "solution": "def count_runs(xs):\n    n, i = 0, 0\n    while i < len(xs):\n        i = run_end(xs, i)\n        n += 1\n    return n",
     "tests": "assert count_runs(xs) == 2\nassert count_runs([]) == 0", "notes": "The definition line holds.",
     "source": "arrays/02-synth, *Arrays 2: synth*, Bottom-Up Labs notebooks", "ex": "count-runs",
     "tags": ["dsa", "arrays", "synth", "atom::counting", "src::notebook-exercise", "nb::arrays/02"],
     "pythonic": "def count_runs(xs):\n    return sum(1 for i in range(len(xs)) if i == 0 or xs[i] != xs[i - 1])",
     "spec": {"sig": "count_runs(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10"]}},
]


def test_exercise_cards_on_a_synthetic_notebook(synth_tree, tmp_path):
    rc, out = _exercise_cards(synth_tree, tmp=tmp_path)
    assert (rc, out) == (0, f"02 2\n03 skipped: not finished\nCHECK count-runs | {SYNTH_CARDS[1]['front']}\n")
    written = (synth_tree / "arrays" / "cards02-exercises.json").read_text()
    assert written == json.dumps(SYNTH_CARDS, indent=1, ensure_ascii=False)
    assert not (synth_tree / "arrays" / "cards03-exercises.json").exists()
    rc, out = _exercise_cards(synth_tree, "--force", "03", tmp=tmp_path)
    assert (rc, out) == (0, "03 1\n")
    assert json.loads((synth_tree / "arrays" / "cards03-exercises.json").read_text())[0]["tags"] == [
        "dsa", "arrays", "later", "atom::later", "src::notebook-exercise", "nb::arrays/03"]
    before = _tree(synth_tree)
    rc, out = _exercise_cards(synth_tree, "--check", "02", "03", tmp=tmp_path)
    # --check builds even a drafted notebook's cards; count-runs' block agrees with its tests.
    assert (rc, out) == (0, "02-exercises#0 (`run_end(xs, i)` is given: the first ind...): no spec\n"
                            "03-exercises#0 (Write `one()`....): no spec\n"
                            f"CHECK count-runs | {SYNTH_CARDS[1]['front']}\n")
    assert _tree(synth_tree) == before


def test_push_sees_a_trailing_line_break_from_ankis_editor_as_the_same_value(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="old"), cellc("Front B.", "def b(): pass", notes="same")],
         add_cell_cards, capsys)
    na, nb = sorted(f.notes)
    f.notes[na]["fields"]["Notes"] = "old<br>"          # Anki's editor added a line break: still the old value
    f.notes[nb]["fields"]["Notes"] = "same <br />"
    S.write(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="new"), cellc("Front B.", "def b(): pass", notes="same ")])
    assert push([rel], capsys) == (0, "arrays/cards01.json: Notes: Front A.\nUpdated 1 note(s), suspended 0; 0 left alone.\n")
    assert [n["fields"]["Notes"] for n in S.notes(f)] == ["new", "same <br />"]


def test_reconcile_looks_by_front_before_reference(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass"), cellc("Front B.", "def b(): pass")], add_cell_cards, capsys)
    S.write(push_repo, rel, [cellc("Front A.", "def b(): pass"), cellc("Front B.", "def b(): return 2")])
    S.commit(push_repo)
    assert push(["--reconcile", rel], capsys) == (0, "arrays/cards01.json: Solution: Front A.\narrays/cards01.json: Solution: Front B.\n"
                                                     "Updated 2 note(s), suspended 0; 0 left alone.\n")
    assert [(n["fields"]["Front"], n["fields"]["Solution"]) for n in S.notes(f)] == [
        ("Front A.", "def b(): pass"), ("Front B.", "def b(): return 2")]


def test_push_keeps_a_rating_tag_on_a_card_the_file_does_not_rate(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="old")], add_cell_cards, capsys)
    (na,) = f.notes
    f.notes[na]["tags"].append("rating::5")            # rated in Anki, not in the file
    S.write(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="new")])
    assert push([rel], capsys) == (0, "arrays/cards01.json: Notes: Front A.\nUpdated 1 note(s), suspended 0; 0 left alone.\n")
    assert S.notes(f)[0]["tags"] == ["exec::cell", "rating::5"]
    S.commit(push_repo)
    assert push(["--reconcile", rel], capsys) == (0, "Updated 0 note(s), suspended 0; 0 left alone.\n")
    assert S.notes(f)[0]["tags"] == ["exec::cell", "rating::5"]


def test_reconcile_sees_a_stale_value_with_a_trailing_line_break_as_stale(push_repo, monkeypatch, capsys):
    f = S.fake(monkeypatch, "exec-cell-v1")
    rel = "arrays/cards01.json"
    seed(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="one")], add_cell_cards, capsys)
    (na,) = f.notes
    f.notes[na]["fields"]["Notes"] = "one<br>"
    S.write(push_repo, rel, [cellc("Front A.", "def a(): pass", notes="two")])
    S.commit(push_repo)
    assert push(["--reconcile", rel], capsys) == (0, "arrays/cards01.json: Notes: Front A.\nUpdated 1 note(s), suspended 0; 0 left alone.\n")
    assert S.notes(f)[0]["fields"]["Notes"] == "two"
