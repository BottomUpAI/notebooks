import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import card_load as cl  # noqa: E402

TODAY = date(2026, 11, 18)


def rev(day, hms, card, ease=cl.GOOD, how=cl.REVIEW, kind="Tensors", last_ivl=0):
    h, m, s = hms
    return cl.Review(datetime(2026, 11, day, h, m, s), card, ease, how, kind, last_ivl)


def test_day_rolls_over_at_4am():
    assert rev(17, (3, 59, 0), 1).day == date(2026, 11, 16)
    assert rev(17, (4, 0, 0), 1).day == date(2026, 11, 17)


def test_seconds_come_from_gaps_and_breaks_get_the_median():
    rs = [rev(17, (9, 0, 0), 1), rev(17, (9, 0, 20), 2), rev(17, (9, 1, 0), 3), rev(17, (15, 0, 0), 4)]
    spent = cl.seconds_spent(rs)
    assert spent[1] == 20 and spent[2] == 40
    assert spent[0] == 30 and spent[3] == 30  # first of each sitting: the median of 20 and 40


def test_a_kind_with_no_gaps_borrows_from_the_others():
    rs = [rev(17, (9, 0, 0), 1), rev(17, (9, 0, 20), 2), rev(17, (15, 0, 0), 3, kind="Lean")]
    assert cl.seconds_spent(rs)[2] == 20


def test_activity_counts_new_cards_clean_rate_and_minutes():
    rs = [
        rev(10, (9, 0, 0), 1, how=cl.LEARN),             # before the window: card 1 isn't new in it
        rev(16, (9, 0, 0), 1), rev(16, (9, 1, 0), 2, how=cl.LEARN),
        rev(17, (9, 0, 0), 1, ease=cl.HARD), rev(17, (9, 1, 0), 2), rev(17, (9, 2, 0), 3, how=cl.LEARN),
        rev(18, (9, 0, 0), 3),                           # today: not counted
    ]
    a = cl.activity(rs, TODAY, 7)
    assert a.drill_days == 2
    assert a.new_per_day == 1.0        # cards 2 and 3 over two drill days
    assert a.answers_per_day == 2.5
    assert a.reviews == 3 and a.clean == 2 / 3
    assert a.learning_share == 2 / 5
    assert round(a.sec_per_answer) == 60 and a.min_per_day == 2.5


def test_activity_for_one_kind_ignores_the_others():
    rs = [rev(16, (9, 0, 0), 1), rev(16, (9, 1, 0), 2, kind="Lean", ease=cl.AGAIN)]
    assert cl.activity(rs, TODAY, 7, "Tensors").clean == 1.0
    assert cl.activity(rs, TODAY, 7, "Lean").clean == 0.0
    assert cl.activity(rs, TODAY, 7, "ML") == cl.Activity()


def act(**kw):
    base = dict(drill_days=7, new_per_day=20, answers_per_day=100, min_per_day=30, sec_per_answer=18, reviews=200, learning_share=0.4, clean=0.9, settled=200, clean_settled=0.9)
    return cl.Activity(**{**base, **kw})


def counts(**kw):
    return cl.Counts(**{**dict(total=400, new=200, due=40, overdue=0, next7=[30] * 7), **kw})


def test_overdue_cards_come_first():
    verdict, n, _ = cl.suggest(counts(overdue=5), act(), 45)
    assert (verdict, n) == ("Catch up", 0)


def test_a_low_clean_rate_halves_the_intake():
    verdict, n, _ = cl.suggest(counts(), act(clean_settled=0.6), 45)
    assert (verdict, n) == ("Slow down", 10)


def test_over_budget_holds_and_eases_off():
    verdict, n, _ = cl.suggest(counts(), act(min_per_day=50), 45)
    assert (verdict, n) == ("Hold", 15)


def test_scheduled_reviews_near_the_budget_also_hold():
    verdict, _, _ = cl.suggest(counts(next7=[130] * 7), act(), 45)   # 130 × 18 s = 39 min > 36
    assert verdict == "Hold"


def test_todays_reviews_over_budget_means_no_new_cards():
    verdict, n, _ = cl.suggest(counts(due=200), act(), 45)           # 200 × 18 s = 60 min
    assert (verdict, n) == ("Slow down", 0)


