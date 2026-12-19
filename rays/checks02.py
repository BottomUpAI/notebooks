"""Checks for the exercises in 02-where-two-lines-meet.

    import checks02 as check
    check.ex1(gap)

Each check works the answer out afresh, on the notebook's own small tensors or on inputs it
makes itself. A check prints one line and never raises.
"""
import torch

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: how every check reports, and where exercises get their names)


exercise = lesson.exercise

# The pretest at the top of the notebook (docs/predictions.md). Each question comes back as an exercise.
from predict import prediction  # noqa: E402

NB = "rays/02"
pre1 = prediction(NB, "pre-1", "unknowns-left", answer="a",
                  why="Take u D to the left as it is, and take v (L2 - L1) across the equals sign, where it "
                      "changes sign; O goes the other way and changes sign too. (b) forgot that moving a term "
                      "changes its sign. Section 2, exercise 2.")
pre2 = prediction(NB, "pre-2", "stack-columns", answer="b",
                  why="dim=-1 puts the new axis last, so a and b run down the columns. dim=0 (the default) "
                      "would make them the rows, (a). Section 4, exercise 4.")
pre3 = prediction(NB, "pre-3", "parallel-det", answer="b",
                  why="Parallel lines never meet, so the system has no solution, and that is what a zero "
                      "determinant says: the two columns point the same way. Section 8, exercise 8.")
pre4 = prediction(NB, "pre-4", "read-the-answer", answer="b",
                  why="u = 1.5 is in front of the origin, but v = 1.2 is past L2: the lines meet just beyond "
                      "the segment's end. A hit needs u >= 0 and 0 <= v <= 1. Section 7, exercise 7.")


# The notebook's instance: the ray from O along D, the segment from L1 to L2. They meet at u = 1, v = 0.5.
def _instance():
    return (torch.tensor([0.0, 0.0]), torch.tensor([2.0, 1.0]),
            torch.tensor([1.0, 3.0]), torch.tensor([3.0, -1.0]))


def _tensor(out, what="It"):
    """A hint when `out` isn't a tensor, else None."""
    if out is None or out is Ellipsis:
        return f"{what} is still empty. Put your code in place of the ..."
    if not isinstance(out, torch.Tensor):
        return f"{what} should be a tensor, and is a {type(out).__name__}."
    return None


def _same(a, b, atol=1e-5):
    return tuple(a.shape) == tuple(b.shape) and torch.allclose(a.double(), b.double(), atol=atol)


def _shape(out, want, what="It"):
    """A hint when `out` isn't a tensor of shape `want`, else None."""
    hint = _tensor(out, what)
    if hint:
        return hint
    if tuple(out.shape) != tuple(want):
        return f"{what} has shape {tuple(out.shape)}; it should be {tuple(want)}."
    return None


def _show(t):
    return str([round(float(x), 3) for x in t.flatten().tolist()])


def _function(f, name):
    if f is Ellipsis:
        return f"{name} is still empty. Put your code in place of the ..."
    return None if callable(f) else f"{name} should be a function, and is a {type(f).__name__}."


def _columns(D, E):
    return torch.stack([D, E], dim=-1)


# --- 1. Where two lines meet ---

@exercise(1, "gap")
def ex1(gap=...):
    """The ray's point at u = 1 minus the segment's point at v = 0.5: zero, because they are the same point."""
    O, D, L1, L2 = _instance()
    hint = _shape(gap, (2,), "gap")
    if hint:
        return hint
    if _same(gap, torch.zeros(2)):
        want = (O + 1.0 * D) - (L1 + 0.5 * (L2 - L1))
        return None if _same(want, torch.zeros(2)) else "gap should be the difference of the two points."
    if _same(gap, (O + 1.0 * D) - (L1 + 0.5 * L2)):
        return f"gap is {_show(gap)}. The segment's step is L2 - L1, not L2: its point is L1 + 0.5 * (L2 - L1)."
    if _same(gap, (O + 0.5 * D) - (L1 + 1.0 * (L2 - L1))):
        return f"gap is {_show(gap)}: the two parameters are swapped. The ray takes u = 1 and the segment takes v = 0.5."
    return f"gap is {_show(gap)}. Both points should be (2, 1), so the gap is (0, 0): the ray's O + 1.0 * D minus the segment's L1 + 0.5 * (L2 - L1)."


