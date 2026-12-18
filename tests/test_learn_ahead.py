"""Learning cards are shown only when they are due now, not within Anki's 20-minute learn-ahead
(engine review, Dec 18: 230 early graduations from a rerun showing a 10-minute step at once)."""

import time

import pytest

import cell_cards
import drill_core
import exec_cards
import lean_cards
import math_cards
import rust_cards
import shader_cards

FIELDS = {name: {"value": ""} for name in (
    "Front", "Setup", "Answer", "Compare", "Notes", "Variants", "Solution", "Tests",
    "Kind", "Context", "Goal", "Target", "After", "Source")}
LATER, NOW_DUE, REVIEW = 1, 2, 3
MATH_DUE = math_cards.MathKind.due     # the real one: conftest replaces it for every test


class FakeAnki:
    """Card 1 is in learning, due in 8 minutes (Anki's is:due still matches it); card 2 is in
    learning and due a minute ago; card 3 is a review card due today."""

    def __init__(self):
        now = time.time()
        self.info = {
            LATER: {"queue": 1, "due": int(now + 480)},
            NOW_DUE: {"queue": 1, "due": int(now - 60)},
            REVIEW: {"queue": 2, "due": 1200},
        }
        self.calls = []

    def __call__(self, action, **params):
        self.calls.append((action, params))
        if action == "findCards":
            return [LATER, NOW_DUE, REVIEW] if "is:due" in params["query"] else []
        if action == "cardsInfo":
            return [{"cardId": c, "note": 100 + c, "fields": dict(FIELDS), **self.info[c]} for c in params["cards"]]
        if action == "notesInfo":
            return [{"noteId": n, "tags": []} for n in params["notes"]]
        raise AssertionError(f"unexpected {action}")


@pytest.fixture
def anki(monkeypatch):
    fake = FakeAnki()
    monkeypatch.setattr(exec_cards, "anki", fake)
    return fake


def test_due_now_drops_a_learning_card_inside_the_learn_ahead(anki):
    assert exec_cards.due_now("note:x") == [NOW_DUE, REVIEW]


@pytest.mark.parametrize("due", [
    lambda: exec_cards.due_cards(),
    lambda: lean_cards.due_lean_cards(),
    lambda: cell_cards.due_cell_cards(),
    lambda: MATH_DUE(math_cards.MathKind()),
    lambda: rust_cards.RustKind().due(),
    lambda: shader_cards.ShaderKind().due(),
], ids=["code", "lean", "cell", "math", "rust", "shader"])
def test_every_kind_leaves_an_early_learning_card_for_later(anki, due):
    assert [c.card_id for c in due()] == [NOW_DUE, REVIEW]


def test_a_card_that_stopped_being_due_is_not_shown(anki, capsys):
    """Re-checked just before it is shown: a card graded since the queue was built waits."""
    kind = drill_core.Kind()
    kind.key = "code"

    class C:
        def __init__(self, i):
            self.card_id = i
    s = drill_core.Session([(kind, C(LATER)), (kind, C(REVIEW))])
    r = s.next()
    assert r.card.card_id == REVIEW
    assert "isn't due yet" in capsys.readouterr().out


def test_a_card_is_shown_when_its_due_time_cannot_be_read(monkeypatch):
    def down(action, **params):
        raise OSError("closed")
    monkeypatch.setattr(exec_cards, "anki", down)
    kind = drill_core.Kind()

    class C:
        card_id = 7
    assert drill_core.Session([(kind, C())]).next().card.card_id == 7
