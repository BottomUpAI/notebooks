import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("einops")

import exec_cards as ec


SETUP = (
    "import numpy as np<br>from einops import rearrange, reduce, repeat, einsum<br>"
    "rng = np.random.default_rng(0)<br>img = rng.random((3, 4, 5))  # c h w"
)
ANSWER = 'repeat(img, "c h w -&gt; c h (repeat w)", repeat=2)'


def card(**kw):
    f = dict(front="img: c h w. Tile twice.", setup=ec.decode(SETUP),
             answer=ec.decode(ANSWER), compare="", notes="")
    f.update(kw)
    return ec.Card(card_id=42, **f)


def test_decode_turns_anki_html_back_into_code():
    assert ec.decode("a<br>b<div>c</div>&gt;&amp;&nbsp;x") == "a\nbc\n>& x"
    assert ec.decode(ANSWER) == 'repeat(img, "c h w -> c h (repeat w)", repeat=2)'


def test_values_not_text_decide():
    ns = {"ims": np.arange(24).reshape(2, 1, 3, 4)}
    a = ec.evaluate('__import__("einops").reduce(ims, "b h w c -> b () () c", "max")', ns)
    b = ec.evaluate('__import__("einops").reduce(ims, "b h w c -> b 1 1 c", "max")', ns)
    assert ec.same(a, b)


def test_compare_modes():
    assert ec.same(np.array([0.1 + 0.2]), np.array([0.3]), "allclose")
    assert not ec.same(np.array([0.1 + 0.2]), np.array([0.3]), "")
    assert ec.same(np.zeros((2, 3)), np.ones((2, 3)), "shape")
    assert not ec.same(np.zeros((3, 2)), np.zeros((2, 3)), "")
    assert ec.same(5, 5) and not ec.same(5, 6)


def test_diagnose_names_the_kind_of_miss():
    x = np.arange(6)
    assert "same number of elements" in ec.diagnose(x.reshape(2, 3), x.reshape(3, 2))
    assert "wrong places" in ec.diagnose(x[::-1], x)
    assert "different values" in ec.diagnose(x + 1, x)


def test_diagnose_copes_with_answers_that_are_not_arrays():
    target = (3, (2, 4))                                   # the unbind card that crashed the drill, Nov 19
    assert ec.diagnose((2, 4), target) == "item 1 is a number, want a tuple (counting from 0)"
    assert ec.diagnose((2, (2, 3)), target) == "right length, but item 0 and 1 is off (counting from 0)"
    assert ec.diagnose((3, (2, 3)), target) == "right length, but item 1 is off (counting from 0)"
    assert ec.diagnose((3, 2, 4), target) == "3 items, want 2"
    assert ec.diagnose(3, target) == "a number, want a tuple"
    assert ec.diagnose({"a": 1}, {"a": 2}) == "a different value"
    assert not ec.same((2, 4), target) and ec.same((3, (2, 4)), target)


def test_typed_answer_cannot_clobber_setup():
    ns = ec.namespace(card())
    ec.evaluate("globals().update(img=0)", ns)
    assert np.shape(ns["img"]) == (3, 4, 5)


def test_torch_answers_to_both_names():
    torch = pytest.importorskip("torch")
    short = ec.namespace(card(setup="import torch as t\na = t.arange(6).reshape(2, 3)"))
    assert ec.same(ec.evaluate("torch.einsum('ij->j', a)", short), ec.evaluate("t.einsum('ij->j', a)", short))
    full = ec.namespace(card(setup="import torch\na = torch.arange(3)"))
    assert ec.same(ec.evaluate("t.flip(a, dims=(0,))", full), torch.tensor([2, 1, 0]))


def test_a_setup_name_called_t_is_left_alone():
    ns = ec.namespace(card(setup="t = 5"))
    assert ns["t"] == 5 and "torch" not in ns


def run_drill(monkeypatch, typed, c=None, **kw):
    sent = []

    def fake_anki(action, **params):
        if action == "answerCards":
            sent.extend(params["answers"])
            return [True]
        raise AssertionError(action)

    monkeypatch.setattr(ec, "anki", fake_anki)
    monkeypatch.setattr(ec, "due_cards", lambda new=0: [c or card()])
    inputs = iter(typed)
    monkeypatch.setattr("builtins.input", lambda _="": next(inputs))
    ec.drill(**kw)
    return sent


def test_right_first_try_is_good(monkeypatch):
    sent = run_drill(monkeypatch, ['repeat(img, "c h w -> c h (repeat w)", repeat=2)'])
    assert sent == [{"cardId": 42, "ease": ec.GOOD}]


