import json

import paths
import predict


def test_a_prediction_prints_the_answer_and_why_and_logs_the_letter(tmp_path, monkeypatch, capsys):
    log = tmp_path / "predictions.jsonl"
    monkeypatch.setattr(paths, "predictions_log", lambda: log)
    p = predict.prediction("tensors/10", 3, "missing-letter", answer="b", why="j is summed.")
    p("c", sure=True)
    out = capsys.readouterr().out
    assert "Prediction 3: (b), not (c). j is summed." in out and "You were sure" in out
    p("(B)", sure=False)
    assert capsys.readouterr().out.startswith("Prediction 3: (b), yes.")
    rows = [json.loads(line) for line in log.read_text().splitlines()]
    assert [(r["picked"], r["sure"], r["right"]) for r in rows] == [("c", True, False), ("b", False, True)]


def test_a_pretest_is_named_as_one_and_needs_a_letter_and_sure(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(paths, "predictions_log", lambda: tmp_path / "p.jsonl")
    p = predict.prediction("tensors/10", "pre-2", "shape", answer="a", why="...")
    p("e", sure=True)
    p("a")
    out = capsys.readouterr().out
    assert "Pretest 2: put one letter" in out and "Pretest 2: add sure=True" in out
    assert not (tmp_path / "p.jsonl").exists()


def test_an_answer_outside_the_choices_is_refused():
    try:
        predict.prediction("x/01", 1, "n", answer="e", why="")
    except ValueError:
        return
    raise AssertionError("expected ValueError")
