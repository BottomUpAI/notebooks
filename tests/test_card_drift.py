import card_drift
from code_checks import encode


def note(nid, front=None, cards=(1,), lean=None):
    fields = {"Front": {"value": front}} if lean is None else {
        "Front": {"value": "printed by Lean"}, "Goal": {"value": lean[0]}, "Answer": {"value": lean[1]}}
    return {"noteId": nid, "cards": list(cards), "fields": fields}


CELL = {"front": "Sum the list.", "setup": "", "solution": "def f(xs):\n    return sum(xs)", "tests": "assert f([1]) == 1"}
LEAN = {"kind": "proof", "ask": "Prove it.", "goal": "a = a", "answer": "rfl", "after": "rfl", "context": ""}


def test_an_active_note_in_no_file_is_reported_and_a_suspended_one_is_not():
    """Dec 18 review: reverse_chunks was dropped from its file but left active, and came up as new."""
    cards = [("arrays/cards01.json", CELL)]
    front = card_drift.keys_of_card("arrays/cards01.json", CELL).pop()[1]
    notes = [note(1, front, cards=(11,)), note(2, encode("Reverse the chunks."), cards=(12,)),
             note(3, encode("Dropped and suspended."), cards=(13,))]
    orphans, missing = card_drift.drift(cards, notes, suspended={13})
    assert [n["noteId"] for n in orphans] == [2]
    assert missing == []


def test_a_card_with_no_note_is_listed_and_lean_notes_match_by_goal_and_answer():
    cards = [("arrays/cards01.json", CELL), ("lean/cards01.json", LEAN)]
    notes = [note(5, lean=(encode("a = a"), encode("rfl")))]
    orphans, missing = card_drift.drift(cards, notes)
    assert orphans == []
    assert missing == [("arrays/cards01.json", CELL)]


def test_the_known_unlinked_cards_are_read_from_their_section_only(tmp_path):
    doc = tmp_path / "tensors.md"
    doc.write_text("# T\n\n1794000000001 above\n\n## Coverage: every unlinked code card\n\n"
                   "| 1793882457659 | a |\n| 1794061682999 | b |\n\n## Next\n\n1794000000002\n")
    assert card_drift.known_unlinked(doc) == {1793882457659, 1794061682999}
    assert card_drift.known_unlinked(tmp_path / "none.md") == set()


def test_the_real_known_list_is_not_empty():
    assert len(card_drift.known_unlinked()) > 30


def test_a_known_unlinked_id_is_excused_only_while_it_has_no_notebook(monkeypatch, capsys):
    import exec_cards
    stray = {"noteId": 1793882457659, "cards": [1], "tags": ["exec::python"], "fields": {"Front": {"value": "Old one."}}}
    linked = {"noteId": 1793882457660, "cards": [2], "tags": ["exec::python", "nb::tensors/01"],
              "fields": {"Front": {"value": "Dropped from its file."}}}
    replies = {"findNotes": [1, 2], "notesInfo": [stray, linked], "findCards": []}
    monkeypatch.setattr(exec_cards, "anki", lambda action, **params: replies[action])
    monkeypatch.setattr(card_drift, "card_files", lambda: [])
    monkeypatch.setattr(card_drift, "known_unlinked", lambda: {1793882457659, 1793882457660})
    assert card_drift.main([]) == 1
    out = capsys.readouterr().out
    assert "note 1793882457660" in out and "note 1793882457659" not in out
    assert "1 unlinked code card(s)" in out


def test_an_anki_error_is_a_clean_exit(monkeypatch, capsys):
    import exec_cards

    def refuse(action, **params):
        raise RuntimeError("AnkiConnect findNotes: collection is not available")
    monkeypatch.setattr(exec_cards, "anki", refuse)
    assert card_drift.main([]) == 2
    assert "Nothing compared" in capsys.readouterr().out
