"""The rules of a review, with a fake kind: no Anki, no input, no printing of prompts."""
import json
import random

import pytest

import card_times
import drill_core as dc
import exec_cards as ec
from drill_core import AGAIN, GOOD, HARD, Review, Session, Verdict


class Card:
    def __init__(self, card_id=7, front="Q"):
        self.card_id, self.front = card_id, front


class Checked(dc.Kind):
    key, log_name, rules = "code", "code", "code"

    def due(self, new=0):
        return [Card(1), Card(2)][: 1 + new]

    def check(self, card, answer):
        if answer == "right":
            return Verdict("passed")
        if answer == "hang":
            return Verdict("undecided", "it took too long")
        if answer == "typo":
            return Verdict("typo", "NameError: name 'D' is not defined", log="NameError")
        if answer == "off":
            return Verdict("failed", "got 3, wanted 4")
        return Verdict("failed", "raised NameError: nope")

    def reference(self, card):
        return "right"


@pytest.fixture
def sent(monkeypatch):
    out = []
    monkeypatch.setattr(ec, "_send_answer", lambda card, ease: out.append((card.card_id, ease)))
    return out


def rows():
    return [json.loads(line) for line in card_times.LOG.read_text().splitlines()] if card_times.LOG.exists() else []


def test_first_pass_is_good(sent):
    r = Review(Checked(), Card())
    assert r.answer("right").state == "passed" and r.pending == GOOD


def test_pass_after_a_miss_is_again_and_logged(sent):
    r = Review(Checked(), Card())
    assert r.answer("wrong").state == "failed"
    assert r.answer("right").passed and r.pending == AGAIN and r.misses == 1
    r.send()
    assert rows()[0]["misses"] == ["NameError"]


def test_give_up_is_again_and_owes_a_pass(sent):
    r = Review(Checked(), Card())
    r.give_up()
    assert r.pending == AGAIN and r.owed
    r.answer("wrong")
    assert r.owed and r.misses == 0          # a miss after the grade isn't logged as one
    r.answer("right")
    assert not r.owed and r.pending == AGAIN


def test_undecided_sets_no_grade(sent):
    r = Review(Checked(), Card())
    assert r.answer("hang").state == "undecided"
    assert r.pending is None and r.misses == 0
    assert r.send() is False and sent == []


def test_the_undecided_line_has_one_wording():
    assert dc.undecided_line("Lean took too long") == "Couldn't check it (Lean took too long); leaving this card due."


def test_explain_before_a_grade_is_again(sent):
    r = Review(Checked(), Card())
    assert r.explain() is True and r.pending == AGAIN
    p = Review(Checked(), Card())
    p.answer("right")
    assert p.explain() is False and p.pending == GOOD


def test_lower_steps_down_and_floors(sent):
    r = Review(Checked(), Card())
    assert r.lower() is False
    r.answer("right")
    assert r.lower() and r.pending == HARD
    assert r.lower() and r.pending == AGAIN
    assert r.lower() and r.pending == AGAIN


def test_skip_is_refused_once_graded(sent):
    assert Review(Checked(), Card()).skip() is True
    passed = Review(Checked(), Card())
    passed.answer("right")
    assert passed.skip() is False
    gave_up = Review(Checked(), Card())
    gave_up.give_up()
    assert gave_up.skip() is False


def test_skip_after_misses_logs_nothing_and_forgets_them(sent):
    r = Review(Checked(), Card())
    r.answer("wrong")
    r.answer("wrong")
    assert r.skip() and r.send() is False
    assert rows() == [] and sent == []
    again = Review(Checked(), Card())
    again.answer("right")
    again.send()
    assert rows()[0]["misses"] == []


def test_send_is_once(sent):
    r = Review(Checked(), Card())
    r.answer("right")
    assert r.send() is True and r.send() is False
    assert sent == [(7, GOOD)] and r.tally[GOOD] == 1


