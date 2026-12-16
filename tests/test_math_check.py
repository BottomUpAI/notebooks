from sympy import (E, Abs, Integral, Interval, Matrix, MatrixSymbol, Symbol, asec, asin, binomial,
                   cos, exp, factorial, ff, ln, log, pi, sin, sqrt, symbols, Union)
import pytest
import math_check as mc

x, n, r, a, b, c, d, u, v = symbols("x n r a b c d u v")

@pytest.mark.parametrize("typed, expected", [
    ("x^2", x**2), ("2x", 2 * x), ("2sin(x)cos(x)", 2 * sin(x) * cos(x)), ("sin x", sin(x)),
    ("sin^2(x)", sin(x)**2), ("sin^-1(x)", asin(x)), ("arcsin(x)", asin(x)), ("asin(x)", asin(x)),
    ("arcsec(x)", asec(x)), ("ln(x)", ln(x)), ("log(x)", log(x, 10)), ("log(x, 2)", log(x, 2)),
    ("e^x", exp(x)), ("exp(x)", exp(x)), ("e", E), ("pi", pi), ("sqrt(2)/2", sqrt(2) / 2),
    ("|x|", Abs(x)), ("abs(x)", Abs(x)), ("30deg", pi / 6), ("n!", factorial(n)),
    ("C(n, r)", binomial(n, r)), ("u*v - int(v, u)", u * v - Integral(v, u)),
    ("x^n/n!", x**n / factorial(n)), ("mu", Symbol("mu")), ("1/2x", x / 2),
    ("P(n, r)", ff(n, r)), ("lambda", Symbol("lambda")), ("||x|-1|", Abs(Abs(x) - 1)),
])
def test_parse(typed, expected):
    assert mc.parse(typed) == expected

def test_probability_names_are_symbols():
    assert mc.parse("P(A|B)") == Symbol("P(A|B)")
    assert mc.parse("P(A and B)") == Symbol("P(A and B)")
    assert mc.parse("P(A)") == Symbol("P(A)")
    assert mc.parse("P(A  or   B)") == Symbol("P(A or B)")

def test_interval_union():
    assert mc.parse("[0, pi/2) U (pi/2, pi]") == Union(Interval.Ropen(0, pi / 2), Interval.Lopen(pi / 2, pi))

def test_matrix_literal():
    assert mc.parse("[[d, -b], [-c, a]]/(a*d - b*c)") == Matrix([[d, -b], [-c, a]]) / (a * d - b * c)

def test_matrix_symbols_keep_order():
    A, B = MatrixSymbol("A", 3, 3), MatrixSymbol("B", 3, 3)
    got = mc.parse("B^T A^T", {"A": A, "B": B})
    assert got == B.T * A.T and got != A.T * B.T

def test_declared_names():
    from sympy import Function
    f = Function("f")
    assert mc.parse("f(x)^2", {"f": f}) == f(x)**2

@pytest.mark.parametrize("typed", ["sinn(x)", "2x +", "sec x)", "", "foo"])
def test_bad_input_is_a_parse_error(typed):
    with pytest.raises(mc.MathParseError):
        mc.parse(typed)

def test_unknown_name_message():
    with pytest.raises(mc.MathParseError, match="unknown name: sinn"):
        mc.parse("sinn(x)")

def test_evaluate_false_keeps_the_typed_shape():
    assert mc.parse("1 + 1", evaluate=False) != 2

def test_render_shows_the_reading():
    assert mc.render(mc.parse("1/2x")) == "x/2"
    assert mc.render(mc.parse("sin^2(x)")) == "sin(x)^2"

def test_latex():
    assert mc.latex(mc.parse("x/2")) == r"\frac{x}{2}"


def test_adjacent_probability_symbols_do_not_fuse():
    P = Symbol
    assert mc.parse("P(B|A)P(A)/P(B)") == P("P(B|A)") * P("P(A)") / P("P(B)")
    assert mc.parse("P(A|B)P(B)") == P("P(A|B)") * P("P(B)")
    assert mc.parse("lambda P(A)") == P("lambda") * P("P(A)")
    with pytest.raises(mc.MathParseError) as err:
        mc.parse("P(A|B)P(B) +")
    assert "_pq" not in str(err.value)


