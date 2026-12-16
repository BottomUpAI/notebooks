"""The given block on ML cards (tools/ml_spec.py)."""

import glob
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import dsa_spec  # noqa: E402
import ml_spec  # noqa: E402

SETUP = "import torch\nimport torch.nn as nn\n"
SHIFT = ("class Shift(nn.Module):\n    def __init__(self, n):\n        super().__init__()\n"
         "        self.bias = nn.Parameter(torch.zeros(n))\n\n    def forward(self, x):\n        return x + self.bias")
SHIFT_TESTS = "s = Shift(3)\nassert s(torch.ones(2, 3)).shape == (2, 3)"
FORWARD = "forward(self, x: (batch, n)) -> (batch, n)"


def shift_spec(**over):
    c = {"name": "Shift", "init": "n: int", "attrs": [{"text": "bias: learnable (n,), all 0",
                                                       "check": "bool((self.bias == 0).all())"}],
         "methods": [FORWARD]}
    return {"class": {**c, **over}}


def test_a_class_block_reads_like_the_class():
    assert ml_spec.lines(shift_spec()) == [
        "class Shift(nn.Module):",
        "    def __init__(self, n: int)",
        "        self.bias: learnable (n,), all 0",
        "    def forward(self, x: (batch, n)) -> (batch, n)"]


def test_one_method_shows_its_class_as_given():
    spec = {"class": {"name": "Shift", "init": "n: int", "attrs": ["bias: learnable (n,)"]}, "sig": FORWARD}
    assert ml_spec.lines(spec) == ["given class Shift(nn.Module):", "    def __init__(self, n: int)",
                                   "        self.bias: learnable (n,)", "def forward(self, x: (batch, n)) -> (batch, n)"]


def test_a_matching_class_has_no_problems():
    assert ml_spec.problems(shift_spec(), SETUP, SHIFT, SHIFT_TESTS) == []


def test_the_methods_written_are_the_ones_asked_for():
    ps = ml_spec.problems(shift_spec(methods=[]), SETUP, SHIFT, SHIFT_TESTS)
    assert ps == ["Shift defines __init__, forward; the block asks for __init__"]


def test_a_plain_tensor_is_not_learnable():
    plain = SHIFT.replace("nn.Parameter(torch.zeros(n))", "torch.zeros(n)")
    assert any("stores nothing" in p for p in ml_spec.problems(shift_spec(), SETUP, plain, SHIFT_TESTS))


def test_an_attribute_fact_is_checked_as_init_left_it():
    later = SHIFT_TESTS + "\nwith torch.no_grad():\n    s.bias += 1"
    assert ml_spec.problems(shift_spec(), SETUP, SHIFT, later) == []
    ones = SHIFT.replace("torch.zeros(n)", "torch.ones(n)")
    assert "Shift(n=3): not bias: learnable (n,), all 0" in ml_spec.problems(shift_spec(), SETUP, ones, SHIFT_TESTS)


def test_shapes_bind_names_across_a_call():
    spec = shift_spec(methods=["forward(self, x: (batch, n)) -> (batch, 1)"])
    assert ml_spec.problems(spec, SETUP, SHIFT, SHIFT_TESTS) == [
        "forward(x=tensor(2, 3)) returns a value that has shape (2, 3), not (batch, 1)"]


def test_a_size_only_ever_tested_at_one_is_flagged():
    one = "s = Shift(3)\nassert s(torch.ones(1, 3)).shape == (1, 3)"
    assert ml_spec.problems(shift_spec(), SETUP, SHIFT, one) == ["every test has batch = 1: try a size above 1"]


def test_a_star_takes_any_number_of_axes_and_sizes_can_be_worked_out():
    spec = {"sig": "flatten(x: (batch, *rest)) -> (batch, prod(rest))"}
    sol = "def flatten(x):\n    return x.reshape(x.shape[0], -1)"
    assert ml_spec.problems(spec, SETUP, sol, "assert flatten(torch.ones(2, 3, 4)).shape == (2, 12)") == []
    bad = "def flatten(x):\n    return x.reshape(-1)"
    assert ml_spec.problems(spec, SETUP, bad, "flatten(torch.ones(2, 3, 4))") == [
        "flatten(x=tensor(2, 3, 4)) returns a value that has shape (24,), not (batch, prod(rest))"]


def test_dtype_and_where_lines():
    spec = {"sig": "pick(x: (batch, classes), labels: (batch,) long) -> (batch,)",
            "where": ["0 <= labels[i] < classes"]}
    sol = "def pick(x, labels):\n    return x[torch.arange(len(x)), labels]"
    ok = "pick(torch.ones(2, 3), torch.tensor([0, 2]))"
    assert ml_spec.problems(spec, SETUP, sol, ok) == []
    first = "def pick(x, labels):\n    return x[:, 0]"
    ps = ml_spec.problems(spec, SETUP, first, "pick(torch.ones(2, 3), torch.tensor([0., 1.]))")
    assert "pick(x=tensor(2, 3), labels=tensor(2,)): labels has dtype torch.float32, not long" in ps
    ps = ml_spec.problems(spec, SETUP, first, "pick(torch.ones(2, 3), torch.tensor([0, 3]))")
    assert "pick(x=tensor(2, 3), labels=tensor(2,)): not 0 <= labels[i] < classes" in ps


def test_an_unlisted_change_to_an_argument_is_caught():
    spec = {"sig": "step(params: list[Parameter], lr: float) -> None"}
    sol = "def step(params, lr):\n    with torch.no_grad():\n        for p in params:\n            p -= lr"
    case = "w = nn.Parameter(torch.ones(2))\nstep([w], 0.5)"
    assert any("changes params" in p for p in ml_spec.problems(spec, SETUP, sol, case))
    assert ml_spec.problems({**spec, "in_place": ["params"]}, SETUP, sol, case) == []


def test_a_card_that_leaves_names_behind():
    spec = {"leaves": ["g: (2,)"]}
    assert ml_spec.problems(spec, SETUP, "g = torch.zeros(2)", "assert g.sum() == 0") == []
    assert ml_spec.problems(spec, SETUP, "g = torch.zeros(3)", "") == ["g has shape (3,), not (2,)"]


def test_ml_cards_take_their_block_through_the_shared_helpers():
    card = {"front": "Write it.", "tags": ["ml"], "spec": shift_spec()}
    assert dsa_spec.front(card) == ml_spec.front(card)
    assert dsa_spec.front(card).startswith("```\nclass Shift(nn.Module):")


ML_CARDS = [(path, i, c) for path in sorted(glob.glob(str(Path(__file__).resolve().parents[1] / "*/cards*.json")))
            for i, c in enumerate(json.load(open(path)))
            if isinstance(c, dict) and "ml" in c.get("tags", []) and "solution" in c]


@pytest.mark.parametrize("path,i,card", ML_CARDS, ids=[f"{Path(p).parent.name}#{i}" for p, i, _ in ML_CARDS])
def test_every_ml_card_has_a_block_that_agrees_with_its_tests(path, i, card):
    assert ml_spec.all_problems(card) == []
