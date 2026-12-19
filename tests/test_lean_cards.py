"""Lean cards (exec-lean-v1): the note type, drafts, loading and the drill round."""
import random

import pytest

import exec_cards
import lean_cards
import lean_check
import make_lean_model

REAL_REFERENCE_TRACE = lean_cards.reference_trace   # before conftest stubs it

needs_lean = pytest.mark.skipif(not lean_check.available(), reason="lean not installed")


# ---------- the note type ----------


def test_fields():
    assert lean_cards.FIELDS[0] == "Front"
    assert set(lean_cards.FIELDS) == {"Front", "Kind", "Context", "Goal", "Target", "Answer", "After",
                                      "Notes", "Source", "Variants"}


class ModelAnki:
    def __init__(self, models, fields=()):
        self.models, self.fields, self.calls = list(models), list(fields), []

    def __call__(self, action, **params):
        self.calls.append((action, params))
        if action == "modelNames":
            return self.models
        if action == "modelFieldNames":
            return self.fields
        if action == "modelStyling":
            return {"css": ".card {}"}
        if action in ("createModel", "modelFieldAdd"):
            return None
        raise AssertionError(f"unexpected {action}")


def test_model_is_created_when_absent(monkeypatch, capsys):
    a = ModelAnki(["exec-python-v1"])
    monkeypatch.setattr(make_lean_model, "anki", a)
    make_lean_model.main()
    created = [p for act, p in a.calls if act == "createModel"]
    assert len(created) == 1
    assert created[0]["modelName"] == "exec-lean-v1" and created[0]["inOrderFields"] == lean_cards.FIELDS
    assert "created exec-lean-v1" in capsys.readouterr().out


def test_model_gains_only_missing_fields(monkeypatch, capsys):
    a = ModelAnki(["exec-lean-v1"], [f for f in lean_cards.FIELDS if f != "Variants"])
    monkeypatch.setattr(make_lean_model, "anki", a)
    make_lean_model.main()
    assert [p["fieldName"] for act, p in a.calls if act == "modelFieldAdd"] == ["Variants"]
    assert not [1 for act, _ in a.calls if act == "createModel"]


def test_model_already_complete(monkeypatch, capsys):
    a = ModelAnki(["exec-lean-v1"], lean_cards.FIELDS)
    monkeypatch.setattr(make_lean_model, "anki", a)
    make_lean_model.main()
    assert "already exists" in capsys.readouterr().out
    assert not [1 for act, _ in a.calls if act in ("createModel", "modelFieldAdd")]


# ---------- drafts ----------

import json  # noqa: E402

import add_lean_cards  # noqa: E402


def step_draft(**over):
    d = {"kind": "step", "ask": "One tactic.", "context": "(a : MyNat)", "goal": "succ (a + 0) = succ a",
         "target": ["succ a = succ a"], "answer": "rw [add_zero]", "after": "add_succ",
         "notes": "add_zero a : a + 0 = a.", "source": "NNG", "tags": ["src::nng::tutorial"]}
    return {**d, **over}


def proof_draft(**over):
    d = {"kind": "proof", "ask": "Prove it.", "context": "(n : MyNat)", "goal": "0 + n = n",
         "answer": "induction n with d hd\nrw [add_zero]\nrfl\nrw [add_succ, hd]\nrfl",
         "after": "succ_eq_add_one", "notes": "Induction on n.", "source": "NNG", "tags": []}
    return {**d, **over}


@needs_lean
def test_good_drafts_validate():
    assert lean_cards.validate([step_draft(), proof_draft()]) == []


def test_validate_reports_shape_problems_without_running_lean(monkeypatch):
    monkeypatch.setattr(lean_check.subprocess, "run", lambda *a, **k: pytest.fail("lean ran"))
    no_target = step_draft()
    del no_target["target"]
    problems = lean_cards.validate([
        step_draft(kind="cloze"), step_draft(after="nope"), step_draft(ask=""), step_draft(goal=" "),
        step_draft(answer=""), no_target, step_draft(notes="one\ntwo"), step_draft(answer="rw [add_zero]\nrfl"),
    ])
    text = "\n".join(problems)
    for needle in ("unknown kind", "nope", "no ask", "no goal", "no answer", "no target", "one line", "one tactic"):
        assert needle in text, needle
    assert len(problems) == 8
    assert all("succ (a + 0) = succ a" in p or "no goal" in p for p in problems)


