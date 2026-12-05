"""Checks for the exercises in 01-index-sentences.

    import checks01 as check
    check.ex1(two_by_three)

Each check works the answer out afresh, on the notebook's own small tensors or on inputs it
makes itself. A check prints one line and never raises.
"""
import torch

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: how every check reports, and where exercises get their names)


exercise = lesson.exercise


def _m():
    """The notebook's grid: cell (i, j) holds 10 * i + j."""
    return torch.tensor([[0, 1, 2, 3], [10, 11, 12, 13], [20, 21, 22, 23]])


def _grid(rows, cols, seed):
    """A grid of distinct whole numbers in no particular order."""
    g = torch.Generator().manual_seed(seed)
    return (torch.randperm(rows * cols, generator=g) + 1).reshape(rows, cols)


def _tensor(out, what="It"):
    """A hint when `out` isn't a tensor, else None."""
    if out is None:
        return f"{what} returned None. Put your code in place of the ..."
    if not isinstance(out, torch.Tensor):
        return f"{what} should be a tensor, and is a {type(out).__name__}."
    return None


def _same(a, b):
    return tuple(a.shape) == tuple(b.shape) and torch.allclose(a.double(), b.double())


def _number(v, what):
    """`v` as a plain number and a hint; the hint is None when it is one number."""
    if isinstance(v, torch.Tensor) and v.numel() != 1:
        return None, f"{what} should be one number, and has shape {tuple(v.shape)}."
    if isinstance(v, bool) or not isinstance(v, (int, float, torch.Tensor)):
        return None, f"{what} should be one number, and is a {type(v).__name__}."
    return float(v), None


# --- 1. A shape ---

@exercise(1, "shape-from-brackets")
def ex1(two_by_three=...):
    """A tensor of shape (2, 3) holding 1 to 6 in reading order."""
    hint = _tensor(two_by_three, "two_by_three")
    if hint:
        return hint + " Make it with torch.tensor([...])."
    want = torch.tensor([[1, 2, 3], [4, 5, 6]])
    shape = tuple(two_by_three.shape)
    if shape == (3, 2):
        return ("Its shape is (3, 2): 3 rows of 2. The first number in a shape counts the lists just inside "
                "the outer brackets, so (2, 3) is 2 rows, each a list of 3.")
    if shape == (6,):
        return "Its shape is (6,): one pair of brackets makes one axis. Put each row in brackets of its own."
    if shape != (2, 3):
        return f"Its shape is {shape}; it should be (2, 3)."
    if not _same(two_by_three, want):
        if _same(two_by_three, torch.arange(1, 7).reshape(3, 2).T):
            return "The shape is right, and the numbers run down the columns. Reading order is along each row: 1 2 3, then 4 5 6."
        return "The shape is right. The numbers should be 1 2 3 in the first row and 4 5 6 in the second."
    return None


# --- 2. One cell ---

@exercise(2, "one-cell")
def ex2(corner=...):
    """The last entry of the first row of m."""
    m = _m()
    if isinstance(corner, torch.Tensor) and tuple(corner.shape) == (4,):
        return "That is a whole row, shape (4,). Give the column as well: m[row, column]."
    if isinstance(corner, torch.Tensor) and tuple(corner.shape) == (3,):
        return "That is a whole column, shape (3,). One cell needs a number in both places: m[row, column]."
    v, hint = _number(corner, "corner")
    if hint:
        return hint
    named = {20: "That is the first entry of the last row. The row comes first: m[row, column].",
             0: "That is the first entry of the first row. The last entry of a row of 4 is at column 3.",
             23: "That is the last entry of the last row. The first row is row 0."}
    if v == m[0, 3]:
        return None
    return named.get(v, f"That is {v:g}. The first row is row 0, and its last entry is at column 3 (or -1).")


# --- 3. An index sentence ---

