"""Reading and showing math the way Nathan types it: the notation layer of the `math` card kind.

He types one expression in plain notation (`2sin(x)cos(x)`, `sin^2(x)`, `e^x`, `P(A|B)`,
`[[d, -b], [-c, a]]/(a*d - b*c)`); `parse` reads it with SymPy and returns the expression.
`render` shows what was read, one line in the same notation (`1/2x` shows as `x/2`), and
`latex` gives the typeset form. The checks and form rules build on `parse`.

Multi-letter names are whole symbols only when they are in the fixed table below (functions,
`pi`, `e`, Greek letter names) or declared by the card through `names`; any other
multi-letter name is a `MathParseError`, so `sinn(x)` and `xy` are caught instead of read as
products. Single letters are symbols. `parse` uses `evaluate=True` unless told otherwise.
"""

from __future__ import annotations

import json
import math
import random
import re
from dataclasses import dataclass, field, fields

import sympy
from sympy.core.function import AppliedUndef
from sympy.matrices.expressions import MatrixExpr
from sympy.printing.latex import LatexPrinter
from sympy.printing.str import StrPrinter
from sympy.parsing.sympy_parser import (
    convert_xor, factorial_notation, function_exponentiation, implicit_application,
    implicit_multiplication, parse_expr, standard_transformations)

TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication, implicit_application, convert_xor,
    function_exponentiation, factorial_notation)   # convert_xor first: exponentiation reads `**`

TRIG = ("sin", "cos", "tan", "csc", "sec", "cot")
GREEK = ("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron "
         "rho sigma tau upsilon phi chi psi omega "
         "Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega").split()


class MathParseError(ValueError):
    """What he typed can't be read as math."""


def _log(x, base=None, evaluate=True):
    """`log(x)` is base 10, as MathAcademy writes it; `ln` is the natural log. Unevaluated, it
    stays one log-with-base node, `log(x, b)`, distinct from `ln(x)/ln(b)`: the no-ask rule can
    then refuse the question typed back on a change-of-base card, and the evaluated rule still
    sees a `log(100)` left unevaluated."""
    base = 10 if base is None else base
    return sympy.log(x, base) if evaluate else sympy.log(x, base, evaluate=False)


def _permutations(n, r, **_):
    return sympy.ff(n, r)


def _integral(f, *variables, **_):
    return sympy.Integral(f, *variables)


def _factorial(n):
    """factorial_notation calls this while reading, so the size check has to be here."""
    if getattr(n, "is_number", False) and float(n) > 5000:
        raise MathParseError("that number is too large")
    return sympy.factorial(n)


_FUNCTIONS = {
    **{name: getattr(sympy, name) for name in TRIG},
    **{"a" + name: getattr(sympy, "a" + name) for name in TRIG},
    "ln": sympy.log, "log": _log, "exp": sympy.exp, "sqrt": sympy.sqrt, "abs": sympy.Abs,
    "C": sympy.binomial, "P": _permutations, "int": _integral, "det": sympy.det,
    "Matrix": sympy.Matrix,
}
_CONSTANTS = {"e": sympy.E, "pi": sympy.pi, "oo": sympy.oo}
_GREEK = {name: sympy.Symbol(name) for name in GREEK if name != "pi"}
_BASE = {**_FUNCTIONS, **_CONSTANTS, **_GREEK}
# What parse_expr needs to build numbers and symbols; nothing else from sympy is in scope,
# so `I`, `N`, `S`, `Q` are plain letters here.
_GLOBALS = {"Integer": sympy.Integer, "Float": sympy.Float, "Rational": sympy.Rational,
            "Symbol": sympy.Symbol, "Function": sympy.Function, "factorial": _factorial,
            "factorial2": sympy.factorial2,
            "Add": sympy.Add, "Mul": sympy.Mul, "Pow": sympy.Pow}   # the last three: evaluate=False

_PROBABILITY_INSIDE = re.compile(r"\||\b(?:and|or|not)\b|^[A-Z]$")