@pytest.mark.parametrize("typed", ["9^9^9^9", "10^10^10", "9**9**9", "2^100000", "100000!"])
def test_huge_numbers_are_rejected_quickly(typed):
    import time
    start = time.time()
    with pytest.raises(mc.MathParseError, match="too large"):
        mc.parse(typed)
    assert time.time() - start < 1


def test_ordinary_big_numbers_and_render_never_raise():
    assert mc.parse("2^100") == 2**100
    assert mc.parse("x^100") == x**100
    assert mc.parse("10!") == 3628800
    assert isinstance(mc.render(sympy_big()), str)


def sympy_big():
    from sympy import Integer
    return Integer(10)**5000


def test_probability_after_a_number():
    assert mc.parse("2P(A)") == 2 * Symbol("P(A)")
    assert mc.parse("1 - P(A)") == 1 - Symbol("P(A)")


@pytest.mark.parametrize("typed", ["2P(A, B, C)", "sec x)", "f(x", "P(n)"])
def test_errors_never_name_internal_helpers(typed):
    with pytest.raises(mc.MathParseError) as err:
        mc.parse(typed)
    assert "_" not in str(err.value) and "index" not in str(err.value)


# Checks and form rules

def spec(**kw): return mc.Spec(**{"forms": [], "names": {}, **kw})

def test_value_passes_exact_simplified():
    assert mc.check(spec(check="value", ask="sec(pi/3)"), "2", "2").ok

@pytest.mark.parametrize("typed, hint", [
    ("0.5", "exact values only: no decimals"),
    ("2/4", "reduce it to lowest terms"),
    ("1/sqrt(2)", "rationalize the denominator"),
])
def test_value_form_rules(typed, hint):
    r = mc.check(spec(check="value"), typed, {"0.5": "1/2", "2/4": "1/2", "1/sqrt(2)": "sqrt(2)/2"}[typed])
    assert not r.ok and r.hint == hint and not r.slip

def test_value_retyping_the_question_fails():
    r = mc.check(spec(check="value", ask="sec(pi/3)"), "sec(pi/3)", "2")
    assert not r.ok and r.hint == "that's the question: give the other side"

def test_identity_equivalent_form_passes_and_wrong_fails():
    assert mc.check(spec(check="identity", ask="sin(2x)"), "2sin(x)cos(x)", "2sin(x)cos(x)").ok
    assert not mc.check(spec(check="identity", ask="sin(2x)"), "2sin(x)", "2sin(x)cos(x)").ok

def test_identity_only_rule():
    r = mc.check(spec(check="identity", ask="cos(2x)", forms=["only:cos"]), "1 - 2sin(x)^2", "2cos(x)^2 - 1")
    assert not r.ok and r.hint == "use only cos"

def test_antiderivative_any_constant_passes():
    s = spec(check="antiderivative", integrand="sec(x)tan(x)")
    assert mc.check(s, "sec(x)", "sec(x)").ok and mc.check(s, "sec(x) + 5", "sec(x)").ok

def test_antiderivative_needs_abs():
    s = spec(check="antiderivative", integrand="1/x")
    assert not mc.check(s, "ln(x)", "ln|x|").ok and mc.check(s, "ln|x|", "ln|x|").ok

def test_undefined_points_are_skipped():
    assert mc.check(spec(check="identity", ask="tan(x)"), "sin(x)/cos(x)", "sin(x)/cos(x)").ok

def test_too_few_usable_points_is_undecided():
    r = mc.check(spec(check="identity"), "sqrt(-1 - x^2)", "sqrt(-1 - x^2)")
    assert r.undecided and not r.ok

def test_rule_over_function_symbols():
    s = spec(check="rule", names={"f": "function", "g": "function"}, ask="(f g)'")
    assert mc.check(s, "f' g + f g'", "f' g + f g'").ok
    assert not mc.check(s, "f' g'", "f' g + f g'").ok

def test_matrix_order_matters():
    s = spec(check="rule", names={"A": "matrix", "B": "matrix"}, ask="(AB)^T")
    assert mc.check(s, "B^T A^T", "B^T A^T").ok and not mc.check(s, "A^T B^T", "B^T A^T").ok

