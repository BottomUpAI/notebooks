"""Checks for the exercises in 02-rmsprop-to-adamw.

    import checks02 as check
    check.ex1(second_moment)

Each check works the answer out afresh, with torch's own optimizer where there is one, on inputs
it makes itself. A check prints one line and never raises.
"""
import torch

from checks01 import (FROZEN, GRAD_CHANGED, _bowl, exercise, _close, _follow, _net, _pair, _randn, _shape, _slope,
                      _tensor)


def _triple(seed, shape):
    return _randn(seed, *shape), _randn(seed + 10, *shape), _randn(seed + 20, *shape).abs()


# --- 1. The running mean of squared gradients ---

@exercise(1, "second-moment")
def ex1(second_moment=...):
    """second_moment(v, g, alpha): alpha times v, plus (1 - alpha) times g squared."""
    for seed, shape in ((1, (2,)), (2, (3, 2))):
        _, g, v = _triple(seed, shape)
        alpha = 0.8
        kept = v.clone(), g.clone()
        out = second_moment(v, g, alpha)
        hint = _tensor(out) or _shape(out, shape)
        if hint:
            return hint
        if not torch.equal(v, kept[0]) or not torch.equal(g, kept[1]):
            return "It changed its inputs. Return a new tensor."
        v, g = kept
        if not _close(out, alpha * v + (1 - alpha) * g ** 2):
            if _close(out, alpha * v + (1 - alpha) * g):
                return "It averages the gradient. Average its square: g**2."
            if _close(out, (1 - alpha) * v + alpha * g ** 2):
                return "The weights are the other way around: alpha goes with the old v, and 1 - alpha with g**2."
            if _close(out, alpha * v + g ** 2):
                return "That adds the whole square, as SGD's buffer does. This is a running mean: weight g**2 by 1 - alpha."
            return "The values are not right. The new v is alpha * v + (1 - alpha) * g**2."
    return None


# --- 2. Dividing by the root ---

@exercise(2, "scaled")
def ex2(scaled=...):
    """scaled(g, v, eps=1e-8): g over (the square root of v, plus eps)."""
    for seed, shape in ((3, (2,)), (4, (3, 2))):
        _, g, v = _triple(seed, shape)
        try:
            out = scaled(g, v, eps=0.5)
        except TypeError:
            return "It should take eps as a third argument, with a default of 1e-8."
        hint = _tensor(out) or _shape(out, shape)
        if hint:
            return hint
        if not _close(out, g / (v.sqrt() + 0.5)):
            if _close(out, g / (v + 0.5).sqrt()):
                return ("eps is inside the square root. Batch norm put it there; these optimizers add it after: "
                        "g / (v.sqrt() + eps).")
            if _close(out, g / (v + 0.5)):
                return "Divide by the square root of v, not by v."
            if _close(out, g / v.sqrt(), 1e-4):
                return "eps is not being used. Add it to the square root: v.sqrt() + eps."
            return "With eps=0.5 the values are not right. It is g / (v.sqrt() + eps)."
        if not _close(scaled(g, v), g / (v.sqrt() + 1e-8), 1e-4):
            return "With eps left out the values are not right. Its default should be 1e-8."
    flat = scaled(torch.zeros(2), torch.zeros(2))
    if not torch.isfinite(flat).all() or flat.abs().sum() != 0:
        return "With g and v both 0 it should give 0. Add eps to the square root before dividing."
    return None


# --- 3. One RMSprop step ---