def test_right_after_a_real_miss_is_again(monkeypatch, capsys):
    sent = run_drill(monkeypatch, [
        'repeat(img, "c h w -> c h (w repeat)", repeat=2)',   # stretch, not tile
        'repeat(img, "c h w -> c h (repeat w)", repeat=2)',
    ])
    assert sent == [{"cardId": 42, "ease": ec.AGAIN}]
    assert "wrong places" in capsys.readouterr().out


def test_errors_count_as_a_miss_and_giving_up_is_again(monkeypatch, capsys):
    sent = run_drill(monkeypatch, ["nope(img)", "?", 'repeat(img, "c h w -> c h (repeat w)", repeat=2)'])
    assert sent == [{"cardId": 42, "ease": ec.AGAIN}]
    out = capsys.readouterr().out
    assert "NameError" in out and "Answer: repeat(" in out


def test_after_the_answer_is_shown_he_types_it_before_the_grade(monkeypatch, capsys):
    sent = run_drill(monkeypatch, ["?", "", 'repeat(img, "c h w -> c h (w repeat)", repeat=2)', 'repeat(img, "c h w -> c h (repeat w)", repeat=2)'])
    assert sent == [{"cardId": 42, "ease": ec.AGAIN}]      # still Again, once
    out = capsys.readouterr().out
    assert out.index("Now type it.") < out.index("Not yet:") < out.index("→ Again")


def test_quitting_while_typing_it_out_still_records_again(monkeypatch):
    assert run_drill(monkeypatch, ["?", "q"]) == [{"cardId": 42, "ease": ec.AGAIN}]


def test_skip_and_dry_run_send_nothing(monkeypatch):
    assert run_drill(monkeypatch, ["s"]) == []
    assert run_drill(monkeypatch, ['repeat(img, "c h w -> c h (repeat w)", repeat=2)'], dry_run=True) == []


def test_broken_card_is_skipped_not_fatal(monkeypatch, capsys):
    sent = run_drill(monkeypatch, [], c=card(answer="undefined_name"))
    assert sent == []
    assert "doesn't run" in capsys.readouterr().out


GOOD_TYPED = ['repeat(img, "c h w -> c h (repeat w)", repeat=2)']


def drill_with_anki(monkeypatch, fake_anki, typed=GOOD_TYPED):
    monkeypatch.setattr(ec, "anki", fake_anki)
    monkeypatch.setattr(ec, "due_cards", lambda new=0: [card()])
    inputs = iter(typed)
    monkeypatch.setattr("builtins.input", lambda _="": next(inputs))
    ec.drill()


def test_open_review_screen_is_closed_and_the_answer_retried(monkeypatch):
    # Anki refuses answers while its own reviewer holds the queue (Nov 7).
    calls = []

    def fake_anki(action, **params):
        calls.append(action)
        if action == "answerCards" and "guiDeckBrowser" not in calls:
            raise RuntimeError("AnkiConnect answerCards: not at top of queue")
        return [True] if action == "answerCards" else True

    drill_with_anki(monkeypatch, fake_anki)
    assert calls == ["answerCards", "guiDeckBrowser", "answerCards"]


def test_an_answer_anki_wont_take_is_reported_not_fatal(monkeypatch, capsys):
    def fake_anki(action, **params):
        if action == "answerCards":
            raise RuntimeError("AnkiConnect answerCards: not at top of queue")
        return True

    drill_with_anki(monkeypatch, fake_anki)
    out = capsys.readouterr().out
    assert "not recorded in Anki" in out


def test_torch_values_compare_like_arrays():
    torch = pytest.importorskip("torch")
    lin = torch.nn.Linear(4, 3)
    assert ec.same(lin.weight * 1, lin.weight * 1)          # requires_grad tensors
    assert not ec.same(lin.weight, lin.weight + 1)
    assert ec.same(lin.weight.shape, (3, 4))                # torch.Size vs typed tuple
    assert not ec.same(torch.tensor(0.5), 0.5)              # a 0-d tensor is not a number: loss.item() (Dec 18)
    assert ec.same(torch.tensor(0.5), 0.5, "allclose")      # allclose compares numbers only
    assert ec.same(torch.tensor([1.0, 2.0]), torch.tensor([1.0, 2.0000001]), "allclose")
    assert "want (4, 3)" in ec.diagnose(lin.weight, lin.weight.T)