def _matching(text: str, start: int) -> int:
    """Index of the bracket closing the one at `start`, or -1."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] in "([":
            depth += 1
        elif text[i] in ")]":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _opening(text: str, close: int) -> int:
    """Index of the bracket opening the one closing at `close`, or -1."""
    depth = 0
    for i in range(close, -1, -1):
        if text[i] in ")]":
            depth += 1
        elif text[i] in "([":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _call_start(text: str, start: int) -> int:
    """Move back over a call's name, which belongs to the operand: `sin(x)'`, `_T(A)^T`."""
    while start > 0 and (text[start - 1].isalnum() or text[start - 1] == "_"):
        start -= 1
    return start


def _transposes(text: str, matrix_names: list[str]) -> str:
    """`X^T` becomes `_T(X)`, so an unevaluated reading keeps `(AB)^T` as typed."""
    names = "|".join(re.escape(k) for k in matrix_names) or "(?!)"
    while (m := re.search(rf"(?:[)\]]|(?<![A-Za-z_])(?:{names}))\s*\^\s*T\b", text)):
        end = m.start() + len(m[0].split("^")[0].rstrip())
        start = _call_start(text, _opening(text, end - 1)) if text[end - 1] in ")]" else m.start()
        if start < 0:
            break
        text = f"{text[:start]} _T({text[start:end]}){text[m.end():]}"
    return text


def _split_top_level(text: str, sep: str = ",") -> list[str]:
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(text):
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        elif ch == sep and depth == 0:
            parts.append(text[start:i])
            start = i + 1
    parts.append(text[start:])
    return parts


def _probability_symbols(text: str, placeholders: dict) -> str:
    """`P(A|B)`, `P(A and B)`, `P(A)` are names of probabilities, not products or calls."""
    out, i = [], 0
    for m in re.finditer(r"(?<![A-Za-z_])P\s*\(", text):   # `2P(A)` too
        if m.start() < i:
            continue
        close = _matching(text, m.end() - 1)
        if close < 0:
            continue
        inside = text[m.end():close].strip()
        if _PROBABILITY_INSIDE.search(inside):
            key = f"_pq{len(placeholders)}"
            placeholders[key] = sympy.Symbol("P(" + " ".join(inside.split()) + ")")
            out.append(text[i:m.start()] + f"({key})")   # parenthesized so neighbors never fuse
            i = close + 1
    return "".join(out) + text[i:]


def _pipes_to_abs(text: str) -> str:
    previous = None
    while previous != text:
        previous = text
        text = re.sub(r"\|([^|]+)\|", r"(abs(\1))", text)   # `ln|x|` must not fuse to `lnabs`
    return text


def _matrix_literals(text: str) -> str:
    out, i = [], 0
    while i < len(text):
        if text[i] == "[" and text[i + 1:].lstrip().startswith("["):
            close = _matching(text, i)
            if close > 0:
                out.append("Matrix(" + text[i:close + 1] + ")")
                i = close + 1
                continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _as_interval(text: str, names, evaluate, var):
    """An interval or union of intervals, or None when the text is something else."""
    pieces = [p.strip() for p in re.split(r"\s+U\s+|∪", text)]
    result = []
    for piece in pieces:
        if (len(piece) < 5 or piece[0] not in "([" or piece[-1] not in ")]"
                or piece.startswith("[[") or _matching(piece, 0) != len(piece) - 1):
            return None
        ends = _split_top_level(piece[1:-1])
        if len(ends) != 2:
            return None
        low, high = (_parse_core(e, names, evaluate, var) for e in ends)
        result.append(sympy.Interval(low, high, left_open=piece[0] == "(", right_open=piece[-1] == ")"))
    return sympy.Union(*result)


def _primes(text: str, functions: list[str], var: str) -> str:
    """`f` alone is f(x); `f'` is its derivative, `f'(g(x))` the derivative at g(x); `(f g)'` is
    the derivative of what's in the brackets, left unevaluated until a check calls `doit`."""
    for name in functions:
        text = re.sub(rf"(?<![A-Za-z_]){name}\b(?!\s*[('])", f"{name}({var})", text)
        text = re.sub(rf"(?<![A-Za-z_]){name}('+)\s*\(", lambda m: f" _D({name}, {len(m[1])}, ", text)
        text = re.sub(rf"(?<![A-Za-z_]){name}('+)", lambda m: f" _D({name}, {len(m[1])}, {var})", text)
    while (m := re.search(r"\)('+)", text)):
        start = _call_start(text, _opening(text, m.start()))
        if start < 0:
            break
        text = f"{text[:start]} _d({text[start:m.start() + 1]}, {len(m[1])}){text[m.end():]}"
    if "'" in text:
        raise MathParseError("a ' can only follow a declared function or a closing bracket")
    return text


def _derivative_helpers(var: str) -> dict:
    x, t = sympy.Symbol(var), sympy.Dummy("t")
    return {"_d": lambda expr, k, **_: sympy.Derivative(expr, (x, k)),
            "_D": lambda f, k, at, **_: sympy.Lambda(t, sympy.Derivative(f(t), (t, k)))(at)}


def _check_names(text: str, allowed: set[str]) -> None:
    for name in re.findall(r"[A-Za-z_][A-Za-z_0-9]*", text):
        if len(name) > 1 and name not in allowed:
            raise MathParseError(f"unknown name: {name}")


