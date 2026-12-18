"""Notebook 01: traversal. Source of truth for 01-traversal.ipynb
(regenerate with: python tools/dsa_sync.py arrays/01-traversal.ipynb).

Each section's first exercise shows the syntax; the two reps after it don't,
and each changes one thing. Each check runs `setup` fresh, so experiments
that change the notebook's `temps` can't skew later exercises.
"""

from teach import Exercise

TITLE = "Arrays 1: traversal"

INTRO = """\
Nine ways to walk a list, one atom each. Most array problems are one of these loops plus a little bookkeeping, so these should come without thinking. Each section shows the syntax once, then asks for it twice more without the cue, changing one thing each time.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When something fails, look at the failing input and ask which atom you misused or skipped.

Most exercises use a week of daily high temperatures, `temps` below."""

TEMPS = "temps = [61, 64, 59, 70, 72, 68]"
SETUP_CELL = TEMPS

S = ["1. By value", "2. By index", "3. Index and value together", "4. Values, backwards",
     "5. Index, backwards", "6. Neighbors", "7. Carrying state", "8. Stopping early", "9. Steps"]

SECTIONS = {
    S[0]: "When you only need each element, loop over the list itself: `for x in temps:`. There's no index to get wrong.",
    S[1]: "When you need to *write* to the list, you need the slot, so loop over indices: `for i in range(len(temps)):`.",
    S[2]: "`enumerate(temps)` yields `(i, x)` pairs. Reach for it whenever you need both, instead of `range(len(...))` plus `temps[i]`.",
    S[3]: "When you only need the values, `for x in reversed(temps):`. It's section 1 run backwards, with no index to get wrong.",
    S[4]: "When you need the index, count down: `range(len(temps) - 1, -1, -1)`. The arguments are start, stop *before*, step, so the stop is `-1` to include index 0.",
    S[5]: "Many problems compare each element with the one before it. `zip(xs, xs[1:])` yields `(previous, current)` pairs and stops at the end on its own.",
    S[6]: "Some loops carry a value forward: a total, a maximum, a count. Set it up before the loop, update it inside, and record it if you need every step.",
    S[7]: "When you're looking for the first thing that fits, return the moment you find it. The line after the loop runs only if nothing matched.",
    S[8]: "Slices take a step: `xs[start:stop:step]`, and any part can be left out.",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. Which of these nine could you write with a value loop, and which really need the index? What gives it away?
2. `reversed(xs)` and `xs[::-1]` give the same values. What does each cost in time and memory, and when would the difference matter?"""

INTS = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 12))],)"
NONEMPTY = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(1, 12))],)"
INTS_T = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 12))], r.randint(-9, 9))"
R_TEMPS = "lambda r: ([r.randint(0, 12) for _ in range(r.randint(0, 10))],)"
R_TEMPS_T = "lambda r: ([r.randint(0, 12) for _ in range(r.randint(0, 10))], r.randint(0, 12))"
R_TEMPS_D = "lambda r: ([r.randint(0, 12) for _ in range(r.randint(0, 10))], r.randint(-10, 10))"
R_XS = "lambda r: ([r.randint(-100, 100) for _ in range(r.randint(0, 10))],)"
SMALL_V = "lambda r: ([r.randint(0, 3) for _ in range(r.randint(0, 12))], r.randint(0, 3))"

EXERCISES = {
    # ---------- 1. By value ----------
    "by-value": Exercise(
        spec={"sig": "count_above(temps: list[int], t: int) -> int", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100", "0 <= t <= 100"]},
        rating=2,
        section=S[0],
        prompt="Write `count_above(temps, t)`, the number of readings above `t`.",
        setup=TEMPS,
        tests=f"""assert count_above(temps, 65) == 3

assert count_above(temps, 64) == 3

assert count_above(temps, 100) == 0

assert count_above([], 0) == 0

against(count_above, lambda xs, t: sum(x > t for x in xs), {R_TEMPS_T})""",
        solution="""def count_above(temps, t):
    n = 0
    for x in temps:
        if x > t:
            n += 1
    return n""",
        pythonic="""def count_above(temps, t):
    return sum(x > t for x in temps)""",
        notes="A count is a sum of comparisons: `True` counts as 1.",
    ),
    "by-value-sum": Exercise(
        spec={"sig": "total_above(temps: list[int], t: int) -> int", "where": ["0 <= len(temps) <= 20", "-100 <= temps[i] <= 100", "-100 <= t <= 100"]},
        rating=2,
        section=S[0],
        prompt="Write `total_above(temps, t)`, the sum of the readings above `t`.",
        setup=TEMPS,
        tests=f"""assert total_above(temps, 65) == 210

assert total_above(temps, 100) == 0

assert total_above([], 0) == 0

against(total_above, lambda xs, t: sum(x for x in xs if x > t), {INTS_T})""",
        solution="""def total_above(temps, t):
    s = 0
    for x in temps:
        if x > t:
            s += x
    return s""",
        pythonic="""def total_above(temps, t):
    return sum(x for x in temps if x > t)""",
        notes="Same loop as `count_above`; only what you add changes: `x` instead of 1.",
    ),
    "by-value-between": Exercise(
        spec={"sig": "count_between(temps: list[int], lo: int, hi: int) -> int", "where": ["0 <= len(temps) <= 20", "-100 <= temps[i] <= 100", "-100 <= lo <= hi <= 100"]},
        rating=2,
        section=S[0],
        prompt="Write `count_between(temps, lo, hi)`, the number of readings from `lo` to `hi`, both included.",
        setup=TEMPS,
        tests=f"""assert count_between(temps, 60, 70) == 4

assert count_between(temps, 64, 64) == 1

assert count_between(temps, 80, 90) == 0

assert count_between([], 0, 1) == 0

against(count_between, lambda xs, lo, hi: sum(lo <= x <= hi for x in xs), lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 12))], r.randint(-9, 0), r.randint(0, 9)))""",
        solution="""def count_between(temps, lo, hi):
    n = 0
    for x in temps:
        if lo <= x <= hi:
            n += 1
    return n""",
        pythonic="""def count_between(temps, lo, hi):
    return sum(lo <= x <= hi for x in temps)""",
        notes="Python chains comparisons: `lo <= x <= hi` means `lo <= x and x <= hi`.",
    ),
    # ---------- 2. By index ----------
    "by-index": Exercise(
        spec={"sig": "clamp(temps: list[int], hi: int) -> None", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100", "0 <= hi <= 100"], "in_place": ["temps"]},
        rating=2,
        section=S[1],
        prompt="Write `clamp(temps, hi)`: replace every reading above `hi` with `hi`.",
        setup=TEMPS,
        tests=f"""xs = [61, 64, 59, 70, 72, 68]