@exercise(3, "rmsprop-update")
def ex3(rmsprop_update=...):
    """rmsprop_update(theta, g, v, lr, alpha, eps): the new theta and the new v."""
    for seed, shape in ((5, (2,)), (6, (3, 2))):
        theta, g, v = _triple(seed, shape)
        lr, alpha, eps = 0.1, 0.8, 0.5
        kept = [t.clone() for t in (theta, g, v)]
        out = rmsprop_update(theta, g, v, lr, alpha, eps)
        hint = _pair(out, ("new theta", "new v"))
        if hint:
            return hint
        if any(not torch.equal(t, k) for t, k in zip((theta, g, v), kept)):
            return "It changed its inputs. Return new tensors."
        theta, g, v = kept
        new_theta, new_v = out
        hint = _shape(new_theta, shape) or _shape(new_v, shape)
        if hint:
            return hint
        v2 = alpha * v + (1 - alpha) * g ** 2
        if not _close(new_v, v2):
            return "The new v is not right. It is alpha * v + (1 - alpha) * g**2."
        if not _close(new_theta, theta - lr * g / (v2.sqrt() + eps)):
            if _close(new_theta, theta - lr * g / (v.sqrt() + eps)):
                return "v is right, and the step divided by the old v. Update v first, then divide by the new one."
            if _close(new_theta, theta - lr * g):
                return "v is right, and the step is the plain one. Divide the gradient by v.sqrt() + eps."
            if _close(new_theta, theta + lr * g / (v2.sqrt() + eps)):
                return "That steps uphill. Subtract."
            return "v is right and the new theta is not. It is theta - lr * g / (v.sqrt() + eps), with the new v."
    return None


# --- The classes ---

def _state(opt, names):
    """A hint unless each named attribute is a list of plain zero tensors, one in each parameter's shape."""
    params = getattr(opt, "params", None)
    if not isinstance(params, list):
        return "self.params is missing. Call super().__init__(params) first."
    for name in names:
        state = getattr(opt, name, None)
        if not isinstance(state, list) or len(state) != len(params):
            return f"self.{name} should be a list with one tensor for each parameter."
        for s, p in zip(state, params):
            if not isinstance(s, torch.Tensor) or s.shape != p.shape or s.requires_grad or s.abs().sum() != 0:
                return f"Each tensor in self.{name} should start as torch.zeros_like(p)."
    return None


def _against(make_mine, make_torch, what, later=None):
    found = _follow(make_mine, make_torch)
    if found is None:
        return None
    kind, step = found
    if kind == "grad":
        return GRAD_CHANGED
    if kind == "frozen":
        return FROZEN
    if step == 1:
        return f"{what} it parts from torch on the first step."
    return f"{what} it matches torch on step 1 and parts from it on step {step}. " + (
        later or "What it remembers has to last between steps: write into each tensor with copy_.")


@exercise(4, "rmsprop")
def ex4(RMSprop=...):
    """RMSprop: the same numbers as torch.optim.RMSprop, with weight decay and momentum too."""
    opt = RMSprop(_net(7).parameters())
    hint = _state(opt, ("v", "b"))
    if hint:
        return hint
    T = torch.optim.RMSprop
    cases = (("With alpha=0.9", dict(lr=0.01, alpha=0.9)),
             ("With the defaults", dict()),
             ("With eps=0.1", dict(lr=0.01, alpha=0.9, eps=0.1)),
             ("With weight_decay=0.1", dict(lr=0.01, alpha=0.9, weight_decay=0.1)),
             ("With momentum=0.9", dict(lr=0.01, alpha=0.9, momentum=0.9)))
    for what, kw in cases:
        hint = _against(lambda ps: RMSprop(ps, **kw), lambda ps: T(ps, **kw), what)
        if hint:
            if "eps" in kw and "first step" in hint:
                hint += " eps is added after the square root: v.sqrt() + eps."
            if "weight_decay" in kw and "first step" in hint:
                hint += " The decay joins the gradient first, g = p.grad + wd * p, and v is built from that g."
            if "momentum" in kw:
                hint += " The buffer takes the divided gradient: b = mu * b + g / (v.sqrt() + eps), and the step is lr * b."
            if what == "With the defaults" and "first step" in hint:
                hint += " The defaults are lr=0.01, alpha=0.99, eps=1e-8."
            return hint
    return None


# --- 5. The running mean of gradients ---

