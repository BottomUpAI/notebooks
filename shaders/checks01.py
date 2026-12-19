"""Checks for the exercises in 01-one-pixel-at-a-time.

    import checks01 as check
    check.ex3(0.9, 0.0025)

Each check works the answer out afresh, so it doesn't depend on what the notebook has run.
A check prints one line and never raises, so "Run All" still gets to the end.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: each checked answer is one line in the private run log)

# A name for each exercise these checks cover, by number. A name never changes once chosen;
# the notebook goes on calling checks by number.
EXERCISES = {
    1: "one-blue-pixel", 2: "green-down", 3: "u-of-column", 4: "v-of-row", 5: "u-v-at-pixel",
    6: "blue-is-v", 7: "red-at-pixel", 8: "red-green-at-pixel", 9: "white-band-count",
    10: "distances", 11: "disc-size", 12: "circle-count", 13: "mix-quarter",
    14: "moved-circle-count", 15: "three-circles-count", 16: "small-grid-circle-count",
    18: "ring-count", 19: "row-of-circles-count",
}


def _grid(height, width):
    u = (np.arange(width) + 0.5) / width
    v = (np.arange(height) + 0.5) / height
    return np.meshgrid(u, v)


def _centered(height, width):
    x = (np.arange(width) + 0.5 - width / 2) / height
    y = (np.arange(height) + 0.5 - height / 2) / height
    return np.meshgrid(x, y)


def _inside(x, y, cx, cy, radius):
    return np.sqrt((x - cx) ** 2 + (y - cy) ** 2) < radius


def _blank(n, *answers):
    if any(a is ... for a in answers):
        print(f"Exercise {n}: put your answer in place of the ...")
        return True
    return False


def _say(n, ok, hint):
    print(f"Exercise {n}: correct." if ok else f"Exercise {n}: not yet. {hint}")
    lesson.table_run(__file__, EXERCISES, n, ok)


def _same(a, b):
    try:
        a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        return a.shape == b.shape and bool(np.allclose(a, b, atol=1e-6))
    except (TypeError, ValueError):
        return False


def _close_count(a, b):
    """Counts of pixels inside a shape: pixels that sit exactly on the edge may fall either way."""
    try:
        return abs(float(a) - float(b)) <= 0.005 * float(b)
    except (TypeError, ValueError):
        return False


def ex1(picture=...):
    """2 tall, 3 wide, black, top-right pixel blue."""
    if _blank(1, picture):
        return
    want = np.zeros((2, 3, 3))
    want[0, 2] = (0, 0, 1)
    _say(1, _same(picture, want), "The shape is (2, 3, 3), and the top-right pixel is row 0, column 2.")


def ex2(picture=...):
    """green_down painted 3 tall and 5 wide."""
    if _blank(2, picture):
        return
    want = np.zeros((3, 5, 3))
    want[:, :, 1] = (np.arange(3) / 2)[:, None]
    _say(2, _same(picture, want), "Green is the middle of the three numbers, and it should be 0, 0.5 and 1 down the rows.")


def ex3(first=..., second=...):
    """u for column 4 of 5, and for column 0 of 200."""
    if _blank(3, first, second):
        return
    ok = _same(first, (4 + 0.5) / 5) and _same(second, (0 + 0.5) / 200)
    _say(3, ok, "u = (col + 0.5) / width, with the width of that picture.")


def ex4(first=..., second=...):
    """v for row 0 of 3, and for row 119 of 120."""
    if _blank(4, first, second):
        return
    ok = _same(first, (0 + 0.5) / 3) and _same(second, (119 + 0.5) / 120)
    _say(4, ok, "v = (row + 0.5) / height, with the height of that picture.")


def ex5(u=..., v=...):
    """u and v at row 1, column 3 of the grids 2 tall and 4 wide."""
    if _blank(5, u, v):
        return
    gu, gv = _grid(2, 4)
    _say(5, _same(u, gu[1, 3]) and _same(v, gv[1, 3]), "grid(2, 4) returns the u grid and then the v grid. Index each with [1, 3].")


def ex6(picture=...):
    """Blue is v on the 3 by 5 grid."""
    if _blank(6, picture):
        return
    _, v = _grid(3, 5)
    want = np.zeros((3, 5, 3))
    want[:, :, 2] = v
    _say(6, _same(picture, want), "rgb(0, 0, v) puts v in the third place.")


def ex7(red=...):
    """The red at row 0, column 99 of red_across, 60 tall and 100 wide."""
    if _blank(7, red):
        return
    _say(7, _same(red, _grid(60, 100)[0][0, 99]), "The red is u, and u = (col + 0.5) / width.")


def ex8(color=...):
    """red_green at row 30, column 150 of 120 by 200."""
    if _blank(8, color):
        return
    want = ((150 + 0.5) / 200, (30 + 0.5) / 120, 0)
    _say(8, _same(color, want), "u comes from the column and the width, v from the row and the height. Mind the 0.5.")


def ex9(count=...):
    """White pixels where v is at least 0.25, at 120 by 200."""
    if _blank(9, count):
        return
    _, v = _grid(120, 200)
    _say(9, _same(count, (v >= 0.25).sum()), "step(0.25, v) is 1 on each white pixel, so its sum counts them.")


def ex10(distances=...):
    """Distances from (0, 0) on the 3 by 5 grid."""
    if _blank(10, distances):
        return
    u, v = _grid(3, 5)
    _say(10, _same(distances, np.sqrt(u**2 + v**2)), "Pass the whole 3 by 5 grid of distances. From (0, 0) the distance is sqrt(u**2 + v**2).")


def ex11(wide=..., tall=...):
    """Pixels wide and tall of the u, v disc with 0.25 in place of 0.3, at 120 by 200."""
    if _blank(11, wide, tall):
        return
    u, v = _grid(120, 200)
    inside = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) < 0.25
    ok = _same(wide, inside[60].sum()) and _same(tall, inside[:, 100].sum())
    _say(11, ok, "Across, 0.25 is a quarter of 200 pixels. Down, it is a quarter of 120. The shape reaches that far on both sides.")


def ex12(count=...):
    """Pixels inside a circle of radius 0.5 around the middle, at 120 by 200."""
    if _blank(12, count):
        return
    x, y = _centered(120, 200)
    _say(12, _close_count(count, _inside(x, y, 0, 0, 0.5).sum()), "Use the x and y from centered(120, 200), and count the pixels where the distance is below 0.5.")


def ex13(color=...):
    """A quarter of the way from navy to orange."""
    if _blank(13, color):
        return
    navy, orange = np.array([0.1, 0.1, 0.3]), np.array([1.0, 0.6, 0.1])
    _say(13, _same(color, navy * 0.75 + orange * 0.25), "mix(a, b, t) starts at a. A quarter of the way is t = 0.25.")


def ex14(count=...):
    """Pixels inside a circle of radius 0.25 at (-0.4, 0.1), at 120 by 200."""
    if _blank(14, count):
        return
    x, y = _centered(120, 200)
    _say(14, _close_count(count, _inside(x, y, -0.4, 0.1, 0.25).sum()), "inside_circle(x, y, -0.4, 0.1, 0.25), then its sum.")


def ex15(count=...):
    """Pixels inside at least one of three circles."""
    if _blank(15, count):
        return
    x, y = _centered(120, 200)
    any_of = _inside(x, y, -0.15, 0, 0.3) | _inside(x, y, 0.15, 0, 0.3) | _inside(x, y, 0, -0.3, 0.15)
    _say(15, _close_count(count, any_of.sum()), "np.maximum takes two grids at a time: np.maximum(np.maximum(a, b), c).")


def ex16(count=...):
    """Pixels of the 3 by 5 picture inside a circle of radius 0.25 at (0.167, 0.167)."""
    if _blank(16, count):
        return
    x, y = _centered(3, 5)
    _say(16, _same(count, _inside(x, y, 0.167, 0.167, 0.25).sum()), "Use small_x and small_y, and count the pixels inside.")


def ex18(count=...):
    """Pixels in the ring between radius 0.3 and radius 0.4."""
    if _blank(18, count):
        return
    x, y = _centered(120, 200)
    ring = _inside(x, y, 0, 0, 0.4) & ~_inside(x, y, 0, 0, 0.3)
    _say(18, _close_count(count, ring.sum()), "Inside the large circle minus inside the small one.")


def ex19(count=...):
    """Pixels inside a row of five circles."""
    if _blank(19, count):
        return
    x, y = _centered(120, 200)
    row = np.zeros_like(x, dtype=bool)
    for cx in (-0.6, -0.3, 0.0, 0.3, 0.6):
        row |= _inside(x, y, cx, 0, 0.1)
    _say(19, _close_count(count, row.sum()), "Start from a grid of zeros and take np.maximum with each circle in turn.")