def test_clean_and_under_budget_adds_a_quarter():
    verdict, n, _ = cl.suggest(counts(), act(), 45)
    assert (verdict, n) == ("Room to add", 25)


def test_middling_clean_rate_keeps_the_pace():
    verdict, n, _ = cl.suggest(counts(), act(clean_settled=0.8), 45)
    assert (verdict, n) == ("Steady", 20)


def test_too_few_reviews_gives_no_verdict():
    verdict, n, _ = cl.suggest(counts(), act(settled=5), 45)
    assert (verdict, n) == ("Too early to say", 20)


def test_split_follows_the_weights_and_never_exceeds_what_is_waiting():
    assert cl.split(10, {"Tensors": 3, "DSA": 1, "Lean": 0}, {"Tensors": 90, "DSA": 110, "Lean": 5}) == {"Tensors": 8, "DSA": 2, "Lean": 0}
    assert cl.split(10, {"Tensors": 3, "DSA": 1}, {"Tensors": 2, "DSA": 50}) == {"Tensors": 2, "DSA": 8}
    assert cl.split(10, {"Tensors": 1}, {"Tensors": 4}) == {"Tensors": 4}
    assert cl.split(0, {"Tensors": 1}, {"Tensors": 4}) == {"Tensors": 0}


def test_render_marks_overdue_and_lists_the_week():
    c = {label: cl.Counts() for label, _, _ in cl.KINDS}
    c["Tensors"] = counts(overdue=3)
    a = {label: cl.Activity() for label, _, _ in cl.KINDS}
    a["Tensors"] = act()
    out = cl.render(c, a, act(), 45)
    assert "40 (3!)" in out and "Catch up" in out
    assert "ML" not in out        # empty kinds are left out
    assert "30 30 30 30 30 30 30" in out


def test_no_budget_means_time_is_not_judged():
    verdict, n, why = cl.suggest(counts(due=500, next7=[500] * 7), act(min_per_day=300, clean_settled=0.8), None)
    assert (verdict, n) == ("Steady", 20) and "no budget set" in why


def test_slips_still_count_and_the_verdict_says_which_kind_of_miss():
    verdict, n, why = cl.suggest(counts(), act(clean_settled=0.6, slip_share=0.8), None)
    assert (verdict, n) == ("Slow down", 10) and "care more than recall" in why
    _, _, why = cl.suggest(counts(), act(clean_settled=0.6, slip_share=0.2), None)
    assert "settled cards are slipping" in why


def log(day, hms, card, seconds, kind="code", grade="good", misses=()):
    h, m, s = hms
    return {"at": f"2026-11-{day:02d}T{h:02d}:{m:02d}:{s:02d}", "card": card, "kind": kind, "grade": grade,
            "seconds": seconds, "misses": list(misses)}


def test_logged_times_replace_the_gap_estimate_and_away_cards_get_the_median():
    rs = [rev(17, (9, 0, 0), 1), rev(17, (9, 5, 0), 2), rev(17, (9, 9, 0), 3), rev(16, (9, 0, 0), 1), rev(16, (9, 1, 0), 2)]
    times = [log(17, (9, 0, 0), 1, 20), log(17, (9, 5, 0), 2, 40), log(17, (9, 9, 0), 3, 900)]
    a = cl.activity(rs, TODAY, 7, times=times)
    assert a.timed_days == 1 and a.away == 1
    # Nov 17 from the log: 20 + 40 + median 30. Nov 16 from gaps: 60 + (first of sitting) the median gap.
    gaps = cl.seconds_spent(sorted(rs, key=lambda r: r.at))
    assert round(a.min_per_day * 2 * 60) == round(90 + gaps[0] + gaps[1])


