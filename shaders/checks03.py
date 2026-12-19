"""Checks for the exercises in 03-shaping-functions.

    import checks03 as check
    check.ex1(fall_wgsl)

Each check runs your WGSL on the GPU, 120 tall and 200 wide, and compares the picture with one worked out in NumPy.
A check prints one line and never raises, so "Run All" still gets to the end.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: each checked answer is one line in the private run log)

from gpu import render
from shaders01 import centered, mix, rgb, step
from shaders03 import graph, line, plot, smoothstep, upward

# A name for each exercise these checks cover, by number. A name never changes once chosen;
# the notebook goes on calling checks by number.
EXERCISES = {
    1: "falling-gray", 2: "red-green-up", 3: "under-falling-line", 4: "falling-line", 5: "plot-square",
    6: "narrow-smoothstep", 7: "bump", 8: "power-half", 9: "cosine-wave", 10: "two-low-waves",
    11: "wave-moving-left", 12: "vee", 13: "falling-teeth", 14: "five-stairs", 15: "clipped-line",
    16: "two-half-teeth", 17: "floor-mod", 18: "translated", 19: "two-graphs", 20: "shaped-blend",
    21: "ripples",
}

NAVY, ORANGE, WHITE = (0.1, 0.1, 0.3), (1.0, 0.6, 0.1), (1.0, 1.0, 1.0)
HEIGHT, WIDTH = 120, 200
TURN = 6.2832


def _blank(n, *answers):
    if any(a is ... for a in answers):
        print(f"Exercise {n}: put your answer in place of the ...")
        return True
    return False


def _say(n, ok, hint):
    print(f"Exercise {n}: correct." if ok else f"Exercise {n}: not yet. {hint}")
    lesson.table_run(__file__, EXERCISES, n, ok)


def _picture(n, code, time=0.0):
    """Render the shader, or print why it could not be rendered and return None."""
    if not isinstance(code, str):
        print(f"Exercise {n}: pass the WGSL itself, as a string.")
        return None
    try:
        return render(code, HEIGHT, WIDTH, time=time)
    except Exception as error:  # a shader that does not compile must not stop the notebook
        lines = [line_ for line_ in str(error).splitlines() if line_.strip()]
        specific = [line_ for line_ in lines if "error" in line_.lower() and "validation error" not in line_.lower()]
        reason = (specific or lines or ["unknown error"])[0]
        print(f"Exercise {n}: the shader did not run. {reason.strip()}")
        lesson.table_run(__file__, EXERCISES, n, False, type(error).__name__)
        return None


def _matches(picture, want):
    """Same picture, give or take one color level, and a few pixels on a hard edge."""
    want = np.clip(want, 0, 1)  # the GPU keeps a color number above 1 as 1
    differ = (np.abs(picture - want).max(axis=-1) > 1.5 / 255).sum()
    return bool(differ <= picture.shape[0] * picture.shape[1] // 1000)


def _gray(f):
    f = np.clip(np.broadcast_to(np.asarray(f, dtype=float), (HEIGHT, WIDTH)), 0, 1)
    return rgb(f, f, f)


def _compare(n, code, want, hint, slips=(), times=(0.0,)):
    """`want(u, h, time)` is the picture. `slips` are (picture function, hint) pairs for likely wrong answers,
    each tried when the answer isn't right, so the hint can name the slip."""
    if _blank(n, code):
        return
    u, h = upward(HEIGHT, WIDTH)
    for seconds in times:
        picture = _picture(n, code, time=seconds)
        if picture is None:
            return
        if _matches(picture, want(u, h, seconds)):
            continue
        for wrong, named in slips:
            if _matches(picture, wrong(u, h, seconds)):
                _say(n, False, named)
                return
        _say(n, False, hint if len(times) == 1 else f"At time {seconds:g} the picture is off. {hint}")
        return
    _say(n, True, "")


def ex1(code=...):
    """Gray is 1 - u."""
    _compare(1, code, lambda u, h, t: _gray(1 - u), "Only the `let f` line changes: f is 1.0 - u, and the color is vec3f(f).",
             slips=[(lambda u, h, t: _gray(u), "That is f = u, which rises to the right. The gray should fall: 1.0 - u.")])


def ex2(code=...):
    """Red is u, green is h."""
    _compare(2, code, lambda u, h, t: rgb(u, h, 0), "Red is u and green is h, where h is 1.0 - pos.y / size.y. Blue is 0.",
             slips=[(lambda u, h, t: rgb(u, 1 - h, 0), "The green is v, which grows downward. h is 1.0 - v, so the top row is the bright one.")])


