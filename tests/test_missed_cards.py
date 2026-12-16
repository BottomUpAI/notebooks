import json

import missed_cards


def test_cards_are_ranked_by_agains_then_by_share():
    lines = [json.dumps({"card": c, "grade": g, "at": f"2026-12-0{i}"}) for i, (c, g) in enumerate(
        [(1, "again"), (1, "again"), (1, "good"), (2, "again"), (2, "again"), (3, "again"), (3, "good"), (3, "good")], 1)]
    lines.append("not json")
    counts = missed_cards.tally(lines)
    assert counts[1]["again"] == 2 and counts[1]["reviews"] == 3 and counts[1]["last_again"] == "2026-12-02"
    assert [c for c, _ in missed_cards.ranked(counts, 2)] == [2, 1]     # 2 of 2 before 2 of 3
    assert [c for c, _ in missed_cards.ranked(counts, 1)] == [2, 1, 3]


def test_a_cards_home_is_its_notebook_else_its_atom_else_its_source():
    assert missed_cards.home(["exec::python", "nb::tensors/04", "src::arena::0.0"]) == "tensors/04"
    assert missed_cards.home(["dsa", "atom::fast-slow"]) == "atom::fast-slow"
    assert missed_cards.home(["src::arena::0.0"]) == "src::arena::0.0"
    assert missed_cards.home([]) == "no source"
