"""Checks for the exercises in 01-meet-mario.

    import checks01 as check
    check.ex4(40)

Each check works the answer out afresh on its own console, so it doesn't depend on what the notebook has run.
A check prints one line and never raises, so "Run All" still gets to the end.
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: each checked answer is one line in the private run log)

import greenstone as gs

# A name for each exercise these checks cover, by number. A name never changes once chosen;
# the notebook goes on calling checks by number.
EXERCISES = {
    1: "read-byte", 3: "left-wall", 4: "walk-speed-row", 5: "turnaround-row", 6: "run-speed-row",
    7: "first-scroll", 9: "air-frames", 10: "jump-heights", 11: "landing-position",
    12: "backward-scroll-total",
}

POSITION, SPEED, SCROLL, DEPTH, AIR = 0x0755, 0x0057, 0x0775, 0x00CE, 0x001D


@lru_cache(maxsize=None)
def _play(*parts):
    """Memory after each frame of a run from the start: _play(gs.RIGHT, 120, gs.LEFT, 60)."""
    buttons = np.concatenate([np.full(n, b, np.uint8) for b, n in zip(parts[::2], parts[1::2])])
    return gs.boot("smb1").play(buttons)


def _speed(ram):
    return ram[:, SPEED].astype(np.int8).astype(int)


def _blank(n, *answers):
    if any(a is ... or (isinstance(a, (list, tuple)) and any(x is ... for x in a)) for a in answers):
        print(f"Exercise {n}: put your answer in place of the ...")
        return True
    return False


def _say(n, ok, hint):
    print(f"Exercise {n}: correct." if ok else f"Exercise {n}: not yet. {hint}")
    lesson.table_run(__file__, EXERCISES, n, ok)


def _same(a, b):
    try:
        return bool(np.array_equal(np.asarray(a).astype(int), np.asarray(b).astype(int)))
    except (TypeError, ValueError):
        return False


def ex1(value=...):
    """The byte at 0x000E."""
    if _blank(1, value):
        return
    _say(1, _same(value, gs.boot("smb1").peek(0x000E)), "Read address 0x000E with nes.peek, or index nes.ram with it.")


def ex3(position=...):
    """Where the position stops after 60 frames of Left."""
    if _blank(3, position):
        return
    _say(3, _same(position, _play(gs.LEFT, 60)[-1, POSITION]), "Look at the last rows of the position column.")


def ex4(row=...):
    """The first row where the walking speed byte is 24."""
    if _blank(4, row):
        return
    speed = _speed(_play(gs.RIGHT, 180))
    answer = int(np.argmax(speed == 24))
    if _same(row, answer + 1):
        return _say(4, False, "One too many. Row i is the memory after frame i + 1; the question asks for the row.")
    if np.isscalar(row) and answer < int(row) < len(speed) and speed[int(row)] == 24:
        return _say(4, False, "The speed is 24 on that row, but it got there earlier.")
    _say(4, _same(row, answer), "The speed byte is not yet 24 on that row.")


def ex5(row=...):
    """Right for 120 frames, then Left for 60: the first row with a negative speed."""
    if _blank(5, row):
        return
    speed = _speed(_play(gs.RIGHT, 120, gs.LEFT, 60))
    answer = int(np.argmax(speed < 0))
    if np.isscalar(row) and 0 <= int(row) < len(speed) and speed[int(row)] >= 128:
        return _say(5, False, "Did you read the speed as a signed byte (section 7)?")
    if np.isscalar(row) and 0 <= int(row) < len(speed) and speed[int(row)] < 0 and int(row) != answer:
        return _say(5, False, "The speed is negative on that row, but it went negative earlier.")
    _say(5, _same(row, answer), "The speed is not negative on that row. Mario has to slow down before he turns round.")


def ex6(row=...):
    """The first row where the running speed byte is 40."""
    if _blank(6, row):
        return
    speed = _speed(_play(gs.RIGHT | gs.B, 100))
    _say(6, _same(row, int(np.argmax(speed == 40))), "Use the run from section 8 and the method of exercise 4.")


def ex7(row=..., position_before=..., position_two_before=...):
    """Running: the first row with a scroll, and the positions on the two rows before it."""
    if _blank(7, row, position_before, position_two_before):
        return
    run = _play(gs.RIGHT | gs.B, 100)
    answer = int(np.argmax(run[:, SCROLL] > 0))
    if _same(row, int(np.argmax(_play(gs.RIGHT, 180)[:, SCROLL] > 0))):
        return _say(7, False, "That is the row for the walking run, `walk`. The exercise asks about `run`, from section 8.")
    if not _same(row, answer):
        return _say(7, False, "The row is not right. It is the first row of `run` where the SCROLL byte is above 0.")
    ok = _same(position_before, run[answer - 1, POSITION]) and _same(position_two_before, run[answer - 2, POSITION])
    _say(7, ok, "The row is right. The positions are those on the row before it and on the row before that.")


def ex9(frames=...):
    """How many frames Mario is in the air during section 10's jump."""
    if _blank(9, frames):
        return
    jump = _play(gs.A, 70)
    if _same(frames, len(jump)):
        return _say(9, False, "That is every row of the run. len counts True and False alike; count only the True ones.")
    _say(9, _same(frames, int((jump[:, AIR] != 0).sum())), "Count the rows where the AIR byte is not 0.")