clamp(xs, 65)
assert xs == [61, 64, 59, 65, 65, 65]

xs = []
clamp(xs, 1)
assert xs == []

assert clamp([1], 0) is None

against(lambda xs, hi: (clamp(xs, hi), xs), lambda xs, hi: (None, [min(x, hi) for x in xs]), {R_TEMPS_T})""",
        solution="""def clamp(temps, hi):
    for i in range(len(temps)):
        if temps[i] > hi:
            temps[i] = hi""",
        notes="A value loop can't do this: `x = hi` rebinds the name `x`, not the slot in the list. No comprehension either: it changes the list in place.",
    ),
    "by-index-floor": Exercise(
        spec={"sig": "raise_floor(temps: list[int], lo: int) -> None", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100", "0 <= lo <= 100"], "in_place": ["temps"]},
        rating=2,
        section=S[1],
        prompt="Write `raise_floor(temps, lo)`: every reading below `lo` becomes `lo`.",
        setup=TEMPS,
        tests=f"""xs = [61, 64, 59, 70]
raise_floor(xs, 62)
assert xs == [62, 64, 62, 70]

xs = [5, 6]
raise_floor(xs, 0)
assert xs == [5, 6]

xs = []
raise_floor(xs, 1)
assert xs == []

assert raise_floor([1], 5) is None

against(lambda xs, lo: (raise_floor(xs, lo), xs), lambda xs, lo: (None, [max(x, lo) for x in xs]), {R_TEMPS_T})""",
        solution="""def raise_floor(temps, lo):
    for i in range(len(temps)):
        if temps[i] < lo:
            temps[i] = lo""",
        notes="Writing needs the slot, so loop over indexes and set `temps[i] = lo` wherever the reading is below `lo`; it's `clamp` with the comparison flipped.",
    ),
    "by-index-shift": Exercise(
        spec={"sig": "shift(temps: list[int], d: int) -> None", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100", "-10 <= d <= 10"], "in_place": ["temps"]},
        rating=2,
        section=S[1],
        prompt="Write `shift(temps, d)`: add `d` to every reading.",
        setup=TEMPS,
        tests=f"""xs = [1, 2, 3]
