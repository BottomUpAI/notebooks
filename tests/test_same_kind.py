"""exec_cards.same compares the kind of value as well as the value (card-code sweep, Dec 18): an
answer that hands back the card's input unchanged must not pass a card that asks to convert it."""
import numpy as np
import pytest
import torch

import exec_cards as ec


@pytest.mark.parametrize("mine, target", [
    (torch.tensor([1.0, 2.0]), np.array([1.0, 2.0])),               # x for x.cpu().numpy()
    (torch.tensor([1, 2]), [1, 2]),                                  # v for v.tolist()
    (torch.tensor(0.5), 0.5),                                        # loss for loss.item()
    (torch.arange(12).reshape(3, 4), torch.arange(12).reshape(3, 4).unbind()),   # m for m.unbind()
    ((torch.tensor([1, 2]), torch.tensor([3, 4])), [torch.tensor([1, 2]), torch.tensor([3, 4])]),   # tuple, list
    ([1, 2], (1, 2)),
])
def test_a_different_kind_of_value_fails(mine, target):
    assert not ec.same(mine, target)
    assert not ec.same(mine, target, "dtype")


@pytest.mark.parametrize("mine, target", [
    (torch.tensor([1, 2]), torch.tensor([1, 2])),
    (np.array([1, 2]), np.array([1, 2])),
    (3, np.int64(3)),                     # a number is a number, Python's or NumPy's
    (0.5, 0.5),
    (torch.Size([2, 3]), (2, 3)),         # a shape is a tuple
    ((torch.tensor([1]), torch.tensor([2])), (torch.tensor([1]), torch.tensor([2]))),
    ("ab", "ab"),
])
def test_the_same_kind_and_value_passes(mine, target):
    assert ec.same(mine, target)


def test_dtype_is_left_to_the_dtype_mode():
    assert ec.same(torch.ones(2) * 7, torch.full((2,), 7))
    assert not ec.same(torch.ones(2) * 7, torch.full((2,), 7), "dtype")


def test_unpack_mode_takes_whatever_unpacks_into_the_same_items():
    img = torch.arange(60).reshape(3, 4, 5)
    assert ec.same(img, img.unbind(0), "unpack")                     # r, g, b = img works
    v = torch.tensor([1.0, 2.0, 3.0])
    assert not ec.same(v, v.tolist(), "unpack")                      # a, b, c = v gives tensors, not numbers
    assert ec.same(tuple(v.tolist()), v.tolist(), "unpack")
    assert not ec.same(5, [5], "unpack")


def test_shape_mode_compares_only_shapes():
    assert ec.same(torch.zeros(2, 3), np.ones((2, 3)), "shape")


def test_modules_are_compared_by_state_not_identity():
    """Card 1795012527526 (model.eval()) could never pass: two runs build two Sequentials."""
    def build():
        torch.manual_seed(0)
        return torch.nn.Sequential(torch.nn.Linear(2, 2), torch.nn.Dropout())
    assert ec.same(build().eval(), build().eval())
    assert not ec.same(build(), build().eval())                    # still training: model, not model.eval()
    other = build().eval()
    with torch.no_grad():
        other[0].weight += 1
    assert not ec.same(other, build().eval())


def test_a_miss_of_kind_says_so():
    assert ec.diagnose(torch.tensor([1.0]), np.array([1.0])) == "a float32 tensor on cpu, want a NumPy array"
    assert ec.diagnose((torch.tensor([1]), [2]), (torch.tensor([1]), torch.tensor([2]))) == \
        "item 1 is a list, want a int64 tensor on cpu (counting from 0)"


def _card(answer):
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    for p in sorted(root.glob("cards/*/cards*.json")):
        for d in json.loads(p.read_text()):
            if isinstance(d, dict) and d.get("answer") == answer:
                setup = "import torch as t\nimport numpy as np\n" + d["setup"]    # the older sets left the imports to Anki
                return ec.Card(0, d["front"], setup, d["answer"], str(d.get("compare") or "").lower(), "")
    raise LookupError(answer)


@pytest.mark.parametrize("answer, wrong", [
    ("x.cpu().numpy()", "x"),
    ("v.tolist()", "v"),
    ("loss.item()", "loss"),
    ("m.unbind()", "m"),
    ("t.stack(parts, dim=1)", "x"),
    ("model.eval()", "model"),
])
def test_the_input_handed_back_unchanged_fails(answer, wrong):
    c = _card(answer)
    target = ec.evaluate(c.answer, ec.namespace(c))
    try:
        mine = ec.evaluate(wrong, ec.namespace(c))
    except NameError:
        return                     # not in scope at all
    assert not ec.same(mine, target, c.compare)
    assert ec.same(ec.evaluate(c.answer, ec.namespace(c)), target, c.compare)   # and the answer still passes