def test_dtype_mode_needs_the_same_values_and_the_same_dtype():
    torch = pytest.importorskip("torch")
    arr = np.arange(1.0, 8.0)
    want = torch.from_numpy(arr).float()
    assert ec.same(torch.tensor(arr, dtype=torch.float32), want, "dtype")
    assert not ec.same(torch.from_numpy(arr), want, "dtype")       # float64: same values, wrong dtype
    assert ec.same(torch.from_numpy(arr), want, "")                # the other modes still ignore dtype
    assert not ec.same(want + 1, want, "dtype")
    assert "float64, want float32" in ec.diagnose(torch.from_numpy(arr), want)


# ---------- Lean cards in the drill ----------


def test_lean_cards_are_skipped_when_lean_is_missing(monkeypatch, capsys):
    import lean_check
    monkeypatch.setattr(lean_check, "available", lambda: False)
    monkeypatch.setattr(ec, "due_lean_cards", lambda new=0: ["a lean card", "another"])
    sent = run_drill(monkeypatch, GOOD_TYPED)
    out = capsys.readouterr().out
    assert "Lean cards skipped: lean isn't installed (2 left due)." in out
    assert [a["ease"] for a in sent] == [ec.GOOD]


def test_only_lean_cards_due_and_no_lean_does_not_say_nothing_due(monkeypatch, capsys):
    import lean_check
    monkeypatch.setattr(lean_check, "available", lambda: False)
    monkeypatch.setattr(ec, "due_cards", lambda new=0: [])
    monkeypatch.setattr(ec, "due_lean_cards", lambda new=0: ["a lean card"])
    ec.drill()
    out = capsys.readouterr().out
    assert "Lean cards skipped" in out and "Nothing due" not in out


def test_lean_false_never_fetches_lean_cards(monkeypatch):
    def boom(new=0):
        raise AssertionError("lean cards fetched")
    monkeypatch.setattr(ec, "due_cards", lambda new=0: [])
    monkeypatch.setattr(ec, "due_lean_cards", boom)
    ec.drill(lean=False)


def test_lean_round_runs_after_code_cards(monkeypatch):
    import lean_check
    order = []
    monkeypatch.setattr(lean_check, "available", lambda: True)
    monkeypatch.setattr(ec, "due_lean_cards", lambda new=0: ["L"])
    real = ec.input_round

    def spy(kind, cards, *a, **kw):
        if kind.key == "lean":
            return order.append(("lean", cards)) or False
        return real(kind, cards, *a, **kw)
    monkeypatch.setattr(ec, "input_round", spy)
    monkeypatch.setattr(ec, "anki", lambda action, **p: [True])
    monkeypatch.setattr(ec, "due_cards", lambda new=0: [card()])
    inputs = iter(GOOD_TYPED)
    monkeypatch.setattr("builtins.input", lambda _="": order.append(("code",)) or next(inputs))
    ec.drill()
    assert order == [("code",), ("lean", ["L"])]


# ---------- The shared input round ----------

import drill_core


class FakeKind(drill_core.Kind):
    key = log_name = rules = "code"

    def intro(self, n):
        return f"{n} fake card(s)."

    def check(self, c, answer):
        return drill_core.Verdict("passed") if answer == "right" else drill_core.Verdict("failed", "no\nnot that")

    def answer_text(self, c):
        return "right"


def run_input_round(monkeypatch, typed, kind=None):
    sent = []
    monkeypatch.setattr(ec, "_send_answer", lambda c, ease: sent.append((c.card_id, ease)))
    it = iter(typed)
    tally = {ec.GOOD: 0, ec.HARD: 0, ec.AGAIN: 0}
    quit_ = ec.input_round(kind or FakeKind(), [card()], False, tally, read=lambda prompt="": next(it))
    return sent, quit_


def test_the_input_round_drills_any_kind(monkeypatch, capsys):
    sent, quit_ = run_input_round(monkeypatch, ["wrong", "right"])
    assert sent == [(42, ec.AGAIN)] and quit_ is False
    out = capsys.readouterr().out
    assert "1 fake card(s)." in out and "  no\n  not that" in out and "Right." in out


def test_the_input_round_skips_and_quits(monkeypatch):
    assert run_input_round(monkeypatch, ["wrong", "s"]) == ([], False)
    assert run_input_round(monkeypatch, ["q"]) == ([], True)


def test_a_colon_command_is_never_checked_as_an_answer(monkeypatch, capsys):
    sent, _ = run_input_round(monkeypatch, [":skip", "right"])
    assert sent == [(42, ec.GOOD)]              # not a miss
    assert "Commands:" in capsys.readouterr().out


def test_read_answer_takes_lines_until_a_dot_for_a_multiline_kind():
    class Long(FakeKind):
        def is_multiline(self, c):
            return True
    it = iter(["first", "", "  third", "."])
    assert ec.read_answer(Long(), card(), lambda prompt="": next(it)) == "first\n\n  third"
    for command in ("?", "??", "s", ":skip"):
        assert ec.read_answer(Long(), card(), lambda prompt="": command) == command
    assert ec.read_answer(Long(), card(), lambda prompt="": "q") is None


