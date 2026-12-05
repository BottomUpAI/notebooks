"""Pictures for 03-groups-and-search.ipynb. Plumbing: nothing here is part of the lesson.

Every function draws one figure from the values the notebook hands it and shows it.
"""
import matplotlib.pyplot as plt
import numpy as np

from figs01 import BLUE, COLORS, GRAY, INK, ORANGE, _np, bars, curves, smooth  # noqa: F401


def samples(rows, labels, low, high, mark=None):
    """Each list of sampled values as dots on one line, on an axis where every tenfold step is the same width."""
    fig, ax = plt.subplots(figsize=(7.6, 0.55 * len(rows) + 1.0))
    rng = np.random.default_rng(0)
    for i, values in enumerate(rows):
        values = _np(values)
        ax.scatter(values, -i + rng.uniform(-0.18, 0.18, len(values)), s=10, color=COLORS[i % len(COLORS)], alpha=0.6)
    if mark is not None:
        ax.axvline(mark, color=GRAY, linestyle="--", linewidth=1)
    ax.set_xscale("log")
    ax.set_xlim(low * 0.8, high * 1.25)
    ax.set_yticks([-i for i in range(len(rows))])
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_ylim(-len(rows) + 0.5, 0.5)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(left=False)
    plt.tight_layout()
    plt.show()


def sweep(xs, ys, groups=None, xlabel="learning rate", ylabel="test accuracy", group_name=""):
    """One dot for each run: a setting along a tenfold axis against the result, colored by a second setting."""
    xs, ys = _np(xs), _np(ys)
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    if groups is None:
        ax.scatter(xs, ys, s=28, color=BLUE)
    else:
        for i, value in enumerate(sorted(set(groups))):
            pick = np.array([g == value for g in groups])
            ax.scatter(xs[pick], ys[pick], s=28, color=COLORS[i % len(COLORS)], label=f"{group_name} {value}")
        ax.legend(fontsize=8, frameon=False)
    best = int(np.argmax(ys))
    ax.scatter(xs[best:best + 1], ys[best:best + 1], s=140, facecolors="none", edgecolors=INK, linewidths=1.2)
    ax.set_xscale("log")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.show()
