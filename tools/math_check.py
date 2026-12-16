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

import math
import re

import sympy
from sympy.matrices.expressions import MatrixExpr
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


def _log(x, base=None, **_):
    """`log(x)` is base 10, as MathAcademy writes it; `ln` is the natural log."""
    return sympy.log(x, 10 if base is None else base)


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
    for m in re.finditer(r"\bP\s*\(", text):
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
        text = re.sub(r"\|([^|]+)\|", r"abs(\1)", text)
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


def _as_interval(text: str, names, evaluate):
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
        low, high = (_parse_core(e, names, evaluate) for e in ends)
        result.append(sympy.Interval(low, high, left_open=piece[0] == "(", right_open=piece[-1] == ")"))
    return sympy.Union(*result)


def _check_names(text: str, allowed: set[str]) -> None:
    for name in re.findall(r"[A-Za-z_][A-Za-z_0-9]*", text):
        if len(name) > 1 and name not in allowed:
            raise MathParseError(f"unknown name: {name}")


def _parse_core(text: str, names, evaluate: bool):
    names = names or {}
    text = typed = text.strip()
    if not text:
        raise MathParseError("nothing to read")
    placeholders: dict[str, object] = {}
    text = _probability_symbols(text, placeholders)
    text = re.sub(r"(\d+(?:\.\d+)?)\s*deg\b", r"(\1*pi/180)", text)
    text = _pipes_to_abs(text)
    if "|" in text:
        raise MathParseError("unmatched |")
    inverse = "|".join(TRIG)
    text = re.sub(rf"\b({inverse})\s*\^\s*-\s*1\s*\(", r"a\1(", text)
    text = re.sub(rf"\barc({inverse})\b", r"a\1", text)
    if re.search(r"\blambda\b", text):
        placeholders["_lambda"] = sympy.Symbol("lambda")
        text = re.sub(r"\blambda\b", "(_lambda)", text)
    matrix_names = [k for k, v in names.items() if isinstance(v, (MatrixExpr, sympy.MatrixBase))]
    ends_matrix = "|".join(["\\)", "\\]"] + [rf"\b{re.escape(k)}" for k in matrix_names])
    text = re.sub(rf"({ends_matrix})\s*\^\s*T\b", r"\1.T", text)
    text = re.sub(r"\.T(?=\s*[A-Za-z0-9(\[])", ".T*", text)   # `B^T A^T`: the product is explicit
    _check_names(text, set(_BASE) | set(names) | set(placeholders) | {"T"})
    text = _matrix_literals(text)
    local = {**_BASE, **names, **placeholders}

    def read(evaluate_now: bool):
        return parse_expr(text, local_dict=local, global_dict=dict(_GLOBALS),
                          transformations=TRANSFORMATIONS, evaluate=evaluate_now)
    try:
        result = read(False)   # builds the tree without computing, so the size check comes first
        _check_size(result)
        if evaluate:
            result = read(True)
    except MathParseError:
        raise
    except Exception as err:   # SymPy raises SyntaxError, TypeError, TokenError ... for bad input
        raise MathParseError(f"can't read {typed!r}: {err}") from err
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


def parse(text: str, names: dict[str, object] | None = None, evaluate: bool = True):
    """Read `text` as one math expression; `names` maps the extra symbols a card declares
    (`{"f": Function("f")}`, `{"A": MatrixSymbol("A", n, n)}`). Raises MathParseError."""
    if not isinstance(text, str) or not text.strip():
        raise MathParseError("nothing to read")
    interval = _as_interval(text.strip(), names, evaluate) if re.search(r"[,]", text) else None
    return interval if interval is not None else _parse_core(text, names, evaluate)


def render(expr) -> str:
    """One line in the notation he types, so the echo shows how his answer was read."""
    try:
        return sympy.sstr(expr).replace("**", "^")
    except ValueError:   # Python's limit on printing a huge integer
        return "(a number too large to show)"


def latex(expr) -> str:
    return sympy.latex(expr)
