"""Checks for the exercises in 03-batch-norm-to-resnet.

    import checks03 as check
    check.ex1(channel_mean)

Each check works the answer out afresh with torch's own functions on inputs it makes itself.
A check prints one line and never raises.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

from checks01 import exercise, _close, _randn, _set, _shape, _tensor


def _images(seed, n=3, c=2, h=4, w=5):
    """A batch whose channels sit at different levels and spreads, so mixing them up shows."""
    x = _randn(seed, n, c, h, w)
    scale = torch.arange(1, c + 1, dtype=torch.float32)[None, :, None, None]
    return x * scale + 3 * scale


# --- 1 and 2. Statistics for each channel ---

@exercise(1, "channel-mean")
def ex1(channel_mean=...):
    """channel_mean(x): the mean of each channel of an (N, C, H, W) batch, shape (C,)."""
    for seed, c in ((1, 2), (2, 3)):
        x = _images(seed, c=c)
        out = channel_mean(x)
        hint = _tensor(out)
        if hint:
            return hint
        if tuple(out.shape) != (c,):
            if out.dim() == 0:
                return "That is one mean for the whole batch. Give mean the axes to average over: 0, 2 and 3."
            return f"The result has shape {tuple(out.shape)}; it should be ({c},), one number for each channel. Average over axes 0, 2 and 3."
        if not _close(out, x.mean(dim=(0, 2, 3)), 1e-4):
            return "The shape is right and the values are not. Average over the batch, the rows and the columns."
    return None


@exercise(2, "channel-var")
def ex2(channel_var=...):
    """channel_var(x): the variance of each channel, dividing by the count, shape (C,)."""
    for seed, c in ((3, 2), (4, 3)):
        x = _images(seed, c=c)
        out = channel_var(x)
        hint = _tensor(out) or _shape(out, (c,))
        if hint:
            return hint
        if not _close(out, x.var(dim=(0, 2, 3), unbiased=False), 1e-4):
            if _close(out, x.var(dim=(0, 2, 3)), 1e-4):
                return "That divides by one less than the count. Pass unbiased=False."
            if _close(out, x.std(dim=(0, 2, 3), unbiased=False), 1e-4) or _close(out, x.std(dim=(0, 2, 3)), 1e-4):
                return "That is the standard deviation, the square root of the variance."
            return "The shape is right and the values are not."
    return None


# --- 3 and 4. Normalizing ---

def _normalizes(normalize, eps):
    for seed, shape in ((5, (3, 2, 4, 5)), (6, (3, 4, 2, 4))):
        x = _images(seed, *shape)
        c = shape[1]
        mean = torch.arange(1.0, c + 1)
        var = torch.arange(2.0, c + 2)
        want = (x - mean[:, None, None]) / (var[:, None, None] + eps).sqrt()   # by hand: some torch versions refuse eps=0
        try:
            out = normalize(x, mean, var)
        except RuntimeError:
            return (f"It fails on a batch of shape {shape}. mean has shape ({c},), which lines up with the last axis. "
                    "Index it as mean[:, None, None] so it lines up with the channels.")
        hint = _tensor(out) or _shape(out, shape)
        if hint:
            return hint
        if not _close(out, want, 1e-4):
            own = (x - x.mean(dim=(0, 2, 3), keepdim=True)) / (x.var(dim=(0, 2, 3), unbiased=False, keepdim=True) + eps).sqrt()
            if _close(out, own, 1e-3):
                return "It works out its own mean and variance. Use the ones passed in."
            if _close(out, (x - mean[:, None, None]) / var[:, None, None], 1e-4):
                return "Divide by the square root of the variance, not by the variance."
            if _close(out, x - mean[:, None, None], 1e-4):
                return "The mean is subtracted. Now divide by the square root of the variance."
            if shape[1] == shape[3]:
                return (f"On a batch of shape {shape} the values are wrong. Here the channels and the columns are both "
                        f"{c} long, so a mean of shape ({c},) lined up with the columns without complaint. Use mean[:, None, None].")
            return "The shape is right and the values are not: subtract the channel's mean, then divide by the square root of its variance."
    return None


@exercise(3, "normalize")
def ex3(normalize=...):
    """normalize(x, mean, var): each channel minus its mean, over the square root of its variance."""
    return _normalizes(normalize, 0.0)


@exercise(4, "normalize-eps")
def ex4(normalize=...):
    """normalize(x, mean, var, eps=1e-5): the same, with eps added to the variance under the root."""
    x = _images(7)
    mean, var = torch.tensor([1.0, 2.0]), torch.tensor([0.0, 4.0])
    try:
        out = normalize(x, mean, var, eps=0.25)
    except TypeError:
        return "It should take eps as a fourth argument, with a default of 1e-5."
    hint = _tensor(out) or _shape(out, x.shape)
    if hint:
        return hint
    if not torch.isfinite(out).all():
        return "A channel with variance 0 still gives inf or nan. Add eps to the variance before the square root."
    want = F.batch_norm(x, mean, var, training=False, eps=0.25)
    if not _close(out, want, 1e-4):
        if _close(out, (x - mean[:, None, None]) / (var[:, None, None].sqrt() + 0.25), 1e-4):
            return "eps goes inside the square root: sqrt(var + eps)."
        return "With eps=0.25 the values are not right. Divide by sqrt(var + eps)."
    default = normalize(x, mean, torch.tensor([1.0, 4.0]))
    if not _close(default, F.batch_norm(x, mean, torch.tensor([1.0, 4.0]), training=False, eps=1e-5), 1e-4):
        return "With eps left out the values are not right. Its default should be 1e-5."
    return _normalizes(lambda x, m, v: normalize(x, m, v, eps=0.5), 0.5)


# --- 5. Scale and shift ---

@exercise(5, "scale-shift")
def ex5(scale_shift=...):
    """scale_shift(x, weight, bias): each channel times its weight, plus its bias."""
    for seed, shape in ((8, (3, 2, 4, 5)), (9, (3, 4, 2, 4))):
        x = _images(seed, *shape)
        c = shape[1]
        weight, bias = torch.arange(2.0, c + 2), torch.arange(10.0, c + 10)
        try:
            out = scale_shift(x, weight, bias)
        except RuntimeError:
            return f"It fails on a batch of shape {shape}. weight has shape ({c},): index it as weight[:, None, None]."
        hint = _tensor(out) or _shape(out, shape)
        if hint:
            return hint
        want = x * weight[:, None, None] + bias[:, None, None]
        if not _close(out, want, 1e-4):
            if _close(out, (x + bias[:, None, None]) * weight[:, None, None], 1e-4):
                return "Multiply by the weight first, then add the bias."
            if _close(out, x * weight[:, None, None], 1e-4):
                return "The bias isn't being added."
            return f"On a batch of shape {shape} the values are wrong. weight and bias go with the channels: [:, None, None]."
    return None


# --- 6. A buffer ---

@exercise(6, "count-buffer")
def ex6(Count=...):
    """Count(): a module with a buffer `calls` that goes up by one each time forward runs."""
    m = Count()
    if not isinstance(m, nn.Module):
        return "Count should be a class that inherits from nn.Module."
    if "calls" in dict(m.named_parameters()):
        return "`calls` is a parameter. It should be a buffer: self.register_buffer(\"calls\", ...)."
    if "calls" not in dict(m.named_buffers()):
        if hasattr(m, "calls"):
            return "`calls` is a plain attribute, so the module doesn't own it. Use self.register_buffer(\"calls\", ...)."
        return "It has no buffer called `calls`."
    if list(m.parameters()):
        return "It should own no parameters."
    if float(m.calls) != 0:
        return f"`calls` should start at 0, and starts at {float(m.calls):g}."
    x = _randn(10, 2, 3)
    for n in (1, 2, 3):
        out = m(x)
        if not isinstance(out, torch.Tensor) or not _close(out, x):
            return "forward should return its input unchanged."
        if "calls" not in dict(m.named_buffers()):
            return "After a call, `calls` is no longer a buffer. Update it with self.calls += 1 or assign a tensor to self.calls."
        if float(m.calls) != n:
            return f"After {n} call{'s' if n > 1 else ''}, `calls` is {float(m.calls):g}; it should be {n}."
    return None


# --- 7. The running update ---

@exercise(7, "running-update")
def ex7(update=...):
    """update(running, new, momentum=0.1): move running a fraction `momentum` of the way to new."""
    running, new = torch.tensor([0.0, 10.0, -2.0]), torch.tensor([4.0, 20.0, 2.0])
    for momentum in (None, 0.5, 0.01):
        m = 0.1 if momentum is None else momentum
        before = running.clone()
        out = update(running, new) if momentum is None else update(running, new, momentum)
        hint = _tensor(out) or _shape(out, (3,))
        if hint:
            return hint
        said = "With the default momentum" if momentum is None else f"With momentum={momentum}"
        if not _close(out, (1 - m) * before + m * new, 1e-5):
            if _close(out, m * before + (1 - m) * new, 1e-5):
                return f"{said} it is the wrong way round: the momentum multiplies the new value, and 1 − momentum the running one."
            if momentum is not None and _close(out, 0.9 * before + 0.1 * new, 1e-5):
                return f"{said} it still uses 0.1. Use the argument."
            return f"{said} it gives {out.tolist()}; it should be {((1 - m) * before + m * new).tolist()}."
    return None


# --- 8. Which statistics ---

@exercise(8, "pick-stats")
def ex8(pick_stats=...):
    """pick_stats(x, running_mean, running_var, training): the batch's own statistics when training, the running ones when not."""
    x = _images(11)
    rm, rv = torch.tensor([7.0, 8.0]), torch.tensor([0.5, 0.25])
    for training in (True, False):
        out = pick_stats(x, rm, rv, training)
        if not isinstance(out, (tuple, list)) or len(out) != 2:
            return "It should return two things: the mean and the variance."
        mean, var = out
        if _tensor(mean) or _tensor(var):
            return "Both the mean and the variance should be tensors."
        want = (x.mean(dim=(0, 2, 3)), x.var(dim=(0, 2, 3), unbiased=False)) if training else (rm, rv)
        other = (rm, rv) if training else (x.mean(dim=(0, 2, 3)), x.var(dim=(0, 2, 3), unbiased=False))
        if not (_close(mean, want[0], 1e-4) and _close(var, want[1], 1e-4)):
            if _close(mean, other[0], 1e-4) and _close(var, other[1], 1e-4):
                return ("With training=True it returns the running statistics; it should return the batch's own." if training
                        else "With training=False it returns the batch's statistics; it should return the running ones.")
            if _close(mean, want[1], 1e-4) and _close(var, want[0], 1e-4):
                return "The mean and the variance are in the wrong order."
            return f"With training={training} the statistics are not right."
    return None


