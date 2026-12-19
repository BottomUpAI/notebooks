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
