"""Checks for the exercises in 01-the-step-to-sgd.

    import checks01 as check
    check.ex1(plain_step)

Each check works the answer out afresh, with torch's own optimizer where there is one, on inputs
it makes itself. A check prints one line and never raises.
"""
import torch
import torch.nn as nn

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


def _pair(out, names):
    """A hint when `out` isn't a tuple of len(names) tensors, else None."""
    if out is None:
        return "It returned None. Put your code in place of the ..."
    if not isinstance(out, (tuple, list)) or len(out) != len(names):
        return f"It should return {len(names)} things: {', '.join(names)}."
    for value, name in zip(out, names):
        hint = _tensor(value, f"The {name} it returns")
        if hint:
            return hint
    return None


def _net(seed):
    """A small network with fixed values, the same for every call with the same seed."""
    net = nn.Sequential(nn.Linear(3, 4), nn.Tanh(), nn.Linear(4, 2))
    g = _gen(seed)
    with torch.no_grad():
        for p in net.parameters():
            p.copy_(torch.randn(p.shape, generator=g) * 0.5)
    return net


def _follow(make_mine, make_torch, seed=1, steps=4):
    """Train two equal networks, one with each optimizer, and say where they first part.

    None when they agree throughout. Otherwise ("grad", step), ("frozen", step) or ("differs", step),
    with step counted from 1.
    """
    mine, ref = _net(seed), _net(seed)
    x = _randn(seed + 100, 5, 3)
    opt_mine, opt_ref = make_mine(mine.parameters()), make_torch(ref.parameters())
    for step in range(1, steps + 1):
        for net, opt in ((mine, opt_mine), (ref, opt_ref)):
            opt.zero_grad()
            (net(x) ** 2).sum().backward()
        grads = [p.grad.clone() for p in mine.parameters()]
        before = [p.detach().clone() for p in mine.parameters()]
        opt_mine.step()
        opt_ref.step()
        if any(p.grad is None or not torch.equal(p.grad, g) for p, g in zip(mine.parameters(), grads)):
            return ("grad", step)
        if all(torch.equal(p.detach(), b) for p, b in zip(mine.parameters(), before)):
            return ("frozen", step)
        if not all(_close(p.detach(), q.detach(), 1e-5) for p, q in zip(mine.parameters(), ref.parameters())):
            return ("differs", step)
    return None


GRAD_CHANGED = ("step() changed a parameter's .grad. Build the gradient you step with as a new tensor, "
                "g = p.grad + ..., and leave p.grad alone.")
FROZEN = ("step() left the parameters as they were. Change each one in place, p -= ..., under torch.no_grad(); "
          "p = p - ... only moves the name.")


def _bowl(x, y):
    return 0.5 * x ** 2 + 12.5 * y ** 2


def _slope(x, y):
    return 3 * x - 2 * y + x * y


# --- 1. The plain step ---

@exercise(1, "plain-step")
def ex1(plain_step=...):
    """plain_step(theta, g, lr): theta minus lr times g, as a new tensor."""
    for seed, shape in ((1, (2,)), (2, (3, 4))):
        theta, g, lr = _randn(seed, *shape), _randn(seed + 10, *shape), 0.25
        before, g_before = theta.clone(), g.clone()
        out = plain_step(theta, g, lr)
        hint = _tensor(out) or _shape(out, shape)
        if hint:
            return hint
        if not torch.equal(theta, before) or not torch.equal(g, g_before):
            return "It changed its inputs. Return a new tensor: theta - lr * g."
        if not _close(out, before - lr * g_before):
            if _close(out, before + lr * g_before):
                return "That steps uphill. Subtract lr * g."
            if _close(out, before - g_before):
                return "The step should be lr times the gradient, not the whole gradient."
            return "The values are not right. The new point is theta - lr * g."
    return None


# --- 2. A path ---

def _path(fn, start, lr, n, clear=True, clone=True):
    xy = torch.tensor(start, requires_grad=True)
    rows = [xy.detach().clone()]
    for _ in range(n):
        fn(xy[0], xy[1]).backward()
        with torch.no_grad():
            xy -= lr * xy.grad
        if clear:
            xy.grad = None
        rows.append(xy.detach().clone())
    if not clone:
        rows = [rows[-1]] * len(rows)
    return torch.stack(rows)