@needs_lean
def test_validate_catches_a_reference_that_fails():
    problems = lean_cards.validate([step_draft(answer="rw [add_succ]")])
    assert len(problems) == 1 and "reference fails" in problems[0] and "succ (a + 0) = succ a" in problems[0]


@needs_lean
def test_validate_catches_a_variant_that_fails():
    v = {"context": "(b : MyNat)", "goal": "succ (b + 0) = succ b", "target": ["succ b = succ b"], "answer": "rfl"}
    problems = lean_cards.validate([step_draft(variants=[v])])
    assert len(problems) == 1 and "variant 1" in problems[0]


@needs_lean
def test_front_for_a_step():
    assert lean_cards.front_for(step_draft()) == "One tactic.\n\na : ℕ\n⊢ succ (a + 0) = succ a\n\nReach:\nsucc a = succ a"


@needs_lean
def test_front_for_a_proof_and_a_finishing_step():
    assert lean_cards.front_for(proof_draft()) == "Prove it.\n\nn : ℕ\n⊢ 0 + n = n"
    done = lean_cards.front_for(step_draft(goal="a = a", target=[], answer="rfl"))
    assert done.endswith("Reach:\nno goals left")


def test_to_note_round_trips_awkward_text(monkeypatch):
    monkeypatch.setattr(lean_check, "goal_text", lambda c, g, a: f"⊢ {g}")
    answer = "rw [← h]\nrw [<- h2] -- a < b & c"
    v = {"context": "", "goal": "x = y", "answer": answer}
    note = lean_cards.to_note(proof_draft(answer=answer, variants=[v]), "Some::Deck")
    f = {k: exec_cards.decode(val) for k, val in note["fields"].items()}
    assert f["Answer"] == answer
    assert json.loads(f["Variants"])[0]["answer"] == answer
    assert f["Kind"] == "proof" and f["Target"] == "" and f["After"] == "succ_eq_add_one"
    assert note["deckName"] == "Some::Deck" and note["modelName"] == "exec-lean-v1"
    assert "exec::lean" in note["tags"]
    assert set(note["fields"]) == set(lean_cards.FIELDS)


def test_due_cards_are_built_from_anki(monkeypatch):
    monkeypatch.setattr(lean_check, "goal_text", lambda c, g, a: f"⊢ {g}")
    fields = lean_cards.to_note(step_draft(), "D")["fields"]
    queries = []

    def fake(action, **params):
        if action == "findCards":
            queries.append(params["query"])
            return [7] if "is:due" in params["query"] else [8, 9]
        if action == "cardsInfo":
            return [{"cardId": c, "fields": {k: {"value": v} for k, v in fields.items()}} for c in params["cards"]]
        raise AssertionError(action)

    monkeypatch.setattr(exec_cards, "anki", fake)
    monkeypatch.setattr(exec_cards, "released", lambda ids, kind: ids)     # every notebook finished
    cards = lean_cards.due_lean_cards(new=1)
    assert [c.card_id for c in cards] == [7, 8]
    assert cards[0].targets == ["succ a = succ a"] and cards[0].variants == [] and cards[0].kind == "step"
    assert all("note:exec-lean-v1" in q for q in queries)


def test_pick_returns_a_variant_with_the_cards_id():
    v = {"front": "F2", "context": "(b : MyNat)", "goal": "g2", "target": ["t2"], "answer": "a2"}
    card = lean_cards.LeanCard(5, "F1", "step", "(a : MyNat)", "g1", ["t1"], "a1", "add_succ", "n", [v])
    seen = {lean_cards.pick(card, random.Random(s)).goal for s in range(20)}
    assert seen == {"g1", "g2"}
    picked = next(p for s in range(20) if (p := lean_cards.pick(card, random.Random(s))).goal == "g2")
    assert (picked.card_id, picked.front, picked.targets, picked.answer, picked.after, picked.kind) == \
        (5, "F2", ["t2"], "a2", "add_succ", "step")
    assert type(picked) is lean_cards.LeanCard