def test_slip_share_is_reported_without_changing_clean():
    rs = [rev(17, (9, 0, 0), 1, ease=cl.HARD), rev(17, (9, 1, 0), 2, ease=cl.HARD), rev(17, (9, 2, 0), 3)]
    times = [log(17, (9, 0, 0), 1, 30, grade="hard", misses=["SyntaxError", "NameError"]),
             log(17, (9, 1, 0), 2, 30, grade="hard", misses=["SyntaxError", "value"]),
             log(17, (9, 2, 0), 3, 30),
             log(18, (9, 0, 0), 4, 30, grade="hard", misses=["SyntaxError"])]      # today: outside the window
    a = cl.activity(rs, TODAY, 7, times=times)
    assert a.clean == 1 / 3 and a.slip_share == 0.5 and a.missed_logged == 2
    assert cl.activity(rs, TODAY, 7, "Lean", times).slip_share is None
    assert cl.activity(rs, TODAY, 7).slip_share is None


def test_young_and_settled_reviews_are_rated_apart():
    rs = [rev(16, (9, 0, 0), 1, ease=cl.HARD, last_ivl=1), rev(16, (9, 1, 0), 2, ease=cl.AGAIN, last_ivl=-600),
          rev(16, (9, 2, 0), 3, last_ivl=3), rev(16, (9, 3, 0), 4, last_ivl=7), rev(16, (9, 4, 0), 5, ease=cl.HARD, last_ivl=21),
          rev(16, (9, 5, 0), 6, how=cl.LEARN)]                 # a first sitting: in neither rate
    a = cl.activity(rs, TODAY, 7)
    assert a.clean_young == 1 / 3 and a.clean_settled == 1 / 2 and a.settled == 2
    assert a.reviews == 5 and a.clean == 2 / 5


def test_a_low_young_rate_alone_gives_no_verdict():
    verdict, n, why = cl.suggest(counts(), act(settled=3, clean_settled=1.0, clean_young=0.5), None)
    assert (verdict, n) == ("Too early to say", 20) and "learning curve" in why
    verdict, _, _ = cl.suggest(counts(), act(clean=0.5, clean_young=0.4), None)   # settled cards are fine
    assert verdict == "Room to add"


def test_cell_cards_are_counted_per_deck(monkeypatch):
    where = {1: "Boot Camp::Interview::Coding", 2: "Boot Camp::ML"}

    def fake(action, **params):
        assert action == "findCards"
        q = params["query"]
        if "note:exec-cell-v1" not in q:
            return []
        return [c for c, deck in where.items() if f'deck:"{deck}"' in q or 'deck:"Boot Camp" ' in q]

    monkeypatch.setattr(cl, "anki", fake)
    counts = {label: cl.fetch_counts(note_type, cl.KIND_DECK.get(label, cl.DECK)) for label, note_type, _ in cl.KINDS}
    assert counts["DSA"].total == 1 and counts["ML"].total == 1
    how = {label: how for label, _, how in cl.KINDS}
    assert how["ML"] == 'the "ml" number in start(new={...}) in tools/drill.ipynb'


def test_logged_ml_drill_time_counts_under_ml_cells_not_dsa():
    times = [log(17, (9, 0, 0), 1, 20, kind="cell"), log(17, (9, 5, 0), 2, 40, kind="cell")]
    secs, _ = cl.logged_seconds(cl.relabel(times, ml_cards={2}))
    by_kind = {kind: s for (_day, kind), s in secs.items()}
    assert by_kind == {"DSA": 20, "ML": 40}


def test_lean_cards_have_a_row():
    how = {label: how for label, _, how in cl.KINDS}
    assert how["Lean"].replace("lean", "tensors") == how["Tensors"] == 'the "tensors" number in start(new={...}) in tools/drill.ipynb'
    assert "Prose" not in how and "Design" not in how and "prose" not in cl.LOG_KIND and "design" not in cl.LOG_KIND
    assert ("Lean", "exec-lean-v1", how["Lean"]) in cl.KINDS
    assert cl.KIND_DECK["Lean"] == "Boot Camp::Formal" and cl.LOG_KIND["lean"] == "Lean"
    c = {label: cl.Counts() for label, _, _ in cl.KINDS}
    c["Lean"] = counts(overdue=3)
    a = {label: cl.Activity() for label, _, _ in cl.KINDS}
    a["Lean"] = act()
    assert "Lean" in cl.render(c, a, act(), 45)