# --- 2. The unknowns to the left ---

@exercise(2, "unknowns-left")
def ex2(E=..., b=...):
    """E, the vector that multiplies v once both unknowns are on the left (L1 - L2), and b, the right side (L1 - O)."""
    O, D, L1, L2 = _instance()
    hint = _shape(E, (2,), "E") or _shape(b, (2,), "b")
    if hint:
        return hint
    if _same(E, L2 - L1):
        return (f"E is {_show(E)}, which is L2 - L1, the segment's step. Moving v (L2 - L1) across the equals sign "
                "changes its sign: it becomes v (L1 - L2).")
    if _same(E, D):
        return "E is D, which multiplies u. The vector that multiplies v comes from the segment's side."
    if not _same(E, L1 - L2):
        return f"E is {_show(E)}; the vector that multiplies v is L1 - L2 = {_show(L1 - L2)}."
    if _same(b, O - L1):
        return f"b is {_show(b)}, which is O - L1. O leaves the left side, so it changes sign: the right side is L1 - O."
    if _same(b, L2 - O) or _same(b, L2):
        return "b uses L2. The right side holds what has no unknown in it, and L2 is inside the v term: L1 - O."
    if not _same(b, L1 - O):
        return f"b is {_show(b)}; the right side is L1 - O = {_show(L1 - O)}."
    return None


# --- 3. A sum of columns is a matrix times a vector ---

@exercise(3, "columns-times")
def ex3(Ax=...):
    """x[0] times A's column 0 plus x[1] times A's column 1, for the notebook's A and x."""
    A = torch.tensor([[2.0, -2.0], [1.0, 4.0]])
    x = torch.tensor([1.0, 0.5])
    hint = _shape(Ax, (2,), "Ax")
    if hint:
        return hint
    if _same(Ax, A @ x):
        return None
    if _same(Ax, x[0] * A[0] + x[1] * A[1]):
        return (f"Ax is {_show(Ax)}: that adds the rows, A[0] and A[1]. A column is every row at one position: "
                "A[:, 0] and A[:, 1].")
    return f"Ax is {_show(Ax)}; it should be {_show(A @ x)}, which is x[0] * A[:, 0] + x[1] * A[:, 1]."


# --- 4. Stacking vectors as columns ---

@exercise(4, "stack-columns")
def ex4(A=...):
    """The matrix whose column 0 is D and column 1 is L1 - L2, made with one torch.stack."""
    O, D, L1, L2 = _instance()
    hint = _shape(A, (2, 2), "A")
    if hint:
        if isinstance(A, torch.Tensor) and tuple(A.shape) == (4,):
            return "A has shape (4,): that is torch.cat, which joins the two end to end. torch.stack makes a new axis."
        return hint
    want = _columns(D, L1 - L2)
    if _same(A, want):
        return None
    if _same(A, want.T):
        return "D and L1 - L2 are the rows of A. Stack with dim=-1 to make them the columns."
    if _same(A, _columns(D, L2 - L1)):
        return "Column 1 is L2 - L1. It should be L1 - L2, the vector that multiplies v (section 2)."
    return f"A is {_show(A)} (row by row); it should be {_show(want)}."


# --- 5. Solving the system, and 6. any ray, any segment ---

@exercise(5, "solve")
def ex5(x=...):
    """torch.linalg.solve(A, b) for the notebook's A and b: (1, 0.5)."""
    hint = _shape(x, (2,), "x")
    if hint:
        return hint
    if _same(x, torch.tensor([1.0, 0.5])):
        return None
    if _same(x, torch.tensor([0.1, 0.8])):
        return "x is (0.1, 0.8), which solves the system with A's rows and columns swapped. Pass A as stacked in exercise 4."
    if _same(x, torch.tensor([1.0, -0.5])):
        return "x is (1, -0.5): A's column 1 is L2 - L1. It should be L1 - L2."
    return f"x is {_show(x)}; it should be (1, 0.5). Check it: A @ x should be b."


