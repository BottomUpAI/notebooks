"""Pictures for 02-convolution-and-pooling.ipynb. Plumbing: nothing here is part of the lesson.

Every function draws one figure from the values the notebook hands it and shows it.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

from figs01 import BATCH_COLORS, BLUE, GRAY, INK, LIGHT, ORANGE, _arrow, _blank, _cell, _np, _num

SOFT_ORANGE = "#fbe9d3"
SOFT_BLUE = "#dbe7f6"


def _grid(ax, values, x0=0.0, y0=0.0, face=None, title=None, size=9, lit=None, lit_face=SOFT_ORANGE, blank=False):
    """A grid of numbered cells with its top left corner at (x0, y0), rows going down.
    `lit` is a set of (row, col) drawn highlighted; `face` is a function (row, col) -> color."""
    values = np.atleast_2d(values)
    rows, cols = values.shape
    for r in range(rows):
        for c in range(cols):
            on = lit is not None and (r, c) in lit
            color = lit_face if on else (face(r, c) if face else "white")
            _cell(ax, x0 + c, y0 - r - 1, "" if blank else _num(values[r, c]), face=color,
                  edge=ORANGE if on else GRAY, size=size)
    if title:
        ax.text(x0 + cols / 2, y0 + 0.2, title, ha="center", va="bottom", fontsize=10)
    return rows, cols


def _outline(ax, x0, y0, rows, cols, color=ORANGE, width=2.5):
    ax.add_patch(Rectangle((x0, y0 - rows), cols, rows, fill=False, edgecolor=color, linewidth=width, zorder=5))


def _frame(ax, left, right, bottom, top):
    ax.set_xlim(left, right)
    ax.set_ylim(bottom, top)
    _blank(ax)


def window(x, i, j, k):
    """The image as a grid, with the k by k window at (i, j) outlined."""
    x = _np(x)
    rows, cols = x.shape
    fig, ax = plt.subplots(figsize=(0.5 * cols + 1.2, 0.5 * rows + 0.8))
    lit = {(r, c) for r in range(i, i + k) for c in range(j, j + k)}
    _grid(ax, x, lit=lit)
    _outline(ax, j, -i, k, k)
    for r in range(rows):
        ax.text(-0.3, -r - 0.5, str(r), ha="right", va="center", fontsize=8, color=GRAY)
    for c in range(cols):
        ax.text(c + 0.5, 0.15, str(c), ha="center", va="bottom", fontsize=8, color=GRAY)
    _frame(ax, -1, cols + 0.3, -rows - 0.3, 0.8)
    plt.show()


def window_dot(x, kernel, i, j):
    """The window at (i, j), times the kernel, entry by entry, and the sum."""
    x, kernel = _np(x), _np(kernel)
    k = kernel.shape[0]
    win = x[i:i + k, j:j + k]
    prod = win * kernel
    fig, ax = plt.subplots(figsize=(1.75 * k + 3.2, 0.55 * k + 1.0))
    _grid(ax, win, 0, 0, title="window", face=lambda r, c: SOFT_ORANGE)
    ax.text(k + 0.6, -k / 2, "×", ha="center", va="center", fontsize=14)
    _grid(ax, kernel, k + 1.2, 0, title="kernel", face=lambda r, c: LIGHT)
    ax.text(2 * k + 1.8, -k / 2, "=", ha="center", va="center", fontsize=14)
    _grid(ax, prod, 2 * k + 2.4, 0, title="products")
    ax.text(3 * k + 3.0, -k / 2, "→  sum", ha="left", va="center", fontsize=11)
    _cell(ax, 3 * k + 4.9, -k / 2 - 0.5, _num(prod.sum()), face=SOFT_BLUE, edge=BLUE, weight="bold")
    _frame(ax, -0.3, 3 * k + 6.2, -k - 0.3, 1.0)
    plt.show()


def slide(x, kernel, at=None):
    """The image and the grid of outputs. `at` is a list of (i, j) windows to outline, with their outputs marked."""
    x, kernel = _np(x), _np(kernel)
    k = kernel.shape[0]
    rows, cols = x.shape
    out = np.array([[(x[i:i + k, j:j + k] * kernel).sum() for j in range(cols - k + 1)] for i in range(rows - k + 1)])
    at = at or [(0, 0)]
    fig, ax = plt.subplots(figsize=(0.5 * (cols + out.shape[1]) + 2.4, 0.5 * rows + 0.9))
    _grid(ax, x, title="image")
    ox = cols + 2.4
    oy = -(rows - out.shape[0]) / 2
    _grid(ax, out, ox, oy, title="outputs", lit=set(at), lit_face=SOFT_BLUE)
    for n, (i, j) in enumerate(at):
        color = BATCH_COLORS[(n + 1) % len(BATCH_COLORS)]
        _outline(ax, j, -i, k, k, color=color)
        _outline(ax, ox + j, oy - i, 1, 1, color=color)
    _arrow(ax, (cols + 0.5, -rows / 2), (ox - 0.5, -rows / 2), color=GRAY)
    _frame(ax, -0.3, ox + out.shape[1] + 0.3, -rows - 0.3, 1.0)
    plt.show()


def response(image, kernel, out, title="output"):
    """An image, a kernel and the kernel's output over the image: orange where positive, purple where negative."""
    image, kernel, out = _np(image), _np(kernel), _np(out)
    fig, ax = plt.subplots(1, 3, figsize=(8, 2.7), gridspec_kw={"width_ratios": [1, 0.55, 1]})
    ax[0].imshow(image, cmap="gray_r")
    ax[0].set_title("image", fontsize=10)
    lim = max(abs(kernel).max(), 1e-9)
    ax[1].imshow(kernel, cmap="PuOr_r", vmin=-lim, vmax=lim)
    for (r, c), v in np.ndenumerate(kernel):
        ax[1].text(c, r, _num(v), ha="center", va="center", fontsize=9, color="white" if abs(v) > 0.6 * lim else INK)
    ax[1].set_title("kernel", fontsize=10)
    lim = max(abs(out).max(), 1e-9)
    ax[2].imshow(out, cmap="PuOr_r", vmin=-lim, vmax=lim)
    ax[2].set_title(title, fontsize=10)
    for a in ax:
        a.set_xticks([])
        a.set_yticks([])
    plt.tight_layout()
    plt.show()


