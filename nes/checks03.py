"""Checks and written solutions for the exercises in 03-the-scroll-question.

    import checks03 as check
    check.ex2(neuron)
    check.solution(2)

Each check works the answer out afresh from the recorded sessions (seeds 1 to 6, loaded from data/).
A check prints one line and never raises, so "Run All" still gets to the end.
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lesson  # noqa: E402  (tools/lesson.py: each checked answer is one line in the private run log)

from mario import STATE, died, record

# A name for each exercise these checks cover, by number. A name never changes once chosen;
# the notebook goes on calling checks by number.
EXERCISES = {
    1: "spots-and-ceiling", 2: "neuron-any-inputs", 3: "totals", 4: "chosen-line",
    5: "line-as-rule", 6: "line-and-hidden-cost",
}

POSITION, SPEED, SCROLL = 0x0755, 0x0057, 0x0775
LINE, SOON = 80, 30
LEARN, SCORE = (1, 2, 4, 5), (3, 6)


def _blank(n, *answers):
    if any(a is ... or a is None or (isinstance(a, (list, tuple)) and any(x is ... for x in a)) for a in answers):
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


def _moments(session):
    ram = session["ram"]
    n = len(ram)
    play = (ram[:, STATE] == 0x08) & ~died(ram)
    moved = ram[:, SCROLL] != 0
    restart = np.zeros(n, bool)
    restart[session["restarts"]] = True
    speed = ram[:, SPEED].astype(np.int8)
    keep = np.array([i for i in range(n - SOON)
                     if play[i] and ram[i, POSITION] < LINE and speed[i] >= 0
                     and play[i + 1 : i + SOON + 1].all() and not restart[i + 1 : i + SOON + 1].any()])
    soon = np.array([moved[i + 1 : i + SOON + 1].any() for i in keep])
    return np.stack([ram[keep, POSITION] / 16, speed[keep] / 16], axis=1), soon


@lru_cache(maxsize=None)
def _data():
    d = {seed: _moments(record(seed)) for seed in LEARN + SCORE}
    join = lambda seeds, k: np.concatenate([d[s][k] for s in seeds])
    return join(LEARN, 0), join(LEARN, 1), join(SCORE, 0), join(SCORE, 1)


@lru_cache(maxsize=None)
def _spots():
    x, y, _, _ = _data()
    spots, which = np.unique(x, axis=0, return_inverse=True)
    which = which.ravel()
    n_per = np.bincount(which)
    yes_per = np.bincount(which, weights=y)
    mixed = int(((yes_per > 0) & (yes_per < n_per)).sum())
    return len(spots), mixed, float(np.maximum(yes_per, n_per - yes_per).sum() / len(x))


@lru_cache(maxsize=None)
def _best_learn_score():
    x, y, _, _ = _data()
    best = 0.0
    for angle in np.linspace(0, np.pi / 2, 181):
        t = x @ np.array([np.cos(angle), np.sin(angle)])
        cuts = np.linspace(t.min(), t.max(), 200)
        best = max(best, ((t[:, None] > cuts[None, :]) == y[:, None]).mean(axis=0).max())
    return float(best)


def _score(x, y, W, B):
    return float(((x @ np.asarray(W, float) + B > 0) == y).mean())


def _share(a, b):
    """Equal as shares, whether given as 0.94 or 94."""
    return abs(float(a) - b) < 0.0005 or abs(float(a) - 100 * b) < 0.05


def ex1(n_spots=..., n_mixed=..., ceiling=...):
    """Spots the learning moments sit on, spots holding both answers, and the ceiling."""
    if _blank(1, n_spots, n_mixed, ceiling):
        return
    spots, mixed, top = _spots()
    if int(n_spots) != spots:
        return _say(1, False, "The number of spots is not right. A spot is one different row of x_learn.")
    if int(n_mixed) != mixed:
        return _say(1, False, "The spots are right. The number holding both answers is not: "
                              "a spot holds both if it has at least one yes and at least one no.")
    _say(1, _share(ceiling, top), "The two counts are right. The ceiling is not: each spot gets right "
                                  "the bigger of its yes count and its no count; add those up and divide by the moments.")


def ex2(neuron=...):
    """neuron(inputs, weights, bias): the total, for one moment, with any number of inputs."""
    if _blank(2, neuron):
        return
    cases = (([4.5, 0.75], [1.0, 1.61], -3.98), ([2.0, 3.0, 4.0], [0.5, -1.0, 2.0], 1.0), ([7.0], [3.0], 0.0))
    for inputs, weights, bias in cases:
        want = bias + sum(x * w for x, w in zip(inputs, weights))
        got = _call(2, neuron, list(inputs), list(weights), bias)
        if got is _RAISED:
            return
        if got is None:
            return _say(2, False, "It returns nothing yet.")
        if isinstance(got, (bool, np.bool_)):
            return _say(2, False, "It should return the total, a number. Comparing with zero comes later.")
        try:
            got = float(got)
        except (TypeError, ValueError):
            return _say(2, False, f"It should return the total, a number; it returns {type(got).__name__}.")
        if not np.isclose(float(got), want):
            if np.isclose(float(got), want - bias):
                return _say(2, False, "The bias is missing from the total.")
            if len(inputs) != 2:
                return _say(2, False, f"It is right for two inputs but not for {len(inputs)}. Loop over however many there are.")
            return _say(2, False, f"For inputs {inputs}, weights {weights} and bias {bias} it gives {float(got):.4f}.")
    _say(2, True, "")


def ex3(totals=...):
    """totals(x, w, b): every moment's total at once."""
    if _blank(3, totals):
        return
    x = np.array([[2.5, 0.0], [2.75, 0.625], [3.75, 1.1875], [4.5, 0.75], [4.9375, 0.25]])
    w, b = np.array([1.0, 1.61]), -3.98
    got = _call(3, totals, x, w, b)
    if got is _RAISED:
        return
    if got is None:
        return _say(3, False, "It returns nothing yet.")
    got = np.asarray(got)
    if got.shape != (5,):
        return _say(3, False, f"It should return one total per moment, shape (5,) here; it returns shape {got.shape}.")
    if got.dtype == bool:
        return _say(3, False, "It should return the totals, not whether they are above zero.")
    if np.allclose(got, x @ w):
        return _say(3, False, "The bias is missing from the totals.")
    _say(3, np.allclose(got, x @ w + b), "The totals are not w1 * blocks + w2 * speed + b on section 2's five moments.")


