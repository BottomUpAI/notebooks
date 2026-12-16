# Math

The math notebooks and the `math` card kind: identities, rules, tables and exact values from trigonometry through single-variable calculus, plus counting and probability and a few linear algebra identities. MathAcademy is where Nathan learns and solves; these are only for remembering. Every answer is one expression, typed on one line and checked by machine. Nothing here takes working on paper. Design: `docs/superpowers/specs/2026-12-16-math-identity-cards-design.md` in the private boot-camp folder.

- A notebook: `math/NN-<name>.ipynb`, opened with `uv run jupyter lab math/<file>`. Its checks, `math/checksNN.py`, call `tools/math_check.py`, the module the cards use, so an answer that passes in a notebook passes on a card. An exercise cell is `check.exN("...")`: he types the answer between the quotes. `check.read("...")` shows how a line reads without checking it.
- Every check is declared with a stable name through `tools/lesson.py`, as in `@exercise(12, "product-rule")`, and recorded in `tests/test_lesson_files.py`. `tests/test_math_notebook.py` runs every shown solution through its check.
- Card drafts: `math/cardsNN.json`, tagged `nb::math/NN`. The card format, the deck and the adder are in [`decks.md`](decks.md), under "Math cards".
- A family card (`tools/math_families.py`, such as `unit-circle-value`) shows a fresh instance at each review: typeset in the notebook drill, as plain text (`sec(7*pi/6)`) in the terminal. In the notebook drill each review is logged with what the instance varied, through `tools/family_log.py`, as the other kinds' families are.
- A pass isn't offered `lower()`: the form rules have already judged the answer's form.

## Notation

He types plain math. `math_check.parse` reads it with SymPy: `^` is a power, a product needs no sign (`2x`, `x sin(x)`), and a function may take its input without parentheses (`sin x`). Multi-letter names are only the ones in the table below or the ones a card declares; any other (`mn`, `xy`) is an unknown name, not a product. After every answer the check shows what it read (`1/2x` shows as `x/2`), and a misreading is a miss.

| What | Typed as |
|---|---|
| a power, a product | `x^2`, `3x^2 y` (a space or `*` between letters) |
| a fraction | `(x + 1)/(2x)`: parentheses around any top or bottom of more than one piece |
| a power of a trig function | `sin^2(x)`, meaning (sin x)² |
| inverse trig | `arcsin(x)` or `sin^-1(x)` (both mean arcsin, as MathAcademy writes it); `asin(x)` too |
| logs | `ln(x)` natural; `log(x)` base 10, as MathAcademy uses it; `log(x, b)` base b |
| e | `e^x` or `exp(x)`; an exponent of more than one piece in parentheses, `e^(2x)` |
| absolute value | `abs(x)` or `|x|` |
| roots, pi | `sqrt(x)`; other roots as fractional powers, `x^(1/3)`; `pi` |
| degrees | `30deg`, where a card asks in degrees |
| undefined | the word `undefined`, where a value card's answer has no value |
| an integral inside a formula | `int(v, u)` for ∫ v du (by parts: `u*v - int(v, u)`) |
| conditional probability | `P(A|B)`; `P(A and B)`, `P(A or B)`, `P(not A)` |
| factorial, choose, permutations | `n!`, `C(n, r)`, `P(n, r)` |
| Greek letters | `mu`, `sigma`, `theta` |
| a series | the general term, with `n` as its index (`x^n/n!`) |
| which substitution | the right side of `x = ?` (`a*sin(theta)`) |
| an interval or union | `[0, pi/2) U (pi/2, pi]` |
| a matrix | `[[d, -b], [-c, a]]/(a*d - b*c)` |
| matrix transpose, inverse, determinant | `A^T`, `A^-1`, `det(A)`, multiplied in order (`B^T A^T`) |
| an antiderivative | with or without `+ C` |

The echo is written in the same notation: the natural log as `ln`, a base-10 log as `log(x)` (also in the typeset echo), a power of e as `e^x` or `e^(2*x)`, and an absolute value as `|x|`. It shows the evaluated reading (`sqrt(9)` shows as 3), except on a card with an `expanded` or `factored` rule, where it shows the typed shape that rule judges (`2(x-1)(x+1)` shows as `2*(x - 1)*(x + 1)`).

## Checks

Each card (and each notebook exercise) names one check in its spec (`math_check.Spec`):