def windows(x, k, stride=1):
    """Every k by k window of x, laid out in the grid of positions they come from."""
    x = _np(x)
    rows = (x.shape[0] - k) // stride + 1
    cols = (x.shape[1] - k) // stride + 1
    gap = 0.7
    fig, ax = plt.subplots(figsize=(0.42 * cols * (k + gap) + 0.8, 0.42 * rows * (k + gap) + 0.6))
    for i in range(rows):
        for j in range(cols):
            x0, y0 = j * (k + gap), -i * (k + gap)
            _grid(ax, x[i * stride:i * stride + k, j * stride:j * stride + k], x0, y0, size=8,
                  face=lambda r, c: SOFT_ORANGE)
            ax.text(x0 + k / 2, y0 + 0.1, f"[{i}, {j}]", ha="center", va="bottom", fontsize=8, color=GRAY)
    _frame(ax, -0.3, cols * (k + gap), -rows * (k + gap) + gap - 0.3, 0.7)
    plt.show()


def padded(x, p):
    """x with its border of zeros, the border shaded."""
    x = _np(x)
    big = np.pad(x, p)
    rows, cols = big.shape
    fig, ax = plt.subplots(figsize=(0.5 * cols + 0.6, 0.5 * rows + 0.6))
    inside = lambda r, c: p <= r < rows - p and p <= c < cols - p
    _grid(ax, big, face=lambda r, c: "white" if inside(r, c) else LIGHT)
    _outline(ax, p, -p, x.shape[0], x.shape[1], color=BLUE, width=1.5)
    _outline(ax, 0, 0, 3, 3)
    _frame(ax, -0.3, cols + 0.3, -rows - 0.3, 0.3)
    plt.show()


def strides(n, k, stride_list=(1, 2)):
    """A row of n cells for each stride, with every window position drawn under it."""
    fig, ax = plt.subplots(figsize=(0.55 * n + 2.6, 1.05 * len(stride_list) + 0.2 * n))
    y = 0.0
    for s in stride_list:
        starts = list(range(0, n - k + 1, s))
        for c in range(n):
            _cell(ax, c, y - 1, str(c), face="white" if c < starts[-1] + k else LIGHT, size=9)
        ax.text(-0.4, y - 0.5, f"stride {s}", ha="right", va="center", fontsize=10)
        for m, start in enumerate(starts):
            yy = y - 1.25 - 0.28 * m
            color = BATCH_COLORS[m % len(BATCH_COLORS)]
            ax.plot([start + 0.08, start + k - 0.08], [yy, yy], color=color, linewidth=4, solid_capstyle="butt")
        ax.text(n + 0.4, y - 0.5, f"{len(starts)} positions", ha="left", va="center", fontsize=9, color=GRAY)
        y -= 1.6 + 0.28 * len(starts)
    _frame(ax, -2.4, n + 3.2, y + 0.6, 0.3)
    plt.show()