def test_matrix_entries():
    s = spec(check="matrix", names={"a": "symbol", "b": "symbol", "c": "symbol", "d": "symbol"})
    good = "[[d, -b], [-c, a]]/(a*d - b*c)"
    assert mc.check(s, good, good).ok and not mc.check(s, "[[a, -b], [-c, d]]/(a*d - b*c)", good).ok

def test_interval():
    s = spec(check="interval")
    want = "[0, pi/2) U (pi/2, pi]"
    assert mc.check(s, want, want).ok and not mc.check(s, "[0, pi]", want).ok

def test_parse_error_is_a_slip_with_no_reading():
    r = mc.check(spec(check="value"), "sinn(x)", "1")
    assert not r.ok and r.slip and r.read == "" and "sinn" in r.hint

def test_reading_is_always_reported():
    assert mc.check(spec(check="identity"), "1/2x", "1/(2x)").read == "x/2"

def test_spec_from_json_rejects_unknown_check():
    with pytest.raises(ValueError, match="check"):
        mc.spec_from_json('{"check": "guess"}')


# Beyond the brief: the rulings on evaluation, sampling and undefined answers

@pytest.mark.parametrize("typed", ["cos(pi/3)", "log(100)", "ln(e)", "asin(1/2) + 1"])
def test_value_left_unevaluated_fails(typed):
    want = {"cos(pi/3)": "1/2", "log(100)": "2", "ln(e)": "1", "asin(1/2) + 1": "pi/6 + 1"}[typed]
    r = mc.check(spec(check="value"), typed, want)
    assert not r.ok and r.hint == "evaluate it: that's still the question"

def test_wrong_value_is_told_wrong_not_unsimplified():
    r = mc.check(spec(check="value"), "2/6", "1/2")
    assert not r.ok and r.hint != "reduce it to lowest terms"

@pytest.mark.parametrize("typed", ["1/0", "0/0"])
def test_undefined_answer_never_passes(typed):
    for kind, want in [("value", "1"), ("identity", "x")]:
        r = mc.check(spec(check=kind), typed, want)
        assert not r.ok and not r.undecided and "undefined" in r.hint

def test_identity_disagreement_names_a_point():
    r = mc.check(spec(check="identity"), "2sin(x)", "2sin(x)cos(x)")
    assert r.hint.startswith("at x = ") and "yours gives" in r.hint and "the answer gives" in r.hint

def test_antiderivative_missing_abs_hint():
    r = mc.check(spec(check="antiderivative", integrand="1/x"), "ln(x)", "ln|x|")
    assert r.hint.startswith("yours isn't defined at x = -")
    assert r.hint.endswith("where the integrand is: is an absolute value missing?")

def test_antiderivative_wrong_derivative_hint():
    r = mc.check(spec(check="antiderivative", integrand="sec(x)tan(x)"), "tan(x)", "sec(x)")
    assert not r.ok and r.hint.startswith("the derivative of yours is ")

def test_checks_are_deterministic():
    s = spec(check="identity")
    assert mc.check(s, "2sin(x)", "sin(2x)") == mc.check(s, "2sin(x)", "sin(2x)")

def test_retyping_a_rule_question_fails():
    s = spec(check="rule", names={"f": "function", "g": "function"}, ask="(f g)'")
    assert mc.check(s, "(f g)'", "f' g + f g'").hint == "that's the question: give the other side"

def test_expanded_and_factored():
    assert mc.check(spec(check="identity", forms=["expanded"]), "(x+1)^2", "x^2 + 2x + 1").hint == "expand it"
    assert mc.check(spec(check="identity", forms=["factored"]), "x^2 - 1", "(x-1)(x+1)").hint == "factor it"

def test_spec_from_json():
    s = mc.spec_from_json('{"check": "antiderivative", "integrand": "1/x", "forms": ["only:ln"]}')
    assert s.check == "antiderivative" and s.integrand == "1/x" and s.var == "x"
    for bad, word in [('{"check": "value", "colour": 1}', "colour"), ('{"check": "value", "forms": ["neat"]}', "neat"),
                      ('{"check": "antiderivative"}', "integrand"), ("[1]", "object"), ("{", "JSON")]:
        with pytest.raises(ValueError, match=word):
            mc.spec_from_json(bad)