| Check | Passes when |
|---|---|
| `value` | the answer equals an exact value, compared symbolically |
| `identity` | the two sides agree at 5 or more random sample points. A point counts only where the expected side and every piece of it (each log, root and function) is finite and real; there the answer must be defined too, or it fails with "is an absolute value missing?". Simplifying alone never passes, and fewer than 5 usable points out of 40 is undecided, not a pass |
| `antiderivative` | the derivative of the answer equals the integrand at 5 or more sample points, and the answer is defined wherever the integrand is (so `ln(x)` fails for ∫ 1/x dx) |
| `rule` | the two sides are equal symbolically, over named function symbols (`f`, `g`, `f'`); with matrix symbols, also checked on random integer matrices |
| `matrix` | the answer has the reference's shape and each entry simplifies to the reference's entry (symbolic, not sampled) |
| `interval` | the answer names the same interval |

## Form rules

Equal is not enough: the answer has to be in the card's simplified form, as MathAcademy marks it. A right value in the wrong form is a miss, with the message of the rule it broke:

| Rule | When it applies | Message |
|---|---|---|
| `no-ask` | the spec has an `ask`, the question's own expression | that's the question: give the other side |
| `exact` | always | exact values only: no decimals |
| `lowest` | always | reduce it to lowest terms |
| `rationalized` | value cards, and where a spec lists it | rationalize the denominator |
| `simplified` | value cards, and where a spec lists it | simplify the radical or power |
| `evaluated` | value cards, and where a spec lists it: a function at a number with an exact value (`sec(pi/3)`, `log(100)`), or arithmetic left undone, like terms not combined (`1 + 1`, `pi/2 + pi/2`) or a fraction not written as one top over one bottom (`1/(1/2)`, `3*2`). A simplified number such as `2sqrt(3)/3` or `1 + sqrt(2)` is fine | evaluate it: that's still the question |
| `expanded` | where a spec lists it: the typed answer has no product with a sum as a factor and no sum raised to a whole power (`2(2x + 3)` fails, `4x + 6` passes; a sum in a denominator is fine) | expand it |
| `factored` | where a spec lists it: the typed answer is a product of factors that don't factor further, none with a whole-number factor left inside (`2(x-1)(x+1)` and `(1-x)(1+x)` pass; `x^2 - 1` and `(2x-2)(x+1)` fail) | factor it |
| `no-logs` | where a spec lists it | type it without logs |
| `only:<names>` | where a spec lists it (`only:cos`); `only:ln` also refuses a log with a base, `log(x)` or `log(x, b)` | use only cos |

A value card whose answer has no value takes the word `undefined`; anything else there gets "this one has no value". An answer the check itself can't handle (a number too large for SymPy, a card whose reference doesn't parse) is undecided, never graded, and so is a check that runs past 5 seconds. Where a fact has more than one standard form (`cos(2x)` has three), the card names the one it asks for, or it is one card per form.

## The sections

One notebook each, in MathAcademy's rough order:

1. Notation, exponents and logs: typing, the simplified forms, exponent rules, log rules (`01-notation-and-logs`)
2. The unit circle, all six functions: exact values at the standard angles in radians and degrees, signs by quadrant, reference angles, undefined values
3. Inverse trig, all six: principal ranges and exact values
4. The basic identities: Pythagorean (all three forms), reciprocal, quotient, even and odd, cofunction, period
5. Sum and difference, double-angle, half-angle, power-reducing
6. Derivative rules: constant multiple, sum, product, quotient, chain
7. The derivative table: powers, eˣ and aˣ, ln and logₐ, all six trig, all six inverse trig
8. The antiderivative table: the reverse of 7
9. Definite-integral rules: sum and constant multiple, flipping the limits, a zero-width interval, splitting the interval, the fundamental theorem (both parts)
10. Integration techniques as formulas: by parts; which substitution goes with √(a²−x²), √(a²+x²), √(x²−a²)
11. Series: geometric sum and its limit; Taylor series of eˣ, sin, cos, ln(1+x), 1/(1−x)
12. Counting and probability: n!, nPr, nCr, Pascal's rule, complement, union, conditional probability, Bayes, independence, E and Var rules, the normal density
13. Linear algebra: `(AB)^T`, `(AB)^-1`, `det(AB)`, `det(A^T)`, `det(cA)`, the 2×2 determinant and inverse

## The ranges of arcsec, arccsc and arccot

Textbooks disagree on the ranges of arcsec, arccsc and arccot, and MathAcademy's convention is not public. Until Nathan confirms it from a MathAcademy lesson, section 3 uses only values where every convention agrees (arguments whose angle is in the first quadrant), and the range cards for those three functions are held. Section 3's notebook states the convention once he has confirmed it.
