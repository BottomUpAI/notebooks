"""Pictures for 03-batch-norm-to-resnet.ipynb. Plumbing: nothing here is part of the lesson.

Every function draws one figure from the values the notebook hands it and shows it.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch

from figs01 import BLUE, GRAY, INK, LIGHT, ORANGE, _arrow, _blank, _cell, _np, _num
from figs02 import SOFT_BLUE, SOFT_ORANGE, pipeline  # noqa: F401  (pipeline is used from the notebook)

CHANNEL = [(SOFT_BLUE, BLUE), (SOFT_ORANGE, ORANGE), ("#dcefe2", "#4f9d69"), ("#eadff0", "#8e5ea2")]


def channels(x, stat=None, name="mean"):
    """A batch drawn image by image, each channel in its own color. `stat` is one number per channel to print."""
    x = _np(x)
    n, c, h, w = x.shape
    fig, ax = plt.subplots(figsize=(0.6 * (n * (w + 1)) + 4.2, 0.6 * c * (h + 0.5) + 0.7))
    for ch in range(c):
        face, edge = CHANNEL[ch % len(CHANNEL)]
        y0 = -ch * (h + 0.5)
        for im in range(n):
            x0 = im * (w + 1)
            for r in range(h):
                for col in range(w):
                    _cell(ax, x0 + col, y0 - r - 1, _num(x[im, ch, r, col]), face=face, edge=edge, size=9)
        ax.text(-0.4, y0 - h / 2, f"channel {ch}", ha="right", va="center", fontsize=9, color=edge)
        if stat is not None:
            ax.text(n * (w + 1) - 0.4, y0 - h / 2, f"→  {name} {_num(_np(stat)[ch])}", ha="left", va="center",
                    fontsize=10, color=edge)
    for im in range(n):
        ax.text(im * (w + 1) + w / 2, 0.15, f"image {im}", ha="center", va="bottom", fontsize=9, color=GRAY)
    ax.set_xlim(-2.6, n * (w + 1) + 3.6)
    ax.set_ylim(-c * (h + 0.5) + 0.3, 0.8)
    _blank(ax)
    plt.show()


def before_after(before, after):
    """Each channel's numbers as dots on a line, before and after."""
    before, after = _np(before), _np(after)
    c = before.shape[1]
    fig, ax = plt.subplots(1, 2, figsize=(8.4, 0.5 * c + 1.1))
    for a, values, title in zip(ax, (before, after), ("before", "after")):
        for ch in range(c):
            dots = values[:, ch].ravel()
            a.scatter(dots, np.full(len(dots), -ch), color=CHANNEL[ch % len(CHANNEL)][1], s=40, zorder=3)
        a.set_yticks([-ch for ch in range(c)])
        a.set_yticklabels([f"channel {ch}" for ch in range(c)], fontsize=9)
        a.set_ylim(-c + 0.4, 0.6)
        a.set_title(title, fontsize=10)
        a.axvline(0, color=GRAY, linewidth=0.6)
        a.spines[["top", "right", "left"]].set_visible(False)
        a.tick_params(left=False)
    plt.tight_layout()
    plt.show()


def running(values, target, start=None):
    """A running value step by step, with the value it is heading for."""
    values = _np(values)
    fig, ax = plt.subplots(figsize=(5.4, 2.6))
    ax.plot([0, len(values) - 1], [float(target)] * 2, color=ORANGE, linestyle="--", linewidth=1)
    ax.text(len(values) - 1, float(target), f"  the batches' mean, {_num(target)}", va="center", ha="left", color=ORANGE,
            fontsize=9)
    ax.plot(np.arange(len(values)), values, "o-", color=BLUE, markersize=3)
    ax.set_xlabel("batches seen")
    ax.set_ylabel("running mean")
    ax.set_xlim(-0.5, len(values) * 1.45)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.show()


def bars(labels, values, colors=None, ylabel="", title=""):
    """A few labeled bars."""
    values = [float(v) for v in values]
    colors = colors or [BLUE] * len(values)
    fig, ax = plt.subplots(figsize=(1.5 * len(values) + 1.2, 2.6))
    drawn = ax.bar(range(len(values)), values, color=colors, width=0.6)
    ax.bar_label(drawn, labels=[f"{v:.3f}" for v in values], padding=2, fontsize=9)
    ax.set_xticks(range(len(values)))
    ax.set_xticklabels(labels, fontsize=9)
    ax.axhline(0, color=INK, linewidth=0.5)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=10)
    ax.margins(y=0.2)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.show()


