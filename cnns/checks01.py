"""Checks for the exercises in 01-modules-to-mlp.

    import checks01 as check
    check.ex1(relu)

Each check works the answer out afresh with torch's own functions on inputs it makes itself.
A check prints one line and never raises. Its own test inputs come from a private generator;
where a check has to build your class (exercises 5, 6 and 9) your code draws from torch's
global generator, which is why the notebook reseeds before each cell whose numbers it quotes.
"""
import copy
import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from digits import load_digits

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: how every check reports, and where exercises get their names)


def _gen(seed):
    return torch.Generator().manual_seed(seed)


def _randn(seed, *shape):
    return torch.randn(*shape, generator=_gen(seed))


def exercise(n, name):
    """lesson.exercise, with this section's wording for an answer that raises."""
    return lesson.exercise(n, name, raised=_raised)


def _raised(e):
    text = " ".join(str(e).split())
    if "a leaf Variable that requires grad" in text:
        return "It changed a parameter in place while torch was recording. Do the update under torch.no_grad()."
    return f"It raised {type(e).__name__}: {text[:160]}"


def _tensor(out, what="It"):
    """A hint when `out` isn't a tensor, else None."""
    if out is None:
        return f"{what} returned None. Put your code in place of the ..."
    if not isinstance(out, torch.Tensor):
        return f"{what} should return a tensor, and returned a {type(out).__name__}."
    return None


def _shape(out, shape):
    return None if tuple(out.shape) == tuple(shape) else f"The result has shape {tuple(out.shape)}; it should be {tuple(shape)}."


def _close(a, b, tol=1e-5):
    return a.shape == b.shape and torch.allclose(a.float(), b.float(), atol=tol)


def _number(v, what="It"):
    if v is None:
        return None, f"{what} returned None. Put your code in place of the ..."
    try:
        return float(v), None
    except (TypeError, ValueError, RuntimeError):
        return None, f"{what} should be one number, and was a {type(v).__name__}."


def _set(module, seed):
    """Give every parameter fixed values, without touching the global random state."""
    g = _gen(seed)
    with torch.no_grad():
        for p in module.parameters():
            p.copy_(torch.randn(p.shape, generator=g) * 0.3)
    return module


# --- 1. ReLU ---

@exercise(1, "relu")
def ex1(relu=...):
    """relu(x): negatives become zero, everything else stays."""
    for x in (torch.tensor([-2.0, -0.5, 0.0, 1.5, 3.0]), _randn(1, 3, 4)):
        before = x.clone()
        out = relu(x)
        hint = _tensor(out) or _shape(out, x.shape)
        if hint:
            return hint
        if not torch.equal(x, before):
            return "It changed its input. Return a new tensor and leave x alone."
        if not _close(out, F.relu(before)):
            if _close(out, before.abs()):
                return "Negatives should become zero, not positive."
            return f"On {before.flatten()[:5].tolist()} it gives {out.flatten()[:5].tolist()}."
    return None


# --- 2. One output of the affine map ---

@exercise(2, "affine-one-output")
def ex2(out1=...):
    """Output 1 of W @ x + b for the notebook's W, x and b."""
    W = torch.arange(12.0).reshape(3, 4)
    x = torch.tensor([1.0, 0.0, -1.0, 2.0])
    b = torch.tensor([0.5, -1.0, 2.0])
    v, hint = _number(out1, "out1")
    if hint:
        return hint
    want = (W[1] @ x + b[1]).item()
    if abs(v - want) < 1e-5:
        return None
    if abs(v - (W[1] @ x).item()) < 1e-5:
        return "That is the dot product. Add the bias for output 1."
    if abs(v - (W[0] @ x + b[0]).item()) < 1e-5 or abs(v - (W[2] @ x + b[2]).item()) < 1e-5:
        return "That is another output. Output 1 uses row 1 of W and entry 1 of b, counting from 0."
    return f"out1 is {v:g}. Multiply row 1 of W by x entry by entry, add them up, then add b[1]."


