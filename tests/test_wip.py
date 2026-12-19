import drill_core
import wip


def test_room_and_cap_follow_the_limit(monkeypatch):
    monkeypatch.setattr(wip, "LIMITS", {"DSA": 20})
    assert wip.limit("Tensors") == 15 and wip.limit("DSA") == 20
    assert wip.room("Tensors", 22) == 0 and wip.room("Tensors", 10) == 5
    assert wip.cap("DSA", 8, 39) == 0 and wip.cap("DSA", 8, 15) == 5 and wip.cap("DSA", 3, 0) == 3


def test_lines_say_what_the_limit_took(monkeypatch):
    monkeypatch.setattr(wip, "LIMITS", {})
    assert wip.line("DSA", 8, 39) == "DSA: 39 unsettled of 15, no new today"
    assert wip.line("ML", 5, 12) == "ML: 12 unsettled of 15, 3 new today instead of 5"
    assert wip.line("Lean", 2, 6) == ""


def test_the_queries_count_a_kind_the_way_card_load_does():
    assert wip.query("DSA") == 'deck:"Boot Camp::Interview::Coding" note:exec-cell-v1 -is:new -is:suspended prop:ivl<7'
    asked = []
    assert wip.shown_today("Tensors", anki=lambda action, query: asked.append(query) or [1, 2]) == 2
    assert asked == ['deck:"Boot Camp" note:exec-python-v1 introduced:1']


def test_left_today_never_goes_below_zero():
    assert wip.left_today(5, 0) == 5 and wip.left_today(5, 3) == 2 and wip.left_today(5, 9) == 0


def test_wip_cap_takes_off_todays_cards_then_applies_the_limit():
    unsettled = {"Tensors": 22, "DSA": 10, "Lean": 6}.__getitem__
    shown = {"Tensors": 0, "DSA": 3, "Lean": 0}.__getitem__
    out, lines = drill_core.wip_cap([("code", 3), ("dsa", 8), ("lean", 2), ("ml", 0)], unsettled, shown)
    assert out == [("code", 0), ("dsa", 5), ("lean", 2), ("ml", 0)]
    assert lines == ["Tensors: no new to come today (22 still settling, limit 15)", "DSA: 5 new to come today (3 of 8 already shown)"]


def test_wip_cap_leaves_a_kind_alone_when_anki_cannot_say():
    def down(name):
        raise OSError("closed")
    assert drill_core.wip_cap([("dsa", 8)], down, down) == ([("dsa", 8)], [])
