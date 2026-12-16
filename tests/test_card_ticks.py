from datetime import date

import card_ticks
import card_times

DAY = date(2026, 12, 5)
FILE = """# Saturday

## Givens

- [ ] Anki review: `jupyter lab tools/drill.ipynb`
  - [ ] Tensors: 2 + 1
  - [ ] Lean: 1 + 0
  - [ ] DSA:
- [ ] MathAcademy: 40 XP
  - [ ] Tensors: not a card line
"""


def rows(*pairs, at="2026-12-05T09:00:00"):
    return [{"at": at, "card": card, "kind": kind, "grade": "good"} for kind, card in pairs]


def test_counts_are_different_cards_graded_that_day():
    r = rows(("code", 1), ("code", 1), ("code", 2), ("cell", 9), ("ml-cell", 4)) + rows(("code", 3), at="2026-12-04T23:59:00")
    assert card_ticks.done_today(DAY, r) == {"Tensors": 2, "DSA": 1, "ML": 1}


def test_a_line_is_ticked_when_its_plan_is_met():
    out = card_ticks.ticked(FILE, {"Tensors": 3, "DSA": 2})
    assert "  - [x] Tensors: 2 + 1, 3 done\n" in out
    assert "  - [ ] Lean: 1 + 0\n" in out and "  - [ ] DSA: 2 done\n" in out
    assert "- [ ] Anki review" in out and "  - [ ] Tensors: not a card line" in out     # other givens are left alone


def test_a_drill_that_ran_out_ticks_its_kinds_and_then_the_review():
    out = card_ticks.ticked(FILE, {"Tensors": 3, "DSA": 2}, exhausted={"Lean", "DSA"})
    assert "  - [x] Lean: 1 + 0\n" in out and "  - [x] DSA: 2 done\n" in out
    assert "- [x] Anki review: `jupyter lab tools/drill.ipynb`" in out


def test_running_it_again_changes_nothing_and_never_unticks():
    once = card_ticks.ticked(FILE, {"Tensors": 3})
    assert card_ticks.ticked(once, {"Tensors": 3}) == once
    assert "  - [x] Tensors: 2 + 1, 4 done" in card_ticks.ticked(once, {"Tensors": 4})
    assert "  - [x] Tensors: 2 + 1" in card_ticks.ticked(once, {})


def test_update_reads_the_log_and_writes_the_days_file(tmp_path, monkeypatch):
    path = card_ticks.day_file(DAY)
    path.parent.mkdir(parents=True)
    path.write_text(FILE)
    monkeypatch.setattr(card_times, "read", lambda: rows(("code", 1), ("code", 2), ("code", 3)))
    card_ticks.update(day=DAY)
    assert "  - [x] Tensors: 2 + 1, 3 done" in path.read_text()


def test_a_missing_day_file_is_left_alone():
    card_ticks.update(day=date(2031, 1, 1))     # no file, no error


def test_math_reviews_have_a_label_and_a_line():
    assert card_ticks.LABEL["math"] == "Math"
    assert card_ticks.LINE.match("  - [ ] Math: 3 due + 2 new")