# --- 3. The affine map on a batch ---

@exercise(3, "linear-forward")
def ex3(linear_forward=...):
    """linear_forward(x, W, b): the affine map for one input or a batch."""
    W, b = _randn(3, 3, 4), _randn(4, 3)
    batch, one = _randn(5, 5, 4), _randn(6, 4)
    try:
        out = linear_forward(batch, W, b)
    except RuntimeError:
        return "It fails on a batch of shape (5, 4). W @ x lines up W's columns with the batch axis; see the Watch out."
    hint = _tensor(out) or _shape(out, (5, 3))
    if hint:
        return hint
    if not _close(out, F.linear(batch, W, b)):
        if _close(out, batch @ W.T):
            return "That is the weights' part. Add the bias."
        return "The shape is right and the values are not. Row i of the result should be W @ x[i] + b."
    out = linear_forward(one, W, b)
    if _tensor(out) or not _close(out, F.linear(one, W, b)):
        return "It works on a batch but not on a single input of shape (4,)."
    return None


# --- 4. A module with a parameter ---

@exercise(4, "shift-module")
def ex4(Shift=...):
    """Shift(n): one parameter called bias, n zeros; forward adds it."""
    m = Shift(3)
    if not isinstance(m, nn.Module):
        return "Shift should be a class that inherits from nn.Module."
    named = dict(m.named_parameters())
    if not named:
        return "Shift(3) has no parameters. Wrap the tensor in nn.Parameter and store it on self."
    if list(named) != ["bias"]:
        return f"Its parameters are called {list(named)}; there should be one, called bias."
    hint = _shape(named["bias"], (3,))
    if hint:
        return hint
    if not _close(named["bias"].detach(), torch.zeros(3)):
        return "The bias should start as zeros."
    x = _randn(7, 2, 3)
    out = m(x)
    hint = _tensor(out, "forward") or _shape(out, (2, 3))
    if hint:
        return hint
    with torch.no_grad():
        m.bias.copy_(torch.tensor([1.0, 2.0, 3.0]))
    if not _close(m(x).detach(), x + torch.tensor([1.0, 2.0, 3.0])):
        return "forward should return x + self.bias, using the parameter's current values."
    return None


# --- 5. Starting values ---

@exercise(5, "uniform-init")
def ex5(uniform=...):
    """uniform(shape, k): random numbers spread evenly from -k up to k."""
    for k in (0.5, 2.0):
        t = uniform((200, 50), k)
        hint = _tensor(t) or _shape(t, (200, 50))
        if hint:
            return hint
        lo, hi = t.min().item(), t.max().item()
        if lo >= 0:
            return f"With k = {k} every number is between {lo:.2f} and {hi:.2f}: none are negative. Stretch 0..1 to -1..1 before scaling by k."
        if lo < -k or hi > k:
            return f"With k = {k} the numbers run from {lo:.2f} to {hi:.2f}; they should stay inside -{k} to {k}."
        if lo > -0.9 * k or hi < 0.9 * k:
            return f"With k = {k} the numbers run from {lo:.2f} to {hi:.2f}; they should reach nearly -{k} and {k}."
        if abs(t.mean().item()) > 0.05 * k:
            return "The numbers aren't centered on zero."
    return None


# --- 6. The Linear class ---

