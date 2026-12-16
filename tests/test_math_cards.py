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

def test_parse_error_is_a_slip():
    v = m.check(card(), "sinn(x)")
    assert v.state == "failed" and v.log == m.SLIP

def test_bad_spec_is_undecided():
    assert m.check(card(tests="{not json"), "2").state == "undecided"

def test_registered_everywhere():
    import cell_cards, exec_cards, explainer
    assert "math" in drill_core.KEYS and drill_core.REGISTRY["math"] == ("math_cards", "MathKind")
    assert "math" in cell_cards.ALL and "math" in exec_cards.INPUT_KINDS and "math" in explainer.KIND_RULES

def test_slip_then_pass_is_hard():
    r = drill_core.Review(m.MathKind(), card(), dry_run=True)
    r.answer("sinn(x)"); r.answer("2")
    assert r.pending == drill_core.HARD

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
    import math_cards
    assert math_cards._family('{"family": "sec_values"}') == "sec_values"
    assert math_cards._family("") == "" and math_cards._family("[1]") == "" and math_cards._family("{x") == ""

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
    monkeypatch.setattr(m.exec_cards, "anki", lambda action, **p: [True] if action == "answerCards" else [])
    s.next_card()
    s.submit("3")
    s.submit("2")
    s.finish()
    assert logged == [(1, "unit-circle-value", {"function": "sec", "quadrant": "I"}, "again", 1)]