# ---------- Choosing kinds and new cards ----------

@pytest.fixture
def asked_for(monkeypatch):
    """Record what drill() asks Anki for, with nothing due anywhere."""
    seen = {}
    for key, name in [("code", "due_cards"), ("lean", "due_lean_cards")]:
        monkeypatch.setattr(ec, name, lambda new=0, key=key: seen.__setitem__(key, new) or [])
    return seen


def test_kinds_chooses_what_runs(asked_for):
    ec.drill(kinds=["lean"])
    assert asked_for == {"lean": 0}


def test_new_takes_a_number_or_a_mapping(asked_for):
    ec.drill(new=3, kinds=["code", "lean"])
    assert asked_for == {"code": 3, "lean": 3}
    asked_for.clear()
    ec.drill(new={"code": 5, "lean": 2})
    assert asked_for == {"code": 5, "lean": 2}


def test_the_old_lean_switch_still_works(asked_for):
    ec.drill(lean=False)
    assert set(asked_for) == {"code"}


def test_kinds_run_in_the_usual_order_whatever_order_is_given(monkeypatch, asked_for):
    order = []
    import lean_check
    monkeypatch.setattr(lean_check, "available", lambda: True)
    monkeypatch.setattr(ec, "due_cards", lambda new=0: [card()])
    monkeypatch.setattr(ec, "due_lean_cards", lambda new=0: ["L"])
    monkeypatch.setattr(ec, "input_round", lambda kind, cards, *a, **kw: order.append(kind.key) or False)
    ec.drill(kinds=["lean", "code"])
    assert order == ["code", "lean"]


def test_an_unknown_kind_is_one_line(asked_for, capsys):
    ec.drill(kinds=["leen"])
    ec.drill(new={"leen": 2})
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 2 and all("leen" in line and "tensors, lean, dsa, ml" in line for line in out)
    assert asked_for == {}


def test_the_removed_kinds_are_unknown(monkeypatch, asked_for, capsys):
    sent = []
    monkeypatch.setattr(ec, "_send_answer", lambda c, ease: sent.append((c.card_id, ease)))
    assert "prose" not in ec.INPUT_KINDS and "design" not in ec.INPUT_KINDS
    ec.drill(kinds=["prose"])
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 1 and "prose" in out[0]
    assert sent == [] and asked_for == {}


def test_a_cell_kind_is_pointed_at_its_notebook(asked_for, capsys):
    ec.drill(kinds=["dsa"])
    ec.drill(kinds=["code", "ml"])
    assert capsys.readouterr().out.splitlines() == ["dsa cards run in tools/drill.ipynb.", "ml cards run in tools/drill.ipynb."]
    assert asked_for == {}


def test_cli_parses_new_and_kinds():
    assert ec.parse_new("3") == 3
    assert ec.parse_new("lean=2,code=5") == {"lean": 2, "code": 5}
    with pytest.raises(ValueError):
        ec.parse_new("lean")
    a = ec.parse_args(["--new", "lean=2", "--kinds", "code,lean", "--dry-run"])
    assert a.new == {"lean": 2} and a.kinds == ["code", "lean"] and a.dry_run
    assert ec.parse_args([]).kinds is None and ec.parse_args([]).new == 0


# ---------- from the final review ----------

def test_a_kind_named_twice_sends_each_grade_once(monkeypatch):
    sent = run_drill(monkeypatch, GOOD_TYPED, kinds=["code", "code"])
    assert sent == [{"cardId": 42, "ease": ec.GOOD}]


def test_one_kind_can_be_given_as_a_string(asked_for):
    ec.drill(kinds="lean")
    assert asked_for == {"lean": 0}


# ---------- Shapes at each step, and the inputs on demand ----------

NLL_SETUP = "import numpy as np\nlogp = -(np.arange(40, dtype=float) ** 2).reshape(4, 10)   # not linear: crossing rows and labels must differ\ny = np.array([1, 0, 3, 2])"
NLL = "-logp[range(y.shape[0]), y].mean()"


def nll_card():
    return card(front="logp: (4, 10) log-probs, y: (4,) labels. NLL.", setup=NLL_SETUP, answer=NLL)


