"""The tensors notebooks (docs/tensors.md): each likely wrong answer gets its own message, and exercise cells are handed over unrun.

The checks that every ML notebook shares (shown solutions pass, no check raises, names are declared) are in
test_ml_atoms.py and test_lesson_files.py, which pick these notebooks up through tracker.SUBJECTS.
"""
import json

import pytest

pytest.importorskip("torch")
import torch  # noqa: E402

from test_ml_atoms import CHECK, EXERCISE, ROOT, STARTED, _checks, _verdict  # noqa: E402

NOTEBOOKS = sorted((ROOT / "tensors").glob("[0-9][0-9]-*.ipynb"))
M = torch.tensor([[0, 1, 2, 3], [10, 11, 12, 13], [20, 21, 22, 23]])
W = torch.arange(12)


def _c01():
    return _checks(ROOT / "tensors" / "01-index-sentences.ipynb")


def test_there_are_notebooks():
    assert NOTEBOOKS


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_exercise_and_check_cells_are_handed_over_unrun(path):
    """No saved output can give an answer away: exercise cells and their check cells have none."""
    if path.stem in STARTED:
        pytest.skip("started: the cells hold his answers and their results")
    for cell in json.loads(path.read_text())["cells"]:
        src = "".join(cell["source"])
        if cell["cell_type"] == "code" and (EXERCISE.search(src) or CHECK.search(src)):
            assert cell["outputs"] == [] and cell["execution_count"] is None, src


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_the_notebook_names_its_sources_near_the_top(path):
    first = "".join(json.loads(path.read_text())["cells"][0]["source"])
    assert "**Sources:**" in first


# --- notebook 1: what each check says to the likely wrong answer ---

def _loop(body, shape="len(v)", args="v"):
    """A function built from source, so each wrong answer below reads as the line he would have typed."""
    ns = {"torch": torch}
    exec(f"def f({args}):\n    out = torch.zeros({shape}, dtype=torch.long)\n{body}\n    return out", ns)
    return ns["f"]


class Strided:
    def __init__(self, flat, shape, strides):
        self.flat, self.shape, self.strides = flat, shape, strides

    def at(self, i, j):
        return self.flat[i * self.strides[0] + j * self.strides[1]]


WRONG_VALUES = [
    (1, torch.tensor([[1, 2], [3, 4], [5, 6]]), "3 rows of 2"),
    (1, torch.tensor([1, 2, 3, 4, 5, 6]), "one pair of brackets"),
    (1, torch.tensor([[1, 3, 5], [2, 4, 6]]), "down the columns"),
    (1, [[1, 2, 3], [4, 5, 6]], "torch.tensor"),
    (2, M[2, 0], "first entry of the last row"),
    (2, M[0, 0], "first entry of the first row"),
    (2, M[0], "whole row"),
    (3, M[2, 3] + M[2, 0], "row 0, same column"),
    (3, M[2, 3], "same j as on the left"),
    (3, M[1, 2] + M[0, 2], "Put 2 for i and 3 for j"),
    (6, M[1], "That is row 1"),
    (6, M[:, 1:2], "keeps the axis"),
    (6, M[:, 2], "column 2"),
    (10, W.reshape(3, 4), "3 rows of 4"),
    (10, W.reshape(3, 4).T, "that is a transpose"),
    (13, (0, 2), "swap the two"),
    (13, (0, 8), "offset in storage"),
    (14, M.flatten(), "reads along the rows"),
    (14, M.T, "transposed grid"),
]


@pytest.mark.parametrize("n, answer, says", WRONG_VALUES, ids=[f"ex{n}: {says}" for n, _, says in WRONG_VALUES])
def test_a_wrong_value_gets_its_named_message(n, answer, says, capsys):
    out = _verdict(getattr(_c01(), f"ex{n}"), answer, capsys=capsys)
    assert out.startswith(f"Exercise {n}: not yet.") and says in out, out


def _alias(v):
    out = v
    for i in range(len(v)):
        out[i] = v[i] + i
    return out


