"""Checks for the exercises in 02-convolution-and-pooling.

    import checks02 as check
    check.ex1(window)

Each check works the answer out afresh with torch's own functions on inputs it makes itself.
A check prints one line and never raises.
"""
import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from checks01 import exercise, _close, _number, _randn, _set, _shape, _tensor


def _conv(x, kernel, **kw):
    """torch's answer for a 2-D image and a 2-D kernel."""
    return F.conv2d(x[None, None], kernel[None, None], **kw)[0, 0]


# --- 1. A window ---

@exercise(1, "window")
def ex1(window=...):
    """window(x, i, j, k): the k by k square of x whose top left corner is row i, column j."""
    x = _randn(1, 6, 7)
    for i, j, k in ((0, 0, 3), (2, 3, 3), (1, 4, 2), (4, 5, 2)):
        out = window(x, i, j, k)
        hint = _tensor(out)
        if hint:
            return hint
        if tuple(out.shape) != (k, k):
            if tuple(out.shape) == tuple(x[i:k, j:k].shape):
                return f"For i={i}, j={j}, k={k} the shape is {tuple(out.shape)}. The slice ends at i + k, not at k."
            return f"For i={i}, j={j}, k={k} the shape is {tuple(out.shape)}; it should be ({k}, {k})."
        if not _close(out, x[i:i + k, j:j + k]):
            if _close(out, x[j:j + k, i:i + k]):
                return "Rows and columns are swapped: i picks the row and j the column."
            return f"For i={i}, j={j}, k={k} the shape is right and the entries are not."
    return None


# --- 2. One output number ---

@exercise(2, "window-dot")
def ex2(window_dot=...):
    """window_dot(x, kernel, i, j): the window at (i, j) times the kernel, entry by entry, summed."""
    x = _randn(2, 6, 7)
    for seed, k, i, j in ((3, 3, 0, 0), (4, 3, 2, 3), (5, 2, 4, 5)):
        kernel = _randn(seed, k, k)
        v, hint = _number(window_dot(x, kernel, i, j))
        if hint:
            return hint
        win = x[i:i + k, j:j + k]
        want = (win * kernel).sum().item()
        if abs(v - want) > 1e-4:
            if abs(v - (win @ kernel).sum().item()) < 1e-4:
                return "Multiply entry by entry, with *. @ is the matrix product."
            if abs(v - (x[:k, :k] * kernel).sum().item()) < 1e-4:
                return "It always uses the window at (0, 0). Start the slice at row i, column j."
            if abs(v - win.sum().item()) < 1e-4:
                return "That is the window's sum. Multiply by the kernel first."
            return f"For a {k} by {k} kernel at ({i}, {j}) it gives {v:.4f}; it should be {want:.4f}."
    return None


# --- 3 and 5. Every window ---

def _slides(fn):
    for seed, (h, w), k in ((6, (5, 5), 3), (7, (6, 8), 3), (8, (7, 5), 2)):
        x, kernel = _randn(seed, h, w), _randn(seed + 50, k, k)
        out = fn(x, kernel)
        hint = _tensor(out)
        if hint:
            return hint
        want = _conv(x, kernel)
        if tuple(out.shape) != tuple(want.shape):
            return (f"For a {h} by {w} image and a {k} by {k} kernel the result has shape {tuple(out.shape)}; "
                    f"it should be {tuple(want.shape)}: one output for each place the window fits.")
        if not _close(out, want, 1e-4):
            if _close(out, _conv(x, kernel.flip(0, 1)), 1e-4):
                return "The kernel is flipped. Use it as it is."
            if _close(out, want.T, 1e-4):
                return "Rows and columns are swapped in the result."
            return "The shape is right and the values are not. Entry (i, j) is the window at (i, j) times the kernel, summed."
    return None


@exercise(3, "slide")
def ex3(slide=...):
    """slide(x, kernel): one output for every position of the window, with loops."""
    return _slides(slide)


@exercise(5, "slide-fast")
def ex5(slide_fast=...):
    """slide_fast(x, kernel): the same grid from unfold, with no loops."""
    return _slides(slide_fast)


# --- 4. A kernel for horizontal edges ---