def ex3(code=...):
    """White at or below f = 0.75 - 0.5 u."""
    f = lambda u: 0.75 - 0.5 * u  # noqa: E731
    _compare(3, code, lambda u, h, t: _gray(step(h, f(u))), "f is 0.75 - 0.5 * u, and step(h, f) is 1 for the pixels at or below it.",
             slips=[(lambda u, h, t: _gray(step(f(u), h)), "That is the pixels above the graph: step(f, h). The pixels under it are step(h, f)."),
                    (lambda u, h, t: _gray(step(h, 0.5 * u + 0.25)), "That is the rising line from the section. This one falls: f is 0.75 - 0.5 * u.")])


def ex4(code=...):
    """A white line along f = 0.75 - 0.5 u, on black."""
    f = lambda u: 0.75 - 0.5 * u  # noqa: E731
    _compare(4, code, lambda u, h, t: _gray(line(h, f(u))), "A pixel is on the line when abs(h - f) is below 0.02: 1.0 - step(0.02, abs(h - f)), with f = 0.75 - 0.5 * u.",
             slips=[(lambda u, h, t: _gray(1 - line(h, f(u))), "That is a black line on white. 1.0 - step(0.02, ...) is 1 on the line."),
                    (lambda u, h, t: _gray(line(h, 0.5 * u + 0.25)), "That is the rising line from the section. This one falls: f is 0.75 - 0.5 * u.")])


def ex5(code=...):
    """The graph picture of f = u * u, with the hard line."""
    _compare(5, code, lambda u, h, t: graph(h, u * u, soft=False), "f is u * u, and the color is mix(vec3f(f), orange, plot(h, f)).",
             slips=[(lambda u, h, t: _gray(u * u), "That is the gray alone. Mix the orange in where plot(h, f) is 1."),
                    (lambda u, h, t: mix(ORANGE, _gray(u * u), line(h, u * u)), "The colors are the other way around: mix(vec3f(f), orange, plot(h, f)) is the gray where plot is 0.")])


def _soft(f, hint, n, code, slips=(), times=(0.0,)):
    """The graph picture of f(u, time) with the soft line of section 7."""
    _compare(n, code, lambda u, h, t: graph(h, f(u, t)), hint,
             slips=[(lambda u, h, t: _gray(f(u, t)), "That is the gray alone. Mix the orange in with plot(h, f)."), *slips], times=times)


def _for(f):
    """A slip's picture: the graph picture of another function."""
    return lambda u, h, t: graph(h, f(u, t))


def ex6(code=...):
    """The graph picture of smoothstep(0.4, 0.6, u), with the hard line of section 5."""
    f = lambda u: smoothstep(0.4, 0.6, u)  # noqa: E731
    _compare(6, code, lambda u, h, t: graph(h, f(u), soft=False), "f is smoothstep(0.4, 0.6, u), in the graph picture of section 5.",
             slips=[(lambda u, h, t: _gray(f(u)), "That is the gray alone. Mix the orange in with plot(h, f)."),
                    (lambda u, h, t: graph(h, smoothstep(0.1, 0.9, u), soft=False), "That is the section's climb, from 0.1 to 0.9. This one climbs from 0.4 to 0.6."),
                    (lambda u, h, t: graph(h, f(u)), "That is the right function with the soft line of section 7. Use the plot of section 5 here.")])


def ex7(code=...):
    """The graph picture of a bump across the picture."""
    f = lambda u, t: smoothstep(0.2, 0.5, u) - smoothstep(0.5, 0.8, u)  # noqa: E731
    _soft(f, "f is smoothstep(0.2, 0.5, u) - smoothstep(0.5, 0.8, u), and plot is the soft one.", 7, code,
          slips=[(lambda u, h, t: graph(h, f(u, t), soft=False), "That is the right function with the hard line of section 5. Give plot the two smoothsteps of this section.")])


def ex8(code=...):
    """The graph picture of pow(u, 0.5)."""
    _soft(lambda u, t: u**0.5, "f is pow(u, 0.5).", 8, code,
          slips=[(_for(lambda u, t: u**5), "That is pow(u, 5.0), from the section. The exponent here is 0.5."),
                 (_for(lambda u, t: u * 0.5), "That is u * 0.5. A power is pow(u, 0.5).")])