def test_first_seen_is_the_day_of_each_cards_first_answer():
    rs = [rev(10, (9, 0, 0), 1), rev(12, (9, 0, 0), 1), rev(11, (3, 0, 0), 2, kind="Lean")]
    assert cl.first_seen(rs) == {"Tensors": {1: date(2026, 11, 10)}, "Lean": {2: date(2026, 11, 10)}}


def test_flow_counts_cards_in_and_out_by_week():
    # TODAY is Wed Nov 18; weeks run Monday to Sunday, the last one unfinished.
    made = {"Tensors": {1: date(2026, 11, 3), 2: date(2026, 11, 10), 3: date(2026, 11, 10), 4: date(2026, 11, 17)}}
    first = {"Tensors": {1: date(2026, 11, 11), 2: date(2026, 11, 16)}}
    rows = cl.flow(made, first, TODAY, weeks=3)
    assert rows == {"Tensors": ([(1, 0), (2, 1), (1, 1)], 2)}           # (added, first shown) per week, then waiting now


def test_flow_lines_show_each_kind_with_cards_and_skip_the_rest():
    made = {"Tensors": {1: date(2026, 11, 10)}, "Lean": {}}
    out = "\n".join(cl.flow_lines(made, {"Tensors": {}}, TODAY, weeks=2))
    assert "Nov 9" in out and "Nov 16" in out
    assert "+1 −0" in out and "Lean" not in out
    assert cl.flow_lines({"Tensors": {}}, {}, TODAY) == []


def test_waiting_by_notebook_counts_unseen_of_total_in_order():
    source = {1: "dsa/arrays/09-rotate", 2: "dsa/arrays/09-rotate", 3: "dsa/arrays/13-maxima-both-ends", 4: ""}
    assert cl.waiting_by_notebook(source, seen={1}) == "DSA cards not yet seen, by notebook: 09 1 of 2 · 13 1 of 1 · other 1 of 1"
    assert cl.waiting_by_notebook({1: "dsa/arrays/09-rotate"}, seen={1}) == ""










def test_math_reviews_are_read_as_the_math_kind():
    assert cl.LOG_KIND["math"] == "Math" and cl.KIND_DECK["Math"] == "Boot Camp::Math"
    assert any(k[0] == "Math" for k in cl.KINDS)


def test_waiting_by_notebook_splits_off_the_notebooks_whose_cards_are_held():
    source = {1: "dsa/arrays/09-rotate", 2: "dsa/arrays/10-triple", 3: "dsa/arrays/10-triple", 4: "dsa/arrays/11-dutch"}
    assert cl.waiting_by_notebook(source, seen=set(), held=lambda nn: nn != "09") == (
        "DSA cards not yet seen, by notebook: 09 1 of 1 · held until the notebook is finished: 10 2 of 2 · 11 1 of 1")
    assert cl.waiting_by_notebook(source, seen={1}, held=lambda nn: True) == (
        "DSA cards not yet seen, by notebook: held until the notebook is finished: 10 2 of 2 · 11 1 of 1")




def test_render_shows_unsettled_of_the_limit_and_suggests_within_it():
    c = {label: cl.Counts() for label, _, _ in cl.KINDS}
    c["Tensors"] = counts(unsettled=22)
    c["DSA"] = counts(unsettled=10)
    a = {label: cl.Activity() for label, _, _ in cl.KINDS}
    a["Tensors"], a["DSA"] = act(), act()
    a["DSA"] = act(new_per_day=4)
    out = cl.render(c, a, act(clean_settled=0.8), None)       # Steady: 20 a day, shared 17 Tensors, 3 DSA
    assert "22/15" in out and "10/15" in out
    assert "Suggested new today: 3 (DSA 3)" in out           # Tensors is full, and its share isn't handed to DSA
    assert "No new cards while at the WIP limit: Tensors (22 unsettled of 15)." in out
    assert "Room under the WIP limit: Tensors 0 · DSA 5" in out


def test_a_kind_is_cut_to_its_room_not_past_its_own_share():
    c = {label: cl.Counts() for label, _, _ in cl.KINDS}
    c["DSA"], c["Shaders"] = counts(unsettled=39), counts(unsettled=1)
    a = {label: cl.Activity() for label, _, _ in cl.KINDS}
    a["DSA"], a["Shaders"] = act(new_per_day=18), act(new_per_day=2)
    out = cl.render(c, a, act(clean_settled=0.8), None)
    assert "Suggested new today: 2 (Shaders 2)" in out        # not DSA's 18 moved over to Shaders