@exercise(2, "descend")
def ex2(descend=...):
    """descend(fn, xy, lr, n): n plain steps down fn from xy; every point visited, shape (n + 1, 2)."""
    for fn, start, lr, n in ((_bowl, [4.0, 2.0], 0.05, 6), (_slope, [1.0, -1.0], 0.1, 3)):
        xy = torch.tensor(start, requires_grad=True)
        out = descend(fn, xy, lr, n)
        hint = _tensor(out)
        if hint:
            return hint
        if tuple(out.shape) != (n + 1, 2):
            if tuple(out.shape) == (n, 2):
                return f"With n={n} it returns {n} points. Put the starting point first, then one point after each step: {n + 1} rows."
            return f"The result has shape {tuple(out.shape)}; with n={n} it should be ({n + 1}, 2)."
        if out.requires_grad:
            return "The path is still on torch's record. Store xy.detach().clone() at each point."
        want = _path(fn, start, lr, n)
        if _close(out, want, 1e-4):
            continue
        if _close(out, _path(fn, start, lr, n, clone=False), 1e-4):
            return ("Every row is the last point. xy changes in place, so each stored row has to be a copy: "
                    "xy.detach().clone().")
        if _close(out, _path(fn, start, lr, n, clear=False), 1e-4):
            return "The first step is right and then the gradients pile up. Clear the gradient after each step: xy.grad = None."
        if not _close(out[0], want[0], 1e-5):
            return "The first row should be the starting point, before any step."
        if _close(out[:2], want[:2], 1e-4):
            return "The first step is right and a later one is not. Each step needs a fresh gradient at the new point."
        return "The first step is not right. One step is xy -= lr * xy.grad, after fn(xy[0], xy[1]).backward()."
    return None


# --- 3. Weight decay ---

@exercise(3, "decayed-grad")
def ex3(decayed_grad=...):
    """decayed_grad(theta, g, wd): the gradient with wd times theta added, as a new tensor."""
    for seed, shape in ((3, (2,)), (4, (3, 2))):
        theta, g, wd = _randn(seed, *shape), _randn(seed + 10, *shape), 0.3
        before, g_before = theta.clone(), g.clone()
        out = decayed_grad(theta, g, wd)
        hint = _tensor(out) or _shape(out, shape)
        if hint:
            return hint
        if not torch.equal(g, g_before):
            return ("It changed g. g += ... writes into the tensor it was given, and in an optimizer that tensor is "
                    "the parameter's .grad. Write g + wd * theta, which makes a new one.")
        if not torch.equal(theta, before):
            return "It changed theta. Only work out the new gradient here; the step comes later."
        if not _close(out, g_before + wd * before):
            if _close(out, g_before - wd * before):
                return "Add wd * theta. The step subtracts the gradient later, and that is what pulls theta toward 0."
            if _close(out, g_before + wd * g_before) or _close(out, wd * g_before):
                return "The decay term is wd times theta, the parameter, not wd times the gradient."
            if _close(out, wd * before):
                return "That is the decay term alone. Add it to g."
            return "The values are not right. The decayed gradient is g + wd * theta."
    return None


# --- 4. The momentum buffer ---

@exercise(4, "momentum-update")
def ex4(momentum_update=...):
    """momentum_update(b, g, mu): mu times the buffer, plus the gradient."""
    for seed, shape in ((5, (2,)), (6, (2, 3))):
        b, g, mu = _randn(seed, *shape), _randn(seed + 10, *shape), 0.8
        b_before, g_before = b.clone(), g.clone()
        out = momentum_update(b, g, mu)
        hint = _tensor(out) or _shape(out, shape)
        if hint:
            return hint
        want = mu * b_before + g_before
        if not _close(out, want):
            if _close(out, mu * b_before + (1 - mu) * g_before):
                return ("That is a running mean: it weights the gradient by 1 - mu. SGD's buffer adds the whole "
                        "gradient: mu * b + g.")
            if _close(out, b_before + mu * g_before):
                return "mu multiplies the old buffer, not the new gradient."
            if _close(out, mu * (b_before + g_before)):
                return "mu multiplies the old buffer only: mu * b + g."
            return "The values are not right. The new buffer is mu * b + g."
    return None