def test_a_miss_shows_the_shape_at_each_step(monkeypatch, capsys):
    sent = run_drill(monkeypatch, ["-logp[:, y].mean()", NLL], nll_card())
    assert sent == [{"cardId": 42, "ease": ec.AGAIN}]
    out = capsys.readouterr().out
    assert "Not quite: right shape (), different values" in out
    assert "    logp[:, y]          (4, 4) float64" in out      # the step the mean hid
    assert "range(" not in out.split("Right.")[0]                # his steps only: the answer isn't given away


def test_an_error_shows_the_steps_that_ran_first(monkeypatch, capsys):
    run_drill(monkeypatch, ["logp[:, y] + np.ones(3)", NLL], nll_card())
    out = capsys.readouterr().out
    assert "ValueError" in out and "    logp[:, y]  (4, 4) float64" in out


def test_a_typo_shows_no_steps(monkeypatch, capsys):
    run_drill(monkeypatch, ["nope(logp)", NLL], nll_card())
    out = capsys.readouterr().out
    assert "NameError" in out and "float64" not in out


def test_i_shows_the_inputs_and_costs_nothing(monkeypatch, capsys):
    sent = run_drill(monkeypatch, ["i", NLL], nll_card())
    assert sent == [{"cardId": 42, "ease": ec.GOOD}]             # not a miss
    out = capsys.readouterr().out
    assert "    logp  (4, 10) float64" in out and "        [1 0 3 2]" in out


def test_i_is_an_answer_when_the_card_has_an_input_called_i(monkeypatch):
    c = card(front="i: an index. Double it.", setup="i = 3", answer="i * 2")
    assert run_drill(monkeypatch, ["i", "i * 2"], c) == [{"cardId": 42, "ease": ec.AGAIN}]


def test_giving_up_shows_the_answers_steps(monkeypatch, capsys):
    run_drill(monkeypatch, ["?", NLL], nll_card())
    out = capsys.readouterr().out
    assert out.index("Answer: -logp[range") < out.index("    logp[range(y.shape[0]), y]  ") < out.index("Now type it.")


def test_other_kinds_have_no_aside(monkeypatch):
    sent, _ = run_input_round(monkeypatch, ["i", "right"])
    assert sent == [(42, ec.AGAIN)]                               # checked as an answer, as before


def test_scratch_shows_steps_and_is_not_an_attempt(monkeypatch, capsys):
    sent = run_drill(monkeypatch, ["= logp[:, y]", "=logp[", "= logp + np.ones(3)", "= " + NLL, NLL], nll_card())
    assert sent == [{"cardId": 42, "ease": ec.GOOD}]             # four tries in scratch, then right first try
    out = capsys.readouterr().out
    assert "    logp[:, y]  (4, 4) float64" in out and "SyntaxError" in out and "ValueError" in out
    assert "Not quite" not in out and out.count("Right.") == 1   # scratch never says whether it matches


def test_i_says_so_when_a_card_has_no_inputs(monkeypatch, capsys):
    c = card(front="k for nn.Linear(100, 10).", setup="import math", answer="1 / 100 ** 0.5", compare="allclose")
    assert run_drill(monkeypatch, ["i", "0.1"], c) == [{"cardId": 42, "ease": ec.GOOD}]
    assert "builds no inputs" in capsys.readouterr().out


def test_in_the_notebook_the_question_and_note_are_rendered(monkeypatch, capsys):
    shown = []
    monkeypatch.setattr(ec, "in_jupyter", lambda: True)
    monkeypatch.setattr(ec, "show_html", shown.append)
    c = card(setup="k = 2", answer="k * 2", front="k. Write twice k.", notes="Double it.",
             front_html="<code>k</code>. Write <b>twice</b> k.", notes_html="<i>Double</i> it.")
    assert run_drill(monkeypatch, ["k * 2"], c) == [{"cardId": 42, "ease": ec.GOOD}]
    assert shown == ["<b>[1/1]</b> <code>k</code>. Write <b>twice</b> k.", "<i>Double</i> it."]
    out = capsys.readouterr().out
    assert "Right." in out and "Write twice" not in out          # not printed a second time as plain text


def test_math_reads_plain_where_nothing_renders_it():
    assert ec.unmath("from \\([-k, k]\\). Write k, not \\(k^2\\).") == "from [-k, k]. Write k, not k^2."


# ---------- variants: a review shows the card or one of its rewordings ----------

VARIANT = {"front": "`k = 5`. Write **three** times k.", "setup": "k = 5", "answer": "k * 3",
           "alts": ["3 * k"], "compare": ""}


def vcard(**kw):
    f = dict(front="k. Write twice k.", setup="k = 2", answer="k * 2", notes="Scale it.", variants=[VARIANT])
    f.update(kw)
    return card(**f)


