import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import push_card_edits as pce  # noqa: E402


def card(front, solution, notes="", **kw):
    return {"front": front, "setup": "", "solution": solution, "tests": "assert True", "notes": notes,
            "source": "arrays/01-traversal", **kw}


def note(nid, c, path="arrays/cards01.json", **changed):
    fields = {k: {"value": v} for k, v in pce.fields(path, c).items()}
    for k, v in changed.items():
        fields[k] = {"value": v}
    return {"noteId": nid, "fields": fields, "tags": ["exec::cell"], "cards": [nid * 10]}


def by_front(*notes):
    out = {}
    for n in notes:
        out.setdefault(n["fields"]["Front"]["value"], []).append(n)
    return out


def test_pairs_follow_the_reference_when_the_file_is_reordered():
    a, b, c = card("A", "def a(): pass"), card("B", "def b(): pass"), card("C", "def c(): pass")
    pairs, dropped, _, _ = pce.pair([a, b, c], [c, a, b])
    assert sorted((o["front"], n["front"]) for o, n in pairs) == [("A", "A"), ("B", "B"), ("C", "C")]
    assert dropped == []


def test_a_changed_front_and_notes_reach_the_note_and_tags_are_added():
    old = card("Write `f(xs)`. Use a loop.", "def f(xs): pass", "why")
    new = card("Write `f(xs)`.", "def f(xs): pass", "the reason first", tags=["nb::arrays/01"])
    n = note(1, old)
    p = pce.plan("arrays/cards01.json", [old], [new], by_front(n))
    assert p.problems == [] and p.suspend == []
    (got, want, add, remove), = p.updates
    assert got is n and set(want) == {"Front", "Notes"} and add == ["nb::arrays/01"] and remove == []


def test_an_edit_made_in_anki_wins():
    old = card("Write `f(xs)`.", "def f(xs): pass", "old note")
    new = card("Write `f(xs)`.", "def f(xs): pass", "new note")
    n = note(1, old, Notes="he rewrote this in Anki")
    p = pce.plan("arrays/cards01.json", [old], [new], by_front(n))
    assert p.updates == [] and len(p.problems) == 1 and "edited in Anki" in p.problems[0]


def test_a_dropped_card_is_suspended_not_deleted():
    keep, gone = card("A", "def a(): pass"), card("B", "def b(): pass")
    p = pce.plan("arrays/cards01.json", [keep, gone], [keep], by_front(note(1, keep), note(2, gone)))
    assert p.updates == [] and p.problems == [] and [s["noteId"] for s in p.suspend] == [2]


def test_a_changed_rating_swaps_its_tag():
    old = card("A", "def a(): pass", rating=4)
    new = card("A", "def a(): pass", rating=3)
    n = note(1, old)
    n["tags"].append("rating::4")
    (got, want, add, remove), = pce.plan("arrays/cards01.json", [old], [new], by_front(n)).updates
    assert want == {} and add == ["rating::3"] and remove == ["rating::4"]


# ---------- the sweep's fixes (Dec 18) ----------


def test_a_drop_does_not_shift_the_pairing():
    """File [A, B, C] became [A, C'] (B dropped, C's solution edited): C' is C, and B is suspended."""
    a, b, c = card("A", "def a(): pass"), card("B", "def b(): pass"), card("C", "def c(): pass")
    c2 = card("C", "def c(): return None")
    pairs, dropped, left_old, left_new = pce.pair([a, b, c], [a, c2])
    assert sorted((o["front"], n["front"]) for o, n in pairs) == [("A", "A"), ("C", "C")]
    assert dropped == [b] and left_old == left_new == []
    p = pce.plan("arrays/cards01.json", [a, b, c], [a, c2], by_front(note(1, a), note(2, b), note(3, c)))
    assert [(u[0]["noteId"], set(u[1])) for u in p.updates] == [(3, {"Solution"})]
    assert [s["noteId"] for s in p.suspend] == [2]


