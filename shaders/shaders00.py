"""The NumPy functions that notebook 00 builds, for the later notebooks to compare against.

    from shaders00 import grid, centered, rgb, step, mix, inside_circle
"""
import numpy as np


def grid(height, width):
    """Every pixel's u and v: 0 to 1 across and down, measured to pixel centers."""
    u = (np.arange(width) + 0.5) / width
    v = (np.arange(height) + 0.5) / height
    return np.meshgrid(u, v)


def centered(height, width):
    """Every pixel's x and y: from the middle of the picture, in units of its height."""
    x = (np.arange(width) + 0.5 - width / 2) / height
    y = (np.arange(height) + 0.5 - height / 2) / height
    return np.meshgrid(x, y)


def rgb(r, g, b):
    """Stack three grids, or plain numbers, into a picture."""
    r, g, b = np.broadcast_arrays(r, g, b)
    return np.stack([r, g, b], axis=-1).astype(float)


def step(edge, x):
    """0 below the edge, 1 from the edge onward."""
    return np.where(x < edge, 0.0, 1.0)


def mix(a, b, t):
    """Color a where t is 0, color b where t is 1."""
    t = np.asarray(t)[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def inside_circle(x, y, cx, cy, radius):
    """1 inside the circle, 0 outside."""
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
    return 1 - step(radius, d)