def _parse_core(text: str, names, evaluate: bool, var: str = "x"):
    names = names or {}
    text = typed = text.strip()
    if not text:
        raise MathParseError("nothing to read")
    placeholders: dict[str, object] = {}
    text = _probability_symbols(text, placeholders)
    if re.search(r"\d\s*deg\b", text):   # `30deg` is notation, read as pi/6 even unevaluated
        placeholders["_deg"] = lambda n, **_: n * sympy.pi / 180
        text = re.sub(r"(\d+(?:\.\d+)?)\s*deg\b", r" _deg(\1)", text)
    if re.search(r"(?<![A-Za-z_])C\b(?!\s*\()", text):   # `+ C` is a constant; `C(n, r)` choose
        placeholders["_C"] = sympy.Symbol("C")
        text = re.sub(r"(?<![A-Za-z_])C\b(?!\s*\()", "(_C)", text)
    text = _pipes_to_abs(text)
    if "|" in text:
        raise MathParseError("unmatched |")
    inverse = "|".join(TRIG)
    text = re.sub(rf"\b({inverse})\s*\^\s*-\s*1\s*\(", r"a\1(", text)
    text = re.sub(rf"\barc({inverse})\b", r"a\1", text)
    if re.search(r"\blambda\b", text):
        placeholders["_lambda"] = sympy.Symbol("lambda")
        text = re.sub(r"\blambda\b", "(_lambda)", text)
    functions = [k for k, v in names.items() if isinstance(v, sympy.FunctionClass)]
    if functions or "'" in text:
        text = _primes(text, functions, var)
        placeholders.update(_derivative_helpers(var))
    matrix_names = [k for k, v in names.items() if isinstance(v, (MatrixExpr, sympy.MatrixBase))]
    text = re.sub(r"\b[A-Z]{2,}\b",   # `AB` with A and B declared matrices is their product
                  lambda m: " ".join(m[0]) if set(m[0]) <= set(matrix_names) else m[0], text)
    text = re.sub(r"\^\s*\(\s*T\s*\)", "^T", text)   # `^(T)` is `^T`; a symbolic matrix power never returns
    text = _transposes(text, matrix_names)
    _check_names(text, set(_BASE) | set(names) | set(placeholders) | {"_T"})
    text = _matrix_literals(text)
    local = {**_BASE, **names, **placeholders}

    def read(evaluate_now: bool):
        exact = {"_T": lambda m: m.T} if evaluate_now else {   # `(AB)^T`, `det(AB)` stay as typed
            "_T": sympy.Transpose, "det": lambda m, **_: sympy.Determinant(m)}
        return parse_expr(text, local_dict={**local, **exact}, global_dict=dict(_GLOBALS),
                          transformations=TRANSFORMATIONS, evaluate=evaluate_now)
    try:
        result = read(False)   # builds the tree without computing, so the size check comes first
        _check_size(result)
        if evaluate:
            result = read(True)
    except MathParseError:
        raise
    except SyntaxError as err:
        raise MathParseError(f"can't read {typed!r}: {err.msg}") from err
    except Exception as err:   # TokenError, TypeError ...: their text names SymPy's internals
        raise MathParseError(f"can't read {typed!r}: check the parentheses, commas and operators") from err
    if not isinstance(result, (sympy.Basic, sympy.MatrixBase)):
        raise MathParseError(f"can't read {typed!r} as a math expression")
    return result


MAX_DIGITS = 1000


def _magnitude(node) -> float:
    """Upper estimate of log10 |value| of a number-like subtree, without computing it."""
    if isinstance(node, sympy.MatrixBase):
        return max([_magnitude(entry) for entry in node] or [0.0])
    if not isinstance(node, sympy.Basic):
        return 0.0
    if node.is_Number:
        return math.log10(abs(float(node))) if node != 0 and abs(node) < 10**300 else (
            0.0 if node == 0 else float(len(str(abs(int(node)))) if node.is_Integer else 300))
    if isinstance(node, sympy.Pow):
        base, exponent = (_magnitude(a) for a in node.args)
        if exponent > 6:   # an exponent past a million
            if base > 0 or not node.args[0].is_Number:
                raise MathParseError("that number is too large")
            return 0.0
        size = max(base, 0.0) * (10 ** exponent if node.args[1].is_Number else 1.0)
        if node.args[1].is_Number and node.args[1] < 0:
            return 0.0
        return _checked(size)
    if isinstance(node, sympy.Mul):
        return _checked(sum(_magnitude(a) for a in node.args))
    parts = [_magnitude(a) for a in node.args]
    return max(parts, default=0.0)


def _checked(digits: float) -> float:
    if digits > MAX_DIGITS:
        raise MathParseError("that number is too large")
    return digits


def _check_size(tree) -> None:
    _magnitude(tree)


def parse(text: str, names: dict[str, object] | None = None, evaluate: bool = True, var: str = "x"):
    """Read `text` as one math expression; `names` maps the extra symbols a card declares
    (`{"f": Function("f")}`, `{"A": MatrixSymbol("A", n, n)}`). A declared function typed bare
    (`f`, `f'`) is applied to `var`. Raises MathParseError."""
    if not isinstance(text, str) or not text.strip():
        raise MathParseError("nothing to read")
    interval = _as_interval(text.strip(), names, evaluate, var) if re.search(r"[,]", text) else None
    return interval if interval is not None else _parse_core(text, names, evaluate, var)


