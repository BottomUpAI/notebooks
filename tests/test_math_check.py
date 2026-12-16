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
