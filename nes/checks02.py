"""Checks for the exercises in 02-one-neuron.

    import checks02 as check
    check.ex1(neuron)

Each check works the answer out afresh from the recorded sessions (seeds 1, 2 and 3, loaded from data/).
A check prints one line and never raises, so "Run All" still gets to the end.
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: each checked answer is one line in the private run log)

from mario import AIR, DEPTH, STATE, VSPEED, died, record

# A name for each exercise these checks cover, by number. A name never changes once chosen;
# the notebook goes on calling checks by number.
EXERCISES = {
    1: "neuron", 2: "best-cut", 3: "cut-per-session", 4: "false-air-count", 5: "neuron2",
    6: "line-by-hand",
}

SOON = 10


def _blank(n, *answers):
    if any(a is ... or (isinstance(a, (list, tuple)) and any(x is ... for x in a)) for a in answers):
        print(f"Exercise {n}: put your answer in place of the ...")
        return True
    return False


def _say(n, ok, hint, more=""):
    print(f"Exercise {n}: correct.{more}" if ok else f"Exercise {n}: not yet. {hint}")
    lesson.table_run(__file__, EXERCISES, n, ok)


_RAISED = object()


def _call(n, f, *args):
    """His function, run on the check's inputs. If it raises, say so (the error's name and message),
    log a run that didn't pass with the error's name, and return _RAISED: the check stops there."""
    try:
        return f(*args)
    except Exception as e:
        print(f"Exercise {n}: not yet. It raised {type(e).__name__}: {e}")
        lesson.table_run(__file__, EXERCISES, n, False, type(e).__name__)
        return _RAISED


def _frames_of(session):
    ram = session["ram"]
    play = (ram[:, STATE] == 0x08) & ~died(ram)
    return np.clip(208 - ram[play, DEPTH].astype(int), 0, None), np.isin(ram[play, AIR], (1, 2))


def _landing(session):
    ram = session["ram"]
    air = np.isin(ram[:, AIR], (1, 2))
    play = (ram[:, STATE] == 0x08) & ~died(ram)
    crossed = np.zeros(len(ram), bool)
    for r in session["restarts"]:
        crossed[max(0, r - SOON + 1) : r + 1] = True
    keep = np.array([t for t in range(len(ram) - SOON) if air[t] and play[t] and not crossed[t]])
    lands = np.array([(~air[t + 1 : t + 1 + SOON]).any() for t in keep])
    x = np.stack([ram[keep, DEPTH].astype(int), ram[keep, VSPEED].astype(np.int8).astype(int)], axis=1)
    return x, lands


@lru_cache(maxsize=None)
def _height_data():
    return [_frames_of(record(seed)) for seed in (1, 2, 3)]


@lru_cache(maxsize=None)
def _landing_data():
    return [_landing(record(seed)) for seed in (1, 2, 3)]


def _best_cut(h, air):
    cuts = np.arange(256)
    scores = ((h[:, None] > cuts[None, :]) == air[:, None]).mean(axis=0)
    return int(cuts[scores.argmax()])


def _is_bools(a, shape):
    return isinstance(a, np.ndarray) and a.dtype == bool and a.shape == shape


def ex1(neuron=...):
    """neuron(height, w, b): True where w * height + b is above zero."""
    if _blank(1, neuron):
        return
    h = np.array([32, 51, 103, 80, 26, 32])
    for w, b in ((1.0, -32.0), (-1.0, 50.0), (0.0, 1.0), (0.5, -40.0)):
        out = _call(1, neuron, h, w, b)
        if out is _RAISED:
            return
        if not _is_bools(out, h.shape):
            return _say(1, False, "It should return an array of True/False, one per height.")
        if not np.array_equal(out, w * h + b > 0):
            if np.array_equal(out, w * h + b >= 0):
                return _say(1, False, "A total of exactly zero is not above zero.")
            return _say(1, False, f"With w = {w} and b = {b} on heights {h.tolist()} it gives {out.tolist()}.")
    _say(1, True, "")


def ex2(cut=..., score_on_3=...):
    """The best cut on sessions 1 and 2, and that cut's score on session 3."""
    if _blank(2, cut, score_on_3):
        return
    (h1, a1), (h2, a2), (h3, a3) = _height_data()
    best = _best_cut(np.concatenate([h1, h2]), np.concatenate([a1, a2]))
    if int(cut) != best:
        return _say(2, False, "Another cut gets more of sessions 1 and 2 right. Did you try every cut from 0 to 255?")
    score = ((h3 > best) == a3).mean()
    if abs(float(score_on_3) - score) < 0.0005 or abs(float(score_on_3) - 100 * score) < 0.05:
        return _say(2, True, "")
    if abs(float(score_on_3) - ((np.concatenate([h1, h2]) > best) == np.concatenate([a1, a2])).mean()) < 0.0005:
        return _say(2, False, "The cut is right, but that score is from sessions 1 and 2. Score it on session 3.")
    _say(2, False, "The cut is right, but the score on session 3 is not.")