class _Printer(StrPrinter):
    """Matrices, intervals, derivatives, ln and |x| in the notation he types, on one line."""

    def _print_MatrixBase(self, m):
        return "[" + ", ".join("[" + ", ".join(map(self._print, row)) + "]" for row in m.tolist()) + "]"

    _print_ImmutableDenseMatrix = _print_MutableDenseMatrix = _print_MatrixBase

    def _print_Interval(self, i):
        return f"{'(' if i.left_open else '['}{self._print(i.start)}, {self._print(i.end)}{')' if i.right_open else ']'}"

    def _print_log(self, e):   # `log` alone is base 10 in his notation, so the natural log is ln
        if len(e.args) == 2:   # a log with a base: unevaluated, or base 10 put back by _base_ten
            base = "" if e.args[1] == 10 else f", {self._print(e.args[1])}"
            return f"log({self._print(e.args[0])}{base})"
        return f"ln({self._print(e.args[0])})"

    def _print_exp(self, e):   # he types e^x and e^(2x)
        power = e.args[0]
        shown = self._print(power)
        return f"e^{shown}" if power.is_Symbol or (power.is_Integer and power >= 0) else f"e^({shown})"

    def _print_Exp1(self, e):
        return "e"

    def _print_Abs(self, e):
        return f"|{self._print(e.args[0])}|"

    def _print_Determinant(self, d):
        return f"det({self._print(d.arg)})"

    def _print_Union(self, u):
        return " U ".join(map(self._print, u.args))

    def _print_Derivative(self, d):
        (var, k), = d.variable_count if len(d.variable_count) == 1 else ((None, 0),)
        if isinstance(d.expr, AppliedUndef) and d.expr.args == (var,):
            return f"{d.expr.func}{chr(39) * k}({self._print(var)})"
        return f"({self._print(d.expr)}){chr(39) * k}" if k else super()._print_Derivative(d)


class _Latex(LatexPrinter):
    """SymPy's typesetting, with a base-10 log as log and any other base as a subscript."""

    def _print_log(self, e, exp=None):
        if len(e.args) == 2:
            base = "" if e.args[1] == 10 else f"_{{{self._print(e.args[1])}}}"
            tex = rf"\log{base}{{\left({self._print(e.args[0])} \right)}}"
            return tex if exp is None else rf"{tex}^{{{exp}}}"
        return super()._print_log(e, exp)


def _base_ten(expr):
    """SymPy evaluates log(x) to ln(x)/ln(10); put it back as one base-10 log for the echo."""
    if isinstance(expr, sympy.MatrixBase):
        return expr.applyfunc(_base_ten)
    if not isinstance(expr, sympy.Basic) or not expr.args:
        return expr
    args = [_base_ten(a) for a in expr.args]
    if isinstance(expr, sympy.Mul) and (tenth := sympy.Pow(sympy.log(10), -1)) in args:
        logs = [a for a in args if isinstance(a, sympy.log) and len(a.args) == 1]
        if len(logs) == 1:
            rest = [a for a in args if a is not logs[0]]
            rest.remove(tenth)
            return sympy.Mul(*rest, sympy.log(logs[0].args[0], 10, evaluate=False), evaluate=False)
    if args == list(expr.args):
        return expr
    try:
        return expr.func(*args, evaluate=False)
    except TypeError:   # a node that takes no evaluate flag
        return expr.func(*args)


def render(expr) -> str:
    """One line in the notation he types, so the echo shows how his answer was read."""
    try:
        return re.sub(r"\.T\b", "^T", _Printer().doprint(_base_ten(expr)).replace("**", "^"))
    except ValueError:   # Python's limit on printing a huge integer
        return "(a number too large to show)"


def latex(expr) -> str:
    return _Latex({"ln_notation": True}).doprint(_base_ten(expr))


# Checks and form rules ------------------------------------------------------------------------

CHECKS = ("value", "identity", "antiderivative", "rule", "matrix", "interval")
FORMS = ("exact", "lowest", "rationalized", "simplified", "evaluated", "expanded", "factored", "no-logs")
MESSAGES = {
    "no-ask": "that's the question: give the other side",
    "exact": "exact values only: no decimals",
    "lowest": "reduce it to lowest terms",
    "rationalized": "rationalize the denominator",
    "simplified": "simplify the radical or power",
    "evaluated": "evaluate it: that's still the question",
    "expanded": "expand it",
    "factored": "factor it",
    "no-logs": "type it without logs",
}
UNDEFINED_WORD = "undefined"   # typed as the answer where the reference has no value
UNDEFINED = "that's undefined: is something divided by zero?"
SAMPLES, ENOUGH, TOLERANCE, SEED = 40, 5, 1e-9, 2026_12_16
_EXACT_FUNCTIONS = tuple(getattr(sympy, n) for n in TRIG) + tuple(
    getattr(sympy, "a" + n) for n in TRIG) + (sympy.log, sympy.exp)


@dataclass
class Spec:
    check: str
    var: str = "x"
    ask: str = ""
    forms: list[str] = field(default_factory=list)
    names: dict[str, str] = field(default_factory=dict)
    integrand: str = ""

    def __post_init__(self):
        if self.check not in CHECKS:
            raise ValueError(f"unknown check {self.check!r}: use one of {', '.join(CHECKS)}")
        for form in self.forms:
            if form not in FORMS and not re.fullmatch(r"only:\w+(,\w+)*", form):
                raise ValueError(f"unknown form rule {form!r}")
        if self.check == "antiderivative" and not self.integrand:
            raise ValueError("an antiderivative check needs an integrand")