@exercise(3, "read-sentence")
def ex3(cell_2_3=...):
    """out[2, 3] of out[i, j] = m[i, j] + m[0, j], for the notebook's m."""
    m = _m()
    v, hint = _number(cell_2_3, "cell_2_3")
    if hint:
        return hint
    if v == m[2, 3] + m[0, 3]:
        return None
    named = {float(m[2, 3] + m[2, 0]): "That adds m[2, 0], the first entry of the same row. The sentence says m[0, j]: row 0, same column.",
             float(m[2, 3]): ("That is 23: m[2, 3] with nothing added, or with m[0, 0] added. The second term is m[0, j], "
                              "and its j is the same j as on the left, so here it is m[0, 3]."),
             float(m[0, 3]): "That is m[0, 3] alone. The sentence's first term is m[i, j].",
             float(m[1, 2] + m[0, 2]): "That is out[1, 2], the cell worked above. Put 2 for i and 3 for j.",
             float(2 * m[2, 3]): "That is m[2, 3] twice. The second term is m[0, j]: row 0."}
    return named.get(v, f"That is {v:g}. Put 2 wherever the sentence has i and 3 wherever it has j, on the right-hand side.")


# --- 4. A loop is the sentence read out ---

@exercise(4, "loop-one-letter")
def ex4(plus_position=...):
    """plus_position(v): out[i] = v[i] + i."""
    for v in (torch.tensor([3, 1, 4, 1, 5]), torch.tensor([7, 7, 7]), torch.tensor([2, 0, 2, 6, 1, 9, 4])):
        before, n = v.clone(), len(v)
        try:
            out = plus_position(v)
        except IndexError:
            return f"An index ran off the end for a v of length {n}. Let i run over range(len(v))."
        hint = _tensor(out)
        if hint:
            return hint
        if not torch.equal(v, before):
            return ("It changed v. `out = v` gives the same tensor a second name. "
                    "Make a new one for the result: torch.zeros(len(v), dtype=v.dtype).")
        want = before + torch.arange(n)
        if tuple(out.shape) != (n,):
            return (f"For a v of length {n} the result has shape {tuple(out.shape)}; it should be ({n},). "
                    "The letter i runs over v, so out is as long as v.")
        if not _same(out, want):
            if _same(out, before + 1):
                return "It adds 1 to every entry. The sentence adds i, the position."
            if _same(out, before):
                return "It returns v's values unchanged. Each cell is v[i] + i."
            if _same(out, before + torch.arange(1, n + 1)):
                return "It adds 1, 2, 3, ... Positions start at 0."
            return f"For v = {before.tolist()} it gives {out.tolist()}; it should be {want.tolist()}."
    return None


# --- 5. Two letters, two loops ---

@exercise(5, "loop-two-letters")
def ex5(table=...):
    """table(x, y): out[i, j] = 10 * x[i] + y[j], shape (len(x), len(y))."""
    for x, y in ((torch.tensor([1, 2, 3]), torch.tensor([4, 5])),
                 (torch.tensor([5, 0]), torch.tensor([1, 2, 3, 4])),
                 (torch.tensor([2, 7, 1]), torch.tensor([3, 0, 8]))):
        bx, by = x.clone(), y.clone()
        try:
            out = table(x, y)
        except IndexError:
            return (f"An index ran off the end for an x of length {len(x)} and a y of length {len(y)}. "
                    "i runs over x and j runs over y, so out has shape (len(x), len(y)).")
        hint = _tensor(out)
        if hint:
            return hint
        if not (torch.equal(x, bx) and torch.equal(y, by)):
            return "It changed x or y. Make a new tensor for the result: torch.zeros(len(x), len(y), dtype=x.dtype)."
        want = 10 * bx[:, None] + by
        if not _same(out, want):
            if _same(out, want.T):
                return ("The axes are swapped: the result is (len(y), len(x)). i is the first letter on the left, "
                        "so the first axis is as long as x.")
            if tuple(out.shape) != tuple(want.shape):
                return (f"For an x of length {len(x)} and a y of length {len(y)} the result has shape "
                        f"{tuple(out.shape)}; it should be {tuple(want.shape)}: i runs over x and j over y, "
                        "so the shape is (len(x), len(y)).")
            if _same(out, 10 * by[None, :] + bx[:, None]):
                return "x and y have changed places: the 10 multiplies x[i], and y[j] is added."
            if _same(out, bx[:, None] + by):
                return "It adds x[i] and y[j]. The sentence multiplies x[i] by 10 first."
            return f"For x = {bx.tolist()}, y = {by.tolist()} it gives {out.tolist()}; it should be {want.tolist()}."
    return None