@exercise(4, "edge-kernel")
def ex4(K_h=...):
    """A 3 by 3 kernel that is positive for bright above dark, and 0 for a flat patch or a left-right edge."""
    hint = _tensor(K_h, "K_h")
    if hint:
        return hint
    if tuple(K_h.shape) != (3, 3):
        return f"K_h has shape {tuple(K_h.shape)}; it should be (3, 3)."
    K_h = K_h.float()
    flat = torch.ones(3, 3)
    above = torch.tensor([[1.0, 1.0, 1.0], [0.5, 0.5, 0.5], [0.0, 0.0, 0.0]])
    left = above.T
    if abs((K_h * flat).sum().item()) > 1e-5:
        return "On a patch that is the same everywhere it should give 0, so the weights must add up to 0."
    if abs((K_h * left).sum().item()) > 1e-5:
        return "It responds to bright on the left against dark on the right. This one should compare above with below."
    v = (K_h * above).sum().item()
    if v < -1e-5:
        return "It is upside down: bright above dark should come out positive."
    if v < 1e-5:
        return "It gives 0 for bright above dark. Put positive weights in the top row and negative in the bottom row."
    return None


# --- 6. Padding ---

@exercise(6, "pad")
def ex6(pad=...):
    """pad(x, p): x with p rows or columns of zeros on every side."""
    x = _randn(9, 4, 5)
    for p in (1, 2):
        out = pad(x, p)
        hint = _tensor(out)
        if hint:
            return hint
        want = F.pad(x, (p, p, p, p))
        if tuple(out.shape) != tuple(want.shape):
            if tuple(out.shape) in ((4, 5 + 2 * p), (4 + 2 * p, 5)):
                return f"Only one axis was padded: the shape is {tuple(out.shape)}, and it should be {tuple(want.shape)}."
            return f"With p={p} a (4, 5) image should become {tuple(want.shape)}; it became {tuple(out.shape)}."
        if not _close(out, want):
            return "The shape is right. The border should be zeros and the middle should be x."
    return None


# --- 7. Output size ---

@exercise(7, "out-size")
def ex7(out_size=...):
    """out_size(n, k, padding, stride): how many window positions fit along one axis."""
    for n, k, p, s in ((5, 3, 0, 1), (5, 3, 1, 1), (5, 3, 0, 2), (28, 3, 1, 2), (6, 3, 0, 2), (28, 2, 0, 2), (7, 5, 2, 3)):
        v, hint = _number(out_size(n, k, p, s))
        if hint:
            return hint
        want = (n + 2 * p - k) // s + 1
        if v != want:
            where = f"For n={n}, k={k}, padding={p}, stride={s} it gives {v:g}; it should be {want}."
            if abs(v - ((n + 2 * p - k) / s + 1)) < 1e-9:
                return where + " Round the division down, with //."
            if v == (n - k) // s + 1:
                return where + " Padding adds p on both sides: 2 * padding."
            if v == (n + p - k) // s + 1:
                return where + " Padding goes on both sides: 2 * padding."
            if v == (n + 2 * p - k + 1) // s:
                return where + " Divide first, then add 1."
            return where
    return None


# --- 8 to 11. Channels, a batch, the whole function ---

@exercise(8, "conv-one")
def ex8(conv_one=...):
    """conv_one(x, kernel): x is (C, H, W), kernel is (C, k, k), the result is (H', W')."""
    for seed, c, k in ((10, 2, 3), (11, 3, 2)):
        x, kernel = _randn(seed, c, 5, 6), _randn(seed + 50, c, k, k)
        out = conv_one(x, kernel)
        want = F.conv2d(x[None], kernel[None])[0, 0]
        hint = _tensor(out) or _shape(out, want.shape)
        if hint:
            return hint + (" The channels are summed too, so the result has no channel axis." if isinstance(out, torch.Tensor) and out.dim() == 3 else "")
        if not _close(out, want, 1e-4):
            return "The shape is right and the values are not. Each output sums over the channel and both window axes."
    return None


