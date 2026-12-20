"""The ML atom notebooks (the ML subjects in tracker.SUBJECTS): every shown solution passes its check, and no check ever raises."""
import contextlib
import importlib.util
import inspect
import io
import json
import os
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
os.environ.setdefault("MPLBACKEND", "Agg")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import tracker  # noqa: E402

NOTEBOOKS = sorted(p for subject in tracker.SUBJECTS["ML"] for p in (ROOT / subject).glob("[0-9][0-9]-*.ipynb"))
EXERCISE = re.compile(r"^# Exercise (\d+)\s*$", re.M)
SOLUTION = re.compile(r"<summary>Solution to exercise (\d+)</summary>\s*```python\n(.*?)```", re.S)
CHECK = re.compile(r"check\.ex(\d+)\(")


def cells(path):
    return [(c["cell_type"], "".join(c["source"])) for c in json.loads(path.read_text())["cells"]]


def solutions(path):
    return {int(n): body for kind, src in cells(path) if kind == "markdown" for n, body in SOLUTION.findall(src)}


def checked(path):
    return sorted({int(n) for kind, src in cells(path) if kind == "code" for n in CHECK.findall(src)})


def _forget():
    """Each section folder has its own checksNN, figsNN, digits and loop: drop the last folder's."""
    for name in [m for m in sys.modules if re.fullmatch(r"checks\d\d|figs\d\d|digits|loop", m)]:
        del sys.modules[name]


def run(path, answers):
    """Run every code cell in one namespace from the notebook's folder, exercise cells replaced by `answers`."""
    out, ns = io.StringIO(), {"__name__": "__main__"}
    here, old_path = os.getcwd(), list(sys.path)
    os.chdir(path.parent)
    sys.path.insert(0, str(path.parent))
    _forget()
    try:
        with contextlib.redirect_stdout(out):
            for kind, src in cells(path):
                if kind != "code":
                    continue
                m = EXERCISE.search(src)
                if m and int(m.group(1)) in answers:
                    src = answers[int(m.group(1))]
                exec(compile(src, path.name, "exec"), ns)
    finally:
        os.chdir(here)
        sys.path[:] = old_path
    return out.getvalue()


def test_there_are_notebooks():
    assert NOTEBOOKS


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_every_checked_exercise_has_a_stub_cell_and_a_shown_solution(path):
    stubs = {int(n) for kind, src in cells(path) if kind == "code" for n in EXERCISE.findall(src)}
    assert set(checked(path)) <= stubs
    assert set(checked(path)) <= set(solutions(path))


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_shown_solutions_pass_every_check(path):
    out = run(path, solutions(path))
    for n in checked(path):
        assert f"Exercise {n}: correct" in out, out


# Notebooks Nathan has started answering in. Their exercise cells are his, so the blank check no longer applies.
STARTED = {"01-modules-to-mlp", "01-index-sentences", "01-a-line-from-a-parameter"}


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_exercise_cells_are_handed_over_blank(path):
    """Before he starts, no exercise cell holds its solution: each check says so in one line."""
    if path.stem in STARTED:
        pytest.skip("started: the exercise cells hold his answers")
    sols = solutions(path)
    for kind, src in cells(path):
        m = EXERCISE.search(src) if kind == "code" else None
        if m and int(m.group(1)) in sols:
            assert sols[int(m.group(1))].strip() not in src


