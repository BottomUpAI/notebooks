"""The NumPy counterparts of what notebook 02 builds, for its checks and the later notebooks to compare against.

    from shaders02 import upward, smoothstep, line, plot, graph, values
"""
import numpy as np

from shaders00 import grid, mix

ORANGE = (1.0, 0.6, 0.1)


def upward(height, width):
    """Every pixel's u and h: u from 0 to 1 across, h from 0 at the bottom edge to 1 at the top."""
    u, v = grid(height, width)
    return u, 1 - v


def smoothstep(low, high, x):
    """0 below low, 1 above high, and a smooth climb between."""
    t = np.clip((np.asarray(x, dtype=float) - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def line(h, f, half=0.02):
    """1 where the height is within `half` of f, 0 elsewhere: the hard line of section 4."""
    return np.where(np.abs(h - f) < half, 1.0, 0.0)


def plot(h, f, half=0.02):
    """1 where the height is f, falling smoothly to 0 at `half` above and below: the soft line of section 7."""
    return smoothstep(f - half, f, h) - smoothstep(f, f + half, h)


def graph(h, f, soft=True):
    """The graph picture of f: f as a gray, with an orange line along it."""
    f = np.broadcast_to(np.asarray(f, dtype=float), np.shape(h))
    gray = np.clip(np.stack([f, f, f], axis=-1), 0, 1)
    return mix(gray, ORANGE, (plot if soft else line)(h, f))


GRAPH_PICTURE = "mix(vec3f(f), orange, plot(h, f))"


def values(code, width, time=0.0):
    """The gray of each column of a graph-picture shader, with the line left off: the function's own numbers."""
    from gpu import render

    if GRAPH_PICTURE not in code:
        raise ValueError(f"values() reads a graph-picture shader: one that returns {GRAPH_PICTURE}")
    return render(code.replace(GRAPH_PICTURE, "vec3f(f)"), 1, width, time=time)[0, :, 0]
