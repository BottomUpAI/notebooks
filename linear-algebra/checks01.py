"""Checks for the exercises in 01-names-as-one-query.

    import checks01 as check
    check.ex1(cost)

Each check works the answer out afresh with torch's own function, on inputs it makes itself.
A check prints one line and never raises.
"""
import torch

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: how every check reports, and where exercises get their names)


exercise = lesson.exercise


def _ints(seed, *shape, low=-3, high=4):
    """Whole numbers as floats, so that exact answers stay exact."""
    return torch.randint(low, high, shape, generator=torch.Generator().manual_seed(seed)).float()


def _result(out, shape):
    """`out` as a tensor and a hint; the hint is None when it is a tensor (or a number, for shape ()) of `shape`."""
    if out is None:
        return None, "It returned None. Put your code in place of the ..."
    if isinstance(out, (int, float)) and not isinstance(out, bool) and tuple(shape) == ():
        out = torch.tensor(float(out))
    if not isinstance(out, torch.Tensor):
        return None, f"It should return a tensor, and returned a {type(out).__name__}."
    if tuple(out.shape) != tuple(shape):
        want = "one number, shape ()" if tuple(shape) == () else f"shape {tuple(shape)}"
        return None, f"The result has shape {tuple(out.shape)}; it should be {want}."
    return out.float(), None


def _same(a, b):
    return a.shape == b.shape and torch.allclose(a, b, atol=1e-5)


# --- 1. Multiply the matching entries, then sum ---

@exercise(1, "cost")
def ex1(cost=...):
    """cost(amount, price): each amount times its own price, summed."""
    for seed in (1, 2):
        amount, price = _ints(seed, 4, low=0, high=5), _ints(seed + 10, 4, low=1, high=6)
        raw = cost(amount, price)
        if isinstance(raw, torch.Tensor) and tuple(raw.shape) == (4,):
            return "That is the four products, one for each ingredient. Add them up."
        out, hint = _result(raw, ())
        if hint:
            return hint
        if not _same(out, (amount * price).sum()):
            if _same(out, amount.sum() * price.sum()):
                return ("That adds up each list first and multiplies the two totals, which pairs every amount with "
                        "every price. Multiply each amount by its own price, then add: (amount * price).sum().")
            return "The value is not right. Multiply each amount by its own price, then add the four products."
    return None


# --- 2. One entry, with a pattern ---

@exercise(2, "one-entry")
def ex2(one_entry=...):
    """one_entry(a, b, i, k): row i of a against column k of b."""
    for seed, (n, m, p) in ((1, (3, 4, 2)), (2, (2, 5, 3))):
        a, b = _ints(seed, n, m), _ints(seed + 10, m, p)
        for i, k in ((0, 0), (n - 1, p - 1), (1, 0)):
            out, hint = _result(one_entry(a, b, i, k), ())
            if hint:
                return hint
            if not _same(out, (a @ b)[i, k]):
                if _same(out, a[i].sum() * b[:, k].sum()):
                    return ("That is the row's total times the column's total. The two vectors must share a letter, "
                            "\"j, j ->\", so that each entry meets only its match.")
                return f"The value for i = {i}, k = {k} is not right. Use row a[i] and column b[:, k]."
    return None


# --- 3. The whole product ---

@exercise(3, "product")
def ex3(product=...):
    """product(a, b): the matrix product."""
    for seed, (n, m, p) in ((1, (3, 4, 2)), (2, (2, 5, 3))):
        a, b = _ints(seed, n, m), _ints(seed + 10, m, p)
        raw = product(a, b)
        if isinstance(raw, torch.Tensor) and tuple(raw.shape) == (n, m, p):
            return (f"The result has shape {(n, m, p)}: j is still in the output, so nothing was summed. "
                    "Leave j out of the output, \"i j, j k -> i k\".")
        if isinstance(raw, torch.Tensor) and tuple(raw.shape) == (p, n):
            return f"The result has shape {(p, n)}; it should be {(n, p)}. The output letters are in the other order."
        out, hint = _result(raw, (n, p))
        if hint:
            return hint
        if not _same(out, a @ b):
            return "The shape is right and the values are not. The pattern is \"i j, j k -> i k\"."
    return None


# --- 4. A matrix times a vector ---

@exercise(4, "apply")
def ex4(apply=...):
    """apply(a, v): the matrix a times the vector v."""
    for seed, (n, m) in ((1, (3, 4)), (2, (2, 5))):
        a, v = _ints(seed, n, m), _ints(seed + 10, m)
        raw = apply(a, v)
        if isinstance(raw, torch.Tensor) and tuple(raw.shape) == (n, m):
            return (f"The result has shape {(n, m)}: j is still in the output, so nothing was summed. "
                    "The pattern is \"i j, j -> i\".")
        out, hint = _result(raw, (n,))
        if hint:
            return hint
        if not _same(out, a @ v):
            return "The shape is right and the values are not. The pattern is \"i j, j -> i\"."
    return None


# --- 5. The dot product ---