def _checks(path):
    n = re.match(r"(\d\d)", path.name).group(1)
    spec = importlib.util.spec_from_file_location(f"checks{n}_{path.parent.name}", path.parent / f"checks{n}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    _forget()
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(str(path.parent))
    return mod


WRONG = [None, ..., 0, "no", lambda *a, **k: None, lambda *a, **k: 1 / 0, lambda *a, **k: "no", type("Empty", (), {})]


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_checks_print_one_line_and_never_raise(path, capsys):
    mod = _checks(path)
    for n in checked(path):
        fn = getattr(mod, f"ex{n}")
        arity = len(inspect.signature(fn).parameters)   # follows the check's wrapper to the real function
        assert arity >= 1
        for wrong in WRONG:
            fn(*[wrong] * arity)
            out = capsys.readouterr().out
            assert out.count("\n") == 1 and out.startswith(f"Exercise {n}:"), (n, wrong, out)
            assert "correct" not in out, (n, wrong, out)
        fn()                                    # called with nothing: still one line
        assert capsys.readouterr().out.startswith(f"Exercise {n}:")


# --- CNNs 1: holes a review found in the checks ---

def _c01():
    return _checks(ROOT / "cnns" / "01-modules-to-mlp.ipynb")


def _said(capsys):
    return capsys.readouterr().out


def _mlp(after_first, after_second=None, before_first=None):
    import torch.nn as nn

    class Net(nn.Module):
        def __init__(self, n_in, n_hidden, n_out):
            super().__init__()
            self.a, self.b = nn.Linear(n_in, n_hidden), nn.Linear(n_hidden, n_out)

        def forward(self, x):
            x = x.reshape(x.shape[0], -1)
            x = before_first(x) if before_first else x
            x = self.b(after_first(self.a(x)))
            return after_second(x) if after_second else x
    return Net


def test_mlp_check_takes_a_right_mlp_built_from_torch_layers(capsys):
    import torch
    _c01().ex9(_mlp(torch.relu))
    assert "correct" in _said(capsys)


@pytest.mark.parametrize("kwargs", [dict(after_first="relu", after_second="relu"), dict(after_first="tanh"),
                                    dict(after_first="relu", before_first="relu")],
                         ids=["relu after the last layer", "tanh for relu", "relu before the first layer"])
def test_mlp_check_turns_down_a_wrong_mlp(kwargs, capsys):
    import torch
    _c01().ex9(_mlp(**{k: getattr(torch, v) for k, v in kwargs.items()}))
    assert "correct" not in _said(capsys)


def test_zero_grads_check_wants_a_parameter_without_a_gradient_handled(capsys):
    def unguarded(params):
        for p in params:
            p.grad.zero_()

    def guarded(params):
        for p in params:
            if p.grad is not None:
                p.grad.zero_()

    c = _c01()
    c.ex15(unguarded)
    out = _said(capsys)
    assert "correct" not in out and "None" in out
    c.ex15(guarded)
    assert "correct" in _said(capsys)


def test_softmax_check_takes_dim_1_for_a_batch(capsys):
    import torch
    c = _c01()
    c.ex10(lambda logits: torch.softmax(logits, dim=1))
    assert "correct" in _said(capsys)
    c.ex10(lambda logits: torch.exp(logits) / torch.exp(logits).sum(dim=1, keepdim=True))
    assert "correct" in _said(capsys)


def test_the_drill_imports_torch_before_the_first_card():
    """So the first card's 2-second limit never pays for the import."""
    first = next(src for kind, src in cells(ROOT / "tools" / "drill.ipynb") if kind == "code")
    assert "import torch" in first


HEADER = re.compile(r"^## (\d+)\. ", re.M)


def _sections(path):
    """[(section number, [checked exercise numbers])] in notebook order."""
    out = []
    for kind, src in cells(path):
        m = HEADER.search(src) if kind == "markdown" else None
        if m:
            out.append((int(m.group(1)), []))
        elif kind == "code" and out:
            out[-1][1].extend(int(n) for n in CHECK.findall(src))
    return out


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_sections_are_numbered_in_order(path):
    numbers = [n for n, _ in _sections(path)]
    assert numbers == list(range(1, len(numbers) + 1))


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_a_section_holds_one_checked_exercise_at_most(path):
    """One idea per section: two checked exercises under one heading means two ideas."""
    crowded = {n: exs for n, exs in _sections(path) if len(exs) > 1}
    assert not crowded


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda p: p.stem)
def test_prose_points_only_at_sections_that_exist(path):
    last = len(_sections(path))
    for kind, src in cells(path):
        if kind == "markdown":
            for n in re.findall(r"[Ss]ections? (\d+)", src):
                assert 1 <= int(n) <= last, src


# --- notebooks 2 and 3: the checks take torch's own layers and turn down near misses ---

def _cnn_checks(n):
    return _checks(ROOT / "cnns" / {2: "02-convolution-and-pooling.ipynb", 3: "03-batch-norm-to-resnet.ipynb"}[n])


def _verdict(check, *answers, capsys):
    capsys.readouterr()
    check(*answers)
    out = capsys.readouterr().out.strip()
    assert len(out.splitlines()) == 1
    return out


