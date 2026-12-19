"""tools/anki_connect.py: the remote Anki first when ANKI_URL names it (with its key), then this machine's;
or this machine's first and ANKI_FALLBACK_URL after it. Never a grade twice."""
import urllib.error

import pytest

import anki_connect

FALLBACK = "https://anki.example.test"
PIN = anki_connect.pin      # the real one: conftest makes a drill's start pin nothing


class FakeAnkis:
    """Each url is up (answers), down (connection refused), or hangs (times out)."""

    def __init__(self, **state):
        self.state = state                       # "local" / "fallback" -> "up" | "down" | "hang"
        self.calls = []                          # (which, action, key)

    def post(self, url, key, action, params, timeout):
        which = "fallback" if url == FALLBACK else "local"
        self.calls.append((which, action, key))
        s = self.state[which]
        if s == "down":
            raise urllib.error.URLError(ConnectionRefusedError(61, "Connection refused"))
        if s == "hang":
            raise urllib.error.URLError(TimeoutError("timed out"))
        if which == "fallback" and key != "k":
            return {"result": None, "error": "valid api key must be provided"}
        return {"result": f"{action}@{which}", "error": None}

    def sent(self, action):
        return [(w, k) for w, a, k in self.calls if a == action]


@pytest.fixture
def ankis(monkeypatch):
    def make(**state):
        fake = FakeAnkis(**state)
        monkeypatch.setattr(anki_connect, "_post", fake.post)
        return fake
    return make


@pytest.fixture
def primary(monkeypatch):
    monkeypatch.setenv("ANKI_URL", FALLBACK)
    monkeypatch.setenv("ANKI_API_KEY", "k")


@pytest.fixture
def fallback(monkeypatch):
    monkeypatch.setenv("ANKI_FALLBACK_URL", FALLBACK)
    monkeypatch.setenv("ANKI_API_KEY", "k")


def test_local_anki_is_used_without_a_key(ankis, fallback):
    fake = ankis(local="up", fallback="up")
    assert anki_connect.request("findCards", {"query": "x"})["result"] == "findCards@local"
    assert fake.sent("findCards") == [("local", None)]


def test_fallback_gets_the_key_when_local_is_closed(ankis, fallback):
    fake = ankis(local="down", fallback="up")
    assert anki_connect.request("answerCards", {"answers": []})["result"] == "answerCards@fallback"
    assert fake.sent("answerCards") == [("fallback", "k")]


def test_without_a_fallback_only_localhost_is_tried(ankis):
    fake = ankis(local="down", fallback="up")
    with pytest.raises(OSError):
        anki_connect.request("deckNames")
    assert {w for w, _, _ in fake.calls} == {"local"}


def test_both_down_raises_an_oserror(ankis, fallback):
    ankis(local="down", fallback="down")
    with pytest.raises(OSError):
        anki_connect.request("deckNames")


def test_switches_when_the_chosen_anki_closes(ankis, fallback):
    fake = ankis(local="up", fallback="up")
    anki_connect.request("deckNames")
    fake.state["local"] = "down"                 # the Mac's Anki is quit mid-drill
    assert anki_connect.request("answerCards", {"answers": []})["result"] == "answerCards@fallback"


def test_a_timeout_is_raised_not_sent_again_elsewhere(ankis, fallback):
    fake = ankis(local="up", fallback="up")
    anki_connect.request("deckNames")
    fake.state["local"] = "hang"
    with pytest.raises(OSError):
        anki_connect.request("answerCards", {"answers": [1]})
    assert fake.sent("answerCards") == [("local", None)]


def test_local_is_preferred_again_once_it_is_back(ankis, fallback, monkeypatch):
    fake = ankis(local="down", fallback="up")
    anki_connect.request("deckNames")
    fake.state["local"] = "up"
    monkeypatch.setattr(anki_connect, "_checked", anki_connect._checked - anki_connect.RECHECK - 1)
    assert anki_connect.request("deckNames")["result"] == "deckNames@local"


def test_a_fallback_that_refuses_our_key_is_not_chosen(ankis, monkeypatch):
    monkeypatch.setenv("ANKI_FALLBACK_URL", FALLBACK)
    monkeypatch.setenv("ANKI_API_KEY", "wrong")
    ankis(local="down", fallback="up")
    with pytest.raises(OSError):
        anki_connect.request("deckNames")


