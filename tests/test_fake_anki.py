"""The in-memory AnkiConnect the characterization tests run against (tests/fake_anki.py)."""

import json
import time

import pytest

import anki_connect
import exec_cards
from fake_anki import DUPLICATE, FIRST_ID, STEP, FakeAnki

CELL = "exec-cell-v1"
DECK = "Boot Camp::Interview::Coding"


def ask(fake, action, **params):
    reply = fake.request(action, params)
    assert reply["error"] is None, reply["error"]
    return reply["result"]


@pytest.fixture
def fake():
    f = FakeAnki()
    f.a = f.add_note(CELL, DECK, {"Front": "<b>two sum</b>", "Source": "arrays/01"}, tags=["exec::cell", "nb::arrays/01"])
    f.b = f.add_note(CELL, DECK, {"Front": "sliding window"}, tags=["exec::cell", "nb::arrays/02::part"])
    f.c = f.add_note(CELL, "Boot Camp::Math", {"Front": "a proof"}, tags=["exec::math"], suspended=True)
    f.d = f.add_note("exec-python-v1", "Boot Camp", {"Front": "x[::-1]"}, tags=["Rating::3"])
    return f


def cid(fake, nid):
    return fake.notes[nid]["cards"][0]


def find(fake, query):
    return ask(fake, "findCards", query=query)


def test_ids_are_counters_and_notes_and_cards_never_share_one(fake):
    assert (fake.a, cid(fake, fake.a), fake.b) == (FIRST_ID, FIRST_ID + 1, FIRST_ID + 2)
    assert ask(fake, "deckNames") == ["Boot Camp", "Boot Camp::Interview", DECK, "Boot Camp::Math", "Default"]


def test_search_terms(fake):
    a, b, c, d = (cid(fake, n) for n in (fake.a, fake.b, fake.c, fake.d))
    assert find(fake, 'deck:"Boot Camp"') == [a, b, c, d]                  # a deck takes in its children
    assert find(fake, f'"deck:{DECK}" note:{CELL}') == [a, b]
    assert find(fake, '"deck:Boot Camp*" -deck:"boot camp::math"') == [a, b, d]
    assert find(fake, "tag:nb::arrays/02") == [b]                         # and a tag its child tags
    assert find(fake, "tag:nb::arrays/0") == []
    assert find(fake, "tag:NB::* -tag:nb::arrays/01") == [b]
    assert find(fake, "tag:rating::3 OR tag:exec::math") == [c, d]
    assert find(fake, "tag:exec::cell (two or proof)") == [a]             # plain text, any field
    assert find(fake, "-(tag:exec::cell or note:exec-python-v1)") == [c]
    assert find(fake, "is:new") == [a, b, c, d]                           # suspended new cards too, as in Anki
    assert find(fake, "is:suspended") == [c]
    assert find(fake, f"cid:{a},{d}") == [a, d]
    assert ask(fake, "findNotes", query=f"nid:{fake.b} or is:suspended") == [fake.b, fake.c]


def test_an_unsupported_term_or_action_raises_and_is_noted():
    fake = FakeAnki()
    with pytest.raises(NotImplementedError, match="rated:1"):
        fake.request("findCards", {"query": "deck:x rated:1"})
    with pytest.raises(NotImplementedError, match="is:buried"):
        fake.request("findCards", {"query": "is:buried"})
    with pytest.raises(NotImplementedError, match="sync"):
        fake.request("sync")
    with pytest.raises(NotImplementedError, match="bogus"):
        fake.request("findCards", {"query": "x", "bogus": 1})
    assert len(fake.unsupported) == 4


def test_a_new_card_takes_a_ten_minute_step_then_graduates(fake):
    a = cid(fake, fake.a)
    assert ask(fake, "cardsInfo", cards=[a])[0]["nextReviews"] == ["<10m", "<10m", "<10m", "4d"]
    assert ask(fake, "answerCards", answers=[{"cardId": a, "ease": 3}, {"cardId": 42, "ease": 3}]) == [True, False]
    (info,) = ask(fake, "cardsInfo", cards=[a])
    assert (info["type"], info["queue"], info["due"]) == (1, 1, int(fake.now) + STEP)
    assert find(fake, "is:learn is:due") == [a]                           # within Anki's 20-minute learn-ahead
    assert find(fake, "introduced:1") == [a] and find(fake, "-is:new") == [a]
    assert ask(fake, "getIntervals", cards=[a]) == [-STEP]
    fake.advance(STEP)
    fake.review(a, 3)
    (info,) = ask(fake, "cardsInfo", cards=[a])
    assert (info["type"], info["queue"], info["interval"], info["due"]) == (2, 2, 1, fake.today() + 1)
    assert find(fake, "is:due") == [] and find(fake, "prop:due=1") == [a] and find(fake, "-is:new prop:ivl<7") == [a]


