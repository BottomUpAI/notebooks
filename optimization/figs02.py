"""Pictures for 02-rmsprop-to-adamw.ipynb. Plumbing: nothing here is part of the lesson.

Every function draws one figure from the values the notebook hands it and shows it.
"""
import matplotlib.pyplot as plt
import numpy as np

from figs01 import BLUE, COLORS, GRAY, INK, ORANGE, _np, _num, bars, curves, smooth, surface  # noqa: F401


def sizes(names, panels, titles):
    """The same coordinates in several panels of bars, one panel for each stage of a calculation."""
    fig, axes = plt.subplots(1, len(panels), figsize=(3.1 * len(panels), 2.6))
    for ax, values, title in zip(np.atleast_1d(axes), panels, titles):
        values = _np(values)
        drawn = ax.bar(range(len(values)), values, color=[COLORS[i % len(COLORS)] for i in range(len(values))], width=0.6)
        ax.bar_label(drawn, labels=[f"{v:g}" for v in values], padding=2, fontsize=9)
        ax.set_xticks(range(len(values)))
        ax.set_xticklabels(names, fontsize=9)
        ax.axhline(0, color=INK, linewidth=0.5)
        ax.set_title(title, fontsize=10)
        ax.margins(y=0.25)
        ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.show()
