import random, time
import drill_core, math_cards as m

def card(**kw):
    base = dict(card_id=1, front="$\\sec(\\pi/3)$ = ?", solution="2",
                tests='{"check": "value", "ask": "sec(pi/3)"}', notes="", variants=[])
    return m.MathCard(**{**base, **kw})

def test_pass_reports_the_reading():
    v = m.check(card(), "2")
    assert v.state == "passed" and v.message == "read as: 2"

def test_misread_is_a_real_miss():
    v = m.check(card(solution="1/(2x)", tests='{"check": "identity"}'), "1/2x")
    assert v.state == "failed" and v.log is None and v.message.startswith("read as: x/2")

def test_parse_error_is_a_typo():
    v = m.check(card(), "sinn(x)")
    assert v.state == "typo" and v.log == m.SLIP

def test_bad_spec_is_undecided():
    assert m.check(card(tests="{not json"), "2").state == "undecided"

def test_registered_everywhere():
    import cell_cards, exec_cards, explainer
    assert "math" in drill_core.KEYS and drill_core.REGISTRY["math"] == ("math_cards", "MathKind")
    assert "math" in cell_cards.ALL and "math" in exec_cards.INPUT_KINDS and "math" in explainer.KIND_RULES

def test_typo_then_pass_is_good():
    r = drill_core.Review(m.MathKind(), card(), dry_run=True)
    r.answer("sinn(x)"); r.answer("2")
    assert r.pending == drill_core.GOOD

def test_misread_then_pass_is_again():
    r = drill_core.Review(m.MathKind(), card(solution="1/(2x)", tests='{"check": "identity"}'), dry_run=True)
    r.answer("1/2x"); r.answer("1/(2x)")
    assert r.pending == drill_core.AGAIN

def test_failed_message_has_reading_then_hint():
    v = m.check(card(solution="1/(2x)", tests='{"check": "identity"}'), "1/2x")
    assert "\n" in v.message

def test_pass_line_is_the_message():
    k = m.MathKind()
    v = m.check(card(), "2")
    assert k.pass_line(v) == "read as: 2"
    assert drill_core.Kind().pass_line(v) == ""

def test_present_picks_a_variant():
    c = card(variants=[{"front": "v", "solution": "3", "tests": '{"check": "value"}'}])
    seen = {m.MathKind().present(c, random.Random(i)).solution for i in range(20)}
    assert seen == {"2", "3"}

def test_kind_basics():
    k = m.MathKind()
    assert k.key == k.log_name == k.rules == "math" and not k.is_multiline(card()) and k.answer_text(card()) == "2"

def test_a_hang_is_undecided_not_a_freeze(monkeypatch):
    monkeypatch.setattr(m, "TIME_LIMIT", 0.3)
    monkeypatch.setattr(m.math_check, "check", lambda *a: time.sleep(5))
    t = time.time()
    v = m.check(card(), "2")
    assert v.state == "undecided" and time.time() - t < 2

def test_the_matrix_card_that_hung_now_answers():
    c = card(solution="B^T A^T", tests='{"check": "rule", "ask": "(AB)^T", "names": {"A": "matrix", "B": "matrix"}}')
    t = time.time()
    assert m.check(c, "(AB)^(T)").state == "failed"
    assert m.check(c, "(B^T A^T)").state == "passed"
    assert time.time() - t < 4


def test_family_is_read_from_the_variants_field():
    import card_fields
    assert card_fields.family_of('{"family": "sec_values"}') == "sec_values"
    assert card_fields.family_of("") == "" and card_fields.family_of("[1]") == "" and card_fields.family_of("{x") == ""

def test_family_card_presents_a_generated_instance(monkeypatch):
    import sys, types
    fake = types.SimpleNamespace(instance=lambda name, rng: {
        "front": f"{name}?", "solution": "2", "tests": '{"check": "value"}', "axes": {"function": "sec"}})
    monkeypatch.setitem(sys.modules, "math_families", fake)
    shown = m.MathKind().present(card(family="sec_values"), random.Random(0))
    assert shown.front == "sec_values?" and shown.solution == "2"

def test_start_accepts_the_math_key():
    plan = drill_core.plan(["math"], {"math": 1}, make=lambda key: key)
    assert plan == [("math", 1)]
    assert "math" in drill_core.SHOWN_KEYS and drill_core.SHOWN_AS["math"] == "Math"


def test_family_review_reaches_the_family_log(monkeypatch):
    import sys, types, cell_cards
    logged = []
    monkeypatch.setattr(cell_cards.family_log, "record", lambda *a: logged.append(a))
    fake = types.SimpleNamespace(instance=lambda name, rng: {
        "front": "sec?", "solution": "2", "tests": '{"check": "value"}', "notes": "",
        "axes": {"function": "sec", "quadrant": "I"}})
    monkeypatch.setitem(sys.modules, "math_families", fake)
    s = cell_cards.Session([(m.MathKind(), card(family="unit-circle-value"))], dry_run=False)
    import exec_cards
    monkeypatch.setattr(exec_cards, "anki", lambda action, **p: [True] if action == "answerCards" else [])
    s.next_card()
    s.submit("3")
    s.submit("2")
    s.finish()
    assert logged == [(1, "unit-circle-value", {"function": "sec", "quadrant": "I"}, "again", 1)]


def test_an_unexpected_error_is_undecided_not_a_crash(monkeypatch):
    v = m.check(card(solution="1", tests='{"check": "value"}'), "e^(e^(e^(e^10)))")
    assert v.state in ("undecided", "failed")
    v = m.check(card(solution="2 +", tests='{"check": "value"}'), "2")
    assert v.state == "undecided" and v.message.startswith("the check broke")
    def boom(*a):
        raise OverflowError("int too large")
    monkeypatch.setattr(m.math_check, "check", boom)
    v = m.check(card(), "2")
    assert v.state == "undecided" and "OverflowError" in v.message


def test_a_math_pass_doesnt_offer_lower(monkeypatch, capsys):
    import cell_cards
    s = cell_cards.Session([(m.MathKind(), card())], dry_run=True)
    s.next_card()
    s.submit("2")
    out = capsys.readouterr().out
    assert "Passed" in out and "read as: 2" in out and "lower()" not in out


def test_the_terminal_shows_a_family_front_as_plain_text(capsys):
    import math_families
    rng = random.Random(3)
    shown = m.MathKind().present(card(family="unit-circle-value"), rng)
    assert "$" in shown.front   # the notebook typesets the LaTeX front
    m.MathKind().show("[1/1]", shown)
    out = capsys.readouterr().out
    assert out.startswith("[1/1] Find the exact value of ") and "$" not in out and "\\" not in out
    ask = m.math_check.spec_from_json(shown.tests).ask
    assert m.math_check.render(m.math_check.parse(ask, evaluate=False)) in out