def conv_shapes(out_channels=False, batch=False):
    """Which axes of the image and the weight meet, and which are left in the result."""
    letters = {"N": "#8e5ea2", "O": "#4f9d69", "C": ORANGE, "H": INK, "W": INK, "k": BLUE, "H′": INK, "W′": INK}
    image = (["N"] if batch else []) + ["C", "H", "W"]
    weight = (["O"] if out_channels else []) + ["C", "k", "k"]
    result = (["N"] if batch else []) + (["O"] if out_channels else []) + ["H′", "W′"]
    fig, ax = plt.subplots(figsize=(8.6, 1.5))

    def shape(x, name, axes):
        ax.text(x, 0.55, name, ha="left", va="center", fontsize=10, color=GRAY)
        for n, letter in enumerate(axes):
            summed = letter in ("C", "k")
            _cell(ax, x + n * 0.75, -0.35, letter, face=SOFT_ORANGE if letter == "C" else SOFT_BLUE if letter == "k" else "white",
                  edge=letters[letter], color=letters[letter], w=0.7, h=0.7, size=11, weight="bold" if not summed else "normal")
        return x + len(axes) * 0.75

    end = shape(0, "image", image)
    ax.text(end + 0.35, 0, "with", ha="center", va="center", fontsize=10)
    end = shape(end + 0.9, "weight", weight)
    _arrow(ax, (end + 0.25, 0), (end + 1.05, 0), color=INK)
    end = shape(end + 1.3, "result", result)
    ax.text(0, -0.75, "C and both k axes are multiplied and summed away. Every other axis is kept.", fontsize=9, color=GRAY,
            va="top")
    _frame(ax, -0.2, max(end, 9.5) + 0.2, -1.2, 0.9)
    plt.show()


def pool(x, k):
    """A grid cut into k by k blocks, the largest entry of each block marked, and the grid of those."""
    x = _np(x)
    rows, cols = x.shape
    shades = [SOFT_BLUE, SOFT_ORANGE, "#dcefe2", "#eadff0"]
    block = lambda r, c: (r // k) * (cols // k) + c // k
    best = set()
    out = np.zeros((rows // k, cols // k))
    for i in range(rows // k):
        for j in range(cols // k):
            part = x[i * k:(i + 1) * k, j * k:(j + 1) * k]
            r, c = np.unravel_index(part.argmax(), part.shape)
            best.add((i * k + r, j * k + c))
            out[i, j] = part.max()
    fig, ax = plt.subplots(figsize=(0.5 * (cols + cols // k) + 2.2, 0.5 * rows + 0.8))
    for r in range(rows):
        for c in range(cols):
            _cell(ax, c, -r - 1, _num(x[r, c]), face=shades[block(r, c) % len(shades)], size=9,
                  weight="bold" if (r, c) in best else "normal", color=INK if (r, c) in best else GRAY)
    ox, oy = cols + 2.2, -(rows - rows // k) / 2
    for i in range(rows // k):
        for j in range(cols // k):
            _cell(ax, ox + j, oy - i - 1, _num(out[i, j]), face=shades[(i * (cols // k) + j) % len(shades)], size=9,
                  weight="bold")
    _arrow(ax, (cols + 0.5, -rows / 2), (ox - 0.5, -rows / 2), color=GRAY)
    _frame(ax, -0.3, ox + cols // k + 0.3, -rows - 0.3, 0.4)
    plt.show()


def pipeline(stages):
    """Shapes flowing through a network. `stages` is a list of (what happens, shape after it)."""
    fig, ax = plt.subplots(figsize=(1.9 * len(stages) + 0.4, 1.3))
    w, gap = 1.55, 0.95
    for n, (name, shape) in enumerate(stages):
        x = n * (w + gap)
        _cell(ax, x, 0, " × ".join(str(s) for s in shape), face=SOFT_BLUE, edge=BLUE, w=w, h=0.6, size=8.5)
        ax.text(x + w / 2, -0.15, f"{int(np.prod(shape)):,} numbers", ha="center", va="top", fontsize=8, color=GRAY)
        if n:
            _arrow(ax, (x - gap + 0.05, 0.3), (x - 0.05, 0.3), color=INK)
            ax.text(x - gap / 2, 0.42, name, ha="center", va="bottom", fontsize=8)
        else:
            ax.text(x + w / 2, 0.7, name, ha="center", va="bottom", fontsize=8.5)
    _frame(ax, -0.2, len(stages) * (w + gap), -0.6, 1.25)
    plt.show()


def learned(model, image):
    """The model's first-layer kernels, and under them the grids they make from one image, after ReLU."""
    import torch
    import torch.nn.functional as F
    params = list(model.parameters())
    weight = next((p for p in params if p.ndim == 4 and p.shape[1] == 1), None)
    if weight is None:
        print("No convolution weight with one input channel in this model.")
        return
    bias = next((p for p in params if p.ndim == 1 and p.shape[0] == weight.shape[0]), None)
    with torch.no_grad():
        grids = torch.relu(F.conv2d(image[None, None], weight, bias, padding=weight.shape[-1] // 2))[0]
    weight, grids = _np(weight), _np(grids)
    count = weight.shape[0]
    fig, axes = plt.subplots(2, count, figsize=(count * 1.0, 2.2))
    lim = abs(weight).max()
    for a, kernel in zip(axes[0], weight):
        a.imshow(kernel[0], cmap="PuOr_r", vmin=-lim, vmax=lim)
    for a, grid in zip(axes[1], grids):
        a.imshow(grid, cmap="gray_r", vmin=0)
    for a in axes.ravel():
        a.set_xticks([])
        a.set_yticks([])
    plt.tight_layout(pad=0.3)
    plt.show()