@exercise(6, "linear-module")
def ex6(Linear=...):
    """Linear(in_features, out_features): weight (out, in), bias (out,), both from uniform(1/sqrt(in))."""
    layer = Linear(4, 3)
    if not isinstance(layer, nn.Module):
        return "Linear should be a class that inherits from nn.Module."
    shapes = {name: tuple(p.shape) for name, p in layer.named_parameters()}
    if shapes != {"weight": (3, 4), "bias": (3,)}:
        if shapes == {"weight": (4, 3), "bias": (3,)}:
            return "The weight has shape (4, 3). It should be (out_features, in_features): one row per output."
        return f"Linear(4, 3) has parameters {shapes}; it should have weight (3, 4) and bias (3,)."
    big = Linear(100, 50)
    k = 1 / math.sqrt(100)
    for name, p in big.named_parameters():
        lo, hi = p.min().item(), p.max().item()
        if lo < -k - 1e-6 or hi > k + 1e-6 or (name == "weight" and (lo > -0.9 * k or hi < 0.9 * k)):
            return f"In Linear(100, 50) the {name} runs from {lo:.3f} to {hi:.3f}; the bound is 1/sqrt(100) = 0.1 on both sides."
    x = _randn(8, 5, 4)
    out = layer(x)
    hint = _tensor(out, "forward") or _shape(out, (5, 3))
    if hint:
        return hint
    if not _close(out, F.linear(x, layer.weight, layer.bias)):
        return "forward should return x @ self.weight.T + self.bias."
    ref = _set(nn.Linear(4, 3), 9)
    layer.load_state_dict(ref.state_dict())
    if not _close(layer(x), ref(x)):
        return "Given nn.Linear's weights it should give nn.Linear's output."
    return None


# --- 7. Counting parameters ---

@exercise(7, "count-parameters")
def ex7(count_parameters=...):
    """count_parameters(model): how many numbers the model owns."""
    model = nn.Sequential(nn.Linear(4, 3), nn.ReLU(), nn.Linear(3, 2))
    v, hint = _number(count_parameters(model))
    if hint:
        return hint
    if v == 23:
        return None
    if v == 4:
        return "That is how many parameter tensors there are. Count the numbers inside them with .numel()."
    return f"It gives {v:g} for layers of 4→3 and 3→2. That model has 4·3 + 3 + 3·2 + 2 numbers."


# --- 8. Flatten ---

@exercise(8, "flatten")
def ex8(flatten=...):
    """flatten(x): keep the batch axis, merge the rest."""
    for shape, want in (((5, 28, 28), (5, 784)), ((2, 3, 4, 5), (2, 60))):
        x = _randn(10, *shape)
        out = flatten(x)
        hint = _tensor(out)
        if hint:
            return hint
        if tuple(out.shape) == (x.numel(),):
            return f"An input of shape {shape} came back as {tuple(out.shape)}: the batch axis is gone. Keep axis 0."
        hint = _shape(out, want)
        if hint:
            return hint
        if not torch.equal(out, x.reshape(want)):
            return "The shape is right, but the numbers moved between images."
    return None


# --- 9. The MLP class ---

@exercise(9, "mlp")
def ex9(MLP=...):
    """MLP(n_in, n_hidden, n_out): flatten, linear, relu, linear."""
    for n_in, n_hidden, n_out in ((64, 32, 10), (6, 4, 3)):
        m = MLP(n_in, n_hidden, n_out)
        if not isinstance(m, nn.Module):
            return "MLP should be a class that inherits from nn.Module."
        have = sum(p.numel() for p in m.parameters())
        want = n_in * n_hidden + n_hidden + n_hidden * n_out + n_out
        if have == 0:
            return "The MLP has no parameters. Store the two Linear layers on self in __init__."
        if have != want:
            return f"MLP({n_in}, {n_hidden}, {n_out}) owns {have} numbers; two layers of those sizes own {want}."
    m = MLP(64, 32, 10)
    _set(m, 11)
    a = _randn(12, 5, 8, 8)
    out = m(a)
    hint = _tensor(out, "forward") or _shape(out, (5, 10))
    if hint:
        return hint
    # Work the answer out from the model's own numbers, found by shape, so attribute names are free.
    by_shape = {tuple(p.shape): p for p in m.parameters()}
    if set(by_shape) != {(32, 64), (32,), (10, 32), (10,)}:
        return f"MLP(64, 32, 10) should own weights of shape (32, 64) and (10, 32) with their biases; it owns {sorted(by_shape)}."
    W1, b1, W2, b2 = by_shape[(32, 64)], by_shape[(32,)], by_shape[(10, 32)], by_shape[(10,)]
    flat = a.reshape(5, 64)
    want = F.relu(flat @ W1.T + b1) @ W2.T + b2
    if _close(out, want, 1e-4):
        return None
    if _close(out, (flat @ W1.T + b1) @ W2.T + b2, 1e-4):
        return "It behaves like one linear layer: the ReLU between the two layers is missing."
    if _close(out, F.relu(want), 1e-4):
        return "There is a ReLU after the last layer too. The logits must be free to go negative; ReLU goes between the layers only."
    if _close(out, F.relu(F.relu(flat) @ W1.T + b1) @ W2.T + b2, 1e-4) and not _close(F.relu(flat), flat):
        return "There is a ReLU before the first layer. It goes after the first layer only."
    return "The shapes are right and the numbers are not. forward is: flatten, first layer, ReLU, second layer, and nothing else."