shift(xs, -1)
assert xs == [0, 1, 2]

xs = []
shift(xs, 5)
assert xs == []

assert shift([1], 1) is None

against(lambda xs, d: (shift(xs, d), xs), lambda xs, d: (None, [x + d for x in xs]), {R_TEMPS_D})""",
        solution="""def shift(temps, d):
    for i in range(len(temps)):
        temps[i] += d""",
        notes="No condition this time: every slot changes. `temps = [x + d for x in temps]` inside the function builds a new list and leaves the caller's alone.",
    ),
    # ---------- 3. Index and value together ----------
    "enumerate": Exercise(
        spec={"sig": "indices_above(temps: list[int], t: int) -> list[int]", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100", "0 <= t <= 100"]},
        rating=2,
        section=S[2],
        prompt="Write `indices_above(temps, t)`, a list of the indices whose reading is above `t`.",
        setup=TEMPS,
        tests=f"""assert indices_above(temps, 65) == [3, 4, 5]

assert indices_above(temps, 100) == []

assert indices_above([], 0) == []

against(indices_above, lambda xs, t: [i for i, x in enumerate(xs) if x > t], {R_TEMPS_T})""",
        solution="""def indices_above(temps, t):
    out = []
    for i, x in enumerate(temps):
        if x > t:
            out.append(i)
    return out""",
        pythonic="""def indices_above(temps, t):
    return [i for i, x in enumerate(temps) if x > t]""",
        notes="`enumerate` gives `(index, value)` pairs: no `temps[i]` lookups. It's a filter (each index goes in or out on its own), so a comprehension fits.",
    ),
    "enumerate-of": Exercise(
        spec={"sig": "indices_of(xs: list[int], v: int) -> list[int]", "where": ["0 <= len(xs) <= 20", "0 <= xs[i] <= 5", "0 <= v <= 5"]},
        rating=2,
        section=S[2],
        prompt="Write `indices_of(xs, v)`, a list of every index where `xs` holds `v`.",
        setup="",
        tests=f"""assert indices_of([3, 1, 3, 3], 3) == [0, 2, 3]

assert indices_of([1], 2) == []

assert indices_of([], 0) == []

against(indices_of, lambda xs, v: [i for i in range(len(xs)) if xs[i] == v], {SMALL_V})""",
        solution="""def indices_of(xs, v):
    out = []
    for i, x in enumerate(xs):
        if x == v:
            out.append(i)
    return out""",
        pythonic="""def indices_of(xs, v):
    return [i for i, x in enumerate(xs) if x == v]""",
        notes="`xs.index(v)` finds only the first one.",
    ),
    "enumerate-pairs": Exercise(
        spec={"sig": "pairs_above(temps: list[int], t: int) -> list[tuple[int, int]]", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100", "0 <= t <= 100"]},
        rating=2,
        section=S[2],
        prompt="Write `pairs_above(temps, t)`, a list of `(day, reading)` tuples for the readings above `t`.",
        setup=TEMPS,
        tests=f"""assert pairs_above(temps, 65) == [(3, 70), (4, 72), (5, 68)]

assert pairs_above(temps, 100) == []

assert pairs_above([], 0) == []

against(pairs_above, lambda xs, t: [(i, x) for i, x in enumerate(xs) if x > t], {R_TEMPS_T})""",
        solution="""def pairs_above(temps, t):
    out = []
    for i, x in enumerate(temps):
        if x > t:
            out.append((i, x))
    return out""",
        pythonic="""def pairs_above(temps, t):
    return [(i, x) for i, x in enumerate(temps) if x > t]""",
        notes="`enumerate` already yields these tuples; you keep the ones you want.",
    ),
    # ---------- 4. Values, backwards ----------
    "reverse-values": Exercise(
        spec={"sig": "newest_first_above(temps: list[int], t: int) -> list[int]", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100", "0 <= t <= 100"]},
        rating=2,
        section=S[3],
        prompt="Write `newest_first_above(temps, t)`, the readings above `t`, newest first.",
        setup=TEMPS,
        tests=f"""assert newest_first_above(temps, 65) == [68, 72, 70]