def test_a_card_replaced_by_a_new_one_is_reported_not_paired():
    a, b, d = card("A", "def a(): pass"), card("B", "def b(): pass"), card("D", "def d(): pass")
    p = pce.plan("arrays/cards01.json", [a, b], [a, d], by_front(note(1, a), note(2, b)))
    assert p.updates == [] and p.suspend == []
    assert len(p.problems) == 1 and "rewritten or dropped" in p.problems[0]


def test_cards_pair_by_exercise_name_when_front_and_reference_change():
    o = card("Old words.", "def f(): pass", ex="f-loop")
    n = card("New words.", "def f(): return 1", ex="f-loop")
    pairs, dropped, *_ = pce.pair([o], [n])
    assert pairs == [(o, n)] and dropped == []


def test_kind_reads_lean_drafts_and_paths_outside_the_working_directory():
    lean = {"ask": "Prove it.", "kind": "proof", "goal": "a = a", "answer": "rfl", "after": "rfl"}
    assert pce.kind("lean/cards01.json", lean) == "lean"
    shader = {"front": "f", "solution": "s", "tests": "t"}
    assert pce.kind(str(pce.paths.REPO / "shaders" / "cards00.json"), shader) == "shader"


def test_a_lean_card_gets_its_fields_from_the_lean_adder(monkeypatch):
    import lean_check
    monkeypatch.setattr(lean_check, "goal_text", lambda c, g, a, world="": f"⊢ {g}")
    lean = {"ask": "Prove it.", "kind": "proof", "goal": "a = a", "answer": "rfl", "after": "rfl"}
    assert pce.fields("lean/cards01.json", lean)["Answer"] == "rfl"


def test_a_suspended_card_back_in_its_file_is_reported_not_unsuspended():
    a = card("A", "def a(): pass")
    n = note(1, a)
    p = pce.plan("arrays/cards01.json", [], [a], by_front(n), suspended={10})
    assert p.returning == [n] and p.updates == []


def test_an_edit_whose_reference_fails_is_not_pushed():
    old = card("A", "def a(): pass")
    new = {**card("A", "def a(): pass"), "tests": "assert a() == 1"}
    p = pce.plan("arrays/cards01.json", [old], [new], by_front(note(1, old)))
    assert p.updates == [] and any("reference fails" in x for x in p.problems)


def test_reconcile_pushes_what_anki_holds_only_as_an_older_file_version():
    """The 51 DSA notes with pre-Dec-15 tests: the edit was committed before it was pushed."""
    old = card("A", "def a(): pass")
    new = {**old, "tests": "assert a() is None"}
    held = pce.held_values("arrays/cards01.json", [[old], [new]])
    n = note(1, old)
    p = pce.reconcile("arrays/cards01.json", [new], [n], held)
    assert [(u[0]["noteId"], u[1]) for u in p.updates] == [(1, {"Tests": "assert a() is None"})]


def test_reconcile_keeps_a_field_he_edited_in_anki():
    old = card("A", "def a(): pass", "a note")
    new = card("A", "def a(): pass", "a better note")
    held = pce.held_values("arrays/cards01.json", [[old], [new]])
    n = note(1, old, Notes="his own words")
    p = pce.reconcile("arrays/cards01.json", [new], [n], held)
    assert p.updates == [] and "edited in Anki" in p.problems[0]


def test_reconcile_finds_a_note_by_its_exercise_tag_when_the_front_changed():
    old = card("Old words.", "def f(): pass", ex="f-loop")
    new = card("New words.", "def f(): pass", ex="f-loop")
    n = note(1, old)
    n["tags"].append("ex::f-loop")
    p = pce.reconcile("arrays/cards01.json", [new], [n], pce.held_values("arrays/cards01.json", [[old]]))
    assert [set(u[1]) for u in p.updates] == [{"Front"}]