WRONG_FUNCTIONS = [
    (4, _alias, "second name"),
    (4, _loop("    for i in range(5):\n        out[i] = v[i] + i", shape="5"), "range(len(v))"),
    (4, lambda v: v + 1, "adds 1 to every entry"),
    (4, lambda v: v + torch.arange(1, len(v) + 1), "Positions start at 0"),
    (5, lambda x, y: (10 * x[:, None] + y).T, "axes are swapped"),
    (5, lambda x, y: 10 * y[None, :] + x[:, None], "changed places"),
    (5, _loop("    for i in range(len(x)):\n        for j in range(len(y)):\n            out[i, j] = 10 * x[i] + y[j]",
              shape="len(x), len(x)", args="x, y"), "len(x), len(y)"),
    (7, _loop("    for i in range(m.shape[1]):\n        for j in range(m.shape[0]):\n            out[i, j] = m[j, i]",
              shape="m.shape[0], m.shape[1]", args="m"), "ran off the end"),
    (7, lambda m: m, "Swap the letters"),
    (7, lambda m: m.reshape(m.shape[1], m.shape[0]), "poured into the new shape"),
    (8, lambda i, j, shape: i * shape[0] + j, "number of rows"),
    (8, lambda i, j, shape: j * shape[1] + i, "changed places"),
    (8, lambda i, j, shape: i * shape[1] + j + 1, "start at 0"),
    (9, lambda flat, strides, i, j: flat[i * strides[1] + j * strides[0]], "crossed"),
    (9, lambda flat, strides, i, j: i * strides[0] + j * strides[1], "returns the offset"),
]


@pytest.mark.parametrize("n, answer, says", WRONG_FUNCTIONS, ids=[f"ex{n}: {says}" for n, _, says in WRONG_FUNCTIONS])
def test_a_wrong_function_gets_its_named_message(n, answer, says, capsys):
    out = _verdict(getattr(_c01(), f"ex{n}"), answer, capsys=capsys)
    assert out.startswith(f"Exercise {n}: not yet.") and says in out, out


def test_strided_check_wants_the_storage_kept_and_read_through_the_strides(capsys):
    c = _c01()
    assert "correct" in _verdict(c.ex11, Strided, capsys=capsys)

    class Copies(Strided):
        def __init__(self, flat, shape, strides):
            super().__init__(list(flat), shape, strides)
    assert "copied the storage" in _verdict(c.ex11, Copies, capsys=capsys)

    class RowsOnly(Strided):
        def at(self, i, j):
            return self.flat[i * self.shape[1] + j]
    assert "i * strides[0] + j * strides[1]" in _verdict(c.ex11, RowsOnly, capsys=capsys)

    class Forgets:
        def __init__(self, flat, shape, strides):
            self.flat, self.shape = flat, shape
    assert "no .strides" in _verdict(c.ex11, Forgets, capsys=capsys)


def test_transposed_check_wants_the_same_storage_and_both_swaps(capsys):
    c = _c01()
    right = lambda g: Strided(g.flat, g.shape[::-1], g.strides[::-1])
    assert "correct" in _verdict(c.ex12, right, Strided, capsys=capsys)

    def rebuilt(g):
        rows, cols = g.shape
        return Strided([g.at(j, i) for i in range(cols) for j in range(rows)], (cols, rows), (rows, 1))
    assert "No number needs to move" in _verdict(c.ex12, rebuilt, Strided, capsys=capsys)
    copied = lambda g: Strided(list(g.flat), g.shape[::-1], g.strides[::-1])
    assert "copied the storage" in _verdict(c.ex12, copied, Strided, capsys=capsys)
    shape_only = lambda g: Strided(g.flat, g.shape[::-1], g.strides)
    assert "strides are not" in _verdict(c.ex12, shape_only, Strided, capsys=capsys)

    def in_place(g):
        g.shape, g.strides = g.shape[::-1], g.strides[::-1]
        return g
    assert "changed g itself" in _verdict(c.ex12, in_place, Strided, capsys=capsys)


def test_right_answers_in_other_spellings_pass(capsys):
    c = _c01()
    for n, answer in [(1, torch.arange(1, 7).reshape(2, 3)), (2, M[0, -1]), (2, 3), (3, 26), (6, M.T[1]),
                      (10, W.reshape(-1, 3)), (13, [2, 0]), (14, M.T.reshape(12)), (14, M.T.contiguous().view(-1)),
                      (4, lambda v: v + torch.arange(len(v))), (5, lambda x, y: 10 * x[:, None] + y),
                      (7, lambda m: m.T), (8, lambda i, j, shape: shape[1] * i + j)]:
        assert "correct" in _verdict(getattr(c, f"ex{n}"), answer, capsys=capsys), n
