from types import SimpleNamespace

import pytest

import cell_cards
import exec_cards as ec
import explainer
from claude_client import GraderError

from test_exec_cards import run_drill
from test_cell_cards import RIGHT, WRONG, card as cell_card, recorder, sent  # noqa: F401 (fixtures)


@pytest.fixture
def asked(monkeypatch):
    """Record every explanation request instead of calling Claude."""
    calls = []

    def fake(kind, front, answer, notes="", attempt="", setup="", followups=()):
        calls.append(SimpleNamespace(kind=kind, front=front, answer=answer, attempt=attempt, setup=setup,
                                     followups=followups))
        return "Plain words.\n\nOne idea to keep."

    monkeypatch.setattr(explainer, "explain", fake)
    return calls


# ---------- The call ----------

class FakeClient:
    def __init__(self, text="Here is why."):
        self.seen = {}
        self.messages = self
        self.text = text

    def create(self, **kw):
        self.seen = kw
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.text)], stop_reason="end_turn")


def test_explain_sends_card_attempt_and_kind_rule():
    c = FakeClient()
    out = explainer.explain("dsa", "Write f.", "def f(): ...", "a note", "my try", "xs = [1]", client=c)
    assert out == "Here is why."
    msg = c.seen["messages"][0]["content"]
    assert "Write f." in msg and "my try" in msg and "xs = [1]" in msg and "a note" in msg
    assert "Never trace the code" in c.seen["system"]


def test_explain_without_attempt_says_so():
    c = FakeClient()
    explainer.explain("code", "Trace.", "einsum(m, 'i i ->')", client=c)
    assert "didn't attempt" in c.seen["messages"][0]["content"]


def test_empty_reply_is_an_error():
    with pytest.raises(GraderError):
        explainer.explain("code", "q", "a", client=FakeClient(text="  "))


def test_show_reports_failure_and_carries_on(capsys):
    def broken(*a):
        raise GraderError("no key")
    explainer.show("code", "q", "a", explainer=broken)
    assert "Couldn't explain (no key)" in capsys.readouterr().out


RIGHT_CODE = 'repeat(img, "c h w -> c h (repeat w)", repeat=2)'
WRONG_CODE = 'repeat(img, "c h w -> c h (w repeat)", repeat=2)'


@pytest.fixture(autouse=True)
def cleared(monkeypatch):
    """Count screen clears instead of wiping the test output."""
    n = []
    monkeypatch.setattr(explainer, "clear", lambda: n.append(1))
    return n


# ---------- Code cards ----------

def test_code_relearn_loops_until_right_with_followups(monkeypatch, asked, cleared, capsys):
    sent = run_drill(monkeypatch, ["nope(img)", "??", "", WRONG_CODE, "", RIGHT_CODE])
    assert sent == [{"cardId": 42, "ease": ec.AGAIN}]
    assert asked[0].kind == "code" and asked[0].attempt == "nope(img)" and asked[0].followups == ()
    (said, attempt, result), = asked[1].followups
    assert said == "Plain words.\n\nOne idea to keep." and attempt == WRONG_CODE and "wrong places" in result
    assert len(cleared) == 2
    out = capsys.readouterr().out
    assert "From memory now" in out and "back in your head" in out


def test_code_relearn_skip_moves_on(monkeypatch, asked):
    sent = run_drill(monkeypatch, ["??", "", ":skip"])
    assert sent == [{"cardId": 42, "ease": ec.AGAIN}] and len(asked) == 1


def test_code_relearn_q_quits_with_again_sent(monkeypatch, asked, capsys):
    sent = run_drill(monkeypatch, ["??", "", "q"])
    assert sent == [{"cardId": 42, "ease": ec.AGAIN}]
    assert "Done:" in capsys.readouterr().out


def test_code_single_question_does_not_explain(monkeypatch, asked):
    run_drill(monkeypatch, ["?", 'repeat(img, "c h w -> c h (repeat w)", repeat=2)'])   # shown, then typed out
    assert asked == []


def test_failed_explanation_skips_the_loop(monkeypatch, capsys):
    def broken(*a, **kw):
        raise GraderError("no key")
    monkeypatch.setattr(explainer, "explain", broken)
    sent = run_drill(monkeypatch, ["??"])
    assert sent == [{"cardId": 42, "ease": ec.AGAIN}]
    assert "Couldn't explain" in capsys.readouterr().out


# ---------- DSA cell cards ----------

def test_eli5_before_passing_is_again(recorder, sent, asked, capsys):
    s = cell_cards.Session([cell_card()])
    s.next_card()
    s.submit(WRONG)
    s.eli5()
    s.finish()
    assert sent == [(42, 1)] and asked[0].kind == "dsa" and asked[0].attempt == WRONG
    assert "Reference:" in capsys.readouterr().out


def test_eli5_after_passing_keeps_grade(recorder, sent, asked):
    s = cell_cards.Session([cell_card()])
    s.next_card()
    s.submit(RIGHT)
    s.eli5()
    s.finish()
    assert sent == [(42, 3)] and asked[0].attempt == RIGHT


def test_eli5_relearn_followup_then_pass(recorder, sent, asked, capsys):
    s = cell_cards.Session([cell_card()])
    s.next_card()
    s.eli5()
    s.submit(WRONG)
    assert len(asked) == 2 and asked[1].followups[0][1] == WRONG
    s.submit(RIGHT)
    s.finish()
    out = capsys.readouterr().out
    assert sent == [(42, 1)] and "back in your head" in out and not s.relearning


def test_eli5_after_pass_does_not_relearn(recorder, sent, asked):
    s = cell_cards.Session([cell_card()])
    s.next_card()
    s.submit(RIGHT)
    s.eli5()
    assert not s.relearning


def test_eli5_without_card_is_harmless(recorder, asked, capsys):
    cell_cards.Session([]).eli5()
    assert asked == [] and "No card" in capsys.readouterr().out


def test_missing_sdk_is_reported_not_fatal(monkeypatch, capsys):
    import builtins
    real = builtins.__import__

    def no_anthropic(name, *a, **kw):
        if name == "anthropic":
            raise ImportError(name)
        return real(name, *a, **kw)

    monkeypatch.setattr(builtins, "__import__", no_anthropic)
    explainer.show("code", "q", "a")
    assert "isn't installed" in capsys.readouterr().out