# --- 10. Softmax ---

@exercise(10, "softmax")
def ex10(softmax=...):
    """softmax(logits): each row becomes positive numbers that add up to 1."""
    logits = _randn(14, 4, 3)
    out = softmax(logits)
    hint = _tensor(out) or _shape(out, (4, 3))
    if hint:
        return hint
    if not _close(out, torch.softmax(logits, dim=-1)):
        if _close(out, torch.softmax(logits, dim=0)):
            return "The columns add up to 1, not the rows. Sum over the last axis and keep it, so the division lines up."
        if _close(out.sum(), torch.tensor(1.0)):
            return "The whole batch adds up to 1. Each row should add up to 1 on its own."
        return f"Row 0 adds up to {out[0].sum().item():.3f} and should be {torch.softmax(logits, -1)[0].tolist()}."
    return None


# --- 11. Cross-entropy ---

@exercise(11, "cross-entropy")
def ex11(cross_entropy=...):
    """cross_entropy(logits, labels): the mean over the batch of -log(probability of the right class)."""
    logits = _randn(16, 6, 10)
    labels = torch.tensor([3, 0, 9, 9, 1, 4])
    v, hint = _number(cross_entropy(logits, labels))
    if hint:
        return hint
    want = F.cross_entropy(logits, labels).item()
    if abs(v - want) < 1e-4:
        return None
    if abs(v - 6 * want) < 1e-3:
        return "That is the total over the batch. Take the mean."
    p = torch.softmax(logits, -1)[torch.arange(6), labels]
    picked_logits = logits[torch.arange(6), labels]
    if abs(v - (-picked_logits.mean().item())) < 1e-4 or abs(v - (-picked_logits.log().nan_to_num().mean().item())) < 1e-4:
        return "That picks from the logits, which are not probabilities yet (a logit can be negative, or above 1). Softmax each row first, then pick."
    if abs(v - (-p.mean().item())) < 1e-4 or abs(v - p.mean().item()) < 1e-4:
        return "That averages the probabilities. Take the log of each one first, and flip the sign."
    if abs(v + want) < 1e-4:
        return "The sign is flipped: a loss is minus the log."
    return f"It gives {v:.4f}; torch's F.cross_entropy gives {want:.4f} on the same batch."


# --- 12. Accuracy ---

@exercise(12, "accuracy")
def ex12(accuracy=...):
    """accuracy(logits, labels): the fraction of rows whose largest logit is at the label."""
    logits = torch.tensor([[2.0, 1.0, 0.0], [0.0, 3.0, 1.0], [1.0, 0.0, 5.0], [4.0, 0.0, 1.0],
                           [0.0, 1.0, 2.0], [1.0, 2.0, 0.0], [3.0, 2.0, 1.0], [0.0, 0.5, 0.2]])
    labels = torch.tensor([0, 1, 2, 1, 2, 0, 0, 2])   # five of the eight are right
    v, hint = _number(accuracy(logits, labels))
    if hint:
        return hint
    if v == 5:
        return "That is how many are right. Divide by how many there are."
    if abs(v - 0.625) >= 1e-6:
        return f"It gives {v:g}; five of these eight rows are right, so it should give 0.625. Take the argmax along the last axis."
    g = torch.Generator().manual_seed(12)   # a second batch, so a fixed number can't pass
    logits, labels = torch.randn(50, 7, generator=g), torch.randint(7, (50,), generator=g)
    want = (logits.argmax(dim=-1) == labels).float().mean().item()
    v, hint = _number(accuracy(logits, labels))
    if hint:
        return hint
    if abs(v - want) < 1e-6:
        return None
    return f"On a batch of 50 rows and 7 classes it gives {v:g}, and should give {want:g}. Work from the logits and labels it is given."