@exercise(9, "conv-many")
def ex9(conv_many=...):
    """conv_many(x, weight): x is (C, H, W), weight is (O, C, k, k), the result is (O, H', W')."""
    for seed, o, c, k in ((12, 4, 2, 3), (13, 2, 3, 2)):
        x, weight = _randn(seed, c, 5, 6), _randn(seed + 50, o, c, k, k)
        out = conv_many(x, weight)
        want = F.conv2d(x[None], weight)[0]
        hint = _tensor(out) or _shape(out, want.shape)
        if hint:
            return hint
        if not _close(out, want, 1e-4):
            return "The shape is right and the values are not. Output channel o uses only weight[o]."
    return None


@exercise(10, "conv-batch")
def ex10(conv_batch=...):
    """conv_batch(x, weight): x is (N, C, H, W), weight is (O, C, k, k), the result is (N, O, H', W')."""
    for seed, n, o, c, k in ((14, 3, 4, 2, 3), (15, 1, 2, 3, 2)):
        x, weight = _randn(seed, n, c, 5, 6), _randn(seed + 50, o, c, k, k)
        out = conv_batch(x, weight)
        want = F.conv2d(x, weight)
        hint = _tensor(out) or _shape(out, want.shape)
        if hint:
            return hint
        if not _close(out, want, 1e-4):
            return "The shape is right and the values are not. Image n of the result should depend only on image n of x."
    return None


@exercise(11, "conv2d")
def ex11(conv2d=...):
    """conv2d(x, weight, padding=0, stride=1), the same answer as F.conv2d without a bias."""
    x, weight = _randn(16, 2, 3, 7, 8), _randn(17, 4, 3, 3, 3)
    out = conv2d(x, weight)
    want = F.conv2d(x, weight)
    hint = _tensor(out) or _shape(out, want.shape)
    if hint:
        return "With no padding and stride 1: " + hint
    if not _close(out, want, 1e-4):
        return "With no padding and stride 1 the shape is right and the values are not."
    for p, s in ((1, 1), (0, 2), (2, 3), (1, 2)):
        out = conv2d(x, weight, padding=p, stride=s)
        want = F.conv2d(x, weight, padding=p, stride=s)
        hint = _tensor(out)
        if hint:
            return hint
        if tuple(out.shape) != tuple(want.shape) or not _close(out, want, 1e-4):
            where = f"With padding={p} and stride={s} the result should have shape {tuple(want.shape)}"
            got = tuple(out.shape)
            if got == tuple(F.conv2d(x, weight, stride=s).shape) and p:
                return where + f", and has {got}. The padding isn't being applied."
            if got == tuple(F.conv2d(x, weight, padding=p).shape) and s > 1:
                return where + f", and has {got}. The stride isn't being used: it is unfold's third argument."
            if got != tuple(want.shape):
                return where + f", and has {got}."
            return where + ". The shape is right and the values are not."
    return None


# --- 12. The class ---

@exercise(12, "conv2d-module")
def ex12(Conv2d=...):
    """Conv2d(in_channels, out_channels, kernel_size, padding=0, stride=1): a module owning weight and bias."""
    layer = Conv2d(3, 4, 3)
    if not isinstance(layer, nn.Module):
        return "Conv2d should be a class that inherits from nn.Module."
    names = dict(layer.named_parameters())
    for name, shape in (("weight", (4, 3, 3, 3)), ("bias", (4,))):
        if name not in names:
            if hasattr(layer, name):
                return f"`{name}` is there, but it is not a parameter. Wrap it in nn.Parameter."
            return f"It has no parameter called `{name}`. It has: {sorted(names) or 'none'}."
        if tuple(names[name].shape) != shape:
            return f"For Conv2d(3, 4, 3), `{name}` has shape {tuple(names[name].shape)}; it should be {shape}."
    bound = 1 / math.sqrt(3 * 3 * 3)
    big = Conv2d(3, 64, 3)
    w = dict(big.named_parameters())["weight"].detach()
    if w.abs().max().item() > bound + 1e-6:
        return (f"The weights reach {w.abs().max().item():.3f}. They should stay within 1/√(C·k·k), "
                f"which is {bound:.3f} for 3 channels and a 3 by 3 kernel.")
    if w.abs().max().item() < 0.8 * bound or w.min().item() >= 0:
        return f"The weights should be spread from −{bound:.3f} to {bound:.3f}. Theirs run from {w.min().item():.3f} to {w.max().item():.3f}."
    x = _randn(18, 2, 3, 7, 8)
    for kw in ({}, {"padding": 1}, {"stride": 2}, {"padding": 2, "stride": 3}):
        layer = _set(Conv2d(3, 4, 3, **kw), 19)
        p = dict(layer.named_parameters())
        out = layer(x)
        want = F.conv2d(x, p["weight"], p["bias"], **kw)
        hint = _tensor(out, "forward")
        if hint:
            return hint
        said = f"With {kw or 'the defaults'}: "
        if tuple(out.shape) != tuple(want.shape):
            return said + f"forward gives shape {tuple(out.shape)}; it should be {tuple(want.shape)}."
        if not _close(out, want, 1e-4):
            if _close(out, F.conv2d(x, p["weight"], **kw), 1e-4):
                return said + "the bias isn't being added."
            return said + "the shape is right and the values are not. Each output channel gets its own bias: bias[:, None, None]."
    return None