@pytest.fixture
def last_choice(monkeypatch):
    """The session rng picks the last of its choices: the last variant, when a card has any."""
    import random
    monkeypatch.setattr(random, "choice", lambda xs: xs[-1])


def anki_with_fields(monkeypatch, fields, card_id=7):
    def fake(action, **params):
        if action == "findCards":
            return [card_id]
        return [{"cardId": card_id, "fields": {k: {"value": v} for k, v in fields.items()}}]
    monkeypatch.setattr(ec, "anki", fake)


FIELDS = {"Front": "<code>k</code>. Write twice k.", "Setup": "k = 2", "Answer": "k * 2", "Compare": "",
          "Notes": "Scale it.", "Source": ""}


def test_due_cards_read_variants_and_a_note_without_the_field_loads_as_before(monkeypatch, capsys):
    import json
    from code_checks import encode
    anki_with_fields(monkeypatch, FIELDS)                          # the note type before the field existed
    (plain,) = ec.due_cards()
    assert plain.variants == [] and plain.alts == []
    assert (plain.front, plain.setup, plain.answer, plain.compare, plain.notes) == (
        "k. Write twice k.", "k = 2", "k * 2", "", "Scale it.")
    anki_with_fields(monkeypatch, {**FIELDS, "Variants": ""})
    assert ec.due_cards() == [plain]
    anki_with_fields(monkeypatch, {**FIELDS, "Variants": encode(json.dumps([VARIANT]))})
    (c,) = ec.due_cards()
    assert c.variants == [VARIANT]
    assert replace_variants(c) == plain and capsys.readouterr().out == ""
    assert "k * 3" not in repr(c)                                  # Jupyter displays return values


def replace_variants(c):
    from dataclasses import replace
    return replace(c, variants=[])


def test_a_malformed_variants_field_warns_once_and_the_card_is_drilled_without(monkeypatch, capsys):
    import json
    anki_with_fields(monkeypatch, {**FIELDS, "Variants": "[{not json"})
    (c,) = ec.due_cards()
    out = capsys.readouterr().out
    assert c.variants == [] and c.answer == "k * 2"
    assert out.count("\n") == 1 and "Card 7" in out and "Variants" in out
    for bad in ([{"front": "only a front"}], {"front": "x"}, "text", [VARIANT, 3]):
        anki_with_fields(monkeypatch, {**FIELDS, "Variants": json.dumps(bad)})
        (c,) = ec.due_cards()
        out = capsys.readouterr().out
        assert c.variants == [] and out.count("\n") == 1 and "Card 7" in out, bad


def test_a_variant_replaces_the_question_and_the_stored_card_is_graded(monkeypatch, capsys, last_choice):
    sent = run_drill(monkeypatch, ["k * 2", "3 * k"], vcard())      # the stored answer is a miss here
    assert sent == [{"cardId": 42, "ease": ec.AGAIN}]
    out = capsys.readouterr().out
    assert "[1/1] k = 5. Write three times k." in out and "Write twice" not in out
    assert "Card's version: k * 3" in out and "(Scale it.)" in out   # the note stays the stored card's


def test_the_stored_card_is_one_of_the_choices(monkeypatch, capsys):
    import random
    monkeypatch.setattr(random, "choice", lambda xs: xs[0])
    assert run_drill(monkeypatch, ["k * 2"], vcard()) == [{"cardId": 42, "ease": ec.GOOD}]
    assert "Write twice k." in capsys.readouterr().out


def test_a_card_without_variants_never_asks_the_rng(monkeypatch):
    import random
    monkeypatch.setattr(random, "choice", lambda xs: 1 / 0)
    assert run_drill(monkeypatch, ["k * 2"], vcard(variants=[])) == [{"cardId": 42, "ease": ec.GOOD}]


def test_a_variant_takes_its_own_compare_mode(monkeypatch, last_choice):
    v = {"front": "A third.", "setup": "", "answer": "1 / 3", "compare": "Allclose"}
    assert run_drill(monkeypatch, ["0.3333333333"], vcard(variants=[v])) == [{"cardId": 42, "ease": ec.GOOD}]
    shown = ec.CodeKind().present(vcard(), __import__("random"))
    assert shown.alts == ["3 * k"] and shown.compare == "" and shown.card_id == 42