# --- 9. The class ---

@exercise(9, "batchnorm2d")
def ex9(BatchNorm2d=...):
    """BatchNorm2d(channels, eps=1e-5, momentum=0.1): weight and bias, running_mean and running_var, two modes."""
    bn = BatchNorm2d(2)
    if not isinstance(bn, nn.Module):
        return "BatchNorm2d should be a class that inherits from nn.Module."
    params, buffers = dict(bn.named_parameters()), dict(bn.named_buffers())
    for name, start in (("weight", 1.0), ("bias", 0.0)):
        if name not in params:
            return f"It has no parameter called `{name}`. It has: {sorted(params) or 'none'}."
        if tuple(params[name].shape) != (2,) or not _close(params[name].detach(), torch.full((2,), start)):
            return f"`{name}` should have shape (2,) for 2 channels and start at {start:g}."
    for name, start in (("running_mean", 0.0), ("running_var", 1.0)):
        if name not in buffers:
            if name in params:
                return f"`{name}` is a parameter. It should be a buffer, so that training doesn't move it."
            return f"It has no buffer called `{name}`. Use self.register_buffer(\"{name}\", ...)."
        if tuple(buffers[name].shape) != (2,) or not _close(buffers[name], torch.full((2,), start)):
            return f"`{name}` should have shape (2,) and start at {start:g}."
    theirs = nn.BatchNorm2d(2)
    bn.train()
    x = _images(12)
    out = bn(x)
    want = theirs(x)
    hint = _tensor(out, "forward") or _shape(out, x.shape)
    if hint:
        return hint
    if not _close(out, want, 1e-4):
        return "In training mode the output is not right. It should use the batch's own mean and variance."
    buffers = dict(bn.named_buffers())
    if "running_mean" not in buffers or "running_var" not in buffers:
        return "After a forward pass the running statistics are no longer buffers. Assign tensors to them, as in self.running_mean = update(...)."
    if not _close(bn.running_mean, theirs.running_mean, 1e-4):
        if _close(bn.running_mean, torch.zeros(2)):
            return "In training mode running_mean should move toward the batch's mean, and it has not moved."
        return "After one training batch running_mean is not right. It should be 0.9 × the old one + 0.1 × the batch's mean."
    biased = 0.9 * torch.ones(2) + 0.1 * x.var(dim=(0, 2, 3), unbiased=False)
    if not (_close(bn.running_var, biased, 1e-4) or _close(bn.running_var, theirs.running_var, 1e-4)):
        return "After one training batch running_var is not right. It should be 0.9 × the old one + 0.1 × the batch's variance."
    if bn.running_mean.requires_grad or bn.running_mean.grad_fn is not None or bn.running_var.grad_fn is not None:
        return "The running statistics are carrying torch's record. Use mean.detach() and var.detach() in the update."
    out.sum().backward() if out.requires_grad else None
    if not out.requires_grad or bn.weight.grad is None:
        return "No gradient reaches `weight`. The output should be x_hat times weight plus bias, with no torch.no_grad() around it."
    theirs.running_var.copy_(bn.running_var)
    bn.eval()
    theirs.eval()
    y = _images(13, n=1)
    seen_mean = bn.running_mean.clone()
    out = bn(y)
    if not _close(out, theirs(y), 1e-4):
        own = F.batch_norm(y, None, None, training=True)
        if _close(out, own, 1e-3):
            return "In eval mode it still uses the batch's own statistics. Check self.training."
        return "In eval mode the output is not right. It should use running_mean and running_var."
    if not _close(bn.running_mean, seen_mean):
        return "In eval mode the running statistics should not change, and running_mean moved."
    try:
        other = BatchNorm2d(2, eps=0.5, momentum=0.5)
    except TypeError:
        return "It should take eps and momentum as arguments, with defaults 1e-5 and 0.1."
    ref = nn.BatchNorm2d(2, eps=0.5, momentum=0.5)
    other.train()
    if not _close(other(x), ref(x), 1e-4):
        return "With eps=0.5 the output is not right. Is eps being passed along?"
    if not _close(other.running_mean, ref.running_mean, 1e-4):
        return "With momentum=0.5 running_mean is not right. Is the momentum being passed along?"
    return None