# --- 13. Max pooling ---

@exercise(13, "maxpool2d")
def ex13(maxpool2d=...):
    """maxpool2d(x, k): the largest entry of each k by k block of an (N, C, H, W) tensor."""
    for seed, shape, k in ((20, (2, 3, 4, 6), 2), (21, (1, 2, 6, 9), 3)):
        x = _randn(seed, *shape)
        out = maxpool2d(x, k)
        want = F.max_pool2d(x, k)
        hint = _tensor(out)
        if hint:
            return hint
        if tuple(out.shape) != tuple(want.shape):
            if tuple(out.shape) == tuple(F.max_pool2d(x, k, stride=1).shape):
                return f"The windows overlap: the shape is {tuple(out.shape)}. Step by k, so that each entry is read once."
            return f"For shape {shape} and k={k} the result has shape {tuple(out.shape)}; it should be {tuple(want.shape)}."
        if not _close(out, want):
            if _close(out, F.avg_pool2d(x, k)):
                return "That is the mean of each block. Take the largest entry."
            return "The shape is right and the values are not. Take the largest over both window axes."
    return None


# --- 14. The network ---

@exercise(14, "convnet")
def ex14(ConvNet=...):
    """ConvNet(): conv 1→8, ReLU, pool, conv 8→16, ReLU, pool, flatten, linear 784→10, for (N, 28, 28) images."""
    model = ConvNet()
    if not isinstance(model, nn.Module):
        return "ConvNet should be a class that inherits from nn.Module."
    by_shape = {tuple(p.shape): p for p in model.parameters()}
    need = {(8, 1, 3, 3): "the first convolution's weight", (8,): "the first convolution's bias",
            (16, 8, 3, 3): "the second convolution's weight", (16,): "the second convolution's bias",
            (10, 784): "the linear layer's weight", (10,): "the linear layer's bias"}
    for shape, what in need.items():
        if shape not in by_shape:
            have = sorted(by_shape)
            return f"No parameter has shape {shape}, which is {what}. It has shapes {have}."
    if len(list(model.parameters())) != 6:
        return f"It should own 6 parameters and owns {len(list(model.parameters()))}."
    _set(model, 22)
    x = _randn(23, 5, 28, 28)
    out = model(x)
    hint = _tensor(out, "forward") or _shape(out, (5, 10))
    if hint:
        return hint
    p = by_shape

    def reference(relu=True, pool=F.max_pool2d):
        act = torch.relu if relu else (lambda t: t)
        a = pool(act(F.conv2d(x[:, None], p[(8, 1, 3, 3)], p[(8,)], padding=1)), 2)
        b = pool(act(F.conv2d(a, p[(16, 8, 3, 3)], p[(16,)], padding=1)), 2)
        return F.linear(b.reshape(5, -1), p[(10, 784)], p[(10,)])

    with torch.no_grad():
        if _close(out, reference(), 1e-3):
            return None
        if _close(out, reference(relu=False), 1e-3):
            return "The ReLUs are missing: one after each convolution."
        if _close(out, reference(pool=F.avg_pool2d), 1e-3):
            return "The pooling takes the mean. It should take the largest."
    return "The shapes are right and the values are not. The order is conv, ReLU, pool, conv, ReLU, pool, flatten, linear."