# --- 13. A gradient ---

@exercise(13, "bias-gradient")
def ex13(bias_grad=..., layer=..., x=..., y=...):
    """The gradient of the loss with respect to layer.bias."""
    hint = _tensor(bias_grad, "bias_grad")
    if hint:
        return hint
    want = torch.autograd.grad(F.cross_entropy(layer(x), y), layer.bias)[0]
    hint = _shape(bias_grad, want.shape)
    if hint:
        return hint
    if _close(bias_grad, want, 1e-5):
        return None
    for times in (2, 3, 4):
        if _close(bias_grad, times * want, 1e-5):
            return f"That is {times} times the gradient: backward ran {times} times and the results added up. Set layer.bias.grad = None, then run backward once."
    return "That isn't the gradient of this loss. Compute the loss from layer(x) and y, call backward on it, then read layer.bias.grad."


# --- 14. One step downhill ---

def _with_grads(seed):
    m = _set(nn.Linear(4, 3), seed)
    x, y = _randn(seed + 1, 6, 4), torch.tensor([0, 2, 1, 1, 0, 2])
    F.cross_entropy(m(x), y).backward()
    return m


@exercise(14, "sgd-step")
def ex14(sgd_step=...):
    """sgd_step(params, lr): move each parameter against its gradient, in place."""
    m = _with_grads(17)
    params = list(m.parameters())
    before = [p.detach().clone() for p in params]
    grads = [p.grad.clone() for p in params]
    sgd_step(params, 0.1)
    if all(torch.equal(p.detach(), b) for p, b in zip(params, before)):
        return "The parameters didn't change. Subtract lr * p.grad from each one, in place (p -= ...)."
    for p, b, g in zip(params, before, grads):
        if _close(p.detach(), b + 0.1 * g):
            return "It stepped uphill. Subtract the gradient: the gradient points the way the loss grows."
        if not _close(p.detach(), b - 0.1 * g):
            return "Each parameter should end at its old value minus lr times its gradient."
    return None


# --- 15. Clearing gradients ---

@exercise(15, "zero-grads")
def ex15(zero_grads=...):
    """zero_grads(params): no gradient left on any parameter."""
    m = _with_grads(19)
    params = list(m.parameters()) + [nn.Parameter(torch.zeros(2))]   # the last has had no backward yet
    try:
        zero_grads(params)
    except AttributeError:
        return "It failed on a parameter whose .grad is None, which is every parameter of a fresh model. Setting p.grad = None works whether or not there is a gradient."
    left = [p for p in params if p.grad is not None and p.grad.abs().sum() > 0]
    if left:
        return f"{len(left)} of the {len(params)} parameters still hold a gradient. Set p.grad = None for every p."
    return None


# --- 16. One training step ---

def _small_net(seed):
    return _set(nn.Sequential(nn.Flatten(), nn.Linear(784, 16), nn.ReLU(), nn.Linear(16, 10)), seed)


def _reference_step(model, x, y, lr):
    loss = F.cross_entropy(model(x), y)
    for p in model.parameters():
        p.grad = None
    loss.backward()
    with torch.no_grad():
        for p in model.parameters():
            p -= lr * p.grad
    return loss.item()


def _same(a, b, tol=1e-4):
    return all(_close(p.detach(), q.detach(), tol) for p, q in zip(a.parameters(), b.parameters()))