def test_dry_run_sends_nothing(sent, capsys):
    r = Review(Checked(), Card(), dry_run=True)
    r.answer("right")
    r.send()
    assert sent == [] and "(dry run, not sent)" in capsys.readouterr().out


def test_log_row_uses_the_kinds_log_name(sent):
    class Cell(Checked):
        key, log_name = "dsa", "cell"
    r = Review(Cell(), Card())
    r.answer("right")
    r.send()
    assert rows()[0]["kind"] == "cell"


def test_session_walks_the_queue_and_tallies(sent):
    class Variants(Checked):
        def present(self, card, rng):
            return Card(card.card_id, front=f"variant {rng.choice([1])}")
    k = Variants()
    s = Session([(k, Card(1)), (k, Card(2))], rng=random.Random(0))
    first = s.next()
    assert first.shown.front == "variant 1" and first.card.card_id == 1 and s.left() == 1
    first.answer("right")
    second = s.next()                     # sends the first card's grade
    assert sent == [(1, GOOD)]
    second.answer("wrong")
    second.answer("right")
    assert s.next() is None and sent == [(1, GOOD), (2, AGAIN)]
    assert s.next() is None and len(sent) == 2
    assert s.summary() == "Done: 1 good, 0 hard, 1 again."


def test_a_broken_card_is_dropped_and_the_session_goes_on(sent):
    class Fussy(Checked):
        def present(self, card, rng):
            if card.card_id == 1:
                raise dc.BrokenCard("its setup doesn't run")
            return card
    s = Session([(Fussy(), Card(1)), (Fussy(), Card(2))])
    with pytest.raises(dc.BrokenCard):
        s.next()
    assert s.next().card.card_id == 2


def test_plan_takes_a_number_or_a_mapping():
    made = lambda key: key
    assert dc.plan(["code", "lean"], 2, make=made) == [("code", 2), ("lean", 2)]
    assert dc.plan(["code", "lean"], {"lean": 2}, make=made) == [("code", 0), ("lean", 2)]


def test_tensors_is_the_name_to_type_for_the_one_line_cards_and_code_still_works():
    assert dc.plan(["tensors", "lean"], {"tensors": 3, "lean": 1}, make=lambda k: k) == [("code", 3), ("lean", 1)]
    assert dc.plan(["code", "tensors"], {"code": 2}, make=lambda k: k) == [("code", 2)]
    assert dc.plan("tensors", 4, make=lambda k: k) == [("code", 4)]


def test_plan_refuses_an_unknown_key():
    with pytest.raises(ValueError, match="tensors, lean, dsa, ml"):
        dc.plan(["leen"], 0, make=lambda k: k)
    with pytest.raises(ValueError, match="leen"):
        dc.plan(["lean"], {"leen": 2}, make=lambda k: k)


# ---------- from the final review ----------

def test_an_interrupted_send_that_never_arrived_is_sent_again(monkeypatch):
    calls = []

    def flaky(card, ease):
        calls.append(ease)
        if len(calls) == 1:
            raise KeyboardInterrupt        # Stop pressed while AnkiConnect hangs
    monkeypatch.setattr(ec, "_send_answer", flaky)
    monkeypatch.setattr(ec, "anki", lambda action, **p: {})     # Anki has no review of it: it never arrived
    r = Review(Checked(), Card())
    r.answer("right")
    with pytest.raises(KeyboardInterrupt):
        r.send()
    assert r.sent is False and r.tally[GOOD] == 0
    assert r.send() is True and calls == [GOOD, GOOD] and r.tally[GOOD] == 1
    assert r.send() is False


def test_plan_drops_a_kind_named_twice_and_takes_one_name_as_a_string():
    made = lambda key: key
    assert dc.plan(["code", "lean", "code"], 1, make=made) == [("code", 1), ("lean", 1)]
    assert dc.plan("lean", 0, make=made) == [("lean", 0)]


def test_a_check_that_cannot_finish_settles_what_is_owed(sent):
    r = Review(Checked(), Card())
    r.give_up()
    assert r.answer("hang").state == "undecided"
    assert r.owed is False and r.pending == AGAIN