def test_waiting_goes_by_the_cards_state_so_a_reset_card_waits_again():
    made = {"DSA": {1: date(2026, 11, 10), 2: date(2026, 11, 10), 3: date(2026, 11, 10)}}
    first = {"DSA": {1: date(2026, 11, 12), 2: date(2026, 11, 12)}}
    assert cl.flow(made, first, TODAY)["DSA"][1] == 1
    assert cl.flow(made, first, TODAY, new_now={2, 3})["DSA"][1] == 2   # card 2 was reset to new


def test_the_unlock_view_replaced_the_late_alarm(tmp_path):
    """Rule 5 (tools/schedule.py): one line per series, read from the nb:: tags in Anki."""
    import json
    for nn in ("01", "02"):
        (tmp_path / "shaders").mkdir(exist_ok=True)
        (tmp_path / "shaders" / f"{nn}-x.ipynb").write_text(json.dumps({"cells": [
            {"cell_type": "markdown", "source": [f"# Shaders {int(nn)}: x"]},
            {"cell_type": "code", "source": ["check.ex1(f)"],
             "outputs": [{"output_type": "stream", "text": ["Exercise 1: correct." if nn == "01" else "no"]}]}]}))
    (tmp_path / "shaders" / "index.yaml").write_text("title: Shaders\nnotebooks:\n  01-x:\n    completed: 2026-11-15\n")

    def anki(action, **params):
        return {"findNotes": [1], "notesInfo": [{"noteId": 1, "tags": ["nb::shaders/01"], "cards": [7, 8]}],
                "cardsInfo": [{"cardId": 7, "queue": 2, "type": 2, "interval": 9}, {"cardId": 8, "queue": 2, "type": 2, "interval": 2}]}[action]
    assert cl.unlock_view(tmp_path, TODAY, anki) == [
        "Notebooks, by series (the next one unlocks when the ones before it settle):",
        "  Shaders 2 unlocks when Shaders 1 settles (1 of 2 settled)."]
    assert not hasattr(cl, "late")


# --- the shared limit (tools/schedule.py, rule 6; his call, Dec 21, 2026) ---

def backlog_case():
    c = {label: cl.Counts() for label, _, _ in cl.KINDS}
    c["Tensors"], c["DSA"] = counts(new=80, unsettled=19), counts(new=110, unsettled=35)    # both full
    c["ML"], c["Shaders"] = counts(new=12, unsettled=11), counts(new=10, unsettled=5)       # room 4 and 10
    a = {label: cl.Activity() for label, _, _ in cl.KINDS}
    a["ML"], a["Shaders"] = act(new_per_day=3), act(new_per_day=1)
    return c, a


def test_over_the_shared_limit_new_cards_rise_to_ten_a_day_within_each_kinds_room():
    c, a = backlog_case()
    out = cl.render(c, a, act(new_per_day=4, clean_settled=0.8), None, waiting=177)
    assert "Waiting from finished notebooks: 177 cards, over the limit of 70" in out
    assert "Suggested new today: 10 (ML 4, Shaders 6)" in out      # ML stops at its room; Shaders takes the rest
    within = cl.render(c, a, act(new_per_day=4, clean_settled=0.8), None, waiting=70)
    assert "within the limit of 70" in within and "Suggested new today: 4 (ML 3, Shaders 1)" in within


def test_the_backlog_never_raises_past_a_brake():
    c, a = backlog_case()
    out = cl.render(c, a, act(new_per_day=4, clean_settled=0.6), None, waiting=177)     # settled rate under 70%
    assert out.count("Slow down") and "Suggested new today: 2 (ML 2)" in out     # halved, not raised
    assert cl.backlog_shares("Catch up", 0, {"ML": 5}, {"ML": 5}) is None
    assert cl.backlog_shares("Hold", 3, {"ML": 5}, {"ML": 5}) is None
    assert cl.backlog_shares("Steady", 3, {"ML": 50, "Lean": 0}, {"ML": 15, "Lean": 15}) == {"ML": 10, "Lean": 0}
