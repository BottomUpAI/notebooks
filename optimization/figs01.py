"""Pictures for 01-the-step-to-sgd.ipynb. Plumbing: nothing here is part of the lesson.

Every function draws one figure from the values the notebook hands it and shows it.
"""
import matplotlib.pyplot as plt
import numpy as np

BLUE = "#3b6fb6"
ORANGE = "#d9822b"
GREEN = "#4f9d69"
PURPLE = "#8e5ea2"
RED = "#c0392b"
GRAY = "#9aa0a6"
LIGHT = "#eef1f5"
INK = "#222222"
COLORS = [BLUE, ORANGE, GREEN, PURPLE, RED]


def _np(t):
    """A tensor, list or number as a float numpy array, off the gradient record."""
    if hasattr(t, "detach"):
        t = t.detach().cpu().numpy()
    return np.asarray(t, dtype=float)


def _num(v):
    """A number as short text: 4.5, 11, -1."""
    v = float(v) + 0.0
    v = 0.0 if v == 0 else v
    return f"{v:g}" if abs(v - round(v, 2)) < 1e-6 else f"{v:.2f}"


def surface(fn, paths=(), labels=(), xlim=(-1.5, 11), ylim=(-2.2, 2.2), arrow=None, minimum=(0, 0), levels=14):
    """fn(x, y) as contour lines seen from above, with the paths taken across it.

    `paths` is a list of (steps + 1, 2) tensors. `arrow` is (point, gradient, lr): the step from that point.
    """
    import torch
    xs, ys = np.linspace(*xlim, 241), np.linspace(*ylim, 161)
    gx, gy = np.meshgrid(xs, ys)
    z = _np(fn(torch.tensor(gx), torch.tensor(gy)))
    fig, ax = plt.subplots(figsize=(8.4, 3.4))
    ax.contour(gx, gy, z, levels=levels, colors=GRAY, linewidths=0.6, alpha=0.8)
    if minimum is not None:
        ax.plot(*minimum, marker="*", color=INK, markersize=11, zorder=5)
    for i, path in enumerate(paths):
        p = _np(path)
        inside = np.clip(p, [xlim[0], ylim[0]], [xlim[1], ylim[1]])
        color = COLORS[i % len(COLORS)]
        label = labels[i] if i < len(labels) else None
        ax.plot(inside[:, 0], inside[:, 1], "o-", color=color, markersize=3, linewidth=1.2, label=label, zorder=3)
        ax.plot(p[0, 0], p[0, 1], "o", color=INK, markersize=6, zorder=4)
    if arrow is not None:
        point, grad, lr = (_np(a) for a in arrow)
        ax.plot(*point, "o", color=INK, markersize=6, zorder=4)
        end = point - lr * grad
        ax.annotate("", xy=end, xytext=point, arrowprops=dict(arrowstyle="-|>", color=BLUE, linewidth=1.8), zorder=4)
        ax.text(end[0], end[1] - 0.22, f"({_num(end[0])}, {_num(end[1])})", ha="center", va="top", color=BLUE,
                fontsize=9)
        ax.text(point[0], point[1] + 0.18, f"({_num(point[0])}, {_num(point[1])})", ha="center", va="bottom",
                color=INK, fontsize=9)
    if labels:
        ax.legend(fontsize=8, loc="upper left", frameon=False)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.show()


def curves(series, labels=(), xlabel="steps", ylabel="", levels=(), log=False, markers=True, width=5.6):
    """One line for each list of values. `levels` is a list of (value, text) drawn as dashed lines."""
    fig, ax = plt.subplots(figsize=(width, 2.7))
    longest = max(len(s) for s in series)
    for value, text in levels:
        ax.plot([0, longest - 1], [float(value)] * 2, color=GRAY, linestyle="--", linewidth=1)
        ax.text(longest - 1, float(value), f"  {text}", va="center", ha="left", color=GRAY, fontsize=9)
    for i, s in enumerate(series):
        s = _np(s)
        ax.plot(np.arange(len(s)), s, "o-" if markers else "-", color=COLORS[i % len(COLORS)], markersize=3,
                linewidth=1.2, label=labels[i] if i < len(labels) else None)
    if log:
        ax.set_yscale("log")
    if labels:
        ax.legend(fontsize=8, frameon=False)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if levels:
        ax.set_xlim(-0.5, longest * 1.35)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.show()


def smooth(values, window=10):
    """The mean of each run of `window` values, so a noisy loss can be read."""
    v = _np(values)
    return np.convolve(v, np.ones(window) / window, mode="valid")


def bars(labels, values, colors=None, ylabel="", title="", digits=3):
    """A few labeled bars."""
    values = [float(v) for v in values]
    colors = colors or COLORS[:len(values)]
    fig, ax = plt.subplots(figsize=(1.5 * len(values) + 1.2, 2.6))
    drawn = ax.bar(range(len(values)), values, color=colors, width=0.6)
    ax.bar_label(drawn, labels=[f"{v:.{digits}f}" for v in values], padding=2, fontsize=9)
    ax.set_xticks(range(len(values)))
    ax.set_xticklabels(labels, fontsize=9)
    ax.axhline(0, color=INK, linewidth=0.5)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=10)
    ax.margins(y=0.2)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.show()
