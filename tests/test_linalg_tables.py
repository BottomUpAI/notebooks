"""linear-algebra/tables.py: tensors as sqlite tables, and query results back as tensors."""
import importlib.util
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

PATH = Path(__file__).resolve().parent.parent / "linear-algebra" / "tables.py"


@pytest.fixture
def tables():
    spec = importlib.util.spec_from_file_location("tables", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_round_trip(tables):
    t = torch.arange(6.0).reshape(2, 3)
    tables.table("t", t, ["i", "j"])
    rows = tables.q("SELECT * FROM t ORDER BY i, j", show=False)
    assert rows == [(0, 0, 0.0), (0, 1, 1.0), (0, 2, 2.0), (1, 0, 3.0), (1, 1, 4.0), (1, 2, 5.0)]
    assert torch.equal(tables.values(rows), t)


def test_vector_and_scalar(tables):
    tables.table("v", torch.tensor([7.0, 8.0, 9.0]), ["j"])
    assert tables.q("SELECT * FROM v ORDER BY j", show=False) == [(0, 7.0), (1, 8.0), (2, 9.0)]
    tables.table("s", torch.tensor(5.0), [])
    rows = tables.q("SELECT * FROM s", show=False)
    assert rows == [(5.0,)]
    assert tables.values(rows).shape == ()


def test_matrix_product_query(tables):
    g = torch.Generator().manual_seed(0)
    a = torch.randint(-3, 4, (3, 4), generator=g).float()
    b = torch.randint(-3, 4, (4, 2), generator=g).float()
    tables.table("a", a, ["i", "j"])
    tables.table("b", b, ["j", "k"])
    rows = tables.q("SELECT a.i, b.k, SUM(a.val * b.val) FROM a JOIN b ON a.j = b.j GROUP BY a.i, b.k", show=False)
    assert torch.equal(tables.values(rows), a @ b)


def test_replace(tables):
    tables.table("t", torch.zeros(2), ["i"])
    tables.table("t", torch.ones(3), ["i"])
    assert len(tables.q("SELECT * FROM t", show=False)) == 3


def test_labels_keep_their_order(tables):
    t = torch.tensor([[1.0, 2.0], [3.0, 4.0]])
    tables.table("t", t, ["dish", "store"], {"dish": ["soup", "bread"], "store": ["west", "east"]})
    rows = tables.q("SELECT * FROM t", show=False)
    assert rows[0] == ("soup", "west", 1.0)
    assert torch.equal(tables.values(rows), t)


def test_show_prints_a_header(tables, capsys):
    tables.table("t", torch.tensor([1.0, 2.0]), ["j"])
    tables.q("SELECT j, val FROM t")
    out = capsys.readouterr().out.splitlines()
    assert out[0].split() == ["j", "val"]
    assert len(out) == 3