@exercise(5, "first-moment")
def ex5(first_moment=...):
    """first_moment(m, g, beta1): beta1 times m, plus (1 - beta1) times g."""
    for seed, shape in ((8, (2,)), (9, (3, 2))):
        m, g, _ = _triple(seed, shape)
        beta1 = 0.8
        kept = m.clone(), g.clone()
        out = first_moment(m, g, beta1)
        hint = _tensor(out) or _shape(out, shape)
        if hint:
            return hint
        if not torch.equal(m, kept[0]) or not torch.equal(g, kept[1]):
            return "It changed its inputs. Return a new tensor."
        m, g = kept
        if not _close(out, beta1 * m + (1 - beta1) * g):
            if _close(out, beta1 * m + g):
                return "That is SGD's buffer, which adds the whole gradient. Adam's m is a running mean: weight g by 1 - beta1."
            if _close(out, (1 - beta1) * m + beta1 * g):
                return "The weights are the other way around: beta1 goes with the old m."
            if _close(out, beta1 * m + (1 - beta1) * g ** 2):
                return "That is v's update. m averages the gradient itself, not its square."
            return "The values are not right. The new m is beta1 * m + (1 - beta1) * g."
    return None


# --- 6. Bias correction ---

@exercise(6, "corrected")
def ex6(corrected=...):
    """corrected(m, beta, t): m over (1 - beta to the power t)."""
    for seed, beta, t in ((10, 0.9, 1), (11, 0.9, 3), (12, 0.999, 7)):
        m = _randn(seed, 3)
        out = corrected(m, beta, t)
        hint = _tensor(out) or _shape(out, (3,))
        if hint:
            return hint
        if not _close(out, m / (1 - beta ** t), 1e-3):
            if t == 1:
                return f"With t=1 it should divide by 1 - beta. Here beta is {beta}, so by {1 - beta:g}."
            if _close(out, m / (1 - beta), 1e-3):
                return f"It divides by 1 - beta whatever t is. With t={t} it should divide by 1 - beta**t."
            if _close(out, m / (1 - beta * t), 1e-3):
                return "beta is raised to the power t: beta**t, not beta * t."
            if _close(out, m * (1 - beta ** t), 1e-3):
                return "Divide by 1 - beta**t. The average starts out too small, and dividing by a number below 1 raises it."
            return f"With beta={beta} and t={t} the values are not right. It is m / (1 - beta**t)."
    return None


# --- 7. One Adam step ---

def _adam(theta, g, m, v, t, lr, beta1, beta2, eps):
    m2 = beta1 * m + (1 - beta1) * g
    v2 = beta2 * v + (1 - beta2) * g ** 2
    m_hat, v_hat = m2 / (1 - beta1 ** t), v2 / (1 - beta2 ** t)
    return theta - lr * m_hat / (v_hat.sqrt() + eps), m2, v2