def test_declared_names_after_a_number():
    from sympy import Derivative, Function, Transpose
    f, A = Function("f"), MatrixSymbol("A", 3, 3)
    assert mc.parse("2A^T", {"A": A}) == 2 * A.T
    assert mc.parse("(A A)^T", {"A": A}, evaluate=False) == Transpose(A * A)
    assert mc.parse("2f'", {"f": f}) == 2 * Derivative(f(x), x)
    assert mc.parse("2f", {"f": f}) == 2 * f(x)

def test_narrow_domains_still_get_enough_points():
    assert mc.check(spec(check="antiderivative", integrand="1/sqrt(1 - x^2)"), "arcsin(x)", "arcsin(x)").ok

@pytest.mark.parametrize("typed, shown", [
    ("[[d, -b], [-c, a]]", "[[d, -b], [-c, a]]"), ("[0, pi/2) U (pi/2, pi]", "[0, pi/2) U (pi/2, pi]"),
    ("f' g + f g'", "f(x)*g'(x) + g(x)*f'(x)"), ("(f g)'", "(f(x)*g(x))'"), ("f''", "f''(x)"),
])
def test_render_is_one_line_in_typed_notation(typed, shown):
    from sympy import Function
    assert mc.render(mc.parse(typed, {"f": Function("f"), "g": Function("g")})) == shown

def test_antiderivative_with_a_named_constant():
    assert mc.check(spec(check="antiderivative", integrand="1/x"), "ln|x| + c", "ln|x|").ok

def test_prime_after_a_call():
    from sympy import Derivative
    assert mc.parse("sin(x)'") == Derivative(sin(x), x)
    assert mc.parse("(x^2)'").doit() == 2 * x


# Coordinator rulings after the first review

def test_plus_capital_c_is_a_constant():
    assert mc.check(spec(check="antiderivative", integrand="sec(x)tan(x)"), "sec(x) + C", "sec(x)").ok
    assert mc.parse("C(5, 2)") == 10

@pytest.mark.parametrize("ask, typed, want, ok", [
    ("det(AB)", "det(A)det(B)", "det(A)det(B)", True),
    ("det(AB)", "det(A) + det(B)", "det(A)det(B)", False),
    ("(AB)^-1", "B^-1 A^-1", "B^-1 A^-1", True),
    ("(AB)^-1", "A^-1 B^-1", "B^-1 A^-1", False),
    ("det(A^T)", "det(A)", "det(A)", True),
])
def test_matrix_rules_never_fail_a_true_fact(ask, typed, want, ok):
    s = spec(check="rule", names={"A": "matrix", "B": "matrix"}, ask=ask)
    r = mc.check(s, typed, want)
    assert r.ok is ok and (ok or r.hint)

def test_matrix_rule_proved_only_by_samples():
    from sympy import Trace, simplify
    assert simplify(Trace(A3 * B3) - Trace(B3 * A3)) != 0   # SymPy can't prove it
    assert mc._equal(Trace(A3 * B3), Trace(B3 * A3), "rule")
    assert not mc._equal(Trace(A3 * B3), Trace(A3) * Trace(B3), "rule")

A3, B3 = MatrixSymbol("A", 3, 3), MatrixSymbol("B", 3, 3)

def test_degrees_are_notation_not_a_fraction():
    assert mc.check(spec(check="value"), "30deg", "30deg").ok
    assert mc.check(spec(check="value"), "30deg", "pi/6").ok
    assert mc.check(spec(check="value"), "0.5deg", "pi/360").hint == "exact values only: no decimals"

def test_render_det():
    assert mc.render(mc.parse("det(A)det(B)", {"A": A3, "B": B3})) == "det(A)*det(B)"


# Task review fixes

def test_identity_answer_must_be_defined_where_the_answer_is():
    s = spec(check="identity", ask="ln(x^2)")
    r = mc.check(s, "2ln(x)", "2ln|x|")
    assert not r.ok and r.hint.startswith("yours isn't defined at x = -")
    assert mc.check(s, "2ln|x|", "2ln|x|").ok