def test_conv2d_check_takes_torchs_and_turns_down_near_misses(capsys):
    import torch.nn.functional as F
    c = _cnn_checks(2)
    right = lambda x, w, padding=0, stride=1: F.conv2d(x, w, padding=padding, stride=stride)
    assert "correct" in _verdict(c.ex11, right, capsys=capsys)
    no_stride = lambda x, w, padding=0, stride=1: F.conv2d(x, w, padding=padding)
    assert "stride" in _verdict(c.ex11, no_stride, capsys=capsys)
    no_padding = lambda x, w, padding=0, stride=1: F.conv2d(x, w, stride=stride)
    assert "padding" in _verdict(c.ex11, no_padding, capsys=capsys)


def test_pooling_and_size_checks_turn_down_near_misses(capsys):
    import torch.nn.functional as F
    c = _cnn_checks(2)
    assert "correct" in _verdict(c.ex13, lambda x, k: F.max_pool2d(x, k), capsys=capsys)
    assert "mean" in _verdict(c.ex13, lambda x, k: F.avg_pool2d(x, k), capsys=capsys)
    assert "overlap" in _verdict(c.ex13, lambda x, k: F.max_pool2d(x, k, stride=1), capsys=capsys)
    assert "//" in _verdict(c.ex7, lambda n, k, p, s: (n + 2 * p - k) / s + 1, capsys=capsys)
    assert "correct" in _verdict(c.ex7, lambda n, k, p, s: (n + 2 * p - k) // s + 1, capsys=capsys)


def test_batch_norm_check_takes_torchs_and_turns_down_near_misses(capsys):
    import torch
    import torch.nn as nn
    c = _cnn_checks(3)
    assert "correct" in _verdict(c.ex9, nn.BatchNorm2d, capsys=capsys)

    class AlwaysBatch(nn.BatchNorm2d):          # ignores the mode
        def forward(self, x):
            return nn.functional.batch_norm(x, self.running_mean, self.running_var, self.weight, self.bias, True,
                                            self.momentum, self.eps)
    assert "eval mode" in _verdict(c.ex9, AlwaysBatch, capsys=capsys)

    class Frozen(nn.BatchNorm2d):               # never updates the running statistics
        def forward(self, x):
            if self.training:
                return nn.functional.batch_norm(x, None, None, self.weight, self.bias, True, self.momentum, self.eps)
            return super().forward(x)
    assert "running_mean" in _verdict(c.ex9, Frozen, capsys=capsys)

    unbiased = lambda x: x.var(dim=(0, 2, 3))
    assert "unbiased=False" in _verdict(c.ex2, unbiased, capsys=capsys)
    lined_up_wrong = lambda x, mean, var: (x - mean) / torch.sqrt(var)
    assert "[:, None, None]" in _verdict(c.ex3, lined_up_wrong, capsys=capsys)


def _block(shortcut=True, last_relu=True, down=True):
    import torch
    import torch.nn as nn

    class Block(nn.Module):
        def __init__(self, i, o, stride=1):
            super().__init__()
            self.conv1, self.bn1 = nn.Conv2d(i, o, 3, stride=stride, padding=1, bias=False), nn.BatchNorm2d(o)
            self.conv2, self.bn2 = nn.Conv2d(o, o, 3, padding=1, bias=False), nn.BatchNorm2d(o)
            self.shortcut = None
            if down and (stride != 1 or i != o):
                self.shortcut = nn.Sequential(nn.Conv2d(i, o, 1, stride=stride, bias=False), nn.BatchNorm2d(o))

        def forward(self, x):
            y = self.bn2(self.conv2(torch.relu(self.bn1(self.conv1(x)))))
            if shortcut:
                y = y + (x if self.shortcut is None else self.shortcut(x))
            return torch.relu(y) if last_relu else y
    return Block


def test_block_checks_turn_down_a_missing_shortcut_and_a_missing_relu(capsys):
    c = _cnn_checks(3)
    assert "correct" in _verdict(c.ex11, _block(), capsys=capsys)
    assert "correct" in _verdict(c.ex12, _block(), capsys=capsys)
    assert "shortcut is missing" in _verdict(c.ex11, _block(shortcut=False), capsys=capsys)
    assert "last ReLU is missing" in _verdict(c.ex11, _block(last_relu=False), capsys=capsys)
    assert "not yet" in _verdict(c.ex12, _block(down=False), capsys=capsys)