def test_the_primary_is_used_first_with_its_key(ankis, primary):
    fake = ankis(local="up", fallback="up")
    assert anki_connect.request("answerCards", {"answers": []})["result"] == "answerCards@fallback"
    assert fake.sent("answerCards") == [("fallback", "k")]


def test_this_machine_when_the_primary_is_down(ankis, primary):
    fake = ankis(local="up", fallback="down")
    assert anki_connect.request("answerCards", {"answers": []})["result"] == "answerCards@local"
    assert fake.sent("answerCards") == [("local", None)]


def test_a_primary_timeout_is_raised_not_sent_to_this_machine(ankis, primary):
    fake = ankis(local="up", fallback="up")
    anki_connect.request("deckNames")
    fake.state["fallback"] = "hang"
    with pytest.raises(OSError):
        anki_connect.request("answerCards", {"answers": [1]})
    assert fake.sent("answerCards") == [("fallback", "k")]


def test_the_primary_is_preferred_again_once_it_is_back(ankis, primary, monkeypatch):
    fake = ankis(local="up", fallback="down")
    anki_connect.request("deckNames")
    fake.state["fallback"] = "up"
    monkeypatch.setattr(anki_connect, "_checked", anki_connect._checked - anki_connect.RECHECK - 1)
    assert anki_connect.request("deckNames")["result"] == "deckNames@fallback"


def test_the_tools_go_through_it(monkeypatch):
    import card_load
    import exec_cards
    import missed_cards
    seen = []
    monkeypatch.setattr(anki_connect, "request", lambda a, p=None, timeout=None: seen.append(a) or {"result": 1, "error": None})
    assert exec_cards.anki("a") == card_load.anki("b") == missed_cards.anki("c") == 1
    assert seen == ["a", "b", "c"]


# A drill session stays on the Anki it started on (card-code sweep, Dec 18).


def test_a_pinned_session_never_moves_to_the_primary_when_it_comes_back(ankis, primary, monkeypatch):
    fake = ankis(local="up", fallback="down")
    assert PIN() == "http://127.0.0.1:9"     # this machine's, in tests
    fake.state["fallback"] = "up"
    monkeypatch.setattr(anki_connect, "_checked", anki_connect._checked - anki_connect.RECHECK - 1)
    assert anki_connect.request("answerCards", {"answers": []})["result"] == "answerCards@local"


def test_a_pinned_session_never_falls_back_when_its_anki_stops(ankis, primary):
    fake = ankis(local="up", fallback="up")
    assert PIN() == FALLBACK
    fake.state["fallback"] = "down"
    with pytest.raises(urllib.error.URLError, match="this drill started on"):
        anki_connect.request("answerCards", {"answers": [1]})
    assert fake.sent("answerCards") == [("fallback", "k")]


def test_pinning_again_chooses_again(ankis, primary):
    fake = ankis(local="up", fallback="down")
    PIN()
    fake.state["fallback"] = "up"
    assert PIN() == FALLBACK


def test_the_probe_waits_out_a_sync(ankis):
    assert anki_connect.PROBE_TIMEOUT >= 15     # lefford's AnkiWeb sync holds AnkiConnect for seconds


def test_start_pins_the_session(monkeypatch):
    import cell_cards
    pinned = []
    monkeypatch.setattr(anki_connect, "pin", lambda: pinned.append(1) or "local")
    monkeypatch.setattr(cell_cards, "due_cell_cards", lambda new=0, deck=None: [])
    monkeypatch.setattr(cell_cards.exec_cards, "anki", lambda action, **p: [])
    cell_cards.start()
    assert pinned == [1]


def test_the_terminal_drill_pins_too(monkeypatch):
    import exec_cards
    pinned = []
    monkeypatch.setattr(anki_connect, "pin", lambda: pinned.append(1) or "local")
    monkeypatch.setattr(exec_cards, "due_cards", lambda new=0: [])
    monkeypatch.setattr(exec_cards, "anki", lambda action, **p: [])
    exec_cards.drill(kinds=["code"])
    assert pinned == [1]