assert newest_first_above(temps, 100) == []

assert newest_first_above([], 0) == []

against(newest_first_above, lambda xs, t: [x for x in xs[::-1] if x > t], {R_TEMPS_T})""",
        solution="""def newest_first_above(temps, t):
    out = []
    for x in reversed(temps):
        if x > t:
            out.append(x)
    return out""",
        pythonic="""def newest_first_above(temps, t):
    return [x for x in reversed(temps) if x > t]""",
        notes="`reversed(xs)` walks backwards without copying (`xs[::-1]` builds a new list). It's a filter, so a comprehension fits.",
    ),
    "reverse-values-all": Exercise(
        spec={"sig": "newest_first(temps: list[int]) -> list[int]", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100"]},
        rating=2,
        section=S[3],
        prompt="Write `newest_first(temps)`, a new list of every reading, newest first.",
        setup=TEMPS,
        tests=f"""assert unchanged(newest_first, temps) == [68, 72, 70, 59, 64, 61]

assert newest_first([5]) == [5]

assert newest_first([]) == []

against(newest_first, lambda xs: xs[::-1], {R_TEMPS})""",
        solution="""def newest_first(temps):
    out = []
    for x in reversed(temps):
        out.append(x)
    return out""",
        pythonic="""def newest_first(temps):
    return temps[::-1]""",
        notes="The slice is the canonical reversed copy. `list(reversed(temps))` gives the same list, but it's not what experienced Python programmers write: `reversed()` only saves memory when you walk the values without keeping them. `temps.reverse()` would flip the caller's list in place and return `None`.",
    ),
    "reverse-values-capped": Exercise(
        spec={"sig": "newest_first_capped(temps: list[int], hi: int) -> list[int]", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100", "0 <= hi <= 100"]},
        rating=2,
        section=S[3],
        prompt="Write `newest_first_capped(temps, hi)`: every reading, newest first, with any reading above `hi` given as `hi`.",
        setup=TEMPS,
        tests=f"""assert newest_first_capped(temps, 65) == [65, 65, 65, 59, 64, 61]

assert newest_first_capped(temps, 100) == [68, 72, 70, 59, 64, 61]

assert newest_first_capped([], 0) == []

against(newest_first_capped, lambda xs, hi: [min(x, hi) for x in xs[::-1]], {R_TEMPS_T})""",
        solution="""def newest_first_capped(temps, hi):
    out = []
    for x in reversed(temps):
        if x > hi:
            out.append(hi)
        else:
            out.append(x)
    return out""",
        pythonic="""def newest_first_capped(temps, hi):
    return [min(x, hi) for x in reversed(temps)]""",
        notes="A map, not a filter: every reading comes out, some changed.",
    ),
    # ---------- 5. Index, backwards ----------
    "reverse-index": Exercise(
        spec={"sig": "last_above(temps: list[int], t: int) -> int", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100", "0 <= t <= 100"]},
        rating=2,
        section=S[4],
        prompt="Write `last_above(temps, t)`, the index of the last reading above `t`, or `-1`.",
        setup=TEMPS,
        tests=f"""assert last_above(temps, 65) == 5

assert last_above([70, 50, 50], 65) == 0

assert last_above(temps, 100) == -1

assert last_above([], 0) == -1

against(last_above, lambda xs, t: max((i for i, x in enumerate(xs) if x > t), default=-1), {R_TEMPS_T})""",
        solution="""def last_above(temps, t):
    for i in range(len(temps) - 1, -1, -1):
        if temps[i] > t:
            return i
    return -1""",
        notes="Start at `len(xs) - 1`, stop *before* `-1` (so index 0 is included), step `-1`. No comprehension: it stops early.",
    ),
    "reverse-index-of": Exercise(
        spec={"sig": "last_index_of(xs: list[int], v: int) -> int", "where": ["0 <= len(xs) <= 20", "0 <= xs[i] <= 5", "0 <= v <= 5"]},
        rating=2,
        section=S[4],
        prompt="Write `last_index_of(xs, v)`, the index of the last `v` in `xs`, or `-1`.",
        setup="",
        tests=f"""assert last_index_of([3, 1, 3], 3) == 2

assert last_index_of([3, 1], 3) == 0

assert last_index_of([1, 2], 5) == -1

assert last_index_of([], 0) == -1

