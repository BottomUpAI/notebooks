# Math

The math notebooks and the `math` card kind: identities, rules, tables and exact values from trigonometry through single-variable calculus, plus counting and probability and a few linear algebra identities. MathAcademy is where Nathan learns and solves; these are only for remembering. Every answer is one expression, typed on one line and checked by machine. Nothing here takes working on paper. Design: `docs/superpowers/specs/2026-12-16-math-identity-cards-design.md` in the private boot-camp folder.

- A notebook: `math/NN-<name>.ipynb`, opened with `uv run jupyter lab math/<file>`. Its checks, `math/checksNN.py`, call `tools/math_check.py`, the module the cards use, so an answer that passes in a notebook passes on a card. An exercise cell is `check.exN("...")`: he types the answer between the quotes. `check.read("...")` shows how a line reads without checking it.
- Every check is declared with a stable name through `tools/lesson.py`, as in `@exercise(12, "product-rule")`, and recorded in `tests/test_lesson_files.py`. `tests/test_math_notebook.py` runs every shown solution through its check.
- Card drafts: `math/cardsNN.json`, tagged `nb::math/NN`. The card format, the deck and the adder are in [`decks.md`](decks.md), under "Math cards".

## Notation

He types plain math. `math_check.parse` reads it with SymPy: `^` is a power, a product needs no sign (`2x`, `x sin(x)`), and a function may take its input without brackets (`sin x`). Multi-letter names are only the ones in the table below or the ones a card declares; any other (`mn`, `xy`) is an unknown name, not a product. After every answer the check shows what it read (`1/2x` shows as `x/2`), and a misreading is a miss.

| What | Typed as |
|---|---|
| a power, a product | `x^2`, `3x^2 y` (a space or `*` between letters) |
| a fraction | `(x + 1)/(2x)`: brackets around any top or bottom of more than one piece |
| a power of a trig function | `sin^2(x)`, meaning (sin x)² |
| inverse trig | `arcsin(x)` or `sin^-1(x)` (both mean arcsin, as MathAcademy writes it); `asin(x)` too |
| logs | `ln(x)` natural; `log(x)` base 10, as MathAcademy uses it; `log(x, b)` base b |
| e | `e^x` or `exp(x)`; an exponent of more than one piece in brackets, `e^(2x)` |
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

The echo is written in the same notation: the natural log as `ln`, an absolute value as `|x|`, and a base-10 log as `ln(x)/ln(10)`.

## Checks

Each card (and each notebook exercise) names one check in its spec (`math_check.Spec`):

| Check | Passes when |
|---|---|
| `value` | the answer equals an exact value |
| `identity` | the two sides agree, by simplifying and at sample points where both are defined |
| `antiderivative` | the derivative of the answer equals the integrand, on the integrand's whole domain (so `ln(x)` fails for ∫ 1/x dx) |
| `rule` | like `identity`, over named function symbols (`f`, `g`, `f'`) |
| `matrix` | each entry passes `identity` |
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
| `evaluated` | value cards, and where a spec lists it | evaluate it: that's still the question |
| `expanded` | where a spec lists it | expand it |
| `factored` | where a spec lists it | factor it |
| `only:<names>` | where a spec lists it (`only:cos`) | use only cos |

A value card whose answer has no value takes the word `undefined`; anything else there gets "this one has no value". Where a fact has more than one standard form (`cos(2x)` has three), the card names the one it asks for, or it is one card per form.

**Known gap:** `log(x, b)` is read as `ln(x)/ln(b)` even before evaluating, so no rule can tell the two apart. A card that asks for the change-of-base form accepts `log(x, b)` itself; Math 1's exercise 24 has no `ask` for that reason.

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