def spec_from_json(text: str) -> Spec:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        raise ValueError(f"the spec isn't valid JSON: {err}") from err
    if not isinstance(data, dict):
        raise ValueError("the spec must be a JSON object")
    unknown = set(data) - {f.name for f in fields(Spec)}
    if unknown:
        raise ValueError(f"unknown spec keys: {', '.join(sorted(unknown))}")
    if "check" not in data:
        raise ValueError("the spec needs a check")
    if not isinstance(data.get("names", {}), dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in data.get("names", {}).items()):
        raise ValueError("names must map each name to a kind, as strings")
    spec = Spec(**data)
    for key in ("ask", "integrand"):
        if getattr(spec, key):
            try:
                parse(getattr(spec, key), _declared(spec), var=spec.var)
            except MathParseError as err:
                raise ValueError(f"the spec's {key} doesn't parse: {err}") from err
    return spec


@dataclass
class Result:
    ok: bool
    hint: str | None
    slip: bool
    read: str
    undecided: bool = False


def _declared(spec: Spec) -> dict:
    kinds = {"function": sympy.Function, "matrix": lambda n: sympy.MatrixSymbol(n, 3, 3)}
    return {name: kinds.get(kind, sympy.Symbol)(name) for name, kind in spec.names.items()}


def check(spec: Spec, answer: str, expected: str) -> Result:
    """Grade one typed answer: equal to `expected` first, then in the card's form."""
    names = _declared(spec)
    says_undefined = answer.strip().lower() == UNDEFINED_WORD
    if expected.strip().lower() == UNDEFINED_WORD:   # a value card whose reference has no value
        if spec.check != "value":
            return Result(False, "only a value card can have the answer undefined", False, "")
        if says_undefined:
            return Result(True, None, False, UNDEFINED_WORD)
    elif says_undefined:
        return Result(False, "this one has a value", False, UNDEFINED_WORD)
    try:
        typed = parse(answer, names, var=spec.var)
    except MathParseError as err:
        return Result(False, str(err), True, "")
    read = render(typed)
    if expected.strip().lower() == UNDEFINED_WORD:
        return Result(False, f"this one has no value: type the word {UNDEFINED_WORD}", False, read)

    def fail(hint, undecided=False):
        return Result(False, hint, False, read, undecided)
    if typed.has(sympy.zoo, sympy.nan):
        return fail(UNDEFINED)
    want = parse(expected, names, var=spec.var)
    try:
        shape = parse(answer, names, evaluate=False, var=spec.var)
    except MathParseError:   # an unevaluated reading SymPy can't build: judge the evaluated one
        shape = typed
    if {"expanded", "factored"} & set(spec.forms):   # these judge the typed shape, so show it
        read = render(_as_typed(shape))
    if _breaks("exact", shape, typed, want, spec):   # a decimal is told so, equal or not
        return fail(MESSAGES["exact"])
    kind = _kind(want)
    if _kind(typed) != kind:
        return fail(f"the answer is {kind}")
    if spec.check in ("identity", "antiderivative"):
        hint, undecided = _sampled(spec, names, typed, want)
        if hint:
            return fail(hint, undecided)
    elif not _equal(typed, want, spec.check):
        matrices = sorted(_matrix_symbols(typed, want), key=str)
        if spec.check == "rule" and matrices:
            listed = ", ".join(map(str, matrices))
            return fail(f"with sample matrices for {listed}, the two sides differ")
        return fail(None)
    for rule in _rules(spec):
        if _breaks(rule, shape, typed, want, spec):
            return fail(MESSAGES.get(rule) or "use only " + ", ".join(rule[5:].split(",")))
    return Result(True, None, False, read)


def _kind(expr) -> str:
    if isinstance(expr, (sympy.MatrixBase, MatrixExpr)):
        return "a matrix"
    return "an interval" if isinstance(expr, sympy.Set) else "a single expression"


def _is_zero(d) -> bool:
    if isinstance(d, sympy.MatrixBase):
        return all(_is_zero(entry) for entry in d)
    return d == 0 or isinstance(d, sympy.ZeroMatrix) or getattr(d, "is_zero", None) is True


def _equal(typed, want, kind: str) -> bool:
    """Exact comparison for the checks that don't sample."""
    if typed == want:
        return True
    if kind == "interval":
        return typed.symmetric_difference(want).is_empty is True
    if isinstance(typed, sympy.MatrixBase):
        return typed.shape == want.shape and all(
            _is_zero(sympy.simplify(a - b)) for a, b in zip(typed, want))
    try:
        if _is_zero(sympy.simplify((typed - want).doit())):
            return True
    except (TypeError, ValueError, sympy.ShapeError):
        return False
    return kind == "rule" and bool(_matrix_symbols(typed, want)) and _matrices_agree(typed, want)


def _matrix_symbols(*exprs) -> set:
    return {a for e in exprs if isinstance(e, sympy.Basic) for a in e.atoms(sympy.MatrixSymbol)}