# --- 10. The shortcut ---

@exercise(10, "residual")
def ex10(residual=...):
    """residual(x, f): x plus f(x)."""
    x = _randn(14, 2, 3, 4, 4)
    out = residual(x, lambda t: torch.zeros_like(t))
    hint = _tensor(out) or _shape(out, x.shape)
    if hint:
        return hint
    if not _close(out, x):
        return "When f gives zeros the result should be x itself."
    out = residual(x, lambda t: 2 * t + 1)
    if not _close(out, 3 * x + 1, 1e-5):
        if _close(out, 2 * x + 1, 1e-5):
            return "That is f(x) alone. Add x to it."
        return "The result should be x + f(x)."
    return None


# --- 11 and 12. The block ---

def _named(block, names):
    for name in names:
        if not isinstance(getattr(block, name, None), nn.Module):
            return f"It should own a layer called `{name}`."
    return None


def _warm(block, x):
    """Give the block fixed weights and running statistics that are not the starting ones."""
    _set(block, 15)
    block.train()
    with torch.no_grad():
        block(x)
    block.eval()


def _block_reference(block, x, shortcut, relu_inside=True, relu_after=True):
    inside = torch.relu if relu_inside else (lambda t: t)
    y = block.bn2(block.conv2(inside(block.bn1(block.conv1(x)))))
    y = y + shortcut if shortcut is not None else y
    return torch.relu(y) if relu_after else y