# --- 6. A letter held still ---

@exercise(6, "column")
def ex6(col=...):
    """out[i] = m[i, 1] for the notebook's m, as one expression."""
    m = _m()
    hint = _tensor(col, "col")
    if hint:
        return hint
    if _same(col, m[:, 1]):
        return None
    if _same(col, m[1]):
        return ("That is row 1: out[j] = m[1, j]. In this sentence the 1 is in the second slot and the letter is "
                "in the first, so the colon goes first.")
    if tuple(col.shape) == (3, 1) and _same(col[:, 0], m[:, 1]):
        return "The values are right and the shape is (3, 1). A range like 1:2 keeps the axis; a plain 1 removes it."
    if tuple(col.shape) == (3,):
        which = [c for c in range(4) if _same(col, m[:, c])]
        if which:
            return f"That is column {which[0]}. The sentence holds the second index at 1."
    if tuple(col.shape) != (3,):
        return f"Its shape is {tuple(col.shape)}. One letter on the left means one axis, and i runs over the 3 rows: shape (3,)."
    return f"That is {col.tolist()}; it should be {m[:, 1].tolist()}."


# --- 7. Swapping the letters ---

@exercise(7, "transpose-loop")
def ex7(transpose=...):
    """transpose(m): out[i, j] = m[j, i], with two loops."""
    for rows, cols, seed in ((3, 4, 1), (2, 5, 2), (3, 3, 3), (4, 1, 4)):
        m = _grid(rows, cols, seed)
        before = m.clone()
        try:
            out = transpose(m)
        except IndexError:
            return (f"An index ran off the end for an m of shape ({rows}, {cols}). On the right, i is m's second "
                    f"index, so i runs over m's {cols} columns and j over its {rows} rows: out has shape ({cols}, {rows}).")
        hint = _tensor(out)
        if hint:
            return hint
        if not torch.equal(m, before):
            return "It changed m. Make a new tensor for the result: torch.zeros(m.shape[1], m.shape[0], dtype=m.dtype)."
        if _same(out, before.T):
            continue
        if _same(out, before):
            return "That is m itself: out[i, j] = m[i, j]. Swap the letters on the right."
        if tuple(out.shape) != (cols, rows):
            return (f"For an m of shape ({rows}, {cols}) the result has shape {tuple(out.shape)}; "
                    f"it should be ({cols}, {rows}).")
        if _same(out, before.reshape(cols, rows)):
            return ("The shape is right, and the numbers are m's in reading order, poured into the new shape. "
                    "Cell (i, j) should be m[j, i].")
        return "The shape is right and the entries are not. Cell (i, j) should be m[j, i]."
    return None


# --- 8. Flat storage ---

@exercise(8, "offset")
def ex8(offset=...):
    """offset(i, j, shape): where cell (i, j) of a (rows, cols) tensor sits in its flat storage."""
    for shape in ((3, 4), (2, 5), (4, 3)):
        rows, cols = shape
        for i in range(rows):
            for j in range(cols):
                got = offset(i, j, shape)
                if got is None:
                    return "It returned None. Put your code in place of the ..."
                if isinstance(got, bool) or not isinstance(got, (int, torch.Tensor)) or isinstance(got, torch.Tensor) and got.numel() != 1:
                    return f"It should return a whole number, and returned a {type(got).__name__}."
                got, want = int(got), i * cols + j
                if got == want:
                    continue
                where = f"For cell ({i}, {j}) of a {shape} tensor it gives {got}; it should be {want}."
                if got == i * rows + j:
                    return (where + " It multiplies i by the number of rows. One step down skips a whole row, "
                            "and a row holds shape[1] entries.")
                if got == j * cols + i or got == j * rows + i:
                    return where + " i and j have changed places: storage runs along a row, so j moves by 1 and i by a whole row."
                if got == want + 1:
                    return where + " Offsets start at 0: cell (0, 0) is at offset 0."
                return where + " Skip i whole rows, then j more."
    return None