@exercise(7, "adam-update")
def ex7(adam_update=...):
    """adam_update(theta, g, m, v, t, lr, beta1, beta2, eps): the new theta, m and v."""
    for seed, shape, t in ((13, (2,), 1), (14, (3, 2), 4)):
        theta, g, v = _triple(seed, shape)
        m = _randn(seed + 30, *shape)
        lr, beta1, beta2, eps = 0.1, 0.8, 0.95, 0.5
        kept = [x.clone() for x in (theta, g, m, v)]
        out = adam_update(theta, g, m, v, t, lr, beta1, beta2, eps)
        hint = _pair(out, ("new theta", "new m", "new v"))
        if hint:
            return hint
        if any(not torch.equal(x, k) for x, k in zip((theta, g, m, v), kept)):
            return "It changed its inputs. Return new tensors."
        theta, g, m, v = kept
        want_theta, want_m, want_v = _adam(theta, g, m, v, t, lr, beta1, beta2, eps)
        new_theta, new_m, new_v = out
        hint = _shape(new_theta, shape) or _shape(new_m, shape) or _shape(new_v, shape)
        if hint:
            return hint
        if not _close(new_m, want_m):
            if _close(new_m, want_m / (1 - beta1 ** t)):
                return "It returns the corrected m. Return m as it is stored; the corrected one is only for this step."
            return "The new m is not right. It is beta1 * m + (1 - beta1) * g."
        if not _close(new_v, want_v):
            if _close(new_v, want_v / (1 - beta2 ** t)):
                return "It returns the corrected v. Return v as it is stored; the corrected one is only for this step."
            return "The new v is not right. It is beta2 * v + (1 - beta2) * g**2."
        if not _close(new_theta, want_theta):
            if _close(new_theta, theta - lr * want_m / (want_v.sqrt() + eps)):
                return "m and v are right, and the step used them uncorrected. Divide m by 1 - beta1**t and v by 1 - beta2**t first."
            v_hat = want_v / (1 - beta2 ** t)
            if _close(new_theta, theta - lr * (want_m / (1 - beta1 ** t)) / (v_hat + eps).sqrt()):
                return "eps is inside the square root. Add it after: v_hat.sqrt() + eps."
            if _close(new_theta, theta - lr * g / (v_hat.sqrt() + eps)):
                return "The step used the gradient. Adam steps with the corrected m in its place."
            return "m and v are right and the new theta is not. It is theta - lr * m_hat / (v_hat.sqrt() + eps)."
    return None


# --- 8, 9 and 10. The Adam classes ---

def _adam_holds(Adam):
    opt = Adam(_net(15).parameters())
    hint = _state(opt, ("m", "v"))
    if hint:
        return hint
    if getattr(opt, "t", None) != 1:
        return "self.t should start at 1. It counts the step about to be taken."
    for name, want in (("lr", 0.001), ("beta1", 0.9), ("beta2", 0.999), ("eps", 1e-8), ("wd", 0.0)):
        if getattr(opt, name, None) != want:
            return f"With the defaults, self.{name} should be {want}."
    opt = Adam(_net(15).parameters(), lr=0.5, betas=(0.8, 0.95), eps=0.1, weight_decay=0.3)
    got = tuple(getattr(opt, name, None) for name in ("lr", "beta1", "beta2", "eps", "wd"))
    if got != (0.5, 0.8, 0.95, 0.1, 0.3):
        return "Keep what it is given as self.lr, self.beta1, self.beta2, self.eps and self.wd. betas is a pair: (beta1, beta2)."
    return None


@exercise(8, "adam-init")
def ex8(Adam=...):
    """Adam.__init__: the settings, a zero m and v for each parameter, and t = 1."""
    return _adam_holds(Adam)


T_LATER = ("t has to go up by 1 after every step: once for each call to step, after the loop over the parameters, "
           "not once for each parameter. And m and v have to last: write into them with copy_.")


@exercise(9, "adam-step")
def ex9(Adam=...):
    """Adam with step(): the same numbers as torch.optim.Adam."""
    hint = _adam_holds(Adam)
    if hint:
        return hint
    if not callable(getattr(Adam, "step", None)):
        return "Add the step method."
    T = torch.optim.Adam
    cases = (("With lr=0.01", dict(lr=0.01)),
             ("With betas=(0.8, 0.95)", dict(lr=0.01, betas=(0.8, 0.95))),
             ("With eps=0.1", dict(lr=0.01, eps=0.1)),
             ("With weight_decay=0.1", dict(lr=0.01, weight_decay=0.1)))
    for what, kw in cases:
        hint = _against(lambda ps: Adam(ps, **kw), lambda ps: T(ps, **kw), what, T_LATER)
        if hint:
            if what == "With lr=0.01" and "first step" in hint:
                hint += (" Check the two corrections, m / (1 - beta1**t) and v / (1 - beta2**t), and that t goes up "
                         "after the loop over the parameters, not inside it.")
            if "eps" in kw and "first step" in hint:
                hint += " eps is added after the square root of the corrected v."
            if "weight_decay" in kw and "first step" in hint:
                hint += " In Adam the decay joins the gradient: g = p.grad + wd * p, before m and v."
            return hint
    return None


