import json
from pathlib import Path

import pytest

pytest.importorskip("numpy")

import add_code_cards
import exec_cards

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["Front", "Setup", "Answer", "Compare", "Notes", "Source", "Variants"]
VARIANT = {"front": "`ys: (4,)`. Its **largest** entry.", "setup": "import numpy as np\nys = np.arange(4)",
           "answer": "ys.max()", "alts": ["np.max(ys)", "ys[-1]"], "compare": ""}


class Anki:
    """AnkiConnect, faked: it records what is added and answers the adder's read-only questions."""

    def __init__(self, fields=FIELDS, fronts=()):
        self.fields, self.fronts = list(fields), list(fronts)
        self.added, self.decks, self.queries = [], [], []

    def __call__(self, action, **params):
        if action == "modelFieldNames":
            assert params == {"modelName": "exec-python-v1"}
            return self.fields
        if action == "findNotes":
            self.queries.append(params["query"])
            return list(range(len(self.fronts)))
        if action == "notesInfo":
            return [{"noteId": i, "fields": {"Front": {"value": self.fronts[i]}}} for i in params["notes"]]
        if action == "createDeck":
            self.decks.append(params["deck"])
            return 1
        if action == "addNotes":
            self.added += params["notes"]
            return [1] * len(params["notes"])
        raise AssertionError(f"unexpected {action}")


@pytest.fixture
def anki(monkeypatch):
    a = Anki()
    monkeypatch.setattr(exec_cards, "anki", a)
    return a


def draft(**kw):
    d = dict(front="`xs: (3,)`. Entries **below** 2, as a mask.", setup="import numpy as np\nxs = np.arange(3)",
             answer="xs < 2", alts=["2 > xs"], compare="", notes="A comparison gives a *mask*.", nb="tensors/01")
    d.update(kw)
    return d


def cards_file(tmp_path, cards):
    p = tmp_path / "cards01.json"
    p.write_text(json.dumps(cards))
    return str(p)


def run(tmp_path, cards, *args):
    return add_code_cards.main([cards_file(tmp_path, cards), *args])


def test_a_card_is_added_with_its_fields_encoded_and_its_tags(tmp_path, anki, capsys):
    assert run(tmp_path, [draft(tags=["topic::indexing"], source="A <a href='x'>source</a>.")]) == 0
    (note,) = anki.added
    assert note["modelName"] == "exec-python-v1" and note["deckName"] == "Boot Camp::Tensors"
    assert anki.decks == ["Boot Camp::Tensors"]
    assert note["fields"] == {
        "Front": "<code>xs: (3,)</code>. Entries <b>below</b> 2, as a mask.",
        "Setup": "import numpy as np<br>xs = np.arange(3)",
        "Answer": "xs &lt; 2",
        "Compare": "",
        "Notes": "A comparison gives a <i>mask</i>.",
        "Source": "A <a href='x'>source</a>.",
        "Variants": "",
    }
    assert set(note["tags"]) == {"exec::python", "nb::tensors/01", "topic::indexing"}
    assert "Added 1 of 1" in capsys.readouterr().out


def test_what_is_stored_reads_back_as_the_card_drafted(tmp_path, anki, monkeypatch):
    assert run(tmp_path, [draft(variants=[VARIANT], compare="Allclose")]) == 0
    fields = {k: {"value": v} for k, v in anki.added[0]["fields"].items()}
    monkeypatch.setattr(exec_cards, "anki", lambda action, **p: [7] if action == "findCards" else
                        [{"cardId": 7, "fields": fields}])
    (c,) = exec_cards.due_cards()
    assert (c.setup, c.answer, c.compare) == ("import numpy as np\nxs = np.arange(3)", "xs < 2", "allclose")
    assert c.front == "xs: (3,). Entries below 2, as a mask."
    assert c.variants == [VARIANT]


def test_a_card_with_no_nb_refuses_the_whole_file(tmp_path, anki, capsys):
    for missing in ({"nb": ""}, {"nb": None}):
        assert run(tmp_path, [draft(), draft(front="Another.", **missing)]) != 0
    d = draft(front="Another.")
    del d["nb"]
    assert run(tmp_path, [draft(), d]) != 0
    out = capsys.readouterr().out
    assert anki.added == [] and anki.decks == []
    assert "no nb" in out and "Another." in out and "Nothing added" in out


def test_a_setup_or_answer_that_does_not_run_refuses_the_whole_file(tmp_path, anki, capsys):
    broken = [draft(answer="nope(xs)"), draft(setup="xs = undefined"),
              draft(variants=[{**VARIANT, "answer": "zs.max()"}]), draft(variants=[{**VARIANT, "setup": "1 / 0"}])]
    for d in broken:
        assert run(tmp_path, [draft(front="Fine."), d]) != 0
        out = capsys.readouterr().out
        assert "doesn't run" in out and "Nothing added" in out
    assert "variant 1" in out
    assert anki.added == []


def test_an_alt_must_give_the_answers_value_under_the_cards_compare_mode(tmp_path, anki, capsys):
    assert run(tmp_path, [draft(alts=["xs <= 2"])]) != 0
    assert "xs <= 2" in capsys.readouterr().out
    assert run(tmp_path, [draft(alts=["nope"])]) != 0
    assert run(tmp_path, [draft(variants=[{**VARIANT, "alts": ["ys.min()"]}])]) != 0
    assert "ys.min()" in capsys.readouterr().out
    thirds = dict(setup="", answer="1 / 3", alts=["0.33333333333"])
    assert run(tmp_path, [draft(**thirds)]) != 0                    # exact by default
    assert anki.added == []
    assert run(tmp_path, [draft(**thirds, compare="allclose")]) == 0
    assert run(tmp_path, [draft(front="Other.", variants=[{**VARIANT, **thirds, "compare": "allclose"}])]) == 0
    assert len(anki.added) == 2