def ex9(code=...):
    """The graph picture of 0.5 + 0.5 cos(6.2832 u)."""
    _soft(lambda u, t: 0.5 + 0.5 * np.cos(TURN * u), "f is 0.5 + 0.5 * cos(6.2832 * u).", 9, code,
          slips=[(_for(lambda u, t: 0.5 + 0.5 * np.sin(TURN * u)), "That is the sine from the section. The cosine starts at its top."),
                 (_for(lambda u, t: np.cos(TURN * u)), "cos runs from -1 to 1. Halve it and add 0.5 to fit it between 0 and 1.")])


def ex10(code=...):
    """The graph picture of 0.5 + 0.25 sin(6.2832 * 2 u)."""
    _soft(lambda u, t: 0.5 + 0.25 * np.sin(TURN * 2 * u), "Two waves across is 6.2832 * 2.0 * u inside the sin. Between 0.25 and 0.75 is 0.5 + 0.25 * sin(...).", 10, code,
          slips=[(_for(lambda u, t: 0.5 + 0.5 * np.sin(TURN * 2 * u)), "Two waves, and they are full height. The number outside the sin sets the height: 0.25 reaches from 0.25 to 0.75."),
                 (_for(lambda u, t: 0.5 + 0.25 * np.sin(TURN * u)), "The height is right, and there is one wave. Multiply u by 2.0 inside the sin for two.")])


def ex11(code=...):
    """The graph picture of 0.5 + 0.5 sin(6.2832 (u + time))."""
    _soft(lambda u, t: 0.5 + 0.5 * np.sin(TURN * (u + t)), "f is 0.5 + 0.5 * sin(6.2832 * (u + time)).", 11, code, times=(0.0, 0.25, 0.6),
          slips=[(_for(lambda u, t: 0.5 + 0.5 * np.sin(TURN * (u - t))), "That wave moves to the right. Adding time inside the sin moves it left."),
                 (_for(lambda u, t: 0.5 + 0.5 * np.sin(TURN * u)), "The wave is not moving. Add time to u inside the sin."),
                 (_for(lambda u, t: 0.5 + 0.5 * np.sin(TURN * u + t)), "time is outside the 6.2832, so a full wave takes 6.2832 seconds to pass. Write 6.2832 * (u + time).")])


def ex12(code=...):
    """The graph picture of abs(2 u - 1)."""
    _soft(lambda u, t: np.abs(2 * u - 1), "f is abs(2.0 * u - 1.0).", 12, code,
          slips=[(_for(lambda u, t: 2 * u - 1), "Without abs, the left half is below 0 and comes out black. Wrap it: abs(2.0 * u - 1.0).")])


def ex13(code=...):
    """The graph picture of 1 - fract(4 u)."""
    _soft(lambda u, t: 1 - (u * 4) % 1, "f is 1.0 - fract(u * 4.0).", 13, code,
          slips=[(_for(lambda u, t: (u * 4) % 1), "Those teeth climb. Subtract the fract from 1.0 and they fall."),
                 (_for(lambda u, t: 1 - u), "That is one fall across the whole picture. fract(u * 4.0) makes four climbs; subtract it from 1.0.")])


def ex14(code=...):
    """The graph picture of ceil(5 u) / 5."""
    _soft(lambda u, t: np.ceil(u * 5) / 5, "f is ceil(u * 5.0) / 5.0.", 14, code,
          slips=[(_for(lambda u, t: np.floor(u * 5) / 5), "That is floor, whose first stair is at 0. ceil rounds up, so the first stair is at 0.2."),
                 (_for(lambda u, t: np.ceil(u * 5)), "ceil(u * 5.0) runs from 1 to 5, which is white everywhere. Divide it by 5.0.")])


def ex15(code=...):
    """The graph picture of u kept between 0.25 and 0.75."""
    _soft(lambda u, t: np.clip(u, 0.25, 0.75), "f is u, never below 0.25 and never above 0.75: max(0.25, min(u, 0.75)).", 15, code,
          slips=[(_for(lambda u, t: u), "That is u unchanged. Keep it at or above 0.25 with max, and at or below 0.75 with min."),
                 (_for(lambda u, t: np.minimum(u, 0.75)), "The top is held at 0.75. The bottom still goes below 0.25: wrap it in max(0.25, ...)."),
                 (_for(lambda u, t: np.maximum(u, 0.25)), "The bottom is held at 0.25. The top still goes above 0.75: use min(u, 0.75) inside.")])