def ex4(W=..., B=...):
    """A line chosen on the learning moments that is as good there as a search finds."""
    if _blank(4, W, B):
        return
    x, y, xs, ys = _data()
    if np.size(W) != 2:
        return _say(4, False, "W should hold the two weights.")
    mine, test = _score(x, y, W, B), _score(xs, ys, W, B)
    _say(4, mine >= _best_learn_score() - 0.005,
         f"Your line gets {mine:.1%} of the learning moments right. A search over directions and cuts finds a better one.",
         f" Your line gets {mine:.1%} of the learning moments right and {test:.1%} of the scoring moments.")


def ex5(k=..., c=..., W=..., B=...):
    """The line W, B rewritten as blocks + k * speed > c."""
    if _blank(5, k, c, W, B):
        return
    W = np.asarray(W, float)
    if np.isclose(float(k), W[0] / W[1]):
        return _say(5, False, "k is upside down. Divide everything by w1, so that the weight on blocks becomes 1.")
    if np.isclose(float(c), B / W[0]):
        return _say(5, False, "c has the wrong sign. Move the bias to the other side of the >.")
    _say(5, np.isclose(float(k), W[1] / W[0], rtol=0.01) and np.isclose(float(c), -B / W[0], rtol=0.01),
         "Divide w1 * blocks + w2 * speed + b > 0 through by w1, then move the bias across.")