def test_right_after_a_real_miss_is_again(sent):
    r = Review(Checked(), Card())
    assert not r.answer("off").passed
    assert r.answer("right").passed and r.pending == AGAIN and r.owed is False


def test_typos_cost_nothing_and_are_logged_apart(sent):     # his call, Dec 25
    r = Review(Checked(), Card())
    assert r.answer("typo").state == "typo" and r.pending is None and r.last == "typo"
    r.answer("typo")
    assert r.answer("right").passed and r.pending == GOOD and r.misses == 0
    r.send()
    row = rows()[0]
    assert sent == [(7, GOOD)] and row["misses"] == [] and row["outcome"] == "passed"
    assert row["typos"] == ["NameError", "NameError"] and row["typo_attempts"] == ["typo", "typo"]


def test_a_typo_leaves_a_passing_version_owed_and_is_not_logged_after_the_grade(sent):
    r = Review(Checked(), Card())
    r.give_up()
    r.answer("typo")
    assert r.owed and r.pending == AGAIN
    r.send()
    assert "typos" not in rows()[0]


def test_a_skipped_cards_typos_are_named_without_the_code(sent):
    r = Review(Checked(), Card())
    r.answer("typo")
    r.skip()
    row = json.loads(card_times.SKIPS.read_text().splitlines()[-1])
    assert row["typos"] == ["NameError"] and "typo_attempts" not in row


def test_one_real_miss_among_typos_is_again(sent):
    r = Review(Checked(), Card())
    r.answer("typo")
    r.answer("off")
    assert r.answer("right").passed and r.pending == AGAIN


class Counted(Checked):
    def __init__(self, key, n):
        self.key, self.n = key, n

    def unseen(self):
        if self.n == "down":
            raise OSError("closed")
        return self.n


def test_unseen_line_names_each_kind_with_its_count():
    line = dc.unseen_line([Counted("code", 12), Counted("lean", 0), Counted("dsa", 171)])
    assert line == "Not yet seen: Tensors 12 · Lean 0 · DSA 171 (today's new cards included)."


def test_unseen_line_leaves_out_a_kind_that_cannot_say():
    assert dc.unseen_line([Counted("code", "down"), Counted("ml", 4)]) == "Not yet seen: ML 4 (today's new cards included)."
    assert dc.unseen_line([Counted("code", "down"), Checked()]) == ""


# "partial": the answer runs as far as it goes and isn't finished (a Lean proof with goals left).
# It is neither a miss nor a grade.

class Building(Checked):
    def check(self, card, answer):
        return Verdict("partial", "⊢ what is left") if answer == "so far" else super().check(card, answer)


def test_a_partial_answer_is_no_miss_and_no_grade(sent):
    r = Review(Building(), Card())
    assert r.answer("so far").state == "partial"
    assert r.misses == 0 and r.pending is None and r.last == "so far"
    assert r.answer("right").passed and r.pending == GOOD
    r.send()
    assert sent == [(7, GOOD)] and rows()[0]["misses"] == []


def test_a_partial_answer_after_a_miss_changes_nothing(sent):
    r = Review(Building(), Card())
    r.answer("off")
    r.answer("so far")
    assert r.misses == 1 and r.pending is None
    assert r.answer("right").passed and r.pending == AGAIN


def test_a_partial_answer_leaves_a_passing_version_owed(sent):
    r = Review(Building(), Card())
    r.give_up()
    r.answer("so far")
    assert r.owed and r.pending == AGAIN


# ----- What a review's row says about it (Dec 19: the learning record's review fields) -----

def test_the_row_says_how_the_review_went(sent):
    outcomes = []
    for steps in (["right"], ["off", "right"], ["give_up"], ["explain"]):
        r = Review(Checked(), Card())
        for step in steps:
            getattr(r, step)() if step in ("give_up", "explain") else r.answer(step)
        r.send()
        outcomes.append((rows()[-1]["outcome"], rows()[-1]["submits"]))
    assert outcomes == [("passed", 1), ("missed", 2), ("gave-up", 0), ("explained", 0)]