def _block_hint(block, x, shortcut, said):
    with torch.no_grad():
        out = block(x)
        want = _block_reference(block, x, shortcut)
        hint = _tensor(out, "forward") or _shape(out, want.shape)
        if hint:
            return said + hint
        if _close(out, want, 1e-4):
            return None
        if _close(out, _block_reference(block, x, None), 1e-4):
            return said + "the shortcut is missing: add the input before the last ReLU."
        if _close(out, _block_reference(block, x, shortcut, relu_after=False), 1e-4):
            return said + "the last ReLU is missing. It comes after the addition."
        if _close(out, _block_reference(block, x, shortcut, relu_inside=False), 1e-4):
            return said + "the ReLU between the two convolutions is missing."
        if _close(out, torch.relu(block.bn2(block.conv2(torch.relu(block.bn1(block.conv1(x)))))) + shortcut, 1e-4):
            return said + "the last ReLU comes before the addition. Add first, then ReLU."
    return said + "the shape is right and the values are not. The order is conv1, bn1, ReLU, conv2, bn2, add the shortcut, ReLU."


def _same_shape_block(ResidualBlock):
    block = ResidualBlock(4, 4)
    if not isinstance(block, nn.Module):
        return "ResidualBlock should be a class that inherits from nn.Module."
    hint = _named(block, ("conv1", "bn1", "conv2", "bn2"))
    if hint:
        return hint
    for name in ("conv1", "conv2"):
        shapes = [tuple(p.shape) for p in getattr(block, name).parameters()]
        if shapes != [(4, 4, 3, 3)]:
            return f"For ResidualBlock(4, 4), `{name}` should own one weight of shape (4, 4, 3, 3) and no bias. It owns {shapes}."
    x = _randn(16, 3, 4, 6, 6)
    _warm(block, x)
    return _block_hint(block, x, x, "With 4 channels in and out: ")