against(last_index_of, lambda xs, v: max((i for i, x in enumerate(xs) if x == v), default=-1), {SMALL_V})""",
        solution="""def last_index_of(xs, v):
    for i in range(len(xs) - 1, -1, -1):
        if xs[i] == v:
            return i
    return -1""",
        notes="Searching from the end means the first hit is the last one.",
    ),
    "reverse-index-all": Exercise(
        spec={"sig": "indices_newest_first_above(temps: list[int], t: int) -> list[int]", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100", "0 <= t <= 100"]},
        rating=2,
        section=S[4],
        prompt="Write `indices_newest_first_above(temps, t)`, the indices of the readings above `t`, last day first.",
        setup=TEMPS,
        tests=f"""assert indices_newest_first_above(temps, 65) == [5, 4, 3]

assert indices_newest_first_above([70, 50], 65) == [0]

assert indices_newest_first_above(temps, 100) == []

assert indices_newest_first_above([], 0) == []

against(indices_newest_first_above, lambda xs, t: [i for i in range(len(xs) - 1, -1, -1) if xs[i] > t], {R_TEMPS_T})""",
        solution="""def indices_newest_first_above(temps, t):
    out = []
    for i in range(len(temps) - 1, -1, -1):
        if temps[i] > t:
            out.append(i)
    return out""",
        pythonic="""def indices_newest_first_above(temps, t):
    return [i for i in range(len(temps) - 1, -1, -1) if temps[i] > t]""",
        notes="No early stop this time, so it's a filter and a comprehension fits.",
    ),
    # ---------- 6. Neighbors ----------
    "adjacent-pairs": Exercise(
        spec={"sig": "rises(temps: list[int]) -> int", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100"]},
        rating=2,
        section=S[5],
        prompt="Write `rises(temps)`, the number of days warmer than the day before.",
        setup=TEMPS,
        tests=f"""assert rises(temps) == 3

assert rises([3, 3, 4]) == 1

assert rises([5]) == 0

assert rises([]) == 0

against(rises, lambda xs: sum(xs[i] > xs[i - 1] for i in range(1, len(xs))), {R_TEMPS})""",
        solution="""def rises(temps):
    n = 0
    for a, b in zip(temps, temps[1:]):
        if b > a:
            n += 1
    return n""",
        pythonic="""def rises(temps):
    return sum(b > a for a, b in zip(temps, temps[1:]))""",
        notes="`zip` stops at the shorter list, so there's no off-by-one to guard. `itertools.pairwise(temps)` does the same without the slice copy.",
    ),
    "adjacent-diffs": Exercise(
        spec={"sig": "changes(temps: list[int]) -> list[int]", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100"]},
        rating=2,
        section=S[5],
        prompt="Write `changes(temps)`, the list of day-to-day changes: each reading minus the one before it.",
        setup=TEMPS,
        tests=f"""assert changes(temps) == [3, -5, 11, 2, -4]

assert changes([5]) == []

assert changes([]) == []

against(changes, lambda xs: [xs[i] - xs[i - 1] for i in range(1, len(xs))], {R_TEMPS})""",
        solution="""def changes(temps):
    out = []
    for a, b in zip(temps, temps[1:]):
        out.append(b - a)
    return out""",
        pythonic="""def changes(temps):
    return [b - a for a, b in zip(temps, temps[1:])]""",
        notes="One shorter than the input: `n` readings have `n - 1` gaps.",
    ),
    "adjacent-peaks": Exercise(
        spec={"sig": "peaks(temps: list[int]) -> int", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100"]},
        rating=2,
        section=S[5],
        prompt="Write `peaks(temps)`, the number of days warmer than both the day before and the day after. The first and last days don't count.",
        setup=TEMPS,
        tests=f"""assert peaks(temps) == 2

assert peaks([1, 3, 1]) == 1

assert peaks([1, 3, 3, 1]) == 0

assert peaks([1, 2]) == 0

assert peaks([]) == 0