def test_the_row_names_the_variant_the_kind_presented_and_the_host(sent):
    card = Card()
    shown = Card(7, "Q2")
    shown.variant = 2
    for seen, variant in ((card, 0), (shown, 2), (Card(7, "generated"), None)):
        r = Review(Checked(), card, seen)
        r.answer("right")
        r.send()
        assert rows()[-1]["variant"] == variant
    assert rows()[-1]["host"] and rows()[-1]["wip_limit"] == 15


def test_a_session_stamps_each_row_with_its_id_place_and_front_end(sent):
    k = Checked()
    s = Session([(k, Card(1)), (k, Card(2))], front_end="notebook")
    for _ in range(2):
        s.next().answer("right")
    s.next()
    first, second = rows()
    assert first["session"] == second["session"] and len(first["session"]) >= 8
    assert (first["position"], second["position"], first["queue"]) == (1, 2, 2)
    assert first["front_end"] == "notebook"


def test_a_skip_is_logged_apart_with_what_the_session_knew(sent):
    s = Session([(Checked(), Card(1))], front_end="notebook")
    r = s.next()
    r.answer("wrong")
    assert r.skip()
    skip = card_times.read(card_times.SKIPS)[0]
    assert skip["card"] == 1 and skip["outcome"] == "skipped" and skip["submits"] == 1
    assert skip["position"] == 1 and skip["misses"] == ["NameError"] and rows() == []


def test_a_send_cut_off_and_found_in_anki_is_marked_interrupted(sent, monkeypatch):
    monkeypatch.setattr(ec, "landed", lambda card, since: True)
    r = Review(Checked(), Card())
    r.answer("right")
    r.in_flight = 1.0
    r.send()
    assert rows()[0]["outcome"] == "passed" and rows()[0]["interrupted"] is True


# ---------- Leaving a card mid-way (Dec 19): a line in the skip log, nothing asked of him ----------

def test_an_abandoned_card_is_logged_apart_as_abandoned(sent):
    s = Session([(Checked(), Card(1))], front_end="notebook")
    r = s.next()
    r.answer("wrong")
    assert r.abandon()
    line = card_times.read(card_times.SKIPS)[0]
    assert line["card"] == 1 and line["outcome"] == "abandoned" and line["submits"] == 1
    assert line["misses"] == ["NameError"] and line["session"] == s.id and rows() == [] and sent == []
    assert r.abandon() is False                   # once
    assert len(card_times.read(card_times.SKIPS)) == 1


def test_a_card_with_a_grade_or_skipped_is_not_abandoned(sent):
    passed = Review(Checked(), Card())
    passed.answer("right")
    skipped = Review(Checked(), Card(2))
    skipped.skip()
    assert passed.abandon() is False and skipped.abandon() is False
    assert [l["outcome"] for l in card_times.read(card_times.SKIPS)] == ["skipped"]


class Alternatives(Checked):
    def check(self, card, answer):
        return Verdict("passed", matched="alt-1") if answer == "alt" else super().check(card, answer)


def test_the_drill_row_says_which_accepted_answer_matched(sent):
    r = Review(Alternatives(), Card(1))
    r.answer("wrong")
    r.answer("alt")
    r.answer("right")                     # a retry after the grade changes nothing
    r.send()
    other = Review(Checked(), Card(2))     # a kind that can't tell
    other.answer("right")
    other.send()
    assert [(row["card"], row["matched"]) for row in rows()] == [(1, "alt-1"), (2, None)]


def test_a_dry_run_logs_no_skip_and_no_abandon(sent):
    s = Session([(Checked(), Card(1)), (Checked(), Card(2))], dry_run=True)
    assert s.next().skip() and s.next().abandon()
    assert card_times.read(card_times.SKIPS) == []