@exercise(16, "train-step")
def ex16(train_step=...):
    """train_step(model, x, y, lr): forward, loss, clear, backward, step; returns the loss as a number."""
    x_train, y_train, _, _ = load_digits()
    x, y = x_train[:32], y_train[:32]
    mine, ref = _small_net(21), _small_net(21)
    start = copy.deepcopy(ref)
    want = _reference_step(ref, x, y, 0.1)
    v, hint = _number(train_step(mine, x, y, 0.1))
    if hint:
        return hint
    if abs(v - want) > 1e-3:
        return f"It returned {v:.4f}; the loss on this batch before the step is {want:.4f}."
    if _same(mine, start):
        return "The loss is right, but the model didn't change. Call backward on the loss, then step."
    if not _same(mine, ref):
        return "The loss is right, but the parameters after the step are not. The step is p -= lr * p.grad for every parameter."
    _reference_step(ref, x, y, 0.1)
    train_step(mine, x, y, 0.1)
    if not _same(mine, ref):
        return "The first step is right and the second is not: the first step's gradients were still there. Clear them before backward."
    return None


# --- 17. Batches ---

@exercise(17, "batches")
def ex17(batches=...):
    """batches(x, y, size): consecutive slices of x and y, the last one shorter if need be."""
    x, y = torch.arange(20).reshape(10, 2), torch.arange(10)
    got = batches(x, y, 4)
    if isinstance(got, torch.Tensor):
        return "It returned one tensor. It should give several (x, y) pairs, one per batch."
    got = list(got)
    if not got:
        return "It gave no batches."
    if not all(isinstance(pair, (tuple, list)) and len(pair) == 2 for pair in got):
        return "Each batch should be a pair: (some rows of x, the same rows of y)."
    sizes = [len(by) for _, by in got]
    if sizes != [4, 4, 2]:
        if sizes == [4, 4]:
            return "Ten rows in batches of four gave sizes [4, 4]: the last two rows were dropped."
        return f"Ten rows in batches of four gave sizes {sizes}; they should be [4, 4, 2]."
    if not torch.equal(torch.cat([bx for bx, _ in got]), x) or not torch.equal(torch.cat([by for _, by in got]), y):
        return "The sizes are right, but the rows aren't in order, or x and y rows don't match."
    return None


# --- 18. Evaluate ---

class _Watch(nn.Module):
    """Wraps a model and notes whether torch was recording when it was called."""
    def __init__(self, inner):
        super().__init__()
        self.inner, self.recording = inner, []

    def forward(self, x):
        self.recording.append(torch.is_grad_enabled())
        return self.inner(x)


@exercise(18, "evaluate")
def ex18(evaluate=...):
    """evaluate(model, x, y): accuracy on x and y, with torch not recording."""
    _, _, x_test, y_test = load_digits()
    model = _Watch(_small_net(23))
    with torch.no_grad():
        want = (model.inner(x_test).argmax(-1) == y_test).float().mean().item()
    v, hint = _number(evaluate(model, x_test, y_test))
    if hint:
        return hint
    if abs(v - want) > 1e-6:
        return f"It gives {v:.4f}; this model gets {want:.4f} of the test images right."
    if not model.recording:
        return "It never called the model."
    if any(model.recording):
        return "The number is right, but torch was recording during the forward pass. Wrap it in torch.no_grad()."
    return None


# --- 19. The training loop ---