# --- 9. Strides ---

@exercise(9, "at")
def ex9(at=...):
    """at(flat, strides, i, j): the cell (i, j) of flat storage read with the given strides."""
    flat = [100 + k for k in range(12)]
    for strides, shape in (((4, 1), (3, 4)), ((6, 1), (2, 6)), ((1, 4), (4, 3)), ((3, 1), (4, 3))):
        for i in range(shape[0]):
            for j in range(shape[1]):
                got = at(flat, strides, i, j)
                if got is None:
                    return "It returned None. Put your code in place of the ..."
                want = flat[i * strides[0] + j * strides[1]]
                if got == want:
                    continue
                where = f"With strides {strides}, cell ({i}, {j}) should be the entry at offset {i * strides[0] + j * strides[1]}."
                if got == i * strides[0] + j * strides[1]:
                    return where + " It returns the offset. Read the storage there: flat[offset]."
                swapped = j * strides[0] + i * strides[1]
                if swapped < len(flat) and got == flat[swapped]:
                    return where + " The strides are crossed: i goes with strides[0] and j with strides[1]."
                return where + f" It gives the entry at offset {flat.index(got)}." if got in flat else where
    return None


# --- 10. Reshape ---

@exercise(10, "reshape-rows")
def ex10(four_by_three=...):
    """The twelve numbers of w = torch.arange(12) as 4 rows of 3."""
    w = torch.arange(12)
    hint = _tensor(four_by_three, "four_by_three")
    if hint:
        return hint
    if _same(four_by_three, w.reshape(4, 3)):
        return None
    shape = tuple(four_by_three.shape)
    if shape == (3, 4):
        return "Its shape is (3, 4): 3 rows of 4. A shape counts rows first, so 4 rows of 3 is (4, 3)."
    if _same(four_by_three, w.reshape(3, 4).T):
        return ("The shape is right, and that is a transpose: its cell (i, j) is w[j * 4 + i]. "
                "A reshape keeps the reading order: cell (i, j) is w[i * 3 + j].")
    if shape != (4, 3):
        return f"Its shape is {shape}; 4 rows of 3 is (4, 3)."
    return "The shape is right and the entries are not. Row 0 should be 0 1 2, row 1 should be 3 4 5."


# --- 12. Storage, shape and strides in one object ---

def _wrong_class(Strided):
    if not isinstance(Strided, type):
        return f"Strided should be a class, and is a {type(Strided).__name__}."
    return None


@exercise(11, "strided")
def ex11(Strided=...):
    """Strided(flat, shape, strides) keeps the three, and at(i, j) reads flat through the strides."""
    hint = _wrong_class(Strided)
    if hint:
        return hint
    flat = [100 + k for k in range(12)]
    for shape, strides in (((3, 4), (4, 1)), ((4, 3), (1, 4)), ((2, 6), (6, 1))):
        g = Strided(flat, shape, strides)
        for name, want in (("flat", flat), ("shape", shape), ("strides", strides)):
            if not hasattr(g, name):
                return f"The object has no .{name}. Keep all three in __init__: self.{name} = {name}."
            if tuple(getattr(g, name)) != tuple(want):
                return f".{name} is {getattr(g, name)}; it should be what was passed in, {want}."
        if g.flat is not flat:
            return "It copied the storage. Keep the very list it was given: self.flat = flat."
        if not hasattr(g, "at"):
            return "The class has no at method. Write at(self, i, j)."
        for i in range(shape[0]):
            for j in range(shape[1]):
                got = g.at(i, j)
                if got is None:
                    return "at returned None. Put your code in place of the ..."
                k = i * strides[0] + j * strides[1]
                if got != flat[k]:
                    return (f"With shape {shape} and strides {strides}, at({i}, {j}) should read offset {k}: "
                            f"i * strides[0] + j * strides[1]. It gave {got!r}; the entry there is {flat[k]}.")
    return None