@pytest.mark.parametrize("typed", ["sin(x*2)", "sin(x+x)"])
def test_rearranged_question_is_still_the_question(typed):
    s = spec(check="identity", ask="sin(2x)")
    assert mc.check(s, typed, "2sin(x)cos(x)").hint == "that's the question: give the other side"
    assert mc.check(s, "2sin(x)cos(x)", "2sin(x)cos(x)").ok

@pytest.mark.parametrize("kind, typed, want", [
    ("value", "1.41", "sqrt(2)"), ("value", "0.333", "1/3"), ("identity", "1.41sin(x)", "sqrt(2)sin(x)"),
])
def test_unequal_decimals_are_told_exact_values_only(kind, typed, want):
    assert mc.check(spec(check=kind), typed, want).hint == "exact values only: no decimals"

def test_only_rule_allows_absolute_value():
    s = spec(check="antiderivative", integrand="1/x", forms=["only:ln"])
    assert mc.check(s, "ln|x| + C", "ln|x|").ok

def test_identity_hint_names_the_variable_once():
    import re
    hint = mc.check(spec(check="identity"), "2sin(x)", "2sin(x)cos(x)").hint
    assert re.fullmatch(r"at x = -?[\d.]+ yours gives -?[\d.e+-]+, the answer gives -?[\d.e+-]+", hint), hint

@pytest.mark.parametrize("typed, want", [("sqrt(8)", "2sqrt(2)"), ("sqrt(4)", "2"), ("2^2", "4")])
def test_value_unsimplified_radicals_and_powers(typed, want):
    assert mc.check(spec(check="value"), typed, want).hint == "simplify the radical or power"

@pytest.mark.parametrize("typed", ["2sqrt(2)", "sqrt(3)/2", "2^(1/3)", "1/4", "-1/2"])
def test_value_simplified_forms_pass(typed):
    assert mc.check(spec(check="value"), typed, typed).ok

def test_spec_from_json_checks_ask_and_names():
    with pytest.raises(ValueError, match="ask"):
        mc.spec_from_json('{"check": "identity", "ask": "sin(2x"}')
    with pytest.raises(ValueError, match="names"):
        mc.spec_from_json('{"check": "rule", "names": {"f": 1}}')
    assert mc.spec_from_json('{"check": "rule", "names": {"f": "function"}, "ask": "(f^2)\'"}').ask

def test_parenthesized_transpose_reads_as_transpose():
    s = spec(check="rule", names={"A": "matrix", "B": "matrix"}, ask="(AB)^T")
    assert mc.check(s, "(B^(T) A^(T))", "B^T A^T").ok
    r = mc.check(s, "(AB)^(T)", "B^T A^T")   # the question itself, not an answer
    assert not r.ok and r.hint


def test_undefined_is_a_value_answer_only_where_the_reference_is_undefined():
    spec = mc.spec_from_json('{"check": "value", "ask": "tan(pi/2)"}')
    assert mc.check(spec, "undefined", "undefined").ok
    assert mc.check(spec, " Undefined ", "undefined").ok
    r = mc.check(spec, "1", "undefined")
    assert not r.ok and not r.slip and "undefined" in r.hint
    r = mc.check(mc.spec_from_json('{"check": "value", "ask": "sec(pi/3)"}'), "undefined", "2")
    assert not r.ok and not r.slip and r.read == "undefined"

def test_render_writes_ln_and_bars_as_typed():
    """`log` alone is base 10 in his notation, so the natural log is shown as ln; Abs as bars."""
    assert mc.render(mc.parse("ln(x) + ln(y)")) == "ln(x) + ln(y)"
    assert mc.render(mc.parse("|x|")) == "|x|"
    assert mc.parse(mc.render(mc.parse("log(x)"))) == mc.parse("log(x)")
    assert mc.parse(mc.render(mc.parse("ln|x| + 2"))) == mc.parse("ln|x| + 2")
    assert mc.latex(mc.parse("ln(x)")) == r"\ln{\left(x \right)}"

