"""Pictures for 01-modules-to-mlp.ipynb. Plumbing: nothing here is part of the lesson.

Every function draws one figure from the values the notebook hands it and shows it.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, Rectangle

BLUE = "#3b6fb6"
ORANGE = "#d9822b"
RED = "#c0392b"
GRAY = "#9aa0a6"
LIGHT = "#eef1f5"
INK = "#222222"
BATCH_COLORS = ["#3b6fb6", "#d9822b", "#4f9d69", "#8e5ea2", "#c0392b"]


def _np(t):
    """A tensor, list or number as a float numpy array, off the gradient record."""
    if hasattr(t, "detach"):
        t = t.detach().cpu().numpy()
    return np.asarray(t, dtype=float)


def _num(v):
    """A number as short text: 4.5, 11, -1."""
    v = float(v) + 0.0          # −0.0 prints as 0
    v = 0.0 if v == 0 else v
    return f"{v:g}" if abs(v - round(v, 2)) < 1e-6 else f"{v:.2f}"


def _blank(ax):
    ax.set_aspect("equal")
    ax.axis("off")


def _cell(ax, x, y, text="", face="white", edge=GRAY, color=INK, w=1.0, h=1.0, size=10, weight="normal"):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=face, edgecolor=edge, linewidth=1))
    if text != "":
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=color, fontsize=size, fontweight=weight)


def _arrow(ax, start, end, color=INK, width=1.5, style="-|>"):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle=style, mutation_scale=12, color=color, linewidth=width,
                                 shrinkA=0, shrinkB=0))


def relu(xs):
    """The ReLU curve, with each input shown where it started and where it lands."""
    xs = _np(xs)
    lo, hi = min(xs.min(), -1) - 0.5, max(xs.max(), 1) + 0.5
    line = np.linspace(lo, hi, 200)
    fig, ax = plt.subplots(figsize=(4.6, 3))
    ax.plot(line, line, color=GRAY, linestyle=":", linewidth=1, label="the input itself")
    ax.plot(line, np.maximum(line, 0), color=BLUE, linewidth=2, label="ReLU")
    for x in xs:
        if x < 0:
            ax.plot([x], [x], "o", markerfacecolor="white", markeredgecolor=GRAY)
            _arrow(ax, (x, x), (x, -0.06), color=ORANGE)
        ax.plot([x], [max(x, 0)], "o", color=ORANGE)
    ax.axhline(0, color=INK, linewidth=0.5)
    ax.axvline(0, color=INK, linewidth=0.5)
    ax.set_xlabel("number in")
    ax.set_ylabel("number out")
    ax.legend(frameon=False, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    plt.show()


def affine(W, x, b, rows=None):
    """W with the inputs above its columns, then + b = outputs. `rows` are the outputs worked so far."""
    W, x, b = _np(W), _np(x), _np(b)
    m, n = W.shape
    rows = list(range(m)) if rows is None else list(rows)
    out = W @ x + b
    fig, ax = plt.subplots(figsize=(1.0 * (n + 5.4), 0.62 * (m + 2.2)))
    top = m + 0.6
    for j in range(n):
        _cell(ax, j, top, _num(x[j]), face=LIGHT)
    ax.text(-0.3, top + 0.5, "x", ha="right", va="center", fontsize=11, style="italic")
    ax.text(-0.3, m / 2, "W", ha="right", va="center", fontsize=11, style="italic")
    for i in range(m):
        y = m - 1 - i
        lit = i in rows
        for j in range(n):
            _cell(ax, j, y, _num(W[i, j]), face="#fbe9d3" if lit else "white", edge=ORANGE if lit else GRAY)
        ax.text(n + 0.45, y + 0.5, "+", ha="center", va="center", fontsize=12)
        _cell(ax, n + 0.9, y, _num(b[i]), face="#fbe9d3" if lit else "white", edge=ORANGE if lit else GRAY)
        ax.text(n + 2.35, y + 0.5, "=", ha="center", va="center", fontsize=12)
        _cell(ax, n + 2.8, y, _num(out[i]) if lit else "", face="#dbe7f6" if lit else "white",
              edge=BLUE if lit else GRAY, weight="bold" if lit else "normal")
    ax.text(n + 1.4, m + 0.25, "b", ha="center", va="bottom", fontsize=11, style="italic")
    ax.text(n + 3.3, m + 0.25, "out", ha="center", va="bottom", fontsize=11, style="italic")
    ax.set_xlim(-1, n + 4.2)
    ax.set_ylim(-0.2, top + 1.2)
    _blank(ax)
    plt.show()


def matmul_shapes(products):
    """Each product as two rectangles drawn to shape. `products` is a list of
    (left name, left shape, right name, right shape). The two sizes that meet are marked."""
    fig, axes = plt.subplots(len(products), 1, figsize=(6.4, 1.9 * len(products)))
    axes = np.atleast_1d(axes)
    u = 0.5
    for ax, (ln, (lr, lc), rn, (rr, rc)) in zip(axes, products):
        ok = lc == rr
        mark = BLUE if ok else RED
        base = 0
        ax.add_patch(Rectangle((0, base), lc * u, lr * u, facecolor=LIGHT, edgecolor=INK))
        ax.text(lc * u / 2, lr * u / 2, ln, ha="center", va="center", fontsize=11)
        ax.text(lc * u / 2, lr * u + 0.12, str(lc), ha="center", va="bottom", color=mark, fontweight="bold")
        ax.text(-0.12, lr * u / 2, str(lr), ha="right", va="center", color=INK)
        x0 = lc * u + 1.5
        ax.text(lc * u + 0.55, lr * u / 2, "@", ha="center", va="center", fontsize=12)
        ax.add_patch(Rectangle((x0, base), rc * u, rr * u, facecolor=LIGHT, edgecolor=INK))
        ax.text(x0 + rc * u / 2, rr * u / 2, rn, ha="center", va="center", fontsize=11)
        ax.text(x0 - 0.12, rr * u / 2, str(rr), ha="right", va="center", color=mark, fontweight="bold")
        ax.text(x0 + rc * u / 2, rr * u + 0.12, str(rc), ha="center", va="bottom", color=INK)
        x1 = x0 + rc * u + 0.5
        if ok:
            ax.text(x1, max(lr, rr) * u / 2, "=", ha="center", va="center", fontsize=12)
            ax.add_patch(Rectangle((x1 + 0.5, base), rc * u, lr * u, facecolor="#dbe7f6", edgecolor=BLUE))
            ax.text(x1 + 0.5 + rc * u / 2, lr * u + 0.12, str(rc), ha="center", va="bottom")
            ax.text(x1 + 0.38, lr * u / 2, str(lr), ha="right", va="center")
            ax.text(x1 + 0.5 + rc * u + 0.4, lr * u / 2, f"{lc} meets {rr}", ha="left", va="center", color=BLUE)
        else:
            ax.text(x1, max(lr, rr) * u / 2, f"{lc} meets {rr}: no product", ha="left", va="center", color=RED)
        ax.set_xlim(-0.6, 9.5)
        ax.set_ylim(-0.2, max(lr, rr) * u + 0.6)
        _blank(ax)
    plt.show()


def stretch(r, k):
    """The same few numbers on three number lines: as drawn, doubled and shifted, then scaled by k."""
    r = _np(r)
    lines = [("torch.rand", r, (0, 1)), ("× 2 − 1", r * 2 - 1, (-1, 1)), (f"× {_num(k)}", (r * 2 - 1) * k, (-k, k))]
    fig, ax = plt.subplots(figsize=(6.4, 2.4))
    colors = [BATCH_COLORS[i % len(BATCH_COLORS)] for i in range(len(r))]
    for row, (name, values, (lo, hi)) in enumerate(lines):
        y = -row
        ax.plot([-1.05, 1.05], [y, y], color=LIGHT, linewidth=1)
        ax.plot([lo, hi], [y, y], color=INK, linewidth=2, solid_capstyle="butt")
        for end in (lo, hi):
            ax.plot([end, end], [y - 0.12, y + 0.12], color=INK, linewidth=1)
            ax.text(end, y - 0.2, _num(end), ha="center", va="top", fontsize=8, color=GRAY)
        ax.scatter(values, [y] * len(values), c=colors, zorder=3, s=36)
        ax.text(-1.2, y, name, ha="right", va="center", fontsize=10)
        if row:
            for before, after, c in zip(lines[row - 1][1], values, colors):
                ax.plot([before, after], [y + 1 - 0.08, y + 0.08], color=c, linewidth=0.8, alpha=0.6)
    ax.set_xlim(-1.9, 1.15)
    ax.set_ylim(-2.5, 0.4)
    ax.axis("off")
    plt.show()


def spread(u, k):
    """How the drawn numbers are spread, with the two bounds marked."""
    u = _np(u).ravel()
    fig, ax = plt.subplots(figsize=(5, 2.4))
    ax.hist(u, bins=20, color=BLUE, alpha=0.85)
    for bound in (-k, k):
        ax.axvline(bound, color=ORANGE, linestyle="--")
        ax.text(bound, ax.get_ylim()[1], _num(bound), ha="center", va="bottom", color=ORANGE)
    ax.set_xlabel("value")
    ax.set_ylabel("how many")
    ax.set_xlim(-1.6 * k, 1.6 * k)
    ax.spines[["top", "right"]].set_visible(False)
    plt.show()


def flatten(n=2, rows=3, cols=4):
    """n small grids on the left; on the right each one laid out as a single row, colored by the row it came from."""
    shades = ["#dbe7f6", "#fbe9d3", "#dcefe2", "#eadff0"]
    fig, ax = plt.subplots(figsize=(8.4, 0.5 * (n * (rows + 1)) + 0.4))
    u = 0.6
    right = cols * u + 1.6
    for item in range(n):
        y_top = -(item * (rows + 1)) * u
        for r in range(rows):
            for c in range(cols):
                value = r * cols + c
                _cell(ax, c * u, y_top - (r + 1) * u, str(value), face=shades[r % len(shades)], w=u, h=u, size=8)
                _cell(ax, right + value * u, y_top - (rows / 2 + 0.5) * u, str(value), face=shades[r % len(shades)],
                      w=u, h=u, size=8)
        _arrow(ax, (cols * u + 0.3, y_top - rows * u / 2), (right - 0.3, y_top - rows * u / 2), color=GRAY)
        ax.text(-0.3, y_top - rows * u / 2, f"item {item}", ha="right", va="center", fontsize=9, color=GRAY)
    ax.text(cols * u / 2, 0.15, f"({n}, {rows}, {cols})", ha="center", va="bottom")
    ax.text(right + rows * cols * u / 2, 0.15, f"({n}, {rows * cols})", ha="center", va="bottom")
    ax.set_xlim(-1.4, right + rows * cols * u + 0.2)
    ax.set_ylim(-(n * (rows + 1) - 1) * u - 0.2, 0.7)
    _blank(ax)
    plt.show()


def forward_pass(image, before_relu, hidden, logits):
    """One image through two layers: the image, the middle numbers before and after ReLU, and the logits."""
    image, before_relu, hidden, logits = _np(image), _np(before_relu), _np(hidden), _np(logits)
    fig, ax = plt.subplots(1, 4, figsize=(11, 2.3), gridspec_kw={"width_ratios": [1, 2, 2, 1.3]})
    ax[0].imshow(image, cmap="gray_r")
    ax[0].set_title(f"image: {image.size} numbers", fontsize=10)
    ax[0].axis("off")
    spots = np.arange(len(hidden))
    lim = max(abs(before_relu).max(), 1e-6) * 1.1
    ax[1].bar(spots, before_relu, color=[ORANGE if v < 0 else BLUE for v in before_relu])
    ax[1].set_title(f"after the first layer: {len(hidden)}", fontsize=10)
    ax[2].bar(spots, hidden, color=BLUE)
    ax[2].set_title("after ReLU: negatives are 0", fontsize=10)
    for a in ax[1:3]:
        a.set_ylim(-lim, lim)
        a.axhline(0, color=INK, linewidth=0.5)
        a.set_xticks([])
    top = int(logits.argmax())
    ax[3].bar(np.arange(len(logits)), logits, color=[ORANGE if i == top else GRAY for i in range(len(logits))])
    ax[3].set_title(f"logits: {len(logits)}", fontsize=10)
    ax[3].set_xticks(np.arange(len(logits)))
    ax[3].axhline(0, color=INK, linewidth=0.5)
    for a in ax[1:]:
        a.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.show()


def softmax_steps(row):
    """Three bar charts: the logits, e to each, and each divided by the total."""
    row = _np(row)
    e = np.exp(row)
    p = e / e.sum()
    spots = np.arange(len(row))
    fig, ax = plt.subplots(1, 3, figsize=(8.4, 2.4))
    for a, values, title in zip(ax, (row, e, p), ("logits", "e to each", "divided by the total")):
        bars = a.bar(spots, values, color=BLUE, width=0.6)
        a.bar_label(bars, labels=[f"{v:.2f}" for v in values], padding=2, fontsize=9)
        a.set_title(title, fontsize=10)
        a.set_xticks(spots)
        a.set_xticklabels([f"class {i}" for i in spots], fontsize=8)
        a.set_ylim(0, max(values) * 1.25)
        a.spines[["top", "right"]].set_visible(False)
    ax[2].set_ylim(0, 1)
    plt.tight_layout()
    plt.show()


def minus_log(probabilities):
    """The curve of −log(p), with the given probabilities marked on it."""
    probabilities = _np(probabilities).ravel()
    line = np.linspace(0.02, 1, 300)
    fig, ax = plt.subplots(figsize=(4.8, 2.8))
    ax.plot(line, -np.log(line), color=BLUE, linewidth=2)
    for p in probabilities:
        loss = -np.log(p)
        ax.plot([p, p], [0, loss], color=GRAY, linestyle=":", linewidth=1)
        ax.plot([0, p], [loss, loss], color=GRAY, linestyle=":", linewidth=1)
        ax.plot([p], [loss], "o", color=ORANGE)
        ax.annotate(f"p = {p:.2f}, loss = {loss:.2f}", (p, loss), textcoords="offset points", xytext=(8, 6),
                    fontsize=9)
    ax.set_xlabel("probability given to the right answer")
    ax.set_ylabel("loss")
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 4)
    ax.spines[["top", "right"]].set_visible(False)
    plt.show()


def valley(w, grad, lr=None):
    """The loss (3·w₀ + 5·w₁)² as a map, with the point w and its gradient.
    With `lr`, also the gradient step from w, drawn to scale."""
    w, grad = _np(w), _np(grad)
    shown = 0.01                                    # the gradient arrow is drawn at 1/100 of its length
    g0, g1 = np.meshgrid(np.linspace(-1.2, 2.6, 200), np.linspace(-0.8, 3.7, 200))
    loss = (3 * g0 + 5 * g1) ** 2
    fig, ax = plt.subplots(figsize=(4.8, 4.8))
    levels = [1, 17.3, 60, 169, 330]
    lines = ax.contour(g0, g1, loss, levels=levels, colors=GRAY, linewidths=0.8)
    ax.clabel(lines, fmt=lambda v: f"{v:g}", fontsize=7)
    floor = np.array([-1.2, 2.6])
    ax.plot(floor, -3 * floor / 5, color=INK, linewidth=1, linestyle="--")
    ax.text(1.55, -0.72, "loss 0", fontsize=8, rotation=-31, ha="center")
    _arrow(ax, tuple(w), tuple(w + shown * grad), color=GRAY if lr else ORANGE, width=2)
    ax.text(*(w + shown * grad / 2 + [0.12, -0.08]), "gradient\n(drawn at 1/100)", fontsize=8, va="top",
            color=GRAY if lr else ORANGE, backgroundcolor="white")
    ax.plot(*w, "o", color=INK)
    ax.text(w[0] - 0.1, w[1] + 0.05, f"w = ({_num(w[0])}, {_num(w[1])})", fontsize=9, ha="right", va="bottom")
    if lr:
        new = w - lr * grad
        _arrow(ax, tuple(w), tuple(new), color=ORANGE, width=2)
        ax.plot(*new, "o", color=ORANGE)
        ax.text(new[0] - 0.1, new[1], f"({_num(new[0])}, {_num(new[1])})", fontsize=9, ha="right", va="center",
                color=ORANGE)
        mid = (w + new) / 2
        ax.text(mid[0] - 0.1, mid[1] + 0.05, f"− {_num(lr)} × gradient", fontsize=8, ha="right", color=ORANGE)
    ax.set_xlabel("w₀")
    ax.set_ylabel("w₁")
    ax.set_xlim(-1.2, 2.6)
    ax.set_ylim(-0.8, 3.7)
    ax.set_aspect("equal")
    plt.show()


def batch_strip(n, size):
    """n items in a row, colored by the batch each falls in."""
    fig, ax = plt.subplots(figsize=(0.55 * n + 0.6, 1.2))
    for i in range(n):
        batch = i // size
        _cell(ax, i, 0, str(i), face=BATCH_COLORS[batch % len(BATCH_COLORS)], edge="white", color="white")
    for batch, start in enumerate(range(0, n, size)):
        stop = min(start + size, n)
        ax.text((start + stop) / 2, 1.15, f"batch {batch}", ha="center", va="bottom", fontsize=9,
                color=BATCH_COLORS[batch % len(BATCH_COLORS)])
        ax.text((start + stop) / 2, -0.15, f"[{start}:{start + size}]", ha="center", va="top", fontsize=8, color=GRAY)
    ax.set_xlim(-0.2, n + 0.2)
    ax.set_ylim(-0.7, 1.7)
    _blank(ax)
    plt.show()


def training_step():
    """The five parts of one training step, in order, with what each one leaves behind."""
    parts = [("forward", "logits"), ("loss", "one number"), ("clear", "every .grad\nis None"),
             ("backward", "every .grad\nis filled"), ("step", "every parameter\nhas moved")]
    fig, ax = plt.subplots(figsize=(9.6, 1.9))
    w, gap = 1.5, 0.55
    for i, (name, leaves) in enumerate(parts):
        x = i * (w + gap)
        _cell(ax, x, 0, name, face="#dbe7f6", edge=BLUE, w=w, h=0.7, size=11)
        ax.text(x + w / 2, -0.15, leaves, ha="center", va="top", fontsize=8.5, color=GRAY)
        ax.text(x + w / 2, 0.8, str(i + 1), ha="center", va="bottom", fontsize=9, color=BLUE)
        if i:
            _arrow(ax, (x - gap + 0.06, 0.35), (x - 0.06, 0.35), color=INK)
    ax.text(-0.25, 0.35, "one\nbatch", ha="right", va="center", fontsize=9)
    ax.set_xlim(-1.1, len(parts) * (w + gap))
    ax.set_ylim(-1.0, 1.15)
    _blank(ax)
    plt.show()


def training_loop(epochs=3, batches=6):
    """Epochs as rows and batches as columns: one training step per cell, one mean loss per row."""
    fig, ax = plt.subplots(figsize=(8.6, 0.55 * epochs + 1.0))
    for e in range(epochs):
        y = -e * 0.8
        for b in range(batches):
            last = b == batches - 1
            x = b + (0.8 if last else 0)
            _cell(ax, x, y, "step", face=BATCH_COLORS[min(b, len(BATCH_COLORS) - 1)] if not last else GRAY,
                  edge="white", color="white", w=0.94, h=0.6, size=8)
        ax.text(batches - 1 + 0.4, y + 0.3, "…", ha="center", va="center", fontsize=12, color=GRAY)
        ax.text(-0.25, y + 0.3, f"epoch {e}", ha="right", va="center", fontsize=9)
        _arrow(ax, (batches + 0.95, y + 0.3), (batches + 1.6, y + 0.3), color=INK)
        ax.text(batches + 1.75, y + 0.3, f"mean of the row's losses  →  history[{e}]", ha="left", va="center",
                fontsize=9)
    for b in range(batches - 1):
        ax.text(b + 0.47, 0.75, "batch 0" if b == 0 else str(b), ha="center", va="bottom", fontsize=8, color=GRAY)
    ax.text(batches + 0.27, 0.75, "last", ha="center", va="bottom", fontsize=8, color=GRAY)
    ax.set_xlim(-1.4, batches + 6.8)
    ax.set_ylim(-(epochs - 1) * 0.8 - 0.2, 1.15)
    _blank(ax)
    plt.show()


def first_layer(model, side=28, count=16):
    """Rows of the model's first weight, each drawn as a side × side picture: orange where the weight is
    positive, purple where it is negative."""
    weight = next((p for p in model.parameters() if p.ndim == 2 and p.shape[1] == side * side), None)
    if weight is None:
        print(f"No weight with {side * side} inputs in this model.")
        return
    weight = _np(weight)[:count]
    cols = 8
    rows = -(-len(weight) // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 1.05, rows * 1.1))
    lim = abs(weight).max()
    for a, row in zip(np.ravel(axes), weight):
        a.imshow(row.reshape(side, side), cmap="PuOr_r", vmin=-lim, vmax=lim)
    for a in np.ravel(axes):
        a.axis("off")
    plt.tight_layout(pad=0.3)
    plt.show()