# --- 5. One SGD step ---

@exercise(5, "sgd-update")
def ex5(sgd_update=...):
    """sgd_update(theta, g, b, lr, mu, wd): the new theta and the new buffer."""
    for seed, shape in ((7, (2,)), (8, (3, 2))):
        theta, g, b = _randn(seed, *shape), _randn(seed + 10, *shape), _randn(seed + 20, *shape)
        lr, mu, wd = 0.1, 0.8, 0.3
        kept = [t.clone() for t in (theta, g, b)]
        out = sgd_update(theta, g, b, lr, mu, wd)
        hint = _pair(out, ("new theta", "new buffer"))
        if hint:
            return hint
        if any(not torch.equal(t, k) for t, k in zip((theta, g, b), kept)):
            return "It changed its inputs. Here, return new tensors; changing in place comes in section 8."
        theta, g, b = kept
        g2 = g + wd * theta
        b2 = mu * b + g2
        new_theta, new_b = out
        hint = _shape(new_theta, shape) or _shape(new_b, shape)
        if hint:
            return hint
        if _close(new_theta, b2) and _close(new_b, theta - lr * b2):
            return "The two results are in the other order: return the new theta first, then the new buffer."
        if not _close(new_b, b2):
            if _close(new_b, mu * b + g):
                return "The buffer was updated with the plain gradient. Add wd * theta to the gradient first."
            return "The new buffer is not right. First g = g + wd * theta, then b = mu * b + g."
        if not _close(new_theta, theta - lr * b2):
            if _close(new_theta, theta - lr * g2):
                return "The buffer is right, and the step used the gradient. Step with the buffer: theta - lr * b."
            if _close(new_theta, theta - lr * (mu * b)) or _close(new_theta, theta - lr * b):
                return "The step used the old buffer. Step with the new one."
            return "The buffer is right and the new theta is not. It is theta - lr * b, with the new buffer."
    return None


# --- 6. Changing tensors in place ---

@exercise(6, "sgd-step-in-place")
def ex6(sgd_step_=...):
    """sgd_step_(p, b, lr, mu, wd): the same step, changing p and b in place and leaving p.grad alone."""
    for seed, shape in ((9, (2,)), (10, (3, 2))):
        start, grad, b0 = _randn(seed, *shape), _randn(seed + 10, *shape), _randn(seed + 20, *shape)
        lr, mu, wd = 0.1, 0.8, 0.3
        p = start.clone().requires_grad_(True)
        p.grad = grad.clone()
        b = b0.clone()
        sgd_step_(p, b, lr, mu, wd)
        if p.grad is None or not torch.equal(p.grad, grad):
            return ("It changed p.grad. g = p.grad and then g += ... writes into p.grad itself. "
                    "Write g = p.grad + wd * p, which makes a new tensor.")
        b2 = mu * b0 + grad + wd * start
        if torch.equal(b, b0):
            return ("The buffer it was given is unchanged. b = mu * b + g only moves the name b to a new tensor. "
                    "Write into the old one: b.copy_(mu * b + g).")
        if not _close(b, b2):
            return "The buffer changed, and not to mu * b + g with g = p.grad + wd * p."
        if torch.equal(p.detach(), start):
            return "p is unchanged. Change it in place: p -= lr * b."
        if not _close(p.detach(), start - lr * b2):
            if _close(p.detach(), start - lr * (grad + wd * start)):
                return "p moved by the gradient. Step with the buffer: p -= lr * b."
            return "The buffer is right and p is not. After the buffer is updated, p -= lr * b."
        if not p.requires_grad or not p.is_leaf:
            return "p is no longer a plain parameter. Do the update under torch.no_grad()."
    return None


# --- 7 and 8. The SGD class ---

