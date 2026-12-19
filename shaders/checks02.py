"""Checks for the exercises in 02-the-same-shaders-in-wgsl.

    import checks02 as check
    check.ex1(teal_wgsl)

Each check runs your WGSL on the GPU and compares the picture with one worked out in NumPy.
A check prints one line and never raises, so "Run All" still gets to the end.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: each checked answer is one line in the private run log)

from gpu import render
from shaders01 import centered, grid, inside_circle, mix, rgb, step

# A name for each exercise these checks cover, by number. A name never changes once chosen;
# the notebook goes on calling checks by number.
EXERCISES = {
    1: "teal", 2: "repaired", 3: "green-down", 4: "blue-is-v", 5: "white-band", 6: "distance-gray",
    7: "circle", 8: "navy-circle", 9: "moved-circle", 10: "three-circles",
    11: "two-circles-vectors", 12: "small-grid-circle-count", 13: "pulsing-circle", 14: "ring",
    15: "row-of-circles",
}

NAVY, ORANGE = (0.1, 0.1, 0.3), (1.0, 0.6, 0.1)


def _blank(n, *answers):
    if any(a is ... for a in answers):
        print(f"Exercise {n}: put your answer in place of the ...")
        return True
    return False


def _say(n, ok, hint):
    print(f"Exercise {n}: correct." if ok else f"Exercise {n}: not yet. {hint}")
    lesson.table_run(__file__, EXERCISES, n, ok)


def _picture(n, code, height, width, time=0.0):
    """Render the shader, or print why it could not be rendered and return None."""
    if not isinstance(code, str):
        print(f"Exercise {n}: pass the WGSL itself, as a string.")
        return None
    try:
        return render(code, height, width, time=time)
    except Exception as error:  # a shader that does not compile must not stop the notebook
        lines = [line for line in str(error).splitlines() if line.strip()]
        specific = [line for line in lines if "error" in line.lower() and "validation error" not in line.lower()]
        reason = (specific or lines or ["unknown error"])[0]
        print(f"Exercise {n}: the shader did not run. {reason.strip()}")
        lesson.table_run(__file__, EXERCISES, n, False, type(error).__name__)
        return None


def _matches(picture, want):
    """Same picture, give or take one color level, and a few pixels on a hard edge."""
    want = np.clip(want, 0, 1)  # the GPU keeps a color number above 1 as 1
    differ = (np.abs(picture - want).max(axis=-1) > 1.5 / 255).sum()
    return bool(differ <= picture.shape[0] * picture.shape[1] // 1000)


def _compare(n, code, want, hint, time=0.0):
    if _blank(n, code):
        return
    picture = _picture(n, code, want.shape[0], want.shape[1], time=time)
    if picture is not None:
        _say(n, _matches(picture, want), hint)


def ex1(code=...):
    """Every pixel (0.0, 0.5, 0.5)."""
    _compare(1, code, rgb(np.zeros((3, 5)), 0.5, 0.5), "Return vec3f(0.0, 0.5, 0.5) for every pixel.")


def ex2(code=...):
    """The broken shader, repaired: every pixel (0.2, 0.4, 0.6)."""
    _compare(2, code, rgb(np.zeros((3, 5)) + 0.2, 0.4, 0.6), "Read the error: it names a line and a column. Every pixel should come out (0.2, 0.4, 0.6).")


def ex3(code=...):
    """Green is pos.y / 3.0 at 3 by 5."""
    _, v = grid(3, 5)
    _compare(3, code, rgb(0, v, 0), "pos.y is the row plus 0.5. Divide it by 3.0 and put it in the middle of vec3f.")


def ex4(code=...):
    """Blue is v, at 120 by 200."""
    _, v = grid(120, 200)
    _compare(4, code, rgb(0, 0, v), "v is pos.y / size.y, and blue is the third number of vec3f.")


def ex5(code=...):
    """Black where v is below 0.25, white elsewhere."""
    _, v = grid(120, 200)
    t = step(0.25, v)
    _compare(5, code, rgb(t, t, t), "step(0.25, v) is 0 above the line and 1 below it. vec3f(t) makes a gray of it.")


def ex6(code=...):
    """Gray is the distance from (0, 0.5)."""
    u, v = grid(120, 200)
    d = np.sqrt(u**2 + (v - 0.5) ** 2)
    _compare(6, code, rgb(d, d, d), "From (0, 0.5) the pixel is u across and v - 0.5 down.")


def ex7(code=...):
    """Black circle of radius 0.5 around the middle, on white."""
    x, y = centered(120, 200)
    t = step(0.5, np.sqrt(x**2 + y**2))
    _compare(7, code, rgb(t, t, t), "Only the radius changes: step(0.5, d).")


def ex8(code=...):
    """Navy circle on orange."""
    x, y = centered(120, 200)
    t = step(0.3, np.sqrt(x**2 + y**2))
    _compare(8, code, mix(NAVY, ORANGE, t), "t is 0 inside the circle, and mix gives its first color where t is 0.")


def ex9(code=...):
    """Orange circle of radius 0.25 at (-0.4, 0.1) on navy."""
    x, y = centered(120, 200)
    _compare(9, code, mix(NAVY, ORANGE, inside_circle(x, y, -0.4, 0.1, 0.25)), "inside_circle(x, y, -0.4, 0.1, 0.25), with navy first in the mix.")


def ex10(code=...):
    """Three circles."""
    x, y = centered(120, 200)
    both = np.maximum(inside_circle(x, y, -0.15, 0, 0.3), inside_circle(x, y, 0.15, 0, 0.3))
    three = np.maximum(both, inside_circle(x, y, 0, -0.3, 0.15))
    _compare(10, code, mix(NAVY, ORANGE, three), "max takes two numbers: max(max(left, right), top).")


def ex11(code=...):
    """The two circles from section 10, written with vectors."""
    x, y = centered(120, 200)
    both = np.maximum(inside_circle(x, y, -0.15, 0, 0.3), inside_circle(x, y, 0.15, 0, 0.3))
    _compare(11, code, mix(NAVY, ORANGE, both), "The picture should be the two circles from section 10: radius 0.3 at (-0.15, 0) and (0.15, 0), orange on navy.")


def ex12(count=...):
    """Pixels of the 3 by 5 picture inside a circle of radius 0.25 at (0.167, 0.167)."""
    if _blank(12, count):
        return
    x, y = centered(3, 5)
    want = inside_circle(x, y, 0.167, 0.167, 0.25).sum()
    try:
        ok = float(count) == float(want)
    except (TypeError, ValueError):
        ok = False
    _say(12, ok, "Render at 3 by 5 and count the pixels whose red is above 0.5.")


def ex13(code=...):
    """A circle whose radius is 0.2 + 0.1 * sin(time)."""
    if _blank(13, code):
        return
    x, y = centered(120, 200)
    for seconds, radius in ((0.0, 0.2), (np.pi / 2, 0.3), (3 * np.pi / 2, 0.1)):
        picture = _picture(13, code, 120, 200, time=seconds)
        if picture is None:
            return
        if not _matches(picture, mix(NAVY, ORANGE, inside_circle(x, y, 0, 0, radius))):
            _say(13, False, f"At time {seconds:.2f} the radius should be {radius}, around the middle, orange on navy.")
            return
    _say(13, True, "")


def ex14(code=...):
    """A ring between radius 0.3 and radius 0.4."""
    x, y = centered(120, 200)
    ring = inside_circle(x, y, 0, 0, 0.4) - inside_circle(x, y, 0, 0, 0.3)
    _compare(14, code, mix(NAVY, ORANGE, ring), "Inside the large circle minus inside the small one, orange on navy.")


def ex15(code=...):
    """A row of five circles."""
    x, y = centered(120, 200)
    row = np.zeros_like(x)
    for cx in (-0.6, -0.3, 0.0, 0.3, 0.6):
        row = np.maximum(row, inside_circle(x, y, cx, 0, 0.1))
    _compare(15, code, mix(NAVY, ORANGE, row), "The centers are at -0.6 + 0.3 * f32(i) for i from 0 to 4, radius 0.1, orange on navy.")