def ex16(code=...):
    """The graph picture of u % 0.5."""
    _soft(lambda u, t: u % 0.5, "f is u % 0.5: two teeth, each climbing from 0 to 0.5.", 16, code,
          slips=[(_for(lambda u, t: (u % 0.5) * 2), "Those teeth reach 1. Leave the remainder as it is: its top is 0.5."),
                 (_for(lambda u, t: (u * 2) % 1), "Those teeth reach 1. u % 0.5 stops at 0.5.")])


def ex17(code=...):
    """The graph picture of mod_floor(u - 0.5, 0.25) * 4."""
    _soft(lambda u, t: ((u - 0.5) % 0.25) * 4, "mod_floor(x, y) is x - y * floor(x / y), and f is mod_floor(u - 0.5, 0.25) * 4.0.", 17, code,
          slips=[(_for(lambda u, t: np.fmod(u - 0.5, 0.25) * 4), "The left half is black: that is `%`, which keeps the sign of a number below zero. Write x - y * floor(x / y)."),
                 (_for(lambda u, t: (u - 0.5) % 0.25), "The teeth are there and reach only 0.25. Multiply by 4.0.")])


def ex18(code=...):
    """The GLSL shader of exercise 18 in WGSL: three bands from navy to orange, moving right."""
    def want(u, h, t):
        return mix(NAVY, ORANGE, (u * 3 - t) % 1)

    _compare(18, code, want, "f is st.x * 3.0 - u_time with GLSL's mod: x - y * floor(x / y), or fract here, since y is 1.", times=(0.0, 0.5),
             slips=[(lambda u, h, t: mix(NAVY, ORANGE, np.fmod(u * 3 - t, 1)), "The left band is off: `%` keeps the sign of a number below zero, so f is negative there. GLSL's mod is x - y * floor(x / y)."),
                    (lambda u, h, t: mix(NAVY, ORANGE, (u * 3) % 1), "The bands are not moving. u_time is `time` here."),
                    (lambda u, h, t: mix(ORANGE, NAVY, (u * 3 - t) % 1), "The colors are the other way around: navy where f is 0, orange where f is 1.")])


def ex19(code=...):
    """Two lines on navy: u * u in orange and pow(u, 0.5) in white."""
    def want(u, h, t):
        return mix(mix(NAVY, ORANGE, plot(h, u * u)), WHITE, plot(h, u**0.5))

    _compare(19, code, want, "Two mixes: mix(navy, orange, plot(h, u * u)), then mix that with white by plot(h, pow(u, 0.5)).",
             slips=[(lambda u, h, t: mix(mix(NAVY, WHITE, plot(h, u * u)), ORANGE, plot(h, u**0.5)), "The two colors are swapped: u * u is the orange line, and pow(u, 0.5) is the white one."),
                    (lambda u, h, t: mix(NAVY, ORANGE, plot(h, u * u)), "The orange line is right. The white line, along pow(u, 0.5), is missing.")])


def ex20(code=...):
    """Navy to orange across the picture, shaped by smoothstep(0.3, 0.7, u)."""
    _compare(20, code, lambda u, h, t: mix(NAVY, ORANGE, smoothstep(0.3, 0.7, u)), "The t of the mix is smoothstep(0.3, 0.7, u): mix(navy, orange, t).",
             slips=[(lambda u, h, t: mix(NAVY, ORANGE, u), "That blend is even all the way across. Shape it: give mix smoothstep(0.3, 0.7, u) in place of u."),
                    (lambda u, h, t: mix(ORANGE, NAVY, smoothstep(0.3, 0.7, u)), "The colors are the other way around: navy on the left, orange on the right.")])


def ex21(code=...):
    """Ripples: navy to orange by 0.5 + 0.5 sin(40 d - 4 time), d the distance from the middle."""
    x, y = centered(HEIGHT, WIDTH)
    d = np.sqrt(x**2 + y**2)

    def want(u, h, t):
        return mix(NAVY, ORANGE, 0.5 + 0.5 * np.sin(40 * d - 4 * t))

    _compare(21, code, want, "d is length(p), f is 0.5 + 0.5 * sin(40.0 * d - 4.0 * time), and the color is mix(navy, orange, f).", times=(0.0, 0.5),
             slips=[(lambda u, h, t: mix(NAVY, ORANGE, 0.5 + 0.5 * np.sin(40 * d)), "The ripples are not moving. Subtract 4.0 * time inside the sin."),
                    (lambda u, h, t: mix(NAVY, ORANGE, 0.5 + 0.5 * np.sin(40 * d + 4 * t)), "Those ripples move inward. Subtract 4.0 * time inside the sin and they move outward.")])