@exercise(6, "make-system")
def ex6(system=...):
    """system(O, D, L1, L2) -> (A, b): A has columns D and L1 - L2, and b is L1 - O."""
    hint = _function(system, "system")
    if hint:
        return hint
    cases = [_instance(),
             (torch.tensor([1.0, -1.0]), torch.tensor([0.5, 2.0]), torch.tensor([-2.0, 0.0]), torch.tensor([3.0, 1.0])),
             (torch.tensor([-1.0, 2.0]), torch.tensor([1.0, 0.0]), torch.tensor([0.0, 5.0]), torch.tensor([0.0, -5.0]))]
    for O, D, L1, L2 in cases:
        call = f"system(O={_show(O)}, D={_show(D)}, L1={_show(L1)}, L2={_show(L2)})"
        out = system(O.clone(), D.clone(), L1.clone(), L2.clone())
        if not isinstance(out, tuple) or len(out) != 2:
            return f"{call} should give two things, A and b, as in: return A, b"
        A, b = out
        hint = _shape(A, (2, 2), f"A from {call}") or _shape(b, (2,), f"b from {call}")
        if hint:
            return hint
        want = _columns(D, L1 - L2)
        if not _same(A, want):
            if _same(A, want.T):
                return f"In {call}, D and L1 - L2 are the rows of A. Stack with dim=-1."
            if _same(A, _columns(D, L2 - L1)):
                return f"In {call}, A's column 1 is L2 - L1; it should be L1 - L2."
            return f"In {call}, A is {_show(A)} (row by row); it should be {_show(want)}."
        if _same(b, O - L1):
            return f"In {call}, b is O - L1; it should be L1 - O."
        if not _same(b, L1 - O):
            return f"In {call}, b is {_show(b)}; it should be L1 - O = {_show(L1 - O)}."
    return None


# --- 7. Reading the answer ---

@exercise(7, "is-hit")
def ex7(is_hit=...):
    """is_hit(x) -> a Python bool: True when u = x[0] >= 0 and 0 <= v = x[1] <= 1."""
    hint = _function(is_hit, "is_hit")
    if hint:
        return hint
    for u, v in [(1.0, 0.5), (1.0, 2.0), (-1.0, 0.5), (0.0, 0.0), (3.0, 1.0), (2.0, -0.25), (0.5, 1.0001)]:
        want = u >= 0 and 0 <= v <= 1
        got = is_hit(torch.tensor([u, v]))
        call = f"is_hit(torch.tensor([{u:g}, {v:g}]))"
        if isinstance(got, torch.Tensor):
            return f"{call} gives a tensor, {got}. Turn each number into a Python number with .item() first."
        if not isinstance(got, bool):
            return f"{call} gives a {type(got).__name__}; it should give True or False."
        if got == want:
            continue
        if not want and v > 1:
            return f"{call} is True, but v = {v:g} is past L2. The segment is 0 <= v <= 1."
        if not want and v < 0:
            return f"{call} is True, but v = {v:g} is before L1. The segment is 0 <= v <= 1."
        if not want and u < 0:
            return f"{call} is True, but u = {u:g} is behind the origin. The ray is u >= 0."
        return f"{call} is {got}; it should be {want}. The ends count: u = 0, v = 0 and v = 1 are hits."
    return None


# --- 8. Parallel lines ---

@exercise(8, "det-by-hand")
def ex8(det2=...):
    """det2(M): a * d - c * b for M = [[a, c], [b, d]], checked against torch.linalg.det."""
    hint = _function(det2, "det2")
    if hint:
        return hint
    for M in [torch.tensor([[2.0, -2.0], [1.0, 4.0]]), torch.tensor([[2.0, -4.0], [1.0, -2.0]]),
              torch.tensor([[3.0, 5.0], [-1.0, 2.0]]), torch.tensor([[0.0, 1.0], [1.0, 0.0]])]:
        call = f"det2({_show(M)})"
        got = det2(M.clone())
        if isinstance(got, torch.Tensor) and got.numel() == 1:
            got = got.item()
        if not isinstance(got, (int, float)) or isinstance(got, bool):
            return f"{call} gives a {type(got).__name__}; it should give one number."
        want = torch.linalg.det(M).item()
        if abs(got - want) < 1e-5:
            continue
        if abs(got + want) < 1e-5:
            return f"{call} is {got:g}, the right size with the wrong sign: it is a * d - c * b, the diagonal from top left first."
        if abs(got - (M[0, 0] * M[1, 1] + M[0, 1] * M[1, 0]).item()) < 1e-5:
            return f"{call} is {got:g}, which adds the two products. The second one is taken away."
        return f"{call} is {got:g}; the determinant is {want:g}."
    return None