def test_review_intervals_lapses_and_the_log(fake):
    a = cid(fake, fake.a)
    fake.review(a, 4)                                   # Easy: straight to 4 days
    fake.advance(4 * 86400)
    assert find(fake, "is:due") == [a]
    fake.review(a, 3)
    assert fake.cards[a]["ivl"] == 10 and find(fake, "prop:ivl>=7") == [a]
    fake.advance(10 * 86400)
    fake.review(a, 1)
    assert (fake.cards[a]["type"], fake.cards[a]["queue"], fake.cards[a]["ivl"], fake.cards[a]["lapses"]) == (3, 1, 5, 1)
    assert find(fake, "is:review is:learn") == [a]
    fake.advance(STEP)
    fake.review(a, 3)
    assert (fake.cards[a]["type"], fake.cards[a]["ivl"]) == (2, 5)
    rows = ask(fake, "getReviewsOfCards", cards=[a])[str(a)]
    assert [(r["ease"], r["ivl"], r["lastIvl"], r["type"]) for r in rows] == [(4, 4, 0, 0), (3, 10, 4, 1), (1, -STEP, 10, 1), (3, 5, -STEP, 2)]
    assert rows[0]["id"] == int(1_798_000_000.0 * 1000)
    raw = ask(fake, "cardReviews", deck=DECK, startID=rows[1]["id"])
    assert [r[:2] for r in raw] == [[rows[2]["id"], a], [rows[3]["id"], a]] and len(raw[0]) == 9
    assert ask(fake, "cardReviews", deck="Boot Camp", startID=0) == []    # its own deck only, as AnkiConnect
    assert find(fake, "introduced:1") == []                                 # first answered two weeks ago


def test_suspend_and_unsuspend_restore_the_queue(fake):
    a = cid(fake, fake.a)
    fake.review(a, 4)
    ask(fake, "suspend", cards=[a])
    assert find(fake, "is:suspended") == [a, cid(fake, fake.c)] and fake.cards[a]["queue"] == -1
    ask(fake, "unsuspend", cards=[a, cid(fake, fake.c)])
    assert (fake.cards[a]["queue"], fake.cards[cid(fake, fake.c)]["queue"]) == (2, 0)


def test_duplicates_are_refused_as_anki_does(fake):
    same = {"deckName": "Boot Camp::Math", "modelName": CELL, "fields": {"Front": "two sum"}}   # HTML aside, the same first field
    other_type = {**same, "modelName": "exec-python-v1"}
    fresh = {**same, "fields": {"Front": "new one"}}
    no_deck = {**fresh, "deckName": "Nowhere"}
    verdicts = ask(fake, "canAddNotesWithErrorDetail", notes=[same, other_type, fresh, no_deck])
    assert verdicts == [{"canAdd": False, "error": DUPLICATE}, {"canAdd": True}, {"canAdd": True},
                        {"canAdd": False, "error": "deck was not found: Nowhere"}]
    before = fake.snapshot()
    reply = fake.request("addNotes", {"notes": [fresh, same]})
    assert reply["result"] is None and DUPLICATE in reply["error"] and fake.snapshot() == before   # nothing added
    ids = ask(fake, "addNotes", notes=[fresh, other_type])
    assert ask(fake, "notesInfo", notes=ids + [7])[0]["fields"]["Front"] == {"value": "new one", "order": 0}
    assert ask(fake, "notesInfo", notes=[7]) == [{}]


def test_edits_tags_and_models(fake):
    ask(fake, "updateNoteFields", note={"id": fake.a, "fields": {"Front": "edited", "Nope": "x"}})
    ask(fake, "addTags", notes=[fake.a], tags="ex::two-sum EXEC::CELL")
    ask(fake, "removeTags", notes=[fake.a], tags="NB::ARRAYS/01")
    (n,) = ask(fake, "notesInfo", notes=[fake.a])
    assert n["fields"]["Front"]["value"] == "edited" and n["tags"] == ["ex::two-sum", "exec::cell"]
    assert "rating::3" in [t.lower() for t in ask(fake, "getTags")]
    ask(fake, "modelFieldAdd", modelName=CELL, fieldName="Variants", index=1)
    assert ask(fake, "modelFieldNames", modelName=CELL) == ["Front", "Variants", "Source"]
    assert ask(fake, "cardsInfo", cards=[cid(fake, fake.a)])[0]["fields"]["Source"] == {"value": "arrays/01", "order": 2}
    assert fake.request("modelStyling", {"modelName": "missing"})["error"] == "model was not found: missing"


def test_snapshot_round_trip_and_determinism(fake):
    def run(f):
        f.add_note(CELL, DECK, {"Front": "q"})
        f.request("answerCards", {"answers": [{"cardId": FIRST_ID + 1, "ease": 1}]})
        f.advance(90)
        f.review(FIRST_ID + 1, 3)
        return json.dumps(f.snapshot(), sort_keys=True)

    assert run(FakeAnki()) == run(FakeAnki())
    copy = FakeAnki(0).load(fake.snapshot())
    assert copy.snapshot() == fake.snapshot()
    assert find(copy, "tag:nb::*") == find(fake, "tag:nb::*")
    fake.review(cid(fake, fake.a), 3)
    assert copy.snapshot() != fake.snapshot()                            # the copy is independent


def test_install_replaces_the_wire_and_the_clock(fake, monkeypatch):
    fake.install(monkeypatch)
    assert exec_cards.anki("version") == 6 and anki_connect.pin() == "fake://anki"
    assert time.time() == fake.now
    assert exec_cards.due_now(f'"deck:{DECK}"') == []
    assert exec_cards.new_ids(f'"deck:{DECK}" note:{CELL}') == [cid(fake, fake.a), cid(fake, fake.b)]
    assert fake.calls[0] == ("version", {})
    with pytest.raises(RuntimeError, match="model was not found"):
        exec_cards.anki("modelFieldNames", modelName="nope")