@exercise(11, "residual-block")
def ex11(ResidualBlock=...):
    """ResidualBlock(in_channels, out_channels, stride=1), for the case where the shape does not change."""
    return _same_shape_block(ResidualBlock)


@exercise(12, "residual-block-shortcut")
def ex12(ResidualBlock=...):
    """ResidualBlock(in_channels, out_channels, stride=1), with a shortcut of its own when the shape changes."""
    hint = _same_shape_block(ResidualBlock)
    if hint:
        return hint
    same = ResidualBlock(4, 4)
    if getattr(same, "shortcut", None) is not None and list(same.shortcut.parameters()):
        return "When the shape does not change, the shortcut should be the input itself, with no layers of its own."
    block = ResidualBlock(4, 8, stride=2)
    hint = _named(block, ("conv1", "bn1", "conv2", "bn2", "shortcut"))
    if hint:
        return "For ResidualBlock(4, 8, stride=2): " + hint[0].lower() + hint[1:]
    x = _randn(17, 3, 4, 6, 6)
    with torch.no_grad():
        try:
            short = block.shortcut(x)
        except RuntimeError as e:
            return f"The shortcut fails on an input of shape (3, 4, 6, 6): {' '.join(str(e).split())[:120]}"
        if tuple(short.shape) != (3, 8, 3, 3):
            return (f"The shortcut turns (3, 4, 6, 6) into {tuple(short.shape)}; it should be (3, 8, 3, 3), "
                    "the same as the main path. Give its 1 by 1 convolution the stride.")
    shapes = sorted(tuple(p.shape) for p in block.shortcut.parameters())
    if (8, 4, 1, 1) not in shapes:
        return f"The shortcut should own a 1 by 1 convolution with a weight of shape (8, 4, 1, 1). It owns {shapes}."
    if len(shapes) != 3:
        return f"The shortcut should own a convolution with no bias and a batch norm: three parameters. It owns {shapes}."
    try:
        _warm(block, x)
    except RuntimeError as e:
        return f"For ResidualBlock(4, 8, stride=2) forward fails: {' '.join(str(e).split())[:140]}"
    with torch.no_grad():
        short = block.shortcut(x)
    return _block_hint(block, x, short, "With 4 channels in, 8 out and stride 2: ")