def test_change_of_base_card_refuses_the_question_itself():
    card = spec(check="identity", ask="log(x, b)")
    r = mc.check(card, "log(x, b)", "ln(x)/ln(b)")
    assert not r.ok and r.hint == mc.MESSAGES["no-ask"]
    assert mc.check(card, "ln(x)/ln(b)", "ln(x)/ln(b)").ok
    assert not mc.check(card, "ln(b)/ln(x)", "ln(x)/ln(b)").ok

def test_a_log_with_a_base_is_still_evaluated_on_a_value_card():
    card = spec(check="value", ask="log(8, 2)")
    assert mc.check(spec(check="value"), "log(8, 2)", "3").hint == mc.MESSAGES["evaluated"]
    assert mc.check(card, "log(8, 2)", "3").hint == mc.MESSAGES["no-ask"]
    assert mc.check(card, "3", "3").ok
    assert mc.check(spec(check="value"), "log(100)", "2").hint == mc.MESSAGES["evaluated"]

@pytest.mark.parametrize("typed, expected", [("log(2)", "log(2)"), ("log(3, 2)", "ln(3)/ln(2)"),
                                             ("1 + log(5)", "1 + log(5)")])
def test_a_log_with_no_closed_form_is_already_evaluated(typed, expected):
    assert mc.check(spec(check="value"), typed, expected).ok

def test_a_log_with_a_closed_form_still_must_be_evaluated():
    assert mc.check(spec(check="value"), "log(8, 2)", "3").hint == mc.MESSAGES["evaluated"]

@pytest.mark.parametrize("ask, typed", [("e^ln(x)", "exp(ln(x))"), ("e^ln(x)", "e^ln(x)"),
                                        ("exp(ln(x))", "e^ln(x)"), ("ln(e^x)", "ln(exp(x))")])
def test_exp_and_e_to_a_power_are_the_same_question(ask, typed):
    card = spec(check="identity", ask=ask)
    assert mc.check(card, typed, "x").hint == mc.MESSAGES["no-ask"]
    assert mc.check(card, "x", "x").ok

def test_render_keeps_the_base_of_a_log():
    assert mc.render(mc.parse("log(x, b)", evaluate=False)) == "log(x, b)"
    assert mc.render(mc.parse("log(x, 10)", evaluate=False)) == "log(x)"


# Final review fixes

def test_domain_guard_sees_every_subexpression_of_the_expected_side():
    """ln(x) - ln(y) is real at x, y < 0 (the i*pi parts cancel), but neither log is defined there."""
    s = spec(check="identity", ask="ln(x/y)")
    r = mc.check(s, "ln(x)/ln(y)", "ln(x) - ln(y)")
    assert not r.ok and not r.undecided and "absolute value" not in r.hint
    assert mc.check(s, "ln(x) + ln(1/y)", "ln(x) - ln(y)").ok

def test_domain_guard_still_catches_a_missing_absolute_value():
    r = mc.check(spec(check="identity", ask="ln(x^2)"), "2ln(x)", "2ln|x|")
    assert not r.ok and r.hint.endswith("is an absolute value missing?")
    r = mc.check(spec(check="antiderivative", integrand="1/x"), "ln(x)", "ln|x|")
    assert not r.ok and r.hint.endswith("is an absolute value missing?")

@pytest.mark.parametrize("typed, want", [
    ("1+1", "2"), ("pi/2 + pi/2", "pi"), ("1/(1/2)", "2"), ("1 - 1/2", "1/2"), ("(1/2)/3", "1/6"),
    ("3*2", "6"), ("1/(2*3)", "1/6"), ("sqrt(2)/4 + sqrt(2)/4", "sqrt(2)/2")])
def test_unperformed_arithmetic_is_not_evaluated(typed, want):
    r = mc.check(spec(check="value"), typed, want)
    assert not r.ok and r.hint == "evaluate it: that's still the question"

@pytest.mark.parametrize("typed", [
    "2sqrt(3)/3", "-sqrt(2)/2", "(sqrt(6)-sqrt(2))/4", "1 + sqrt(2)", "pi/6", "-1/2", "-3/4",
    "-2*sqrt(3)/3", "pi/6 + 1", "2 - sqrt(3)"])
def test_simplified_values_pass_the_evaluated_rule(typed):
    assert mc.check(spec(check="value"), typed, typed).ok