def test_inputs_scratch_and_the_reference_use_the_variant_shown(monkeypatch, capsys, last_choice):
    v = {"front": "`ys: (4,)`. Its total.", "setup": "import numpy as np\nys = np.arange(4)", "answer": "ys.sum()"}
    c = vcard(setup="import numpy as np\nxs = np.arange(3)", answer="xs.sum()", variants=[v])
    sent = run_drill(monkeypatch, ["i", "= ys * 2", "ys.max()", "?", "ys.sum()"], c)
    assert sent == [{"cardId": 42, "ease": ec.AGAIN}]
    out = capsys.readouterr().out
    assert "    ys  (4,) int64" in out and "xs" not in out          # i: the variant's inputs
    assert "    ys * 2  (4,) int64" in out                          # = expr ran on them
    assert "Not quite" in out and "Answer: ys.sum()" in out         # the miss and the reference are the variant's


def test_a_variant_that_does_not_run_is_a_broken_card(monkeypatch, capsys, last_choice):
    for v in ({**VARIANT, "setup": "k = nope"}, {**VARIANT, "answer": "undefined_name"}):
        assert run_drill(monkeypatch, [], vcard(variants=[v])) == []
        assert "doesn't run" in capsys.readouterr().out


def test_in_the_notebook_the_variants_question_is_rendered(monkeypatch, last_choice):
    shown = []
    monkeypatch.setattr(ec, "in_jupyter", lambda: True)
    monkeypatch.setattr(ec, "show_html", shown.append)
    c = vcard(front_html="<code>k</code>. Write <b>twice</b> k.", notes_html="<i>Scale</i> it.")
    assert run_drill(monkeypatch, ["k * 3"], c) == [{"cardId": 42, "ease": ec.GOOD}]
    assert shown == ["<b>[1/1]</b> <code>k = 5</code>. Write <b>three</b> times k.", "<i>Scale</i> it."]


def test_a_leading_return_is_read_as_the_expression(capsys):
    kind = ec.CodeKind()
    shown = kind.present(card(), __import__("random").Random(0))
    v = kind.check(shown, 'return repeat(img, "c h w -> c h (repeat w)", repeat=2)')
    assert v.passed
    assert "return" in capsys.readouterr().out            # it says so, once, in a line
    assert kind.check(shown, 'repeat(img, "c h w -> c h (repeat w)", repeat=2)').passed
    assert capsys.readouterr().out == ""                    # and says nothing when there was none


def test_return_is_only_dropped_as_a_whole_leading_word(capsys):
    kind = ec.CodeKind()
    shown = kind.present(card(setup="returns = 3", answer="returns + 1"), __import__("random").Random(0))
    assert kind.check(shown, "returns + 1").passed and capsys.readouterr().out == ""
    assert not kind.check(shown, "return").passed           # nothing after it: still a miss
    assert not kind.check(shown, "return returns + 2").passed   # a wrong value is still wrong


def test_when_says_minutes_hours_and_days():
    assert ec.when(-60) == "in 1 minute" and ec.when(-600) == "in 10 minutes"
    assert ec.when(-5400) == "in 90 minutes" and ec.when(-3 * 3600) == "in 3 hours"
    assert ec.when(1) == "tomorrow" and ec.when(4) == "in 4 days"
    assert ec.when(None) == "" and ec.when(0) == ""


def _graded_with(monkeypatch, interval, **kw):
    monkeypatch.setattr(ec, "_send_answer", lambda c, ease: None)
    monkeypatch.setattr(ec, "_interval", lambda c: interval)
    ec._grade(card(), ec.GOOD, False, {ec.GOOD: 0, ec.HARD: 0, ec.AGAIN: 0}, **kw)


def test_a_sent_grade_says_when_the_card_comes_back(monkeypatch, capsys):
    _graded_with(monkeypatch, 4)
    assert "→ Good, back in 4 days" in capsys.readouterr().out


def test_a_held_grade_sent_quietly_says_nothing(monkeypatch, capsys):
    """The pass said when the card comes back; nothing about it lands under the next card."""
    monkeypatch.setattr(ec, "_interval", lambda c: 1 / 0)
    monkeypatch.setattr(ec, "_send_answer", lambda c, ease: None)
    ec._grade(card(), ec.GOOD, False, {ec.GOOD: 0, ec.HARD: 0, ec.AGAIN: 0}, quiet=True)
    assert capsys.readouterr().out == ""


def test_an_answer_button_is_read_as_words():
    assert ec.when_button("<\u206810\u2069m") == "in under 10 minutes" and ec.when_button("1d") == "tomorrow"
    assert ec.when_button("\u206825\u2069d") == "in 25 days" and ec.when_button("1.1mo") == "in 1.1 months"
    assert ec.when_button("1mo") == "in 1 month" and ec.when_button("2y") == "in 2 years"
    assert ec.when_button("") == "" and ec.when_button("soon") == ""


