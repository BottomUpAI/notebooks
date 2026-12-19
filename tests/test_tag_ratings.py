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


def test_a_card_with_a_spec_is_matched_by_the_front_the_adder_wrote():
    """Dec 18 review: matching on the prose alone found 1 of 269 rated cards, since the adder writes
    the spec block above the prose (dsa_spec.front)."""
    import dsa_spec
    d = {"front": "Count the temperatures above `t`.", "rating": 2,
         "spec": {"sig": "count_above(temps: list[int], t: int) -> int", "where": ["0 <= len(temps) <= 10"]}}
    shown = dsa_spec.front(d)
    assert shown != d["front"]
    assert tag_ratings.plan([d], [note(7, shown, [])]) == [(7, "rating::2", [])]
    assert tag_ratings.unmatched([d], [note(7, shown, [])]) == []