def test_expanded_judges_the_typed_shape():
    s = spec(check="identity", forms=["expanded"])
    assert mc.check(s, "2(2x+3)", "4x + 6").hint == "expand it"
    assert mc.check(s, "4x + 6", "4x + 6").ok
    assert mc.check(s, "x^2 + 2x + 1", "(x+1)^2").ok
    assert mc.check(s, "1/(x+1) + x", "1/(x+1) + x").ok   # a denominator isn't a product to expand

def test_factored_judges_the_typed_shape():
    s = spec(check="identity", forms=["factored"])
    assert mc.check(s, "2(x-1)(x+1)", "2x^2 - 2").ok
    assert mc.check(s, "(1-x)(1+x)", "1 - x^2").ok
    assert mc.check(s, "(x+1)^2 (x-2)", "(x+1)^2 (x-2)").ok
    assert mc.check(s, "x^2 - 1", "(x-1)(x+1)").hint == "factor it"
    assert mc.check(s, "(2x-2)(x+1)", "2(x-1)(x+1)").hint == "factor it"   # the 2 is a common factor left in
    assert mc.check(s, "(x^2-1)(x+2)", "(x-1)(x+1)(x+2)").hint == "factor it"

def test_factored_echo_shows_the_typed_product():
    r = mc.check(spec(check="identity", forms=["factored"]), "2(x-1)(x+1)", "2x^2 - 2")
    assert "(2*x - 2)" not in r.read

def test_only_ln_refuses_a_log_with_a_base():
    s = spec(check="identity", forms=["only:ln"])
    assert mc.check(s, "log(x)/log(b)", "ln(x)/ln(b)").hint == "use only ln"
    assert mc.check(s, "log(x, e)", "ln(x)").hint == "use only ln"
    assert mc.check(s, "ln(x)/ln(b)", "ln(x)/ln(b)").ok

def test_no_logs_rule():
    s = spec(check="identity", forms=["no-logs"])
    assert mc.check(s, "e^(ln(x^2))", "x^2").hint == "type it without logs"
    assert mc.check(s, "x^2", "x^2").ok

@pytest.mark.parametrize("typed, shown", [
    ("log(x)", "log(x)"), ("2log(x) + 1", "2*log(x) + 1"), ("log(x) + log(y)", "log(x) + log(y)"),
    ("ln(x)/ln(10)", "log(x)"), ("log(x, 2)", "ln(x)/ln(2)"), ("ln(x)/ln(b)", "ln(x)/ln(b)"),
    ("e^x", "e^x"), ("e^(2x)", "e^(2*x)"), ("x e^(-x^2)", "x*e^(-x^2)"), ("exp(x) + 1", "e^x + 1"),
    ("e", "e"), ("e^2x", "x*e^2")])
def test_the_echo_writes_base_ten_logs_and_powers_of_e_as_typed(typed, shown):
    assert mc.render(mc.parse(typed)) == shown
    assert mc.parse(shown) == mc.parse(typed)   # the echo reads back as the same thing

def test_latex_writes_base_ten_logs_as_log():
    assert mc.latex(mc.parse("log(x)")) == r"\log{\left(x \right)}"
    assert mc.latex(mc.parse("2log(x)")) == r"2 \log{\left(x \right)}"
    assert mc.latex(mc.parse("log(x, b)", evaluate=False)) == r"\log_{b}{\left(x \right)}"
    assert mc.latex(mc.parse("e^(2x)")) == r"e^{2 x}"


# Powers of e are values

@pytest.mark.parametrize("typed", ["e^2", "1/e", "e^(-1)", "exp(2)", "e^(1/2)", "e", "2e^3"])
def test_a_power_of_e_is_already_evaluated(typed):
    assert mc.check(spec(check="value"), typed, typed).ok

@pytest.mark.parametrize("typed, want", [("e^0", "1"), ("e^(ln(3))", "3"), ("exp(ln(2))", "2")])
def test_a_power_of_e_with_a_closed_form_still_must_be_evaluated(typed, want):
    assert mc.check(spec(check="value"), typed, want).hint == mc.MESSAGES["evaluated"]