def test_next_due_asks_for_the_button_of_the_grade_and_never_raises(monkeypatch):
    buttons = [{"nextReviews": ["<10m", "5d", "6d", "7d"]}]
    monkeypatch.setattr(ec, "anki", lambda action, **p: buttons if action == "cardsInfo" else 1 / 0)
    assert ec.next_due_from_anki(card(), ec.GOOD) == "in 6 days" and ec.next_due_from_anki(card(), ec.AGAIN) == "in under 10 minutes"

    def down(action, **params):
        raise OSError("closed")
    monkeypatch.setattr(ec, "anki", down)
    assert ec.next_due_from_anki(card(), ec.GOOD) == ""


def test_no_interval_means_no_extra_words(monkeypatch, capsys):
    _graded_with(monkeypatch, None)
    assert capsys.readouterr().out == "  → Good\n\n"
    _graded_with(monkeypatch, None, quiet=True)
    assert capsys.readouterr().out == ""


def test_a_dry_run_asks_anki_nothing(monkeypatch, capsys):
    monkeypatch.setattr(ec, "_interval", lambda c: 1 / 0)
    ec._grade(card(), ec.GOOD, True, {ec.GOOD: 0, ec.HARD: 0, ec.AGAIN: 0})
    assert capsys.readouterr().out == "  → Good (dry run, not sent)\n\n"


def test_interval_is_none_when_anki_cannot_say(monkeypatch):
    def down(action, **params):
        raise OSError("closed")
    monkeypatch.setattr(ec, "anki", down)
    assert ec.interval_from_anki(card()) is None
    monkeypatch.setattr(ec, "anki", lambda action, **params: [-600] if action == "getIntervals" else 1 / 0)
    assert ec.interval_from_anki(card()) == -600


def test_the_input_round_stamps_its_rows_as_the_terminal_front_end(monkeypatch):
    import card_times
    run_input_round(monkeypatch, ["right"])
    row = card_times.read()[0]
    assert row["front_end"] == "terminal" and row["position"] == 1 and row["queue"] == 1 and row["session"]


def test_present_says_which_variant_it_chose():
    c = card()
    c.variants = [{"front": "V1", "setup": c.setup, "answer": c.answer}]
    import random
    seen = {ec.CodeKind().present(c, random.Random(s)).variant for s in range(20)}
    assert seen == {0, 1}


def skip_lines():
    import card_times
    return card_times.read(card_times.SKIPS)


def test_quitting_with_a_card_up_logs_it_as_abandoned(monkeypatch):
    assert run_drill(monkeypatch, ["q"]) == []
    assert [(l["card"], l["outcome"], l["front_end"]) for l in skip_lines()] == [(42, "abandoned", "terminal")]


def test_quitting_once_the_grade_is_decided_abandons_nothing(monkeypatch):
    run_drill(monkeypatch, ["?", "q"])
    assert skip_lines() == []


# ---------- Which accepted answer matched (Dec 19, the learning record) ----------

def test_a_pass_says_which_accepted_answer_it_matched():
    import random
    kind = ec.CodeKind()
    alt = 'repeat(img, "c h w -> c h (w repeat)", repeat=2)[..., __import__("numpy").r_[0:10:2, 1:10:2]]'
    shown = kind.present(card(variants=[{"front": "Tile it.", "setup": ec.decode(SETUP), "answer": ec.decode(ANSWER),
                                         "alts": ['einops.repeat(img, "c h w -> c h (repeat w)", repeat=2)', alt]}]),
                         random.Random(0))
    if shown.variant == 0:
        shown = kind.present(card(variants=shown.variants), random.Random(1))
    assert shown.variant == 1
    assert kind.check(shown, '  repeat(img, "c h w -> c h (repeat w)",  repeat=2) ').matched == "answer"
    assert kind.check(shown, alt).matched == "alt-2"
    assert kind.check(shown, 'np.tile(img, 2)').matched == "other"       # right by value, in his own words
    assert kind.check(shown, "img").matched is None                      # a miss matches nothing


def test_the_einops_functions_are_there_on_every_card():
    import einops
    ns = ec.namespace(card(setup="import numpy as np\nu = np.ones((2, 3))", answer="u"))
    assert all(ns[name] is getattr(einops, name) for name in ec.EINOPS)
    assert ec.evaluate('einsum(u, u, "b i, b i -> b")', ns).tolist() == [3.0, 3.0]
    assert ec.namespace(card(setup="repeat = 3", answer="repeat"))["repeat"] == 3      # the card's own name wins


def test_the_einops_functions_are_not_listed_as_inputs():
    import tensor_view
    said = str(tensor_view.inputs(ec.namespace(card(setup="import numpy as np\nu = np.ones(2)", answer="u"))))
    assert "einsum" not in said and "rearrange" not in said