def block(inside=("f",), shortcut=()):
    """A residual block: the main path left to right, and the shortcut over the top.
    `inside` names the layers on the main path; `shortcut` names any layers on the shortcut."""
    w, gap, h = 1.15, 0.45, 0.6
    n = len(inside)
    plus_x = 0.9 + n * (w + gap) + 0.2
    fig, ax = plt.subplots(figsize=(1.1 * (n + 3) + 1.6, 2.5 if shortcut else 2.1))
    ax.text(0, 0.3, "x", ha="center", va="center", fontsize=13, style="italic")
    prev = 0.2
    for i, name in enumerate(inside):
        x = 0.9 + i * (w + gap)
        _arrow(ax, (prev, 0.3), (x - 0.04, 0.3), color=INK)
        _cell(ax, x, 0, name, face=SOFT_BLUE, edge=BLUE, w=w, h=h, size=9)
        prev = x + w + 0.04
    _arrow(ax, (prev, 0.3), (plus_x - 0.27, 0.3), color=INK)
    ax.add_patch(plt.Circle((plus_x, 0.3), 0.25, facecolor="white", edgecolor=ORANGE, linewidth=1.8))
    ax.text(plus_x, 0.3, "+", ha="center", va="center", fontsize=13, color=ORANGE)
    top = 1.45
    ax.plot([0, 0], [0.6, top], color=ORANGE, linewidth=1.8)
    if shortcut:
        total = len(shortcut) * (w + 0.3) - 0.3
        start = plus_x / 2 - total / 2
        ax.plot([0, start], [top, top], color=ORANGE, linewidth=1.8)
        for i, name in enumerate(shortcut):
            x = start + i * (w + 0.3)
            _cell(ax, x, top - h / 2, name, face=SOFT_ORANGE, edge=ORANGE, w=w, h=h, size=8.5)
            if i:
                ax.plot([x - 0.3, x], [top, top], color=ORANGE, linewidth=1.8)
        ax.plot([start + total, plus_x], [top, top], color=ORANGE, linewidth=1.8)
    else:
        ax.plot([0, plus_x], [top, top], color=ORANGE, linewidth=1.8)
        ax.text(plus_x / 2, top + 0.1, "the shortcut: x itself", ha="center", va="bottom", fontsize=9, color=ORANGE)
    _arrow(ax, (plus_x, top), (plus_x, 0.57), color=ORANGE, width=1.8)
    end = plus_x + 0.27
    if len(inside) > 1:
        _arrow(ax, (end, 0.3), (end + 0.4, 0.3), color=INK)
        _cell(ax, end + 0.44, 0, "ReLU", face=SOFT_BLUE, edge=BLUE, w=0.9, h=h, size=9)
        end = end + 0.44 + 0.9 + 0.04
    _arrow(ax, (end, 0.3), (end + 0.5, 0.3), color=INK)
    ax.text(end + 0.6, 0.3, "out", ha="left", va="center", fontsize=11, style="italic")
    ax.set_xlim(-0.4, end + 1.4)
    ax.set_ylim(-0.25, top + 0.6)
    _blank(ax)
    plt.show()


def average(x):
    """Each channel of one image as a grid, and the one number it becomes."""
    x = _np(x)
    c, h, w = x.shape
    fig, ax = plt.subplots(figsize=(0.55 * c * (w + 3.4), 0.55 * h + 0.5))
    for ch in range(c):
        face, edge = CHANNEL[ch % len(CHANNEL)]
        x0 = ch * (w + 3.6)
        for r in range(h):
            for col in range(w):
                _cell(ax, x0 + col, -r - 1, _num(x[ch, r, col]), face=face, edge=edge, size=9)
        _arrow(ax, (x0 + w + 0.2, -h / 2), (x0 + w + 1.0, -h / 2), color=GRAY)
        _cell(ax, x0 + w + 1.2, -h / 2 - 0.5, _num(x[ch].mean()), face="white", edge=edge, weight="bold")
    ax.set_xlim(-0.3, c * (w + 3.6) - 1.0)
    ax.set_ylim(-h - 0.3, 0.3)
    _blank(ax)
    plt.show()