against(peaks, lambda xs: sum(xs[i - 1] < xs[i] > xs[i + 1] for i in range(1, len(xs) - 1)), {R_TEMPS})""",
        solution="""def peaks(temps):
    n = 0
    for a, b, c in zip(temps, temps[1:], temps[2:]):
        if b > a and b > c:
            n += 1
    return n""",
        pythonic="""def peaks(temps):
    return sum(a < b > c for a, b, c in zip(temps, temps[1:], temps[2:]))""",
        notes="`zip` takes any number of lists, so a window of three is one more slice.",
    ),
    # ---------- 7. Carrying state ----------
    "running-total": Exercise(
        spec={"sig": "running(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-100 <= xs[i] <= 100"]},
        rating=2,
        section=S[6],
        prompt="Write `running(xs)`, the list of running sums. For `[1, 2, 3, 4]` that's `[1, 3, 6, 10]`.",
        setup=TEMPS,
        tests=f"""assert running([1, 2, 3, 4]) == [1, 3, 6, 10]

assert running([]) == []

assert running([3, -5, 1]) == [3, -2, -1]

assert running(temps)[-1] == sum(temps)

against(running, lambda xs: [sum(xs[:i + 1]) for i in range(len(xs))], {R_XS})""",
        solution="""def running(xs):
    out, total = [], 0
    for x in xs:
        total += x
        out.append(total)
    return out""",
        pythonic="""from itertools import accumulate

def running(xs):
    return list(accumulate(xs))""",
        notes="No comprehension: each step depends on the one before. The library has it, though. This loop comes back as prefix sums.",
    ),
    "state-max": Exercise(
        spec={"sig": "warmest(temps: list[int]) -> int", "where": ["1 <= len(temps) <= 20", "-100 <= temps[i] <= 100"]},
        rating=2,
        section=S[6],
        prompt="Write `warmest(temps)`, the highest reading, without `max()`.",
        setup=TEMPS,
        tests=f"""assert warmest(temps) == 72

assert warmest([5]) == 5

assert warmest([-3, -1, -2]) == -1

against(warmest, max, {NONEMPTY})""",
        solution="""def warmest(temps):
    best = temps[0]
    for x in temps:
        if x > best:
            best = x
    return best""",
        pythonic="""def warmest(temps):
    return max(temps)""",
        notes="Start from the first reading, not 0: 0 is wrong when every reading is negative. The Pythonic form breaks this exercise's rule on purpose: in real code it's just `max(temps)`. There's no clean Pythonic form without `max()`: `sorted(temps)[-1]` sorts the whole list, O(n log n), to read one value, and `functools.reduce` is this loop in disguise.",
    ),
    "state-running-max": Exercise(
        spec={"sig": "running_max(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 20", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S[6],
        prompt="Write `running_max(xs)`, the warmest reading so far at each step. For `[1, 3, 2, 5]` that's `[1, 3, 3, 5]`.",
        setup=TEMPS,
        tests=f"""assert running_max([1, 3, 2, 5]) == [1, 3, 3, 5]

assert running_max([-2, -5]) == [-2, -2]

assert running_max([]) == []

from itertools import accumulate
against(running_max, lambda xs: list(accumulate(xs, max)), {INTS})""",
        solution="""def running_max(xs):
    out = []
    for x in xs:
        if not out or x > out[-1]:
            out.append(x)
        else:
            out.append(out[-1])
    return out""",
        pythonic="""from itertools import accumulate

def running_max(xs):
    return list(accumulate(xs, max))""",
        notes="The state is the last thing recorded, so `out[-1]` can carry it. `accumulate` takes any two-argument function.",
    ),
    # ---------- 8. Stopping early ----------
    "first-match": Exercise(
        spec={"sig": "first_above(temps: list[int], t: int) -> int", "where": ["0 <= len(temps) <= 10", "0 <= temps[i] <= 100", "0 <= t <= 100"]},
        rating=2,
        section=S[7],
        prompt="Write `first_above(temps, t)`, the index of the first reading above `t`, or `-1`.",
        setup=TEMPS,
        tests=f"""assert first_above(temps, 65) == 3

assert first_above(temps, 60) == 0

assert first_above(temps, 100) == -1

assert first_above([], 0) == -1

against(first_above, lambda xs, t: next((i for i, x in enumerate(xs) if x > t), -1), {R_TEMPS_T})""",
        solution="""def first_above(temps, t):
    for i, x in enumerate(temps):
        if x > t:
            return i
    return -1""",
        pythonic="""def first_above(temps, t):
    return next((i for i, x in enumerate(temps) if x > t), -1)""",
        notes="`return` stops at the first hit. A list comprehension can't stop early, but `next()` over a generator takes just the first match, with `-1` as the default.",
    ),
    "early-any": Exercise(
        spec={"sig": "any_freezing(temps: list[int | None]) -> bool", "where": ["0 <= len(temps) <= 10", {"text": "0 <= temps[i] <= 100, except that items after the first one at or below 32 may be None", "check": "all(x is None or 0 <= x <= 100 for x in temps) and (None not in temps or any(x <= 32 for x in temps[:temps.index(None)]))"}]},
        rating=2,
        section=S[7],
        prompt="Write `any_freezing(temps)`: `True` if any reading is 32 or below, else `False`. Stop looking once you know.",
        setup=TEMPS,
        tests="""assert any_freezing(temps) is False

