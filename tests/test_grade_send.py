"""A grade reaches Anki once: never lost, never doubled (card-code sweep, Dec 18)."""

import json
import socket
import time
import urllib.error

import pytest

import anki_connect
import card_ticks
import card_times
import exec_cards as ec
from drill_core import GOOD, Review, Session, Verdict
import drill_core as dc


class Card:
    def __init__(self, card_id=42):
        self.card_id, self.front = card_id, "Q"


class Passing(dc.Kind):
    key, log_name, rules = "code", "code", "code"

    def check(self, card, answer):
        return Verdict("passed")


class FakeAnki:
    """Keeps a revlog. `stop_after` and `stop_before` press Stop on the next answerCards, after it
    reached Anki or before."""

    def __init__(self):
        self.revlog: dict[int, list] = {}
        self.answered = []
        self.stop_after = self.stop_before = False
        self.reply = None

    def __call__(self, action, **params):
        if action == "answerCards":
            if self.stop_before:
                self.stop_before = False
                raise KeyboardInterrupt
            if self.reply is not None:
                return self.reply
            for a in params["answers"]:
                self.answered.append((a["cardId"], a["ease"]))
                self.revlog.setdefault(a["cardId"], []).append({"id": int(time.time() * 1000), "ease": a["ease"]})
            if self.stop_after:
                self.stop_after = False
                raise KeyboardInterrupt
            return [True] * len(params["answers"])
        if action == "getReviewsOfCards":
            return {str(c): self.revlog.get(c, []) for c in params["cards"]}
        if action == "cardsInfo":
            return [{"cardId": c, "queue": 2, "due": 0} for c in params["cards"]]
        if action == "findCards":
            return params["query"] and [int(params["query"].split()[0][4:])]
        raise AssertionError(f"unexpected {action}")


@pytest.fixture
def anki(monkeypatch):
    fake = FakeAnki()
    monkeypatch.setattr(ec, "anki", fake)
    return fake


def passed(card_id=42):
    r = Review(Passing(), Card(card_id))
    r.answer("x")
    return r


def logged():
    return [json.loads(l) for l in card_times.LOG.read_text().splitlines() if '"grade"' in l] if card_times.LOG.exists() else []


def test_stop_after_the_grade_reached_anki_is_not_sent_again(anki):
    r = passed()
    anki.stop_after = True
    with pytest.raises(KeyboardInterrupt):
        r.send()
    assert r.send() is True
    assert anki.answered == [(42, GOOD)] and r.tally[GOOD] == 1
    assert r.send() is False


def test_stop_before_the_grade_reached_anki_sends_it_once_on_resume(anki):
    r = passed()
    anki.stop_before = True
    with pytest.raises(KeyboardInterrupt):
        r.send()
    assert r.send() is True
    assert anki.answered == [(42, GOOD)] and r.tally[GOOD] == 1


def test_a_held_grade_interrupted_in_settle_is_kept_and_sent_once(anki):
    s = Session([(Passing(), Card(1)), (Passing(), Card(2))])
    s.next().answer("x")
    s.next(hold=True)
    anki.stop_after = True
    with pytest.raises(KeyboardInterrupt):
        s.settle()
    assert s.held is not None
    s.settle()
    assert anki.answered == [(1, GOOD)] and s.held is None


def test_when_anki_cant_say_whether_it_arrived_it_is_not_resent_and_he_is_told(anki, monkeypatch, capsys):
    r = passed()
    anki.stop_after = True
    with pytest.raises(KeyboardInterrupt):
        r.send()
    def down(action, **params):
        raise urllib.error.URLError("refused")
    monkeypatch.setattr(ec, "anki", down)
    r.send()
    assert anki.answered == [(42, GOOD)]
    assert "check card 42 in Anki" in capsys.readouterr().out


def test_a_card_not_in_this_anki_is_not_counted_as_graded(anki, capsys):
    anki.reply = [False]
    r = passed()
    r.send()
    assert "not recorded in Anki" in capsys.readouterr().out
    assert logged() == []


def test_a_failure_after_the_grade_reached_anki_never_resends_it(anki, monkeypatch, capsys):
    def broken(**kw):
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad day file")
    monkeypatch.setattr(card_ticks, "update", broken)
    r = passed()
    assert r.send() is True
    assert r.send() is False and anki.answered == [(42, GOOD)]


def test_drill_requests_have_a_timeout(monkeypatch):
    seen = []
    monkeypatch.setattr(anki_connect, "request", lambda action, params, timeout=None: seen.append(timeout) or {"result": 1, "error": None})
    ec.anki("version")
    assert seen and seen[0] and seen[0] <= 60


def test_a_timed_out_grade_is_not_resent_and_he_is_told_it_may_have_arrived(anki, monkeypatch, capsys):
    def hung(card, ease):
        raise urllib.error.URLError(socket.timeout("timed out"))
    monkeypatch.setattr(ec, "_send_answer", hung)
    r = passed()
    r.send()
    out = capsys.readouterr().out
    assert "may have reached Anki" in out and r.send() is False


def test_a_grade_refused_by_a_halted_lefford_says_not_to_grade_it_elsewhere(monkeypatch, capsys):
    """Grading by hand on the Mac during a halt makes reviews a full sync can drop (anki-io, Dec 18)."""
    def halted(action, **params):
        raise RuntimeError("AnkiConnect answerCards: Anki on lefford is paused until Nathan picks a "
                           "full-sync direction (infra/anki/README.md)")
    monkeypatch.setattr(ec, "anki", halted)
    passed().send()
    out = capsys.readouterr().out
    assert "stays due" in out and "by hand" not in out


def test_stop_during_the_print_after_the_count_is_still_counted_once(anki, monkeypatch):
    """The grade reached Anki and was counted; Stop lands in the line that follows. Review.send's restore
    and settle must not count it a second time (the tests above stop inside the send, before the count)."""
    r = passed()
    real = ec._interval
    monkeypatch.setattr(ec, "_interval", lambda card: (_ for _ in ()).throw(KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):
        r.send()
    monkeypatch.setattr(ec, "_interval", real)
    assert r.send() is True
    assert anki.answered == [(42, GOOD)] and r.tally[GOOD] == 1
