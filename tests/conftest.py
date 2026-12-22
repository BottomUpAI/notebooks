import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))   # so `arrays.ex01_traversal` imports

import pytest


@pytest.fixture(autouse=True)
def _card_times_to_tmp(tmp_path, monkeypatch):
    """Drill tests grade cards; keep those lines out of the real drill/card-times.jsonl."""
    import card_times
    monkeypatch.setattr(card_times, "LOG", tmp_path / "card-times.jsonl")
    monkeypatch.setattr(card_times, "SKIPS", tmp_path / "skips.jsonl")     # nor the private log of skips
    import card_ticks
    monkeypatch.setattr(card_ticks, "ROOT", tmp_path)     # and never tick a real day file
    import family_log
    monkeypatch.setattr(family_log, "LOG", tmp_path / "family-reviews.jsonl")   # nor write the private family log
    import teach
    monkeypatch.setattr(teach, "_attempts_log", lambda: tmp_path / "whole-problems.jsonl")   # nor the private attempts log
    import ask
    monkeypatch.setattr(ask, "_log", lambda: tmp_path / "notebook-questions.jsonl")   # nor the private log of questions
    ask._EARLIER.clear()
    import lesson
    monkeypatch.setattr(lesson, "_runs_log", lambda: tmp_path / "check-runs.jsonl")   # nor the private log of check runs
    card_times._shown.clear()
    card_times._misses.clear()
    card_times._facts.clear()


@pytest.fixture(autouse=True)
def _no_lean_run_for_references(monkeypatch):
    """The reference shown after a pass runs the card's proof through Lean; tests show the bare answer
    unless they ask for the transcript (tests/test_lean_cards.py)."""
    import lean_cards
    monkeypatch.setattr(lean_cards, "reference_trace", lambda card: None)


@pytest.fixture(autouse=True)
def _no_lean_cards_from_anki(monkeypatch):
    """The terminal drill asks Anki for Lean cards; tests that want some patch this again."""
    try:
        import exec_cards
    except ImportError:
        return
    monkeypatch.setattr(exec_cards, "_interval", lambda card: None)   # nor ask Anki when a graded card is next due
    monkeypatch.setattr(exec_cards, "next_due", lambda card, ease: "")   # nor when it would be, before the grade goes
    monkeypatch.setattr(exec_cards, "due_lean_cards", lambda new=0: [], raising=False)


@pytest.fixture(autouse=True)
def _no_card_counts_from_anki(monkeypatch):
    """The today page asks Anki for card counts; tests that want some pass their own `fetch`."""
    import progress

    def closed():
        raise OSError("Anki is not asked in tests")
    monkeypatch.setattr(progress, "_fetch", closed)
    import notebook_cards

    def closed_too(keys):
        raise OSError("Anki is not asked in tests")
    monkeypatch.setattr(notebook_cards, "_fetch", closed_too)


@pytest.fixture(autouse=True)
def _no_claude_calls(monkeypatch):
    """No test reaches the API: without a client of its own, an explanation or an answer finds no key."""
    import explainer
    monkeypatch.setattr(explainer, "has_key", lambda: False)


@pytest.fixture(autouse=True)
def _no_math_cards_from_anki(monkeypatch):
    """The terminal drill runs the math kind too; without Anki, none are due."""
    try:
        import math_cards
    except ImportError:
        return
    monkeypatch.setattr(math_cards.MathKind, "due", lambda self, new=0: [])


@pytest.fixture(autouse=True)
def _anki_connect_local_only(monkeypatch):
    """Where Anki is comes from the private .env in real use. Tests never reach a real Anki: the local
    address is a closed port and there is no fallback unless a test sets one."""
    import anki_connect
    monkeypatch.setattr(anki_connect, "_load_env", lambda: None)
    monkeypatch.setenv("ANKI_LOCAL_URL", "http://127.0.0.1:9")
    for name in ("ANKI_URL", "ANKI_FALLBACK_URL", "ANKI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(anki_connect, "_current", None)
    monkeypatch.setattr(anki_connect, "_checked", 0.0)
    monkeypatch.setattr(anki_connect, "_pinned", None)
    monkeypatch.setattr(anki_connect, "pin", lambda: "http://127.0.0.1:9")   # a drill's start pins nothing in tests


@pytest.fixture(autouse=True)
def _fresh_cell_session(monkeypatch):
    """start() settles the session it replaces; each test starts with none of an earlier test's grades."""
    import cell_cards
    monkeypatch.setattr(cell_cards, "SESSION", cell_cards.Session([]))


@pytest.fixture(autouse=True)
def _no_schedule_counts_from_anki(monkeypatch):
    """The today page asks Anki for the notebooks' card counts (tools/schedule.py); tests pass their own plan."""
    import today

    def closed():
        raise OSError("Anki is not asked in tests")
    monkeypatch.setattr(today, "_counts", closed)
