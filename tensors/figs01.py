"""Pictures for 01-index-sentences.ipynb. Plumbing: nothing here is part of the lesson.

Every function draws one figure from the values the notebook hands it and shows it.
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import tensor_view  # noqa: E402  (tools/tensor_view.py: the drill's grids, used here for whole tensors side by side)

ORANGE = "#d9822b"
SOFT_ORANGE = "#fbe9d3"
GRAY = "#9aa0a6"
INK = "#222222"
SHADES = LinearSegmentedColormap.from_list("storage", ["#f3f7fc", "#9dbde6"])   # early in storage is pale, late is blue


def _np(t):
    if hasattr(t, "detach"):
        t = t.detach().cpu().numpy()
    return np.asarray(t)


def _cell(ax, x, y, text, face="white", lit=False, size=10):
    ax.add_patch(Rectangle((x, y), 1, 1, facecolor=face, edgecolor=ORANGE if lit else GRAY,
                           linewidth=2.5 if lit else 1, zorder=3 if lit else 2))
    ax.text(x + 0.5, y + 0.5, text, ha="center", va="center", color=INK, fontsize=size, zorder=4)


def _labels(ax, rows, cols, x0=0.0, y0=0.0):
    """Row numbers down the left and column numbers along the top of a grid whose top left corner is (x0, y0)."""
    for r in range(rows):
        ax.text(x0 - 0.3, y0 - r - 0.5, str(r), ha="right", va="center", fontsize=8, color=GRAY)
    for c in range(cols):
        ax.text(x0 + c + 0.5, y0 + 0.15, str(c), ha="center", va="bottom", fontsize=8, color=GRAY)


def _done(ax, left, right, bottom, top):
    ax.set_xlim(left, right)
    ax.set_ylim(bottom, top)
    ax.set_aspect("equal")
    ax.axis("off")
    plt.show()


def grid(m, at=None, row=None, col=None):
    """A 2-D tensor as a grid with its row and column numbers. `at` lights one cell, `row` a row, `col` a column."""
    m = _np(m)
    rows, cols = m.shape
    fig, ax = plt.subplots(figsize=(0.5 * cols + 1.2, 0.5 * rows + 0.8))
    for r in range(rows):
        for c in range(cols):
            lit = (r, c) == tuple(at or ()) or r == row or c == col
            _cell(ax, c, -r - 1, str(m[r, c]), face=SOFT_ORANGE if lit else "white", lit=lit)
    _labels(ax, rows, cols)
    _done(ax, -1, cols + 0.3, -rows - 0.3, 0.8)


def read(flat, shape, strides, at=None):
    """Flat storage as a strip, and above it the grid that `shape` and `strides` read from it.

    A cell's color is its place in storage, so the grid shows the order storage is walked in.
    `at` lights one cell of the grid and the place in storage it reads."""
    flat = list(_np(flat).tolist()) if not isinstance(flat, list) else flat
    rows, cols = shape
    n = len(flat)
    where = lambda r, c: r * strides[0] + c * strides[1]
    shade = lambda k: SHADES(k / max(n - 1, 1))
    left = max((n - cols) / 2, 0.0)                    # the grid sits centered over the strip
    fig, ax = plt.subplots(figsize=(0.5 * max(n, cols) + 1.6, 0.5 * (rows + 1) + 1.9))
    ax.text(left + cols / 2, 1.0, f"shape {tuple(shape)}, strides {tuple(strides)}", ha="center", va="bottom", fontsize=10)
    hit = where(*at) if at else None
    for r in range(rows):
        for c in range(cols):
            k = where(r, c)
            _cell(ax, left + c, -r - 1, str(flat[k]), face=shade(k), lit=k == hit)
    _labels(ax, rows, cols, x0=left)
    base = -rows - 2.6
    ax.text(-0.3, base + 0.5, "storage", ha="right", va="center", fontsize=9, color=INK)
    for k in range(n):
        _cell(ax, k, base, str(flat[k]), face=shade(k), lit=k == hit)
        ax.text(k + 0.5, base - 0.15, str(k), ha="center", va="top", fontsize=8, color=GRAY)
    ax.text(-0.3, base - 0.38, "offset", ha="right", va="center", fontsize=8, color=GRAY)
    _done(ax, -2.6, max(n, left + cols) + 0.3, base - 0.8, 1.7)


def side_by_side(**named):
    """Whole tensors drawn left to right, each under its name and shape (a vector as a row, an (n, 1) as a column)."""
    tensor_view.draw([tensor_view.Step(name, value) for name, value in named.items()])