def ex3(cuts=...):
    """The best cut chosen on each session alone."""
    if _blank(3, cuts):
        return
    answer = [_best_cut(h, a) for h, a in _height_data()]
    if np.size(cuts) != 3:
        return _say(3, False, "Give three cuts, one chosen on each session alone.")
    _say(3, [int(c) for c in np.asarray(cuts).ravel()] == answer, "At least one session has a better cut than the one given.")


def ex4(count=..., w=1.0, b=-32.0):
    """On session 3, with the setting w, b (the notebook passes its W, B): mistakes where the neuron says
    "in the air" and the answer key says "on the ground"."""
    if _blank(4, count):
        return
    h3, a3 = _height_data()[2]
    guess = w * h3 + b > 0
    answer = int((guess & ~a3).sum())
    other = int((~guess & a3).sum())
    if int(count) == other and other != answer:
        return _say(4, False, 'That is the other kind: the neuron says "on the ground" and the answer key says "in the air".')
    if int(count) == answer + other:
        return _say(4, False, "That is every mistake. Keep only those where the neuron says air and the key says ground.")
    _say(4, int(count) == answer, 'Count the frames where the guess is True and the answer is False.')


def ex5(neuron2=...):
    """neuron2(x, w1, w2, b): True where w1 * x[:, 0] + w2 * x[:, 1] + b is above zero."""
    if _blank(5, neuron2):
        return
    x = np.array([[141, -3], [105, 0], [114, 2], [144, 4], [165, 4]])
    for w1, w2, b in ((1.0, 5.0, -152.0), (1.0, 0.0, -140.0), (0.0, 1.0, -1.0), (-1.0, 2.0, 100.0)):
        out = _call(5, neuron2, x, w1, w2, b)
        if out is _RAISED:
            return
        total = w1 * x[:, 0] + w2 * x[:, 1] + b
        if isinstance(out, np.ndarray) and out.shape == (5,) and out.dtype != bool and np.allclose(out, total):
            return _say(5, False, "It returns the totals. The neuron's answer is whether each total is above zero.")
        if not _is_bools(out, (5,)):
            return _say(5, False, "It should return an array of True/False, one per row of x.")
        if not np.array_equal(out, total > 0):
            return _say(5, False, f"With w1 = {w1}, w2 = {w2}, b = {b} on section 13's five frames it gives {out.tolist()}.")
    _say(5, True, "")


def ex6(w1=..., w2=..., b=...):
    """A line chosen on sessions 1 and 2 that is as good there as a search finds."""
    if _blank(6, w1, w2, b):
        return
    (x1, l1), (x2, l2), (x3, l3) = _landing_data()
    x12, l12 = np.concatenate([x1, x2]), np.concatenate([l1, l2])
    best = 0.0
    for angle in np.linspace(0, np.pi / 2, 91):
        t = x12 @ np.array([np.cos(angle), np.sin(angle)])
        cuts = np.linspace(t.min(), t.max(), 200)
        best = max(best, ((t[:, None] > cuts[None, :]) == l12[:, None]).mean(axis=0).max())
    mine12 = ((w1 * x12[:, 0] + w2 * x12[:, 1] + b > 0) == l12).mean()
    mine3 = ((w1 * x3[:, 0] + w2 * x3[:, 1] + b > 0) == l3).mean()
    scores = f" Your line gets {mine12:.1%} of sessions 1 and 2 right and {mine3:.1%} of session 3."
    _say(6, mine12 >= best - 0.005,
         f"Your line gets {mine12:.1%} of sessions 1 and 2 right. A search over directions and cuts finds a better one.", scores)