@exercise(19, "fit")
def ex19(fit=...):
    """fit(model, x, y, epochs, lr, batch_size): a list with each epoch's mean batch loss."""
    x_train, y_train, _, _ = load_digits()
    x, y = x_train[:200], y_train[:200]
    mine, ref = _small_net(25), _small_net(25)
    want = []
    for _ in range(3):
        losses = [_reference_step(ref, x[i:i + 32], y[i:i + 32], 0.1) for i in range(0, 200, 32)]
        want.append(sum(losses) / len(losses))
    got = fit(mine, x, y, 3, 0.1, 32)
    if got is None:
        return "It returned None. Return the list of epoch losses."
    got = [float(v) for v in got]
    if len(got) != 3:
        if len(got) == 21:
            return "It returned one loss per batch (21 of them). Average the batch losses within each epoch: one number per epoch."
        return f"Three epochs should give three losses; it gave {len(got)}."
    if abs(got[0] - want[0]) > 1e-3:
        return f"The first epoch's loss is {got[0]:.4f}; the mean of that epoch's batch losses is {want[0]:.4f}."
    if any(abs(g - w) > 1e-3 for g, w in zip(got, want)) or not _same(mine, ref, 1e-3):
        return f"The first epoch is right, then it drifts: it gave {[round(g, 4) for g in got]}, expected {[round(w, 4) for w in want]}. Every epoch goes through all the batches in order."
    return None


# --- 21. The pick ---

@exercise(24, "pick-label-probs")
def ex24(label_probs=...):
    """label_probs(probs, labels): each row's probability at its label, shape (batch,)."""
    probs = torch.softmax(_randn(24, 5, 4), -1)
    labels = torch.tensor([3, 0, 0, 2, 1])
    out = label_probs(probs, labels)
    hint = _tensor(out)
    if hint:
        return hint
    want = probs[torch.arange(5), labels]
    if tuple(out.shape) == (5, 5):
        return "The result is (5, 5): probs[:, labels] takes every label's column for every row. Pair each row with its own label: a row index beside the labels."
    hint = _shape(out, (5,))
    if hint:
        return hint
    if not _close(out, want):
        if _close(out, probs[labels, torch.arange(5)]):
            return "Row and column are swapped: the row index comes first, the labels second."
        return f"Row 0's label is 3, so its entry should be probs[0, 3] = {want[0].item():.4f}; it gave {out[0].item():.4f}."
    return None


# --- 22. Minus log, then the mean ---

@exercise(25, "mean-minus-log")
def ex25(mean_minus_log=...):
    """mean_minus_log(picked): the mean over the batch of -log(picked), a scalar tensor."""
    picked = torch.tensor([0.9, 0.5, 0.05, 0.3])
    v, hint = _number(mean_minus_log(picked))
    if hint:
        return hint
    want = -torch.log(picked).mean().item()
    if abs(v - want) < 1e-4:
        return None
    if abs(v - (-torch.log(picked.mean()).item())) < 1e-4:
        return "That is minus the log of the mean. Take minus the log of each probability first, then the mean: the two differ."
    if abs(v + want) < 1e-4:
        return "The sign is flipped. The log of a probability is negative or 0, and a loss is minus that."
    if abs(v - 4 * want) < 1e-3:
        return "That is the total. Take the mean."
    return f"It gives {v:.4f}; the mean of -log over [0.9, 0.5, 0.05, 0.3] is {want:.4f}."


# --- 23. Probabilities first ---

@exercise(26, "label-probs-from-logits")
def ex26(label_probs_from_logits=...):
    """label_probs_from_logits(logits, labels): softmax each row, then each row's probability at its label."""
    logits = _randn(26, 5, 4) * 2
    labels = torch.tensor([3, 0, 0, 2, 1])
    out = label_probs_from_logits(logits, labels)
    hint = _tensor(out) or _shape(out, (5,))
    if hint:
        return hint
    want = torch.softmax(logits, -1)[torch.arange(5), labels]
    if _close(out, want):
        return None
    if _close(out, logits[torch.arange(5), labels]):
        return "Those are the logits at the labels. Logits are not probabilities yet (some here are negative); softmax each row first, then pick."
    if _close(out, torch.softmax(logits, 0)[torch.arange(5), labels]):
        return "The softmax ran down the columns. Each row is one example: softmax along the last axis."
    return f"Row 0's label is 3; its probability there is {want[0].item():.4f}, and it gave {out[0].item():.4f}."