def _holds(SGD):
    """Hints for what __init__ and zero_grad should leave behind."""
    net = _net(11)
    opt = SGD(net.parameters(), lr=0.1, momentum=0.8, weight_decay=0.3)   # a generator, as model.parameters() is
    params = getattr(opt, "params", None)
    if params is None:
        return "Keep the parameters as self.params."
    if not isinstance(params, list):
        return ("self.params should be a list. model.parameters() is a generator and can be gone through once; "
                "list(params) keeps them.")
    theirs = list(net.parameters())
    if len(params) != len(theirs) or any(a is not b for a, b in zip(params, theirs)):
        return f"self.params should hold the {len(theirs)} parameters themselves, in order, not copies."
    for name, want in (("lr", 0.1), ("mu", 0.8), ("wd", 0.3)):
        if getattr(opt, name, None) != want:
            return f"Keep the {'learning rate' if name == 'lr' else 'momentum' if name == 'mu' else 'weight decay'} as self.{name}."
    b = getattr(opt, "b", None)
    if not isinstance(b, list) or len(b) != len(theirs):
        return "self.b should be a list with one buffer for each parameter."
    for buf, p in zip(b, theirs):
        if not isinstance(buf, torch.Tensor) or buf.shape != p.shape:
            return "Each buffer should have its parameter's shape: torch.zeros_like(p)."
        if buf.requires_grad or buf.abs().sum() != 0:
            return "Each buffer should start as plain zeros: torch.zeros_like(p)."
    try:
        default = SGD(_net(11).parameters(), lr=0.1)
    except TypeError:
        return "momentum and weight_decay should have defaults of 0.0."
    if getattr(default, "mu", None) != 0.0 or getattr(default, "wd", None) != 0.0:
        return "momentum and weight_decay should default to 0.0."
    (net(_randn(12, 5, 3)) ** 2).sum().backward()
    opt.zero_grad()
    if any(p.grad is not None and p.grad.abs().sum() != 0 for p in theirs):
        return "After zero_grad() a parameter still has its gradient. Set each p.grad to None."
    return None


@exercise(7, "sgd-init")
def ex7(SGD=...):
    """SGD.__init__ keeps the parameters as a list, the three settings and a zero buffer each; zero_grad clears."""
    return _holds(SGD)


@exercise(8, "sgd-step")
def ex8(SGD=...):
    """SGD with step(): the same numbers as torch.optim.SGD, for the plain step, momentum and weight decay."""
    hint = _holds(SGD)
    if hint:
        return hint
    if not callable(getattr(SGD, "step", None)):
        return "Add the step method."
    said = {"plain": "With momentum and weight decay both 0 it",
            "momentum": "The plain step is right. With momentum=0.9 it",
            "decay": "The plain step and momentum are right. With weight_decay=0.1 it",
            "both": "Each setting is right alone. With momentum and weight decay together it"}
    for name, kw in (("plain", {}), ("momentum", {"momentum": 0.9}), ("decay", {"weight_decay": 0.1}),
                     ("both", {"momentum": 0.9, "weight_decay": 0.1})):
        found = _follow(lambda ps: SGD(ps, lr=0.05, **kw), lambda ps: torch.optim.SGD(ps, lr=0.05, **kw))
        if found is None:
            continue
        kind, step = found
        if kind == "grad":
            return GRAD_CHANGED
        if kind == "frozen":
            return FROZEN
        if step == 1:
            more = {"plain": " The step is p -= lr * b, where b is mu * b + g.",
                    "momentum": "",
                    "decay": " The decay joins the gradient before the buffer: g = p.grad + wd * p.",
                    "both": " The order is: decay into the gradient, then the buffer, then the step."}[name]
            return f"{said[name]} parts from torch.optim.SGD on the first step.{more}"
        if name in ("momentum", "both"):
            return (f"{said[name]} matches torch.optim.SGD on step 1 and parts from it on step {step}. The buffer has to "
                    "last between steps: write into it with b.copy_(...).")
        return f"{said[name]} matches torch.optim.SGD on step 1 and parts from it on step {step}."
    return None