@exercise(10, "adamw")
def ex10(AdamW=...):
    """AdamW: the same numbers as torch.optim.AdamW."""
    hint = _adam_holds(AdamW)
    if hint:
        return hint
    T = torch.optim.AdamW
    kw = dict(lr=0.01, weight_decay=0.0)
    hint = _against(lambda ps: AdamW(ps, **kw), lambda ps: T(ps, **kw), "With weight_decay=0", T_LATER)
    if hint:
        return hint
    kw = dict(lr=0.05, weight_decay=0.5)
    hint = _against(lambda ps: AdamW(ps, **kw), lambda ps: T(ps, **kw), "With weight_decay=0.5", T_LATER)
    if hint is None:
        return None
    if hint in (GRAD_CHANGED, FROZEN):
        return hint
    if _follow(lambda ps: AdamW(ps, **kw), lambda ps: torch.optim.Adam(ps, **kw)) is None:
        return ("That is Adam's decay, added to the gradient. AdamW leaves the gradient alone and shrinks the parameter "
                "itself: p *= 1 - lr * wd.")
    return hint + " The shrink is p *= 1 - self.lr * self.wd, and the gradient is p.grad with nothing added."


# --- 11. One loop for any optimizer ---

def _run(fn, start, cls, hyper, n, clear=True, clone=True):
    xy = torch.tensor(start, requires_grad=True)
    opt = cls([xy], **hyper)
    rows = [xy.detach().clone()]
    for _ in range(n):
        if clear:
            opt.zero_grad()
        fn(xy[0], xy[1]).backward()
        opt.step()
        rows.append(xy.detach().clone())
    if not clone:
        rows = [rows[-1]] * len(rows)
    return torch.stack(rows)


@exercise(11, "opt-fn")
def ex11(opt_fn=...):
    """opt_fn(fn, xy, optimizer_class, hyperparams, n): the path, shape (n + 1, 2), for any optimizer."""
    for fn, start, cls, hyper, n in ((_bowl, [4.0, 2.0], torch.optim.SGD, dict(lr=0.05, momentum=0.5), 6),
                                     (_slope, [1.0, -1.0], torch.optim.Adam, dict(lr=0.1, betas=(0.8, 0.9)), 4)):
        xy = torch.tensor(start, requires_grad=True)
        out = opt_fn(fn, xy, cls, hyper, n)
        hint = _tensor(out)
        if hint:
            return hint
        if tuple(out.shape) != (n + 1, 2):
            if tuple(out.shape) == (n, 2):
                return f"With n={n} it returns {n} points. Put the starting point first: {n + 1} rows."
            return f"The result has shape {tuple(out.shape)}; with n={n} it should be ({n + 1}, 2)."
        if out.requires_grad:
            return "The path is still on torch's record. Store xy.detach().clone() at each point."
        want = _run(fn, start, cls, hyper, n)
        if _close(out, want, 1e-4):
            continue
        if _close(out, _run(fn, start, cls, hyper, n, clone=False), 1e-4):
            return "Every row is the last point. Store a copy at each step: xy.detach().clone()."
        if _close(out, _run(fn, start, cls, hyper, n, clear=False), 1e-4):
            return "The first step is right and then the gradients pile up. Call optimizer.zero_grad() on every pass."
        if _close(out, _run(fn, start, cls, {"lr": hyper["lr"]}, n), 1e-4):
            return "Only lr is reaching the optimizer. Hand it the whole dictionary: optimizer_class([xy], **hyperparams)."
        if not _close(out[0], want[0], 1e-5):
            return "The first row should be the starting point, before any step."
        return f"With {cls.__name__} and {hyper} the path is not the one torch's optimizer takes from {start}."
    return None