def ex10(heights=...):
    """The peak height of a jump with A held for 1, 5, 10 and 20 frames."""
    if _blank(10, heights):
        return
    answer = [176 - int(_play(gs.A, n, 0, 70 - n)[:, DEPTH].min()) for n in (1, 5, 10, 20)]
    if np.size(heights) != 4:
        return _say(10, False, "Give four heights, for 1, 5, 10 and 20 frames of A, in that order.")
    right = [bool(a == int(b)) for a, b in zip(answer, np.asarray(heights).ravel())]
    hint = "Right for " + ", ".join(f"{n} frames: {'yes' if r else 'no'}" for n, r in zip((1, 5, 10, 20), right))
    _say(10, all(right), hint + ". Height is 176 minus the smallest depth.")


def ex11(position=...):
    """Right and A for 70 frames: the position on the row where Mario lands."""
    if _blank(11, position):
        return
    ram = _play(gs.RIGHT | gs.A, 70)
    air = ram[:, AIR] != 0
    took_off = int(np.argmax(air))
    landed = took_off + int(np.argmax(~air[took_off:]))
    _say(11, _same(position, ram[landed, POSITION]),
         "Find the first row after takeoff where AIR is back to 0, and read POSITION on that row.")


def ex12(total=...):
    """Right for 120 frames, then Left for 60: the scroll added up over the rows with a negative speed."""
    if _blank(12, total):
        return
    ram = _play(gs.RIGHT, 120, gs.LEFT, 60)
    answer = int(ram[_speed(ram) < 0, SCROLL].sum())
    _say(12, _same(total, answer), "Make a True/False array for 'speed is negative' and use it to pick rows of SCROLL.")