def _matrices_agree(typed, want, trials: int = 4) -> bool:
    """A true matrix fact SymPy can't prove (`det(AB) = det(A)det(B)`) must not fail: put
    random invertible integer matrices in for the symbols and compare exactly."""
    rng = random.Random(SEED)
    symbols = _matrix_symbols(typed, want)
    for _ in range(trials):
        sample = {}
        for m in symbols:
            while (value := sympy.ImmutableMatrix(*m.shape, [rng.randint(-5, 5) for _ in range(
                    m.rows * m.cols)])).det() == 0:
                pass
            sample[m] = value
        try:
            a, b = (sympy.sympify(e.subs(sample).doit()) for e in (typed, want))
            if not _is_zero(sympy.simplify(sympy.Matrix(a) - sympy.Matrix(b))
                            if isinstance(a, sympy.MatrixBase) else sympy.simplify(a - b)):
                return False
        except (TypeError, ValueError, sympy.ShapeError):
            return False
    return True


def _rules(spec: Spec) -> list[str]:
    always = ["lowest"] + (["rationalized", "simplified", "evaluated"] if spec.check == "value" else [])
    rules = (["no-ask"] if spec.ask else []) + always + spec.forms
    return list(dict.fromkeys(rules))


def _nodes(expr):
    if isinstance(expr, sympy.MatrixBase):
        for entry in expr:
            yield from _nodes(entry)
    elif isinstance(expr, sympy.Basic):
        yield from sympy.preorder_traversal(expr)


def _breaks(rule: str, shape, typed, want, spec: Spec) -> bool:
    """Whether the answer breaks one form rule: `shape` is its unevaluated reading, `typed` the
    evaluated one, `want` the evaluated expected answer."""
    nodes, names = list(_nodes(shape)), _declared(spec)
    if rule == "no-ask":
        ask = _plain_exp(parse(spec.ask, names, evaluate=False, var=spec.var))
        if any(node == ask for node in _nodes(_plain_exp(shape))):
            return True
        # Rearranged (`sin(x*2)`, `sin(x+x)`): compare evaluated readings too, unless evaluating
        # already turns the question into part of the answer (`sec(pi/3)` is 2, `(AB)^T` is B^T A^T).
        asked = parse(spec.ask, names, var=spec.var)
        return (not any(n == asked for n in _nodes(want))
                and any(n == asked for n in _nodes(typed)))
    if rule == "exact":
        return any(isinstance(node, sympy.Float) for node in nodes)
    if rule == "lowest":
        return any(math.gcd(_content(n), _denominator(n)) > 1 for n in nodes if isinstance(n, sympy.Mul))
    if rule == "rationalized":
        return any(_radical_below(n) for n in nodes if isinstance(n, sympy.Pow))
    if rule == "simplified":
        return any(_unsimplified_power(n) for n in nodes if isinstance(n, sympy.Pow))
    if rule == "evaluated":
        return any(_evaluates(n) for n in nodes)
    if rule == "expanded":   # the typed shape: evaluated, SymPy has already distributed 2(2x + 3)
        return any(_unexpanded(n) for n in nodes)
    if rule == "factored":
        return not _factored(shape)
    if rule == "no-logs":
        return any(isinstance(n, sympy.log) for n in nodes)
    only = rule[5:].split(",")
    allowed = {"log" if n == "ln" else n for n in only} | {"Abs"} | {
        k for k, v in spec.names.items() if v == "function"}   # |x| and the card's own f, g are notation
    if "log" not in only and any(isinstance(n, sympy.log) and len(n.args) == 2 for n in nodes):
        return True   # `only:ln`: a log with a base, log(x) or log(x, b), is not a natural log
    return any(isinstance(n, sympy.Function) and type(n).__name__ not in allowed for n in nodes)


def _unexpanded(node) -> bool:
    """A product with a sum as a factor, or a sum raised to a whole power: `2(2x + 3)`, `(x + 1)^2`.
    A sum in a denominator (`1/(x + 1)`) or under a root is left alone."""
    if isinstance(node, sympy.Mul):
        return any(isinstance(a, sympy.Add) for a in node.args)
    return (isinstance(node, sympy.Pow) and isinstance(node.base, sympy.Add)
            and node.exp.is_Integer and node.exp > 1)


def _as_typed(node):
    """The typed sums, products and powers of sums kept as typed, everything else worked out:
    `2(x-1)(x+1)` shows as `2*(x - 1)*(x + 1)`, not SymPy's `(x + 1)*(2*x - 2)`."""
    if isinstance(node, (sympy.Add, sympy.Mul)):
        args = [_as_typed(a) for a in _flat(node, type(node))]
        if isinstance(node, sympy.Mul):
            number = sympy.Mul(*(a for a in args if a.is_number))
            args = ([number] if number != 1 else []) + [a for a in args if not a.is_number]
        return args[0] if len(args) == 1 else node.func(*args, evaluate=False) if args else sympy.Integer(1)
    if isinstance(node, sympy.Pow) and isinstance(node.base, sympy.Add):
        return sympy.Pow(_as_typed(node.base), sympy.sympify(node.exp.doit()), evaluate=False)
    return sympy.sympify(node.doit())


