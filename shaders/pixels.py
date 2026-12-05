"""Plumbing for the shader notebooks: drawing a picture.

    from pixels import show
    show(picture)

A picture is an array of shape (rows, columns, 3) holding colors from 0 to 1.
"""
import matplotlib.pyplot as plt
import numpy as np


def show(picture, title=None):
    """Draw a picture. Small pictures get a line around every pixel and a label on every row and column."""
    picture = np.asarray(picture, dtype=float)
    height, width = picture.shape[:2]
    small = max(height, width) <= 16
    size = (0.7 * width + 0.8, 0.7 * height + 0.8) if small else (6, 6 * height / width)
    fig, ax = plt.subplots(figsize=size)
    ax.imshow(picture, interpolation="nearest")
    if small:
        ax.set_xticks(range(width))
        ax.set_yticks(range(height))
        ax.set_xticks(np.arange(width + 1) - 0.5, minor=True)
        ax.set_yticks(np.arange(height + 1) - 0.5, minor=True)
        ax.grid(which="minor", color="gray", linewidth=0.5)
        ax.tick_params(which="minor", length=0)
    ax.set_xlabel("col")
    ax.set_ylabel("row")
    if title:
        ax.set_title(title)
    plt.show()


def differing(a, b):
    """How many pixels of two pictures differ by more than one of the GPU's 256 color levels."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return int((np.abs(a - b).max(axis=-1) > 1 / 255).sum())
