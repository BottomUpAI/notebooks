"""Pictures for 02-where-two-lines-meet.ipynb. Plumbing: nothing here is part of the lesson.

Every function draws one figure from the values the notebook hands it and shows it.
"""
import matplotlib.pyplot as plt
import numpy as np

from figs01 import BLUE, GRAY, INK, ORANGE, _axes, _dot, _np


def meet(O, D, L1, L2):
    """The ray from O along D (dashed behind O), the segment from L1 to L2 (the rest of its line faint),
    and the point where the two lines meet, labeled with its u and v. Parallel lines get no point."""
    O, D, L1, L2 = (_np(p)[:2] for p in (O, D, L1, L2))
    A = np.stack([D, L1 - L2], axis=-1)
    det = np.linalg.det(A)
    u = v = None
    if abs(det) > 1e-9:
        u, v = np.linalg.solve(A, L1 - O)
    hi = max(2.0, (u or 0) + 0.8)
    ray = lambda s: O + s * D
    seg = lambda s: L1 + s * (L2 - L1)
    vlo, vhi = min(-0.3, (v if v is not None else 0) - 0.3), max(1.3, (v if v is not None else 1) + 0.3)
    fig, ax = _axes([ray(-0.6), ray(hi), seg(vlo), seg(vhi), L1, L2], pad=0.6)
    ax.plot(*zip(ray(-0.6), ray(0)), color=GRAY, linewidth=1.0, linestyle="--", zorder=2)
    ax.plot(*zip(ray(0), ray(hi)), color=ORANGE, linewidth=1.8, zorder=3)
    ax.plot(*zip(seg(vlo), seg(vhi)), color=GRAY, linewidth=1.0, linestyle="--", zorder=2)
    ax.plot(*zip(L1, L2), color=BLUE, linewidth=3, solid_capstyle="round", zorder=3)
    _dot(ax, O, "O", color=ORANGE)
    _dot(ax, L1, "L1", color=BLUE)
    _dot(ax, L2, "L2", color=BLUE)
    if u is None:
        ax.set_title("parallel: the lines never meet", fontsize=9, color=GRAY, loc="left")
    else:
        hit = u >= 0 and 0 <= v <= 1
        at, color = ray(u), INK if hit else GRAY
        _dot(ax, at, "", color=color)
        ax.text(at[0] + 0.25, at[1] - 0.15, f"u = {u:.3g}, v = {v:.3g}", ha="left", va="top", fontsize=9, color=color,
                zorder=6, bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
        ax.set_title("a hit" if hit else "the lines meet, but not on both pieces", fontsize=9, color=GRAY, loc="left")
    plt.show()