def _factored(shape) -> bool:
    """The typed shape is a product of factors that don't factor further, each with no whole-number
    factor left inside (`2(x - 1)(x + 1)`, `(1 - x)(1 + x)`), up to a constant in front."""
    for factor in _flat(shape, sympy.Mul) if isinstance(shape, sympy.Mul) else [shape]:
        if isinstance(factor, sympy.Pow) and factor.exp.is_Integer:
            factor = factor.base
        factor = sympy.sympify(factor.doit())
        if factor.is_number or not factor.free_symbols:
            continue
        try:
            _, parts = sympy.factor_list(factor)
            content = sympy.Poly(factor).primitive()[0] if factor.is_polynomial() else 1
        except (sympy.PolynomialError, sympy.GeneratorsNeeded):
            continue   # sin(x), e^x: not a polynomial to factor
        if len(parts) != 1 or parts[0][1] != 1 or abs(content) != 1:
            return False
    return True


def _plain_exp(expr):
    """`exp(u)` as `e^u`, left unevaluated, so the two spellings of one question compare equal."""
    if not isinstance(expr, sympy.Basic) or not any(
            n.func is sympy.exp for n in sympy.preorder_traversal(expr)):   # matrices, sets: untouched
        return expr
    if expr.func is sympy.exp:   # not isinstance: SymPy counts `E**u` as an exp too
        return sympy.Pow(sympy.E, _plain_exp(expr.args[0]), evaluate=False)
    args = [_plain_exp(a) for a in expr.args]
    try:
        return expr.func(*args, evaluate=False)
    except TypeError:   # a node that takes no evaluate flag
        return expr.func(*args)


def _content(node) -> int:
    """The whole-number factor of a numerator: 6 in 6x, 2 in 2x + 4."""
    if isinstance(node, sympy.Rational):
        return abs(int(node.p))
    if isinstance(node, sympy.Mul):
        return math.prod(_content(a) for a in node.args if not _reciprocal(a))
    if isinstance(node, sympy.Add):
        return math.gcd(*(_content(a) for a in node.args))
    if isinstance(node, sympy.Pow) and node.exp.is_Integer and node.exp > 0:
        return _content(node.base) ** int(node.exp)
    return 1


def _reciprocal(node) -> bool:
    return isinstance(node, sympy.Pow) and node.exp.is_Integer and node.exp < 0


def _denominator(mul) -> int:
    return math.prod(_content(a.base) ** int(-a.exp) for a in mul.args if _reciprocal(a)) * math.prod(
        int(a.q) for a in mul.args if isinstance(a, sympy.Rational))


def _radical(node) -> bool:
    exponent = node.exp.doit() if isinstance(node, sympy.Pow) else None
    return exponent is not None and exponent.is_Rational and not exponent.is_Integer


def _unsimplified_power(power) -> bool:
    """`sqrt(8)`, `sqrt(4)`, `2^2`: a power or root of an integer that SymPy would rewrite.
    An exponent of -1 is how a fraction is written, so `1/4` is left to the other rules."""
    base, exponent = power.base.doit(), power.exp.doit()
    if not (base.is_Integer and exponent.is_Rational) or exponent == -1:
        return False
    value = sympy.Pow(base, exponent)
    return not (isinstance(value, sympy.Pow) and value.args == (base, exponent))


def _radical_below(power) -> bool:
    exponent = power.exp.doit()
    if exponent.is_Rational and exponent < 0:
        return not exponent.is_Integer or any(_radical(n) for n in sympy.preorder_traversal(power.base))
    return False


def _evaluates(node) -> bool:
    """A function SymPy can take to an exact value is still the question (`sec(pi/3)`), and so is
    arithmetic left undone: like terms not combined (`1 + 1`, `pi/2 + pi/2`), a fraction divided
    by a fraction (`1/(1/2)`), more than one whole number on the top or bottom (`3*2`, `1/2/3`).
    A simplified number (`2sqrt(3)/3`, `(sqrt(6) - sqrt(2))/4`, `1 + sqrt(2)`) breaks none of these."""
    if isinstance(node, sympy.Add) and node.is_number:
        return _like_terms(node)
    if isinstance(node, sympy.Mul):
        return _undone_division(node)
    if isinstance(node, sympy.Pow) and _divides_by_a_fraction(node):
        return True
    if isinstance(node, sympy.log) and len(node.args) == 2 and node.is_number:
        return not node.doit().has(sympy.log)   # `log(8, 2)` is 3; `log(2)` has no closed form
    if isinstance(node, sympy.exp) and node.is_number:   # `e^2` is a value; `e^0`, `e^ln(3)` are not
        return not node.doit().has(sympy.E, sympy.exp)
    if isinstance(node, _EXACT_FUNCTIONS) and node.is_number:
        return not isinstance(node.doit(), type(node))
    log_quotient = (isinstance(node, sympy.Mul) and len(node.args) == 2
                    and isinstance(node.args[0], sympy.log) and _reciprocal(node.args[1])
                    and isinstance(node.args[1].base, sympy.log))
    if log_quotient and node.is_number:   # `ln(100)/ln(10)` typed out is still log(100)
        return not sympy.log(node.args[0].args[0].doit(), node.args[1].base.args[0].doit()).has(sympy.log)
    return False