@needs_lean
def test_add_dry_run_adds_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(exec_cards, "anki", lambda *a, **k: pytest.fail("anki called"))
    path = tmp_path / "c.json"
    path.write_text(json.dumps([step_draft()]))
    assert add_lean_cards.main([str(path), "--dry-run"]) == 0
    assert "All 1 references pass. Dry run: nothing added." in capsys.readouterr().out


@needs_lean
def test_add_refuses_when_a_reference_fails(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(exec_cards, "anki", lambda *a, **k: pytest.fail("anki called"))
    path = tmp_path / "c.json"
    path.write_text(json.dumps([step_draft(), step_draft(answer="rw [add_succ]")]))
    assert add_lean_cards.main([str(path)]) == 1
    assert "Nothing added" in capsys.readouterr().out


def test_add_points_at_the_model_script_when_the_note_type_is_missing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(lean_cards, "validate", lambda drafts: [])
    monkeypatch.setattr(exec_cards, "anki", lambda action, **k: ["exec-python-v1"] if action == "modelNames" else pytest.fail(action))
    path = tmp_path / "c.json"
    path.write_text(json.dumps([step_draft()]))
    assert add_lean_cards.main([str(path)]) == 1
    assert "uv run tools/make_lean_model.py" in capsys.readouterr().out


def test_add_sends_notes_to_the_deck(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(lean_cards, "validate", lambda drafts: [])
    monkeypatch.setattr(lean_check, "goal_text", lambda c, g, a: f"⊢ {g}")
    calls = []

    def fake(action, **params):
        calls.append((action, params))
        return {"modelNames": ["exec-lean-v1"], "createDeck": 1, "addNotes": [11]}[action]

    monkeypatch.setattr(exec_cards, "anki", fake)
    path = tmp_path / "c.json"
    path.write_text(json.dumps([step_draft()]))
    assert add_lean_cards.main([str(path)]) == 0
    assert ("createDeck", {"deck": "Boot Camp::Formal"}) in calls
    notes = next(p["notes"] for a, p in calls if a == "addNotes")
    assert notes[0]["deckName"] == "Boot Camp::Formal" and "src::nng::tutorial" in notes[0]["tags"]
    assert "Added 1 of 1 cards to Boot Camp::Formal." in capsys.readouterr().out


# ---------- the round ----------

import card_times  # noqa: E402

GOOD, HARD, AGAIN = exec_cards.GOOD, exec_cards.HARD, exec_cards.AGAIN
OK = lean_check.Result(True, "")
MISS = lean_check.Result(False, "Did not find the pattern\n  ?a + succ ?d")
SLOW = lean_check.Result(False, "Lean took too long.", timed_out=True)


def scard(card_id=5, **over):
    c = lean_cards.LeanCard(card_id, "One tactic.\n\na : MyNat\n⊢ succ (a + 0) = succ a\n\nReach:\nsucc a = succ a",
                            "step", "(a : MyNat)", "succ (a + 0) = succ a", ["succ a = succ a"],
                            "rw [add_zero]", "add_succ", "add_zero a : a + 0 = a.", [])
    return lean_cards.replace(c, **over)


def pcard(card_id=6):
    return lean_cards.LeanCard(card_id, "Prove it.\n\nn : MyNat\n⊢ 0 + n = n", "proof", "(n : MyNat)", "0 + n = n", [],
                               "induction n with d hd\nrw [add_zero]\nrfl\nrw [add_succ, hd]\nrfl",
                               "succ_eq_add_one", "", [])


def run_round(monkeypatch, cards, typed, results, dry_run=False):
    """Scripted keyboard and a stubbed checker; returns (quit, tally, grades sent, answers checked)."""
    sent, checked = [], []
    results = iter(results)

    def fake_check(kind):
        def f(*args):
            checked.append((kind, args))
            return next(results)
        return f

    monkeypatch.setattr(lean_check, "check_step", fake_check("step"))
    proof = fake_check("proof")
    monkeypatch.setattr(lean_check, "trace_proof", lambda *args: lean_check.Trace(proof(*args), []))
    monkeypatch.setattr(exec_cards, "anki", lambda action, **p: sent.extend(p["answers"]) or [True])
    keys = iter(typed)
    tally = {GOOD: 0, HARD: 0, AGAIN: 0}
    quit_ = exec_cards.input_round(lean_cards.LeanKind(), cards, dry_run, tally, read=lambda prompt="": next(keys))
    assert next(keys, None) is None, "typed lines left over"
    return quit_, tally, [(a["cardId"], a["ease"]) for a in sent], checked


def test_right_first_try_is_good(monkeypatch, capsys):
    quit_, tally, sent, checked = run_round(monkeypatch, [scard()], ["rw [add_zero a]"], [OK])
    assert not quit_ and tally[GOOD] == 1 and sent == [(5, GOOD)]
    assert checked == [("step", ("(a : MyNat)", "succ (a + 0) = succ a", ["succ a = succ a"], "rw [add_zero a]", "add_succ"))]
    out = capsys.readouterr().out
    assert "[1/1]" in out and "⊢ succ (a + 0) = succ a" in out
    assert "Right." in out and "Card's version: rw [add_zero]" in out and "add_zero a : a + 0 = a." in out


def test_the_cards_own_answer_is_not_echoed_back(monkeypatch, capsys):
    run_round(monkeypatch, [scard()], ["rw [add_zero]"], [OK])
    assert "Card's version" not in capsys.readouterr().out


def test_right_after_a_miss_is_again_and_shows_leans_message(monkeypatch, capsys):
    _, tally, sent, _ = run_round(monkeypatch, [scard()], ["rw [add_succ]", "", "rw [add_zero]"], [MISS, OK])
    assert tally[AGAIN] == 1 and sent == [(5, AGAIN)]
    assert "    ?a + succ ?d" in capsys.readouterr().out
    assert card_times.read()[-1]["kind"] == "lean" and card_times.read()[-1]["misses"] == ["value"]


def test_question_mark_shows_the_answer_is_again_and_has_him_type_it(monkeypatch, capsys):
    _, tally, sent, checked = run_round(monkeypatch, [scard()], ["?", "rw [add_succ]", "rw [add_zero]"], [MISS, OK])
    assert tally[AGAIN] == 1 and sent == [(5, AGAIN)] and len(checked) == 2
    out = capsys.readouterr().out
    assert "rw [add_zero]" in out and "Now type it." in out


def test_q_quits_and_grades_nothing(monkeypatch):
    quit_, tally, sent, checked = run_round(monkeypatch, [scard(), scard(9)], ["q"], [])
    assert quit_ and sent == [] and checked == [] and sum(tally.values()) == 0


def test_a_proof_collects_lines_until_a_dot(monkeypatch):
    lines = ["induction n with d hd", "  rw [add_zero]", "rfl", "."]
    _, tally, _, checked = run_round(monkeypatch, [pcard()], lines, [OK])
    assert tally[GOOD] == 1
    assert checked == [("proof", ("(n : MyNat)", "0 + n = n", "induction n with d hd\n  rw [add_zero]\nrfl", "succ_eq_add_one"))]


def test_a_timed_out_check_grades_nothing_and_goes_on(monkeypatch, capsys):
    quit_, tally, sent, _ = run_round(monkeypatch, [scard(), scard(9)], ["rw [add_zero]", "rw [add_zero]"], [SLOW, OK])
    assert not quit_ and sent == [(9, GOOD)] and tally[GOOD] == 1
    assert "Couldn't check it (Lean took too long); leaving this card due." in capsys.readouterr().out


def test_s_skips_a_step_card(monkeypatch):
    quit_, tally, sent, checked = run_round(monkeypatch, [scard(), scard(9)], ["s", "rw [add_zero]"], [OK])
    assert not quit_ and checked[0][1][3] == "rw [add_zero]" and len(checked) == 1     # 's' never reached Lean
    assert sent == [(9, GOOD)]


@pytest.fixture
def explained(monkeypatch):
    """Count explanations instead of calling Claude; Enter at "ready" and no screen wipe."""
    import explainer
    calls = []
    monkeypatch.setattr(explainer, "explain", lambda *a, **kw: calls.append(a) or "Plain words.")
    monkeypatch.setattr(explainer, "clear", lambda: None)
    monkeypatch.setattr("builtins.input", lambda prompt="": "")
    return calls


def test_a_miss_inside_relearn_is_indented(monkeypatch, explained, capsys):
    _, tally, sent, _ = run_round(monkeypatch, [scard()], ["??", "rw [add_succ]", "rw [add_zero]"], [MISS, OK])
    assert sent == [(5, AGAIN)] and explained[0][0] == "lean" and len(explained) == 2
    assert "  Not yet:\n    Did not find the pattern\n      ?a + succ ?d" in capsys.readouterr().out


def test_a_timeout_inside_relearn_is_not_a_wrong_answer(monkeypatch, explained, capsys):
    _, _, sent, _ = run_round(monkeypatch, [scard()], ["??", "rw [add_zero]"], [SLOW])
    assert sent == [(5, AGAIN)] and len(explained) == 1          # no follow-up explanation
    out = capsys.readouterr().out
    assert "Couldn't check it (Lean took too long); moving on." in out and "Not yet" not in out


def test_dry_run_sends_nothing(monkeypatch):
    _, tally, sent, _ = run_round(monkeypatch, [scard()], ["rw [add_zero]"], [OK], dry_run=True)
    assert sent == [] and tally[GOOD] == 1


def test_a_variant_is_what_gets_shown_and_checked(monkeypatch, capsys):
    v = {"front": "VARIANT FRONT", "context": "(b : MyNat)", "goal": "g2", "target": ["t2"], "answer": "a2"}
    monkeypatch.setattr(lean_cards, "pick", lambda card, rng=None: lean_cards.replace(
        card, front=v["front"], context=v["context"], goal=v["goal"], targets=v["target"], answer=v["answer"]))
    _, _, sent, checked = run_round(monkeypatch, [scard(variants=[v])], ["a2"], [OK])
    assert "VARIANT FRONT" in capsys.readouterr().out
    assert checked[0][1][:3] == ("(b : MyNat)", "g2", ["t2"]) and sent == [(5, GOOD)]


# ---------- from the final review ----------


@needs_lean
def test_the_drafted_cards_all_pass_their_own_check():
    import pathlib
    for path in sorted((pathlib.Path(__file__).parent.parent / "lean").glob("cards*.json")):
        assert lean_cards.validate(json.loads(path.read_text())) == [], path.name


def test_the_jupyter_drill_runs_code_and_lean_cards(monkeypatch, asked=None):
    """drill() in Jupyter drills code, Lean and math by default."""
    import exec_cards as ec
    ran = []
    monkeypatch.setattr(ec, "in_jupyter", lambda: True)
    monkeypatch.setattr(ec.drill_core, "plan", lambda kinds, new=0, make=None: ran.extend(kinds) or [])
    ec.drill(new={"code": 6, "lean": 3})
    assert ran == ["code", "lean", "math"]


def test_the_drill_notebook_starts_every_kind_mixed():
    import pathlib
    nb = json.loads((pathlib.Path(__file__).parent.parent / "tools" / "drill.ipynb").read_text())
    code = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    assert code[0].startswith("%run bootstrap.py") and ("kinds=ALL" in code[1] or code[1].startswith("start_today()")) and code[2].startswith("%%submit")


# A proof that runs so far and isn't finished: he sees the goals left and goes on, with no miss.

SO_FAR = lean_check.Result(False, "n : MyNat\n⊢ 0 + succ d = succ d", partial=True)


def test_the_kind_reports_a_proof_that_runs_so_far_as_partial(monkeypatch):
    monkeypatch.setattr(lean_check, "trace_proof", lambda *a: lean_check.Trace(SO_FAR, []))
    v = lean_cards.LeanKind().check(pcard(), "induction n with d hd")
    assert v.state == "partial" and "⊢ 0 + succ d = succ d" in v.message


def test_an_unfinished_proof_in_the_input_box_shows_the_goals_and_is_no_miss(monkeypatch, capsys):
    lines = ["induction n with d hd", ".", "induction n with d hd", "rw [add_zero]", "rfl", "."]
    _, tally, sent, checked = run_round(monkeypatch, [pcard()], lines, [SO_FAR, OK])
    assert tally[GOOD] == 1 and sent == [(6, GOOD)] and len(checked) == 2
    out = capsys.readouterr().out
    assert "Runs so far. Goals left:" in out and "⊢ 0 + succ d = succ d" in out and "Not quite" not in out
    assert card_times.read()[-1]["misses"] == []


# ---------- The proof so far as a transcript: the start, each line that ran, where he is ----------

S = lean_check.Step


def test_a_transcript_reads_from_the_start_to_where_he_is():
    left = "m : ℕ\n⊢ succ m = succ (m + 0)"
    t = lean_check.Trace(lean_check.Result(False, left, partial=True),
                         [S("rw [one_eq_succ_zero]", "m : ℕ\n⊢ succ m = m + succ 0"), S("rw [add_succ]", left)],
                         start="m : ℕ\n⊢ succ m = m + 1")
    assert lean_cards.transcript(t, left=left).split("\n") == [
        "Start",
        "    m : ℕ",
        "    ⊢ succ m = m + 1",
        "",
        "1.  rw [one_eq_succ_zero]",
        "    ⊢ succ m = m + succ 0",          # the hypotheses didn't change, so they aren't printed again
        "",
        "2.  rw [add_succ]",
        "    ⊢ succ m = succ (m + 0)     ← you are here",
    ]


def test_a_transcript_prints_hypotheses_again_where_a_line_changed_them():
    both = "case base\n⊢ 0 + 0 = 0\n\ncase step\nd : ℕ\nhd : 0 + d = d\n⊢ 0 + succ d = succ d"
    t = lean_check.Trace(lean_check.Result(False, both, partial=True), [S("induction n with d hd", both)],
                         start="n : ℕ\n⊢ 0 + n = n")
    lines = lean_cards.transcript(t, left=both).split("\n")
    assert lines[4] == "1.  induction n with d hd     ← you are here"      # two goals: the mark sits on his line
    assert "    hd : 0 + d = d" in lines and "" in lines[5:] and all(ln == ln.rstrip() for ln in lines)


def test_goals_open_elsewhere_are_listed_under_the_lines():
    """Inside a bullet the last line's goal isn't all that is left."""
    left = "case base\n⊢ 0 = 0\n\ncase step\nd : ℕ\n⊢ 0 + succ d = succ d"
    t = lean_check.Trace(lean_check.Result(False, left, partial=True),
                         [S("· rw [add_zero]", "case base\n⊢ 0 = 0"), S("rfl", "")], start="n : ℕ\n⊢ 0 + n = n")
    out = lean_cards.transcript(t, left=left)
    assert "← you are here" not in out and "    no goals left here" in out
    assert out.endswith("Goals left:\n    case base\n    ⊢ 0 = 0\n\n    case step\n    d : ℕ\n    ⊢ 0 + succ d = succ d")


def test_the_kind_shows_a_partial_proof_as_a_transcript_and_a_failed_line_under_what_ran(monkeypatch):
    kind, start = lean_cards.LeanKind(), "n : ℕ\n⊢ 0 + n = n"
    left = "n : ℕ\n⊢ n = n"
    so_far = lean_check.Trace(lean_check.Result(False, left, partial=True), [S("rw [zero_add]", left)], start=start)
    monkeypatch.setattr(lean_check, "trace_proof", lambda *a: so_far)
    said = kind.partial_line(kind.check(pcard(), "rw [zero_add]"))
    assert said.startswith("Runs so far.\n\nStart\n    n : ℕ") and said.endswith("⊢ n = n     ← you are here")
    stopped = lean_check.Trace(lean_check.Result(False, "no such lemma"), [S("rw [zero_add]", left)], failed="rw [nope]", start=start)
    monkeypatch.setattr(lean_check, "trace_proof", lambda *a: stopped)
    v = kind.check(pcard(), "rw [zero_add]\nrw [nope]")
    assert v.state == "failed" and v.message == "no such lemma"
    assert kind.miss_line(v).endswith("1.  rw [zero_add]\n    ⊢ n = n\n\n2.  rw [nope]     ← Lean stopped here\n    no such lemma")
    refused = lean_check.Trace(lean_check.Result(False, "simp isn't in the game yet"), [])
    monkeypatch.setattr(lean_check, "trace_proof", lambda *a: refused)
    assert kind.miss_line(kind.check(pcard(), "simp")) == "simp isn't in the game yet"


def test_a_stored_front_is_shown_in_the_spelling_lean_prints_now():
    assert lean_cards.LeanKind().front(pcard()) == "Prove it.\n\nn : ℕ\n⊢ 0 + n = n"


def test_inventory_lists_what_the_level_accepts():
    tactics, lemmas = lean_check.inventory("succ_add")
    assert tactics == ["rfl", "rw", "repeat", "nth_rewrite", "induction"]
    assert set(tactics) == lean_check.allowed_tactics("succ_add")
    assert lemmas["addition"] == ["zero_add", "succ_add"] and "add_comm" not in sum(lemmas.values(), [])
    text = lean_cards.inventory_text("succ_add")
    assert text.startswith("You have\nTactics:") and "addition: zero_add, succ_add" in text


def test_every_tactic_has_a_place_in_the_inventory_order():
    assert set().union(*lean_check.WORLD_TACTICS.values()) == set(lean_check._GAME_ORDER)


def test_the_cell_drill_prints_the_inventory_under_a_lean_question(capsys):
    import cell_cards
    from types import SimpleNamespace
    kind = lean_cards.LeanKind() if hasattr(lean_cards, "LeanKind") else lean_cards.KIND
    cell_cards._show(kind, SimpleNamespace(front="One tactic.", front_html="", after="succ_add", kind="step"))
    out = capsys.readouterr().out
    assert "One tactic." in out and "You have" in out and "addition: zero_add, succ_add" in out


# ---------- The reference shows how the proof evolves (his request, Dec 12, 2026) ----------


def test_the_reference_is_the_cards_proof_with_the_goal_after_each_line(monkeypatch):
    trace = lean_check.Trace(lean_check.Result(True, ""),
                             [S("rw [add_zero]", "a : ℕ\n⊢ succ a = succ a"), S("rfl", "")],
                             start="a : ℕ\n⊢ succ (a + 0) = succ a")
    monkeypatch.setattr(lean_cards, "reference_trace", lambda card: trace)
    assert lean_cards.LeanKind().reference_text(pcard()).split("\n") == [
        "Start",
        "    a : ℕ",
        "    ⊢ succ (a + 0) = succ a",
        "",
        "1.  rw [add_zero]",
        "    ⊢ succ a = succ a",
        "",
        "2.  rfl",
        "    no goals left here",
    ]


def test_the_reference_falls_back_to_the_bare_answer(monkeypatch):
    card = pcard()
    for trace in (None, lean_check.Trace(lean_check.Result(False, "boom"), [], failed="rw [nope]")):
        monkeypatch.setattr(lean_cards, "reference_trace", lambda c, t=trace: t)
        assert lean_cards.LeanKind().reference_text(card) == card.answer


def test_the_reference_trace_runs_the_cards_own_answer(monkeypatch):
    seen = []
    monkeypatch.setattr(lean_check, "available", lambda: True)
    monkeypatch.setattr(lean_check, "trace_proof", lambda *a: seen.append(a) or lean_check.Trace(lean_check.Result(True, ""), []))
    card = pcard()
    REAL_REFERENCE_TRACE(card)
    assert seen == [(card.context, card.goal, card.answer.strip("\n"), card.after)]
    monkeypatch.setattr(lean_check, "available", lambda: False)
    assert REAL_REFERENCE_TRACE(card) is None