def ex6(line_cost=..., hidden_cost=..., W=..., B=...):
    """What the straight line costs, and what no rule on these two numbers can get."""
    if _blank(6, line_cost, hidden_cost, W, B):
        return
    x, y, _, _ = _data()
    top = _spots()[2]
    mine = _score(x, y, W, B)
    if not _share(hidden_cost, 1 - top):
        return _say(6, False, "hidden_cost is 1 minus the ceiling.")
    _say(6, _share(line_cost, top - mine), "line_cost is the ceiling minus your line's accuracy on the learning moments.")


SOLUTIONS = {
    1: '''
# Give every moment the number of its spot.
spots, which = np.unique(x_learn, axis=0, return_inverse=True)
which = which.ravel()
n_spots = len(spots)

# Count per spot: how many moments, and how many of them are "yes".
n_per = np.bincount(which)
yes_per = np.bincount(which, weights=y_learn)

# A spot holds both answers if it has at least one yes and at least one no.
n_mixed = ((yes_per > 0) & (yes_per < n_per)).sum()

# Each spot gets right the bigger of its yes count and its no count.
ceiling = np.maximum(yes_per, n_per - yes_per).sum() / len(x_learn)

print(n_spots, "spots,", n_mixed, f"holding both answers, ceiling {ceiling:.1%}")
''',
    2: '''
def neuron(inputs, weights, bias):
    total = bias
    for x, w in zip(inputs, weights):
        total += x * w
    return total
''',
    3: '''
def totals(x, w, b):
    return x @ w + b
''',
    4: '''
best_score = 0
for angle in np.linspace(0, np.pi / 2, 181):            # a direction every half degree
    w = np.array([np.cos(angle), np.sin(angle)])
    sums = x_learn @ w                                  # two numbers per moment become one
    cuts = np.linspace(sums.min(), sums.max(), 200)
    scores = ((sums[:, None] > cuts[None, :]) == y_learn[:, None]).mean(axis=0)
    if scores.max() > best_score:
        best_score, W, B = scores.max(), w, -cuts[scores.argmax()]     # sum > cut is sum - cut > 0

print(f"W = {W.round(3)}, B = {B:.3f}")
print(f"{accuracy(x_learn, y_learn, W, B):.1%} on the learning moments, "
      f"{accuracy(x_score, y_score, W, B):.1%} on the scoring moments")
''',
    5: '''
k = W[1] / W[0]
c = -B / W[0]
print(f"blocks + {k:.2f} x speed > {c:.2f}")
print(f"standing still: yes from {c:.2f} blocks")
print(f"walking at 1.5: yes from {c - k * 1.5:.2f} blocks")
''',
    6: '''
always_no = (~y_learn).mean()
line = accuracy(x_learn, y_learn, W, B)
line_cost = ceiling - line          # what being straight costs
hidden_cost = 1 - ceiling           # what no rule on these two numbers can get
print(f"always no {always_no:.1%}, your line {line:.1%}, the ceiling {ceiling:.1%}")
print(f"the line costs {line_cost:.1%}; out of reach for any rule: {hidden_cost:.1%}")
''',
    7: '''
w_002, b_002 = np.array([1.0, 1.61]), -3.98
print(f"your line:  {accuracy(x_score, y_score, W, B):.1%} on the scoring moments")
print(f"002's line: {accuracy(x_score, y_score, w_002, b_002):.1%}")

disagree = (totals(x_score, W, B) > 0) != (totals(x_score, w_002, b_002) > 0)
print(disagree.sum(), "moments where the two lines disagree")

# Which spots are they on, and how often is each one a "yes"?
where, which = np.unique(x_score[disagree], axis=0, return_inverse=True)
which = which.ravel()
counts = np.bincount(which)
yes = np.bincount(which, weights=y_score[disagree])
for i in np.argsort(-counts)[:8]:
    print(f"{where[i][0]:.4f} blocks, {where[i][1]:.4f} px/frame: {counts[i]} moments, {int(yes[i])} yes")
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
