import json

import add_math_cards as add
import exec_cards
import scale


def test_problems_flag_a_failing_reference_and_a_missing_nb():
    bad = [{"front": "a", "solution": "3", "tests": '{"check": "value", "ask": "sec(pi/3)"}'},
           {"front": "b", "solution": "2", "tests": '{"check": "value", "ask": "sec(pi/3)"}', "nb": "math/01"}]
    out = add.problems(bad)
    assert any("no nb" in p for p in out) and any("the reference fails" in p for p in out)


def test_problems_flag_an_unknown_family():
    assert any("family" in p for p in add.problems([{"front": "a", "family": "nope", "nb": "math/02"}]))


def test_a_good_card_a_good_variant_and_a_family_have_no_problems():
    tests = '{"check": "value", "ask": "sec(pi/3)"}'
    good = [{"front": "a", "solution": "2", "tests": tests, "nb": "math/01",
             "variants": [{"front": "v", "solution": "2", "tests": tests}]},
            {"front": "f", "family": "unit-circle-value", "nb": "math/02"}]
    assert add.problems(good) == []


def test_bad_variants_duplicates_and_multiline_notes_are_flagged():
    tests = '{"check": "value", "ask": "sec(pi/3)"}'
    card = {"front": "a", "solution": "2", "tests": tests, "nb": "math/01", "notes": "x\ny",
            "variants": [{"front": "v"}, {"front": "w", "solution": "5", "tests": tests}]}
    out = add.problems([card, dict(card, notes="")])
    text = "\n".join(out)
    assert "notes must be one line" in text and "variant 1 needs" in text
    assert "variant 2, the reference fails" in text and "same front" in text


def test_dry_run_prints_a_line_per_card_and_adds_nothing(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(exec_cards, "anki", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no Anki")))
    p = tmp_path / "c.json"
    p.write_text(json.dumps([{"front": "a\nb", "solution": "2", "nb": "math/01",
                              "tests": '{"check": "value", "ask": "sec(pi/3)"}'}]))
    assert add.main([str(p), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "✓ math/01" in out and "a" in out and "Dry run" in out


def test_nothing_is_added_when_a_card_has_a_problem(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(exec_cards, "anki", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no Anki")))
    p = tmp_path / "c.json"
    p.write_text(json.dumps([{"front": "a", "solution": "3", "nb": "math/01",
                              "tests": '{"check": "value", "ask": "sec(pi/3)"}'}]))
    assert add.main([str(p)]) == 1
    assert "Nothing added" in capsys.readouterr().out


def test_a_real_run_skips_fronts_already_in_the_deck_and_tags_the_notes(tmp_path, capsys, monkeypatch):
    calls = []

    def fake(action, **kw):
        calls.append((action, kw))
        if action == "findNotes":
            return [7]
        if action == "notesInfo":
            return [{"fields": {"Front": {"value": "old"}}}]
        if action == "addNotes":
            return [1 for _ in kw["notes"]]
        return None
    monkeypatch.setattr(exec_cards, "anki", fake)
    monkeypatch.setattr(exec_cards, "decode", lambda s: s)
    t = '{"check": "value", "ask": "sec(pi/3)"}'
    p = tmp_path / "c.json"
    p.write_text(json.dumps([{"front": "old", "solution": "2", "tests": t, "nb": "math/01"},
                             {"front": "new", "solution": "2", "tests": t, "nb": "math/01", "rating": 3}]))
    assert add.main([str(p)]) == 0
    notes = [kw for a, kw in calls if a == "addNotes"][0]["notes"]
    assert len(notes) == 1 and notes[0]["deckName"] == "Boot Camp::Math" and notes[0]["modelName"] == "exec-cell-v1"
    assert "exec::math" in notes[0]["tags"] and "nb::math/01" in notes[0]["tags"] and scale.tag(3) in notes[0]["tags"]
    assert "Added 1 of 2" in capsys.readouterr().out


def test_a_family_card_stores_its_name_in_variants(tmp_path, monkeypatch):
    notes = []
    monkeypatch.setattr(exec_cards, "anki", lambda a, **k: (notes.extend(k.get("notes", [])) or [1]) if a == "addNotes" else ([] if a == "findNotes" else None))
    p = tmp_path / "c.json"
    p.write_text(json.dumps([{"front": "Unit circle value", "family": "unit-circle-value", "nb": "math/02"}]))
    assert add.main([str(p)]) == 0
    assert exec_cards.decode(notes[0]["fields"]["Variants"]) == '{"family": "unit-circle-value"}'
    assert notes[0]["fields"]["Solution"] == "" and notes[0]["fields"]["Tests"] == ""