@exercise(5, "dot")
def ex5(dot=...):
    """dot(u, v): the dot product of two vectors."""
    for seed, n in ((1, 4), (2, 6)):
        u, v = _ints(seed, n), _ints(seed + 10, n)
        raw = dot(u, v)
        if isinstance(raw, torch.Tensor) and tuple(raw.shape) == (n,):
            return "That is the products, one for each position, with nothing summed. Leave the output empty: \"j, j ->\"."
        if isinstance(raw, torch.Tensor) and tuple(raw.shape) == (n, n):
            return "That is every pair, the outer product. The two vectors must share their letter: \"j, j ->\"."
        out, hint = _result(raw, ())
        if hint:
            return hint
        if not _same(out, torch.dot(u, v)):
            if _same(out, u.sum() * v.sum()):
                return "That is the two totals multiplied. The two vectors must share their letter: \"j, j ->\"."
            return "The value is not right. The pattern is \"j, j ->\"."
    return None


# --- 6. A dot product of zero ---

@exercise(6, "nothing-shared")
def ex6(nothing_shared=...):
    """nothing_shared(u, v): True when the dot product of u and v is 0."""
    cases = [((0., 0., 1., 3.), (1., 1., 0., 0.), True),
             ((2., 3., 2., 1.), (1., 1., 0., 0.), False),
             ((0., 0., 0., 0.), (1., 2., 3., 4.), True),
             ((1., 0., 0., 2.), (0., 5., 0., 1.), False)]
    for u, v, want in cases:
        u, v = torch.tensor(u), torch.tensor(v)
        out = nothing_shared(u, v)
        if isinstance(out, torch.Tensor) and out.numel() == 1:
            out = out.item()
        if not isinstance(out, bool):
            return f"It should return True or False, and returned a {type(out).__name__}."
        if out != want:
            return (f"For u = {[int(x) for x in u]} and v = {[int(x) for x in v]} it returned {out}; "
                    f"their dot product is {int(torch.dot(u, v))}, so it should be {want}.")
    return None


# --- 7. The outer product ---

@exercise(7, "outer")
def ex7(outer=...):
    """outer(u, v): out[i, j] = u[i] * v[j]."""
    for seed, (n, m) in ((1, (3, 4)), (2, (5, 2))):
        u, v = _ints(seed, n), _ints(seed + 10, m)
        raw = outer(u, v)
        if isinstance(raw, torch.Tensor) and tuple(raw.shape) == (m, n):
            return (f"The result has shape {(m, n)}; it should be {(n, m)}. That is the same table turned around: "
                    "put u's letter first in the output, \"i, j -> i j\".")
        if isinstance(raw, torch.Tensor) and raw.ndim == 0:
            return "That is one number: both letters were summed away. Keep both in the output, \"i, j -> i j\"."
        out, hint = _result(raw, (n, m))
        if hint:
            return hint
        if not _same(out, torch.outer(u, v)):
            return "The shape is right and the values are not. Each entry is u[i] * v[j]: \"i, j -> i j\"."
    return None


# --- 8. The transpose ---

@exercise(8, "flip")
def ex8(flip=...):
    """flip(m): the transpose of a matrix."""
    for seed, (n, m) in ((1, (2, 4)), (2, (3, 5))):
        x = _ints(seed, n, m)
        raw = flip(x)
        if isinstance(raw, torch.Tensor) and tuple(raw.shape) == (n, m) and _same(raw.float(), x):
            return "It came back unchanged. Swap the two letters in the output: \"i j -> j i\"."
        out, hint = _result(raw, (m, n))
        if hint:
            return hint
        if not _same(out, x.T):
            return ("The shape is right and the values are not. Entry [j, i] of the result is entry [i, j] of m. "
                    "reshape gives the right shape and the wrong values; rename the axes with \"i j -> j i\".")
    return None


# --- 9. The trace ---

@exercise(9, "trace")
def ex9(trace=...):
    """trace(m): the sum of the entries where the row and the column are the same."""
    for seed, n in ((1, 3), (2, 4)):
        x = _ints(seed, n, n)
        raw = trace(x)
        if isinstance(raw, torch.Tensor) and tuple(raw.shape) == (n,):
            return "That is the diagonal itself, the entries before they are summed. Leave the output empty: \"i i ->\"."
        out, hint = _result(raw, ())
        if hint:
            return hint
        if not _same(out, torch.trace(x)):
            if _same(out, x.sum()):
                return ("That is the sum of every entry. Use one letter for both axes, \"i i ->\", so that only the "
                        "entries with row = column are read.")
            return "The value is not right. The pattern is \"i i ->\"."
    return None


# --- 10. The cross product ---

def _eps():
    eps = torch.zeros(3, 3, 3)
    for i, j, k in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        eps[i, j, k] = 1.0
        eps[i, k, j] = -1.0
    return eps


@exercise(10, "cross")
def ex10(cross=...):
    """cross(signs, u, v): the cross product of two 3D vectors, from the table of signs."""
    signs = _eps()
    for seed in (1, 2):
        u, v = _ints(seed, 3), _ints(seed + 10, 3)
        out, hint = _result(cross(signs, u, v), (3,))
        if hint:
            return hint
        want = torch.linalg.cross(u, v)
        if not _same(out, want):
            if _same(out, -want):
                return ("That is v × u, the same vector pointing the other way. u goes with the table's second letter "
                        "and v with its third: \"i j k, j, k -> i\".")
            return "The values are not right. The pattern is \"i j k, j, k -> i\"."
    return None