SOLUTIONS = {
    1: '''
def neuron(height, w, b):
    return w * height + b > 0
''',
    2: '''
cuts = np.arange(256)
# Heights as a column, cuts as a row: one row per frame, one column per cut.
guesses = h12[:, None] > cuts[None, :]
scores = (guesses == air12[:, None]).mean(axis=0)     # average down each column: one score per cut
best = cuts[scores.argmax()]
print(f"cut at {best}: {scores.max():.1%} on sessions 1 and 2, "
      f"{accuracy(neuron(h3, 1.0, -best), air3):.1%} on session 3")
''',
    3: '''
cuts = np.arange(256)
own_cuts = []
for i, session in enumerate(sessions, 1):
    h, air, _ = frames_of(session)
    scores = ((h[:, None] > cuts[None, :]) == air[:, None]).mean(axis=0)
    own_cuts.append(int(cuts[scores.argmax()]))
    print(f"session {i}: cut at {own_cuts[-1]}, {scores.max():.1%} right")
''',
    4: '''
guess = neuron(h3, W, B)
says_air_is_ground = guess & ~air3      # & is "and", ~ is "not", entry by entry
says_ground_is_air = ~guess & air3
print("mistakes:", (guess != air3).sum())
print("says air, is on the ground:", says_air_is_ground.sum())
print("says ground, is in the air:", says_ground_is_air.sum())
''',
    5: '''
def neuron2(x, w1, w2, b):
    return w1 * x[:, 0] + w2 * x[:, 1] + b > 0
''',
    6: '''
best_score = 0
for angle in np.linspace(0, np.pi / 2, 91):             # one direction per degree
    w = np.array([np.cos(angle), np.sin(angle)])
    totals = x12 @ w                                    # two numbers per frame become one
    cuts = np.linspace(totals.min(), totals.max(), 200)
    scores = ((totals[:, None] > cuts[None, :]) == land12[:, None]).mean(axis=0)
    if angle == 0:
        print(f"depth alone: {scores.max():.1%} on sessions 1 and 2")
    if angle == np.pi / 2:
        print(f"speed alone: {scores.max():.1%} on sessions 1 and 2")
    if scores.max() > best_score:
        best_score, best_w, best_cut = scores.max(), w, cuts[scores.argmax()]

w1, w2, b = best_w[0], best_w[1], -best_cut             # total > cut is total - cut > 0
print(f"both:        {best_score:.1%} on sessions 1 and 2, "
      f"{accuracy(neuron2(x3, w1, w2, b), land3):.1%} on session 3")
print(f"the line: depth + {w2 / w1:.2f} x speed > {-b / w1:.1f}")
''',
    7: '''
# Uses w1, w2, b from exercise 6.
false_alarm = neuron2(x3, w1, w2, b) & ~land3           # says "lands soon", and he doesn't
frames = keep3[false_alarm]                             # their frame numbers in session 3
print(len(frames), "false alarms")

fig, ax = plt.subplots(1, 6, figsize=(15, 2.8))
for a, f in zip(ax, frames[:: len(frames) // 6]):       # six, spread through the session
    a.imshow(picture(sessions[2], f))
    a.set_title(f"frame {f}", fontsize=9)
    a.axis("off")
plt.show()
''',
}


def solution(n):
    """Show one way to do exercise n, to compare with your own once you have an answer."""
    if n not in SOLUTIONS:
        return print(f"Exercise {n}: there is no written solution. It is an open one.")
    text = SOLUTIONS[n].strip("\n")
    try:
        from IPython.display import Code, display
        display(Code(text, language="python"))
    except ImportError:
        print(text)