SOLUTIONS = {
    1: '''
nes.peek(0x000E)
''',
    2: '''
for _ in range(14):
    nes.step(gs.LEFT)
    print("frame", nes.frame, "position", nes.peek(POSITION))
''',
    3: '''
nes.load(start)
left = nes.play(np.full(60, gs.LEFT, np.uint8))

plt.figure(figsize=(7, 2.5))
plt.plot(left[:, POSITION])
plt.xlabel("row")
plt.ylabel("position (px)")
plt.show()

left[-1, POSITION]        # the last row: where he stopped
''',
    4: '''
np.argmax(walk[:, SPEED] == 24)
''',
    5: '''
nes.load(start)
buttons = np.concatenate([np.full(120, gs.RIGHT, np.uint8), np.full(60, gs.LEFT, np.uint8)])
turn = nes.play(buttons)
speed = turn[:, SPEED].astype(np.int8) / 16        # signed first, then sixteenths

plt.figure(figsize=(7, 2.5))
plt.plot(speed)
plt.xlabel("row")
plt.ylabel("speed (px/frame)")
plt.show()

np.argmax(speed < 0)
''',
    6: '''
np.argmax(run[:, SPEED] == 40)
''',
    7: '''
row = np.argmax(run[:, SCROLL] > 0)
row, run[row - 1, POSITION], run[row - 2, POSITION]
''',
    8: '''
nes.load(start)
still = nes.play(np.zeros(70, np.uint8))
np.unique(still[:, DEPTH])        # every different value in the column: there is only one
''',
    9: '''
(jump[:, AIR] != 0).sum()         # True counts as 1, so the sum is the number of rows in the air
''',
    10: '''
heights = []
for n in [1, 5, 10, 20]:
    nes.load(start)
    buttons = np.concatenate([np.full(n, gs.A, np.uint8), np.zeros(70 - n, np.uint8)])
    hop = nes.play(buttons)
    heights.append(176 - int(hop[:, DEPTH].min()))     # the smallest depth is the top of the jump
heights
''',
    11: '''
nes.load(start)
leap = nes.play(np.full(70, gs.RIGHT | gs.A, np.uint8))
leap_height = 176 - leap[:, DEPTH].astype(int)

fig, ax = plt.subplots(2, 1, figsize=(7, 4), sharex=True)
ax[0].plot(leap[:, POSITION]); ax[0].set_ylabel("position (px)")
ax[1].plot(leap_height); ax[1].set_ylabel("height (px)")
ax[1].set_xlabel("row")
plt.show()

air = leap[:, AIR] != 0
takeoff = np.argmax(air)                        # first row in the air
landed = takeoff + np.argmax(~air[takeoff:])    # first row after that back on the ground
leap[landed, POSITION]
''',
    12: '''
nes.load(start)
buttons = np.concatenate([np.full(120, gs.RIGHT, np.uint8), np.full(60, gs.LEFT, np.uint8)])
turn = nes.play(buttons)
speed = turn[:, SPEED].astype(np.int8)
turn[speed < 0, SCROLL].sum()     # a True/False array picks the rows
''',
    13: '''
nes.load(start)
nes.step(gs.RIGHT, frames=2)
nes.poke(SPEED, 40)
after = nes.play(np.full(12, gs.RIGHT, np.uint8))
print("speed   ", after[:, SPEED].astype(np.int8))
print("position", after[:, POSITION])
''',
    14: '''
nes.load(start)
nes.poke(POSITION, 100)
print("just after the poke:", nes.peek(POSITION))
for _ in range(3):
    nes.step()
    print("frame", nes.frame, "position", nes.peek(POSITION))

plt.imshow(nes.picture())
plt.axvline(100, color="white")
plt.show()
''',
    15: '''
# The first row where each one differs from row 0.
depth_changes = np.argmax(jump[:, DEPTH] != jump[0, DEPTH])
picture_changes = np.argmax((pictures != pictures[0]).any(axis=(1, 2, 3)))    # any pixel different
depth_changes, picture_changes
''',
    16: '''
nes.load(start)
buttons = np.where(np.arange(120) % 2 == 0, gs.RIGHT, gs.LEFT).astype(np.uint8)   # Right on even rows, Left on odd
jitter = nes.play(buttons)

plt.figure(figsize=(7, 2.5))
plt.plot(jitter[:, SPEED].astype(np.int8) / 16)
plt.xlabel("row")
plt.ylabel("speed (px/frame)")
plt.show()
''',
}


def solution(n):
    """Show one way to do exercise n, to compare with your own once you have an answer."""
    if n not in SOLUTIONS:
        return print(f"Exercise {n}: there is no written solution.")
    text = SOLUTIONS[n].strip("\n")
    try:
        from IPython.display import Code, display
        display(Code(text, language="python"))
    except ImportError:
        print(text)
