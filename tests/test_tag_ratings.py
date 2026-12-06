import tag_ratings
from code_checks import encode


def note(note_id, front, tags):
    return {"noteId": note_id, "tags": tags, "fields": {"Front": {"value": encode(front)}}}


def test_plan_tags_the_note_whose_front_matches_the_draft():
    drafts = [{"front": "Sum `xs`.", "rating": 2}, {"front": "No rating here."}]
    notes = [note(1, "Sum `xs`.", ["dsa"]), note(2, "No rating here.", ["dsa"])]
    assert tag_ratings.plan(drafts, notes) == [(1, "rating::2", [])]


def test_plan_replaces_a_different_rating_and_skips_a_right_one():
    drafts = [{"front": "A", "rating": 3}, {"front": "B", "rating": 4}]
    notes = [note(1, "A", ["rating::2", "dsa"]), note(2, "B", ["rating::4"])]
    assert tag_ratings.plan(drafts, notes) == [(1, "rating::3", ["rating::2"])]


def test_plan_matches_a_variant_free_card_by_its_own_front_only():
    assert tag_ratings.plan([{"front": "Not in Anki", "rating": 3}], [note(1, "Something else", [])]) == []


def test_unmatched_lists_rated_drafts_with_no_note():
    drafts = [{"front": "A", "rating": 3}, {"front": "Gone", "rating": 1}]
    assert tag_ratings.unmatched(drafts, [note(1, "A", [])]) == ["Gone"]