def test_variants_are_stored_as_json_and_refused_when_the_field_is_missing(tmp_path, anki, monkeypatch, capsys):
    assert run(tmp_path, [draft(variants=[VARIANT])]) == 0
    stored = anki.added[0]["fields"]["Variants"]
    assert "<" not in stored.replace("<br>", "") and json.loads(exec_cards.decode(stored)) == [VARIANT]

    old = Anki(fields=FIELDS[:-1])
    monkeypatch.setattr(exec_cards, "anki", old)
    capsys.readouterr()
    assert run(tmp_path, [draft(), draft(front="Other.", variants=[VARIANT])]) != 0
    out = capsys.readouterr().out
    assert old.added == [] and old.decks == []
    assert 'Anki > Tools > Manage Note Types > exec-python-v1 > Fields > Add "Variants"' in out
    assert run(tmp_path, [draft()]) == 0                             # no variants: the old note type will do
    assert "Variants" not in old.added[0]["fields"]


def test_dry_run_prints_a_line_per_card_and_touches_nothing(tmp_path, anki, capsys):
    cards = [draft(), draft(front="Its `largest`.", answer="xs.max()", alts=[], variants=[VARIANT, VARIANT])]
    assert run(tmp_path, cards, "--dry-run") == 0
    out = capsys.readouterr().out.splitlines()
    assert anki.added == [] and anki.decks == []
    assert len(out) == 3
    assert "tensors/01" in out[0] and "xs: (3,). Entries below 2, as a mask." in out[0] and "1 alt" in out[0]
    assert "2 variants" in out[1]
    assert "Dry run" in out[2] and "2 of 2" in out[2] and "Boot Camp::Tensors" in out[2]
    assert run(tmp_path, [draft(nb="")], "--dry-run") != 0


def test_a_front_already_in_the_deck_is_skipped_so_a_file_can_be_run_again(tmp_path, anki, capsys):
    cards = [draft(), draft(front="Its `largest`.", answer="xs.max()", alts=[])]
    assert run(tmp_path, cards) == 0
    assert len(anki.added) == 2
    anki.fronts = [anki.added[0]["fields"]["Front"]]
    capsys.readouterr()
    assert run(tmp_path, cards) == 0
    out = capsys.readouterr().out
    assert [n["fields"]["Answer"] for n in anki.added[2:]] == ["xs.max()"]
    assert "already in Boot Camp::Tensors" in out and "Entries below 2" in out and "Added 1 of 2" in out
    assert anki.queries[-1] == '"deck:Boot Camp::Tensors" note:exec-python-v1'
    anki.fronts.append(anki.added[1]["fields"]["Front"])
    assert run(tmp_path, cards) == 0 and len(anki.added) == 3        # nothing left to add
    assert "Added 0 of 2" in capsys.readouterr().out


def test_two_cards_with_one_front_in_a_file_are_refused(tmp_path, anki, capsys):
    assert run(tmp_path, [draft(), draft(answer="xs < 2.0")]) != 0
    assert "twice" in capsys.readouterr().out and anki.added == []


def test_the_deck_can_be_chosen(tmp_path, anki):
    assert run(tmp_path, [draft()], "--deck", "Boot Camp::Elsewhere") == 0
    assert anki.decks == ["Boot Camp::Elsewhere"] and anki.added[0]["deckName"] == "Boot Camp::Elsewhere"
    assert anki.queries == ['"deck:Boot Camp::Elsewhere" note:exec-python-v1']


def test_anki_closed_is_one_line(tmp_path, monkeypatch, capsys):
    def closed(action, **params):
        raise OSError("refused")
    monkeypatch.setattr(exec_cards, "anki", closed)
    assert run(tmp_path, [draft()]) != 0
    assert "Anki isn't reachable" in capsys.readouterr().out


def code_draft_files():
    """Every cardsNN.json beside a subject's notebooks that is in the code-card format."""
    return sorted(p for p in ROOT.glob("*/cards[0-9]*.json")
                  if p.parent.name not in ("cards", "tools", "tests", "docs", "data")
                  and add_code_cards.is_code_drafts(json.loads(p.read_text())))


def test_there_are_code_card_drafts_to_check():
    assert ROOT / "tensors" / "cards01.json" in code_draft_files()


@pytest.mark.parametrize("path", code_draft_files(), ids=lambda p: f"{p.parent.name}/{p.name}")
def test_every_code_card_draft_passes_the_adders_validation(path):
    pytest.importorskip("torch")
    assert add_code_cards.problems(json.loads(path.read_text())) == []


def test_an_answer_that_does_not_match_itself_on_fresh_inputs_is_refused():
    """The drill builds the target and his answer in two namespaces (card 1795012527526, Dec 18)."""
    import add_code_cards as acc
    form = {"front": "f", "setup": "import random\nv = random.random()", "answer": "v", "compare": ""}
    assert any("doesn't match itself" in p for p in acc._form_problems(form))
    assert acc._form_problems({**form, "setup": "import random\nrandom.seed(0)\nv = random.random()"}) == []