assert any_freezing([40, 31, 50]) is True

assert any_freezing([32]) is True

assert any_freezing([]) is False

assert any_freezing([30, None]) is True""",
        solution="""def any_freezing(temps):
    for x in temps:
        if x <= 32:
            return True
    return False""",
        pythonic="""def any_freezing(temps):
    return any(x <= 32 for x in temps)""",
        notes="The `None` case checks that you stopped: comparing `None` to 32 raises. `any()` over a generator stops at the first `True`.",
    ),
    "early-all": Exercise(
        spec={"sig": "all_above(temps: list[int | None], t: int) -> bool", "where": ["0 <= len(temps) <= 10", {"text": "0 <= temps[i] <= 100, except that items after the first one at or below t may be None", "check": "all(x is None or 0 <= x <= 100 for x in temps) and (None not in temps or any(x <= t for x in temps[:temps.index(None)]))"}, "0 <= t <= 100"]},
        rating=2,
        section=S[7],
        prompt="Write `all_above(temps, t)`: `True` if every reading is above `t`, else `False`. Stop looking once you know.",
        setup=TEMPS,
        tests="""assert all_above(temps, 58) is True

assert all_above(temps, 60) is False

assert all_above([50, None], 60) is False

assert all_above([], 0) is True""",
        solution="""def all_above(temps, t):
    for x in temps:
        if x <= t:
            return False
    return True""",
        pythonic="""def all_above(temps, t):
    return all(x > t for x in temps)""",
        notes="Look for a counterexample and stop at the first one. An empty list has none, so it's `True`.",
    ),
    # ---------- 9. Steps ----------
    "every-other": Exercise(
        spec={"sig": "every_other(xs: list[int], start: int) -> list[int]", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 100", "0 <= start <= len(xs)"]},
        rating=1,
        section=S[8],
        prompt="Write `every_other(xs, start)`, the readings at `start`, `start + 2`, and so on.",
        setup=TEMPS,
        tests="""assert every_other(temps, 0) == [61, 59, 72]

assert every_other(temps, 1) == [64, 70, 68]

assert every_other([], 0) == []""",
        solution="""def every_other(xs, start):
    return xs[start::2]""",
        notes="Here the slice is the atom, not a shortcut for a loop: `xs[start:stop:step]`, any part can be left out, and a negative step walks backwards.",
    ),
    "step-kth": Exercise(
        spec={"sig": "every_kth(xs: list[int], k: int) -> list[int]", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10", "1 <= k <= 10"]},
        rating=1,
        section=S[8],
        prompt="Write `every_kth(xs, k)`, the items at index 0, `k`, `2k`, and so on.",
        setup="",
        tests="""assert every_kth(list(range(10)), 3) == [0, 3, 6, 9]

assert every_kth([1, 2], 5) == [1]

assert every_kth([1, 2, 3], 1) == [1, 2, 3]

assert every_kth([], 2) == []""",
        solution="""def every_kth(xs, k):
    return xs[::k]""",
        notes="Start and stop left out; the step can be any variable.",
    ),
    "step-backwards": Exercise(
        spec={"sig": "backwards_every_other(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10"]},
        rating=1,
        section=S[8],
        prompt="Write `backwards_every_other(xs)`: the last item, then every other one going back toward the start.",
        setup="",
        tests="""assert backwards_every_other([1, 2, 3, 4, 5]) == [5, 3, 1]

assert backwards_every_other([1, 2, 3, 4]) == [4, 2]

assert backwards_every_other([7]) == [7]

assert backwards_every_other([]) == []""",
        solution="""def backwards_every_other(xs):
    return xs[::-2]""",
        notes="With a negative step, a left-out start means the last item.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("by-value", "by-index", "enumerate", "reverse-values", "reverse-index", "neighbors", "carrying-state", "stopping-early", "steps")