# --- 9. Zero, give or take ---

@exercise(9, "is-parallel")
def ex9(parallel=...):
    """parallel(A) -> a Python bool: True when |det A| < 1e-6."""
    hint = _function(parallel, "parallel")
    if hint:
        return hint
    cases = [(torch.tensor([[2.0, -2.0], [1.0, 4.0]]), False),
             (torch.tensor([[2.0, -4.0], [1.0, -2.0]]), True),
             (torch.tensor([[0.1, -0.3], [0.3, -0.9]]), True),          # det about -1e-8, not exactly 0
             (torch.tensor([[1.0, 1.0], [0.0, -0.001]]), False),        # det -0.001: steep, but not parallel
             (torch.tensor([[-3.0, 0.0], [0.0, 2.0]]), False)]          # det -6: a negative determinant is not small
    for A, want in cases:
        got = parallel(A.clone())
        call = f"parallel({_show(A)})"
        if isinstance(got, torch.Tensor):
            return f"{call} gives a tensor, {got}. Make it a Python bool, with .item() or bool(...)."
        if not isinstance(got, bool):
            return f"{call} gives a {type(got).__name__}; it should give True or False."
        if got == want:
            continue
        d = torch.linalg.det(A).item()
        if want and d != 0:
            return f"{call} is False, and its determinant is {d:.3g}: not exactly 0, but well under 1e-6. Compare the size with a tolerance."
        if not want and d < 0:
            return f"{call} is True, and its determinant is {d:g}. Compare the size: abs(det) < 1e-6."
        return f"{call} is {got}; its determinant is {d:g}, so it should be {want}."
    return None


# --- 10. Putting it together ---

@exercise(10, "meets")
def ex10(meets=...):
    """meets(O, D, L1, L2) -> a Python bool: False for parallel lines, else whether the solution is a hit."""
    hint = _function(meets, "meets")
    if hint:
        return hint
    t = torch.tensor
    cases = [((t([0.0, 0.0]), t([2.0, 1.0]), t([1.0, 3.0]), t([3.0, -1.0])), True, "the notebook's hit"),
             ((t([0.0, 0.0]), t([2.0, 1.0]), t([1.0, 3.0]), t([1.5, 2.0])), False, "a segment that stops short"),
             ((t([0.0, 0.0]), t([-2.0, -1.0]), t([1.0, 3.0]), t([3.0, -1.0])), False, "a segment behind the origin"),
             ((t([0.0, 0.0]), t([2.0, 1.0]), t([0.0, 2.0]), t([4.0, 4.0])), False, "parallel lines"),
             ((t([0.0, 0.0]), t([0.1, 0.3]), t([1.0, 0.0]), t([1.3, 0.9])), False, "lines parallel up to rounding"),
             ((t([1.0, -1.0]), t([0.0, 1.0]), t([0.0, 1.0]), t([2.0, 1.0])), True, "a vertical ray"),
             ((t([0.0, 0.0]), t([1.0, 0.0]), t([2.0, -1.0]), t([2.0, 0.0])), True, "a hit at the segment's end")]
    for (O, D, L1, L2), want, what in cases:
        call = f"meets(O={_show(O)}, D={_show(D)}, L1={_show(L1)}, L2={_show(L2)}), {what},"
        try:
            got = meets(O.clone(), D.clone(), L1.clone(), L2.clone())
        except Exception as e:  # noqa: BLE001
            if "singular" in str(e).lower():
                return f"{call} raised: the matrix is singular. Check parallel(A) before calling solve."
            raise
        if isinstance(got, torch.Tensor):
            return f"{call} gives a tensor, {got}. It should give True or False."
        if not isinstance(got, bool):
            return f"{call} gives a {type(got).__name__}; it should give True or False."
        if got != want:
            return f"{call} is {got}; it should be {want}."
    return None