def _flat(node, kind) -> list:
    """The arguments of a typed sum or product, with nested sums (products) opened up."""
    return [a for arg in node.args for a in (_flat(arg, kind) if isinstance(arg, kind) else [arg])]


def _like_terms(add) -> bool:
    """Two terms of a typed numeric sum that combine: rationals, or the same multiple of pi or sqrt(2)."""
    rests = [sympy.sympify(term.doit()).as_coeff_Mul()[1] for term in _flat(add, sympy.Add)]
    return len(rests) != len(set(rests))


def _divides_by_a_fraction(power) -> bool:
    """`(1/2)^-1`, `1/(2*3)`: dividing by a rational that wasn't typed as a whole number."""
    return (power.exp == -1 and not power.base.is_Integer and power.base.is_number
            and sympy.sympify(power.base.doit()).is_Rational)


def _undone_division(mul) -> bool:
    """A typed product whose whole-number part isn't one top over one bottom: `3*2`, `1/2/3`, `1/(1/2)`."""
    factors = _flat(mul, sympy.Mul)
    tops = [f for f in factors if f.is_Integer and abs(f) != 1]
    bottoms = [f for f in factors if isinstance(f, sympy.Pow) and f.exp == -1 and f.base.is_number
               and sympy.sympify(f.base.doit()).is_Rational]
    return len(tops) > 1 or len(bottoms) > 1 or any(_divides_by_a_fraction(b) for b in bottoms)


def _sampled(spec: Spec, names, typed, want) -> tuple[str | None, bool]:
    """Compare at random points: (hint, undecided), hint None when 5 or more usable points agree.
    The answer itself must be defined wherever the expected side is (the integrand, for an
    antiderivative, whose derivative is what's compared): that catches ln(x) for ln|x|."""
    x = sympy.Symbol(spec.var)
    real = sympy.Symbol(spec.var, real=True)
    if spec.check == "antiderivative":
        typed = typed.subs(x, real)
        ours, theirs = sympy.diff(typed, real), parse(spec.integrand, names, var=spec.var).subs(x, real)
        symbols = sorted((typed.free_symbols | ours.free_symbols | theirs.free_symbols) - {real}, key=str) + [real]
        where_defined = "the integrand is"
    else:
        ours, theirs = typed, want
        symbols = sorted(typed.free_symbols | want.free_symbols, key=str)
        where_defined = "the answer is"
    rng, usable = random.Random(SEED), 0
    for _ in range(SAMPLES):
        point = {s: _draw(rng) for s in symbols}
        where = ", ".join(f"{s} = {float(v):g}" for s, v in point.items())
        b = _defined(theirs, point)
        if b is None:   # the expected side, or any piece of it (each log, root, function), isn't defined
            continue
        a = _number(typed, point)
        if a is None:   # ln(x) where ln|x| is defined: never skipped
            return (f"yours isn't defined at {where}, where {where_defined}: "
                    "is an absolute value missing?"), False
        if ours is not typed:
            a = _number(ours, point)
        if a is None:
            continue
        if abs(a - b) > TOLERANCE * max(1.0, abs(a), abs(b)):
            if spec.check == "antiderivative":
                return (f"the derivative of yours is {render(sympy.simplify(ours).subs(real, x))}; "
                        f"the integrand is {render(theirs.subs(real, x))}"), False
            return f"at {where} yours gives {a:.4g}, the answer gives {b:.4g}", False
        usable += 1
    if usable < ENOUGH:
        return "too few points where both sides are defined to check this one", True
    return None, False


def _draw(rng: random.Random):
    """A point with |value| between 0.01 and 10, either sign, spread evenly over the scales,
    so a function defined only on [-1, 1] (arcsin) still gets enough usable points."""
    return sympy.Rational(f"{rng.choice((-1, 1)) * 10 ** rng.uniform(-2, 1):.3g}")


def _defined(expr, point) -> float | None:
    """The value at `point` when every subexpression is finite and real there, else None:
    `ln(x) - ln(y)` is real at x, y < 0 (the i*pi parts cancel), but it isn't defined there."""
    for node in sympy.preorder_traversal(expr):
        if not node.is_Atom and node is not expr and _number(node, point) is None:
            return None
    return _number(expr, point)


def _number(expr, point) -> float | None:
    """The value at `point` if it is finite and real, else None."""
    try:
        value = complex(sympy.N(expr.subs(point), 30))
    except (TypeError, ValueError, ZeroDivisionError, OverflowError):
        return None
    if not (math.isfinite(value.real) and math.isfinite(value.imag)):
        return None
    if abs(value.imag) > TOLERANCE * max(1.0, abs(value.real)):
        return None
    return value.real