# --- 13. Transpose ---

@exercise(12, "transposed")
def ex12(transposed=..., Strided=...):
    """transposed(g): a new Strided over the same storage, with shape and strides swapped."""
    hint = _wrong_class(Strided)
    if hint:
        return hint
    flat = [100 + k for k in range(12)]
    for shape, strides in (((3, 4), (4, 1)), ((2, 6), (6, 1)), ((4, 3), (1, 4))):
        g = Strided(flat, shape, strides)
        t = transposed(g)
        if t is None:
            return "It returned None. Put your code in place of the ..."
        if not all(hasattr(t, name) for name in ("flat", "shape", "strides", "at")):
            return f"It should return a Strided, and returned a {type(t).__name__}."
        if t is g or tuple(g.shape) != shape or tuple(g.strides) != strides:
            return "It changed g itself. Return a new Strided and leave g as it was: both are views of one storage."
        if t.flat is not flat:
            if list(t.flat) == flat:
                return "It copied the storage. No number needs to move: hand g.flat itself to the new Strided."
            return ("It built new storage. No number needs to move: hand g.flat itself to the new Strided, "
                    "and swap the shape and the strides.")
        if tuple(t.shape) != shape[::-1]:
            return f"For a g of shape {shape} the result's shape is {tuple(t.shape)}; it should be {shape[::-1]}."
        if tuple(t.strides) != strides[::-1]:
            if tuple(t.strides) == strides:
                return ("The shape is swapped and the strides are not, so at(i, j) still reads g's cell (i, j). "
                        "Swap the strides too.")
            return f"For a g with strides {strides} the result's strides are {tuple(t.strides)}; they should be {strides[::-1]}."
        for i in range(shape[1]):
            for j in range(shape[0]):
                if t.at(i, j) != g.at(j, i):
                    return f"The result's at({i}, {j}) should be g.at({j}, {i})."
    return None


# --- 14. A view shares its storage ---

@exercise(13, "shared-cell")
def ex13(changed=...):
    """t = m2.T; t[0, 2] = -1 changes m2[2, 0]."""
    if isinstance(changed, torch.Tensor):
        changed = changed.tolist()
    if not isinstance(changed, (tuple, list)) or len(changed) != 2 or not all(type(c) is int for c in changed):
        return f"changed should be a pair of whole numbers like (i, j), and is {changed!r}."
    pair = tuple(changed)
    if pair == (2, 0):
        return None
    if pair == (0, 2):
        return "(0, 2) is the cell of t that was written. t[i, j] is m2[j, i], so swap the two."
    if pair == (0, 8) or pair == (8, 0):
        return "8 is the offset in storage. Say which row and column of m2 that is: offset = i * 4 + j."
    return f"Not {pair}. t[0, 2] reads the same storage as one cell of m2, and t[i, j] is m2[j, i]."


# --- 15. When a view is not enough ---

@exercise(14, "column-order")
def ex14(by_columns=...):
    """The values of the notebook's m read down its columns, as a 1-D tensor of 12."""
    m = _m()
    hint = _tensor(by_columns, "by_columns")
    if hint:
        return hint
    if _same(by_columns, m.T.flatten()):
        return None
    if _same(by_columns, m.flatten()):
        return ("That reads along the rows: 0, 1, 2, 3, 10, ... Transpose first, so that reading order runs down "
                "m's columns.")
    if _same(by_columns, m.T):
        return "That is the transposed grid, shape (4, 3). Now read it out as one axis of 12."
    if tuple(by_columns.shape) != (12,):
        return f"Its shape is {tuple(by_columns.shape)}; it should be (12,)."
    return f"It starts {by_columns[:4].tolist()}; it should start 0, 10, 20, 1."
