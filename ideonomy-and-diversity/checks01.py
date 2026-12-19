"""Checks for the exercises in 01-vendi-score.

    import checks01 as check
    check.ex2(1.38)

Each check works the answer out afresh, so it doesn't depend on what the notebook has run.
A check prints one line and never raises, so "Run All" still gets to the end.
"""
import numpy as np

# A name for each exercise these checks cover, by number. A name never changes once chosen;
# the notebook goes on calling checks by number.
EXERCISES = {1: "two-item-shares", 2: "two-item-score", 3: "equal-similarity-score", 4: "vendi"}


def _grid(n, s):
    """n items, every pair with similarity s, each item with similarity 1 to itself."""
    return np.full((n, n), float(s)) + (1 - s) * np.eye(n)


def _shares(K):
    return np.linalg.eigvalsh(K) / len(K)


def _entropy(p):
    p = p[p > 1e-12]
    return float(-np.sum(p * np.log(p)))


def _score(K):
    return float(np.exp(_entropy(_shares(K))))


def _blank(n, *answers):
    if any(a is ... or a is None for a in answers):
        print(f"Exercise {n}: put your answer in place of the ...")
        return True
    return False


def _say(n, ok, hint=""):
    print(f"Exercise {n}: correct." if ok else f"Exercise {n}: not yet. {hint}")


def _number(x):
    try:
        x = float(np.asarray(x).item())
    except (TypeError, ValueError):
        return None
    return x if np.isfinite(x) else None


def _close(a, b, tol=1e-3):
    return a is not None and abs(a - b) < tol


def _score_hint(given, K):
    """A hint for a wrong score of the grid K."""
    eig = np.linalg.eigvalsh(K)
    if _close(given, _entropy(_shares(K))):
        return "That is the entropy. The score is e raised to the entropy."
    if _close(given, float(np.exp(_entropy(eig)))):
        return "Divide the eigenvalues by n before taking the entropy."
    if any(_close(given, float(np.exp(_entropy(_shares(K)) / np.log(base)))) for base in (2, 10)):
        return "Use the natural log, np.log, for the entropy, and np.exp after it."
    if given is not None and not 1 <= given <= len(K):
        return f"The score of {len(K)} items is always between 1 and {len(K)}."
    return "Work the steps in order: eigenvalues, divide by n, entropy, exponential."


def ex1(shares=...):
    """The shares (eigenvalues of K / n) of the 2 x 2 grid with s = 0.8, in either order."""
    if _blank(1, shares):
        return
    try:
        got = np.sort(np.asarray(shares, dtype=float).ravel())
    except (TypeError, ValueError):
        return _say(1, False, "Give the two shares as a list or an array of numbers.")
    if got.shape != (2,):
        return _say(1, False, f"A 2 x 2 grid has two shares; this has {got.size}.")
    if np.allclose(got, [0.2, 1.8], atol=1e-6):
        return _say(1, False, "Those are the eigenvalues of K. Divide each by n = 2.")
    _say(1, np.allclose(got, [0.1, 0.9], atol=1e-6), "The eigenvalues of K are 1 + s and 1 - s; the shares add up to 1.")


def ex2(score=...):
    """The Vendi score of the 2 x 2 grid with s = 0.8."""
    if _blank(2, score):
        return
    K, given = _grid(2, 0.8), _number(score)
    if given is None:
        return _say(2, False, "Give the score as one number.")
    _say(2, _close(given, _score(K)), _score_hint(given, K))


def ex3(score=...):
    """The Vendi score of 4 items, every pair with similarity 0.5."""
    if _blank(3, score):
        return
    K, given = _grid(4, 0.5), _number(score)
    if given is None:
        return _say(3, False, "Give the score as one number.")
    if _close(given, _score(_grid(3, 0.5))):
        return _say(3, False, "That is the score for 3 items, from section 10. This grid has 4.")
    _say(3, _close(given, _score(K)), _score_hint(given, K))


# The grids exercise 4 is tried on: (what it is, the grid).
CASES = [
    ("two items with similarity 0.5", _grid(2, 0.5)),
    ("two items with similarity 0.8", _grid(2, 0.8)),
    ("three identical items", np.ones((3, 3))),
    ("four distinct items", np.eye(4)),
    ("four items with similarity 0.5", _grid(4, 0.5)),
    ("five ideas, each said twice", np.kron(np.eye(5), np.ones((2, 2)))),
]


def ex4(vendi=...):
    """vendi(K): the Vendi score of any similarity grid K."""
    if _blank(4, vendi):
        return
    if not callable(vendi):
        return _say(4, False, "Pass the function itself, vendi, without calling it.")
    for what, K in CASES:
        try:
            with np.errstate(all="ignore"):
                got = vendi(K.copy())
        except Exception as e:  # his code may raise anything; the notebook must keep running
            return _say(4, False, f"On {what} it raised {type(e).__name__}: {' '.join(str(e).split())[:120]}")
        given, want = _number(got), _score(K)
        if got is None:   # the body is still `...`, or it forgot to return
            if what == CASES[0][0]:
                _blank(4, None)
                return
            return _say(4, False, f"On {what} it returned None.")
        if given is None:
            hint = "Drop the zero shares before the entropy (section 7)." if np.any(_shares(K) < 1e-9) else "Return one number."
            return _say(4, False, f"On {what} it returned {got!r}. {hint}")
        if not _close(given, want):
            return _say(4, False, f"On {what} it returned {given:.4f}; the score is {want:.4f}.")
    _say(4, True)