# --- 13. Average pooling ---

@exercise(13, "global-avg-pool")
def ex13(global_avg_pool=...):
    """global_avg_pool(x): the mean of each channel of each image, (N, C, H, W) to (N, C)."""
    x = _images(18, n=3, c=4, h=5, w=6)
    out = global_avg_pool(x)
    hint = _tensor(out)
    if hint:
        return hint
    if tuple(out.shape) != (3, 4):
        if tuple(out.shape) == (4,):
            return "That averages over the batch too. Keep axis 0: average over axes 2 and 3 only."
        return f"The result has shape {tuple(out.shape)}; it should be (3, 4)."
    if not _close(out, x.mean(dim=(2, 3)), 1e-4):
        if _close(out, x.amax(dim=(2, 3)), 1e-4):
            return "That is the largest entry. Take the mean."
        return "The shape is right and the values are not."
    return None


# --- 14. The network ---

@exercise(14, "small-resnet")
def ex14(SmallResNet=...):
    """SmallResNet(): stem, bn, ReLU, block1, block2, average pool, out, for (N, 28, 28) images."""
    model = SmallResNet()
    if not isinstance(model, nn.Module):
        return "SmallResNet should be a class that inherits from nn.Module."
    hint = _named(model, ("stem", "bn", "block1", "block2", "out"))
    if hint:
        return hint
    count = sum(p.numel() for p in model.parameters())
    x = _randn(19, 5, 28, 28)
    with torch.no_grad():
        try:
            a = model.stem(x[:, None])
        except RuntimeError as e:
            return f"`stem` fails on a batch of shape (5, 1, 28, 28): {' '.join(str(e).split())[:120]}"
        if tuple(a.shape) != (5, 8, 14, 14):
            return f"`stem` turns (5, 1, 28, 28) into {tuple(a.shape)}; it should be (5, 8, 14, 14): 8 channels, stride 2, padding 1."
    _set(model, 20)
    model.train()
    with torch.no_grad():
        try:
            model(x)
        except RuntimeError as e:
            return f"forward fails on a batch of shape (5, 28, 28): {' '.join(str(e).split())[:140]}"
    model.eval()
    with torch.no_grad():
        out = model(x)
        hint = _tensor(out, "forward") or _shape(out, (5, 10))
        if hint:
            return hint

        def reference(relu=True):
            a = model.bn(model.stem(x[:, None]))
            a = torch.relu(a) if relu else a
            b = model.block2(model.block1(a))
            return model.out(b.mean(dim=(2, 3)))

        if not _close(out, reference(), 1e-4):
            if _close(out, reference(relu=False), 1e-4):
                return "The ReLU after the first batch norm is missing."
            return "The shapes are right and the values are not. The order is stem, bn, ReLU, block1, block2, average pool, out."
    if count != 5122:
        return f"It owns {count:,} numbers and should own 5,122. Check that the convolutions have no bias and that the channels go 1, 8, 8, 16."
    return None
