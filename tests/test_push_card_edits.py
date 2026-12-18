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
    pairs, dropped = pce.pair([a, b, c], [c, a, b])
    assert sorted((o["front"], n["front"]) for o, n in pairs) == [("A", "A"), ("B", "B"), ("C", "C")]
    assert dropped == []


def test_a_changed_front_and_notes_reach_the_note_and_tags_are_added():
    old = card("Write `f(xs)`. Use a loop.", "def f(xs): pass", "why")
    new = card("Write `f(xs)`.", "def f(xs): pass", "the reason first", tags=["nb::arrays/01"])
    n = note(1, old)
    updates, suspend, problems = pce.plan("arrays/cards01.json", [old], [new], by_front(n))
    assert problems == [] and suspend == []
    (got, want, add, remove), = updates
    assert got is n and set(want) == {"Front", "Notes"} and add == ["nb::arrays/01"] and remove == []


def test_an_edit_made_in_anki_wins():
    old = card("Write `f(xs)`.", "def f(xs): pass", "old note")
    new = card("Write `f(xs)`.", "def f(xs): pass", "new note")
    n = note(1, old, Notes="he rewrote this in Anki")
    updates, _, problems = pce.plan("arrays/cards01.json", [old], [new], by_front(n))
    assert updates == [] and len(problems) == 1 and "edited in Anki" in problems[0]


def test_a_dropped_card_is_suspended_not_deleted():
    keep, gone = card("A", "def a(): pass"), card("B", "def b(): pass")
    updates, suspend, problems = pce.plan("arrays/cards01.json", [keep, gone], [keep],
                                          by_front(note(1, keep), note(2, gone)))
    assert updates == [] and problems == [] and [s["noteId"] for s in suspend] == [2]


def test_a_changed_rating_swaps_its_tag():
    old = card("A", "def a(): pass", rating=4)
    new = card("A", "def a(): pass", rating=3)
    n = note(1, old)
    n["tags"].append("rating::4")
    (got, want, add, remove), = pce.plan("arrays/cards01.json", [old], [new], by_front(n))[0]
    assert want == {} and add == ["rating::3"] and remove == ["rating::4"]
