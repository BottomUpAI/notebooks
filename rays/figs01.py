"""Pictures for 01-a-line-from-a-parameter.ipynb. Plumbing: nothing here is part of the lesson.

Every function draws one figure from the values the notebook hands it and shows it.
"""
import matplotlib.pyplot as plt
import numpy as np

ORANGE = "#d9822b"
BLUE = "#3b6fb6"
GRAY = "#9aa0a6"
INK = "#222222"


def _np(t):
    if hasattr(t, "detach"):
        t = t.detach().cpu().numpy()
    return np.asarray(t, dtype=float)


def _axes(points, pad=0.8, size=(5.2, 3.6)):
    pts = np.array(points, dtype=float)
    fig, ax = plt.subplots(figsize=size)
    ax.set_xlim(pts[:, 0].min() - pad, pts[:, 0].max() + pad)
    ax.set_ylim(pts[:, 1].min() - pad, pts[:, 1].max() + pad)
    ax.set_aspect("equal")
    ax.grid(color="#eeeeee", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=8, colors=GRAY)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_xlabel("x", fontsize=9, color=GRAY)
    ax.set_ylabel("y", fontsize=9, color=GRAY, rotation=0, labelpad=8)
    return fig, ax


def _dot(ax, p, text, color=INK, dy=0.28):
    ax.plot([p[0]], [p[1]], "o", color=color, markersize=6, zorder=5)
    ax.text(p[0], p[1] + dy, text, ha="center", va="bottom", fontsize=9, color=color, zorder=6)


def _arrow(ax, a, b, color=ORANGE):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=color, linewidth=2.2, shrinkA=0, shrinkB=0), zorder=4)


def line(O, D, us, ray=False):
    """The line through O with step D, a dot at each parameter in `us`, and the step drawn as an arrow from O.

    With ray=True the part behind O (u < 0) is dashed and its dots are gray."""
    O, D = _np(O)[:2], _np(D)[:2]
    us = [float(u) for u in us]
    lo, hi = min(us + [0.0]) - 0.4, max(us + [1.0]) + 0.4
    at = lambda u: O + u * D
    fig, ax = _axes([at(u) for u in us + [lo, hi]])
    if ray:
        ax.plot(*zip(at(lo), at(0)), color=GRAY, linewidth=1.2, linestyle="--", zorder=2)
        ax.plot(*zip(at(0), at(hi)), color=BLUE, linewidth=1.6, zorder=2)
    else:
        ax.plot(*zip(at(lo), at(hi)), color=BLUE, linewidth=1.2, zorder=2)
    _arrow(ax, at(0), at(1))
    mid = at(0.5)
    ax.text(mid[0], mid[1] - 0.32, "D", ha="center", va="top", fontsize=10, color=ORANGE, fontweight="bold")
    for u in us:
        behind = ray and u < 0
        label = f"u = {u:g}" + (" (O)" if u == 0 else "")
        _dot(ax, at(u), label, color=GRAY if behind else INK)
    plt.show()


def segment(L1, L2, vs):
    """The segment from L1 to L2 with a dot at each parameter in `vs`; the line it lies on is drawn faintly."""
    L1, L2 = _np(L1)[:2], _np(L2)[:2]
    vs = [float(v) for v in vs]
    at = lambda v: L1 + v * (L2 - L1)
    lo, hi = min(vs + [0.0]) - 0.25, max(vs + [1.0]) + 0.25
    fig, ax = _axes([at(v) for v in vs + [lo, hi]])
    ax.plot(*zip(at(lo), at(hi)), color=GRAY, linewidth=1.0, linestyle="--", zorder=2)
    ax.plot(*zip(at(0), at(1)), color=BLUE, linewidth=3, solid_capstyle="round", zorder=3)
    for v in vs:
        name = {0.0: " (L1)", 1.0: " (L2)"}.get(v, "")
        _dot(ax, at(v), f"v = {v:g}{name}", color=INK if 0 <= v <= 1 else GRAY)
    plt.show()


def fan(rays, reach=1.5):
    """Rays of shape (n, 2, 3) seen from above the xy plane: each drawn from its origin, `reach` steps along its direction.

    A dot marks where each ray is after one step, and a dashed line marks the screen those dots lie on."""
    rays = _np(rays)
    origins, steps = rays[:, 0, :2], rays[:, 1, :2]
    ends = origins + reach * steps
    marks = origins + steps
    fig, ax = _axes(np.concatenate([origins, ends, marks]), pad=0.5, size=(5.2, 3.8))
    for o, e in zip(origins, ends):
        ax.plot([o[0], e[0]], [o[1], e[1]], color=BLUE, linewidth=1.2, zorder=2)
    moving = np.abs(steps).sum(axis=1) > 0
    if moving.any():
        xs = marks[moving, 0]
        if np.allclose(xs, xs[0]) and len(np.unique(np.round(marks[moving, 1], 6))) > 1:
            lo, hi = ax.get_ylim()
            ax.plot([xs[0], xs[0]], [lo, hi], color=GRAY, linewidth=1.0, linestyle="--", zorder=1)
            ax.text(xs[0], hi, "screen", ha="center", va="bottom", fontsize=8, color=GRAY)
        ax.plot(marks[moving, 0], marks[moving, 1], "o", color=ORANGE, markersize=5, zorder=5)
    ax.plot(origins[:, 0], origins[:, 1], "o", color=INK, markersize=6, zorder=6)
    n = len(rays)
    ax.set_title(f"{n} ray{'s' if n != 1 else ''}", fontsize=9, color=GRAY, loc="left")
    plt.show()
