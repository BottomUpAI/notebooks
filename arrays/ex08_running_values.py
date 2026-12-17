"""Notebook 08: running values. Source of truth for 08-running-values.ipynb
(regenerate with: python tools/dsa_sync.py arrays/08-running-values.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 8: running values"

INTRO = """\
Three kinds of state carried across a list. A running sum is the total so far. A running max or min is the best so far. A prefix-sum list keeps every running sum, so that any range sum becomes one subtraction.

The meaning line says what the carried value covers: which items, and whether the current one is in yet. Write the meaning line and the three answers (start, step, exit) as comments before the code.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When a check fails, go back to your meaning line, not the symptom."""

S1, S2, S3 = ("1. Running sums", "2. Running max and min", "3. Prefix sums")

SECTIONS = {
    S1: """\
A running sum is carried state with a meaning you can check: after reading `xs[:i]`, the total is `sum(xs[:i])`. In 02 and 04 you carried a total to the end, or wrote it back in place. Here the totals along the way are the answer.

```python
def running_sums(xs):
    out = []
    t = 0
    for x in xs:          # meaning: t is the sum of the items read so far, and out holds every total up to here
        t += x
        out.append(t)
    return out
```

The three questions:

1. **Start.** Nothing has been read, so `t` is 0 and `out` is empty.
2. **Step.** Adding `x` makes `t` the sum through `x`, and that total is appended.
3. **Exit.** Everything has been read, so `out` holds one total per item.

Two things to pin down every time, because the reps change both. Does the total include the current item yet, or only the ones before it? And is the answer a count of items or an index? Those differ by one, and the meaning line is where you decide.""",
    S2: """\
A running max or min is carried state too: after reading `xs[:i]`, `best` is the largest of them. What decides the code is what `best` is before anything has been read.

There are two honest starts. Start from the first item and loop from 1, which needs a list that isn't empty. Or start from a value that loses to everything, `float('-inf')` for a max and `float('inf')` for a min, and loop from 0. A start of 0 is neither: it's wrong as soon as every item is negative.

```python
def argmax(xs):           # xs is not empty
    best = 0
    for i in range(1, len(xs)):   # meaning: best is the index of the first largest item in xs[:i]
        if xs[i] > xs[best]:
            best = i
    return best
```

The three questions:

1. **Start.** `i = 1`: `xs[:1]` is one item, and index 0 is its largest.
2. **Step.** `xs[i]` replaces `best` only if it's strictly larger, so a tie keeps the earlier one.
3. **Exit.** `i == len(xs)`, so `best` is the first largest of the whole list.

Carrying the index instead of the value loses nothing, since `xs[best]` is the value. The strict `>` is a decision, not a detail: `>=` would return the last largest instead.""",
    S3: """\
A prefix-sum list answers any range sum with one subtraction. `prefix[i]` is the sum of `xs[:i]`, the first `i` items, so the list has `len(xs) + 1` slots and `prefix[0]` is 0.

```python
def prefix_sums(xs):
    n = len(xs)
    prefix = [0] * (n + 1)
    for i in range(n):    # meaning: for every j <= i, prefix[j] is the sum of xs[:j]
        prefix[i + 1] = prefix[i] + xs[i]
    return prefix
```

The three questions:

1. **Start.** `i = 0`: only `prefix[0]` is covered, and the sum of no items is 0.
2. **Step.** `xs[:i + 1]` is `xs[:i]` plus `xs[i]`, so its sum is `prefix[i] + xs[i]`.
3. **Exit.** `i == n`, so every slot from 0 to `n` holds its sum.

The extra slot is what keeps the arithmetic clean. The sum of `xs[lo:hi]` is everything before `hi` minus everything before `lo`: `prefix[hi] - prefix[lo]`, with no `+ 1` or `- 1` anywhere. It's 03's half-open range again: `prefix` is indexed by boundaries, not by items.

The other layout, where slot `i` holds the sum through `xs[i]`, is the `running_sums` list from section 1. It works, but a range that starts at 0 then needs a special case. If a `- 1` shows up in your range arithmetic, check which layout you built.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. `prefix` has `n + 1` slots and `running_sums` has `n`: rewrite `span_sum` for the `n`-slot layout in your head. Where does the special case appear, and what is it saying about the empty prefix?
2. `max_rise` never looks back: why is it safe to forget every earlier price except the lowest? And could `best_window` drop the prefix list for one running sum that adds the item entering and subtracts the one leaving?"""

LISTS = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 9))],)"
NONEMPTY = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(1, 9))],)"
WITH_GOAL = "lambda r: ([r.randint(-5, 9) for _ in range(r.randint(0, 8))], r.randint(-3, 25))"
WITH_DEFAULT = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 6))], r.randint(-9, 9))"
WINDOWS = "lambda r: (lambda xs: (xs, r.randint(1, len(xs))))([r.randint(-9, 9) for _ in range(r.randint(1, 9))])"

PREFIX_SETUP = "xs = [3, 1, 4, 1, 5]\nprefix = [0, 3, 4, 8, 9, 14]"

EXERCISES = {
    # ---------- 1. Running sums ----------
    "sum-running": Exercise(
        spec={"sig": "running_sums(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `running_sums(xs)`: a new list whose item `i` is the sum of `xs[0]` through `xs[i]`. `[1, 2, 3]` gives `[1, 3, 6]`.",
        how="Use the loop above. Meaning line and three answers first.",
        setup="",
        tests=f"""assert running_sums([1, 2, 3]) == [1, 3, 6]

assert running_sums([5]) == [5]

assert running_sums([2, -2, 2]) == [2, 0, 2]

assert running_sums([]) == []

assert unchanged(running_sums, [1, 2, 3]) == [1, 3, 6]

against(running_sums, lambda xs: [sum(xs[:i + 1]) for i in range(len(xs))], {LISTS})""",
        solution="""# meaning: t is the sum of the items read so far, and out holds every total up to here
# start: nothing read; t is 0 and out is empty
# step: adding x makes t the sum through x, and that total is appended
# exit: everything read, so out holds one total per item
def running_sums(xs):
    out = []
    t = 0
    for x in xs:
        t += x
        out.append(t)
    return out""",
        pythonic="""from itertools import accumulate

def running_sums(xs):
    return list(accumulate(xs))""",
        notes="`accumulate` is this loop: it carries the total and yields it after each item. Here the total includes the current item by the time it's appended.",
    ),
    "sum-reach": Exercise(
        spec={"sig": "first_reach(xs: list[int], goal: int) -> int | None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "-50 <= goal <= 50"]},
        rating=2,
        section=S1,
        prompt="Write `first_reach(xs, goal)`: the smallest `k` such that the first `k` items sum to at least `goal`, or `None` if no prefix gets there. `first_reach([3, 1, 4], 4)` is `2`, and `first_reach([3, 1, 4], 0)` is `0`. The answer is a count, not an index.",
        how="Meaning line and three answers first.",
        setup="",
        tests=f"""assert first_reach([3, 1, 4], 4) == 2

assert first_reach([3, 1, 4], 3) == 1

assert first_reach([3, 1, 4], 8) == 3

assert first_reach([3, 1, 4], 9) is None

assert first_reach([3, 1, 4], 0) == 0

assert first_reach([], 0) == 0

assert first_reach([], 1) is None

assert first_reach([5, -4, 5], 6) == 3

against(first_reach, lambda xs, goal: next((k for k in range(len(xs) + 1) if sum(xs[:k]) >= goal), None), {WITH_GOAL})""",
        solution="""# meaning: t is the sum of xs[:k], and no prefix shorter than k reaches goal
# start: k = 0 and t = 0, the empty prefix; nothing is shorter than it
# step: t < goal, so k items aren't enough; adding xs[k] makes t the sum of xs[:k + 1]
# exit: t >= goal, so k is the smallest count; or k == len(xs) with t < goal, so no prefix reaches
def first_reach(xs, goal):
    t = 0
    k = 0
    while t < goal:
        if k == len(xs):
            return None
        t += xs[k]
        k += 1
    return k""",
        pythonic="""from itertools import accumulate

def first_reach(xs, goal):
    return next((k for k, t in enumerate(accumulate(xs, initial=0)) if t >= goal), None)""",
        notes="`k` counts items, so `t` is the sum of `xs[:k]` and the empty prefix is a real candidate: a goal of 0 or less is reached before reading anything. `accumulate(xs, initial=0)` yields that empty total first, which is section 3's layout.",
    ),
    "sum-balance": Exercise(
        spec={"sig": "balance_point(xs: list[int]) -> int | None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=3,
        section=S1,
        prompt="Write `balance_point(xs)`: the first index `i` where the items before `i` and the items after `i` have the same sum, or `None`. `balance_point([2, 1, 5, 3])` is `2`, with 2 + 1 on the left and 3 on the right. Either side can be empty, and an empty side sums to 0. One pass after a `sum(xs)`.",
        how="Meaning line and three answers first.",
        setup="",
        tests=f"""assert balance_point([2, 1, 5, 3]) == 2

assert balance_point([1, 2]) is None

assert balance_point([7]) == 0

assert balance_point([0, 0]) == 0

assert balance_point([-1, 1, 0]) == 2

assert balance_point([4, 9, -4]) is None

assert balance_point([]) is None

assert unchanged(balance_point, [1, 9, 1]) == 1

against(balance_point, lambda xs: next((i for i in range(len(xs)) if sum(xs[:i]) == sum(xs[i + 1:])), None), {LISTS})""",
        solution="""# meaning: left is the sum of xs[:i], and no index before i balances
# start: i = 0; left is 0, the sum of nothing, and no index is before 0
# step: the right side is total - left - xs[i]; if it differs from left, i doesn't balance, and xs[i] joins left
# exit: a return at the first i that balances; or every index was tried, so None
def balance_point(xs):
    total = sum(xs)
    left = 0
    for i in range(len(xs)):
        if left == total - left - xs[i]:
            return i
        left += xs[i]
    return None""",
        notes="The test comes before the add: at index `i`, `left` must not include `xs[i]` yet. The right side is never summed; it's what remains of the total once the left side and the item are taken out.",
    ),
    # ---------- 2. Running max and min ----------
    "max-arg": Exercise(
        spec={"sig": "argmax(xs: list[int]) -> int", "where": ["1 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S2,
        prompt="Write `argmax(xs)`: the index of the largest item of `xs`, the first one on a tie. No `max()` and no `.index()`.",
        how="Use the loop above. Meaning line and three answers first.",
        setup="",
        tests=f"""assert argmax([1, 3, 2]) == 1

assert argmax([3, 1, 3]) == 0

assert argmax([-5, -2, -9]) == 1

assert argmax([1, 2, 3]) == 2

assert argmax([7]) == 0

assert unchanged(argmax, [1, 3, 2]) == 1

against(argmax, lambda xs: xs.index(max(xs)), {NONEMPTY})""",
        solution="""# meaning: best is the index of the first largest item in xs[:i]
# start: i = 1; xs[:1] is one item, and index 0 is its largest
# step: xs[i] replaces best only if it's strictly larger, so a tie keeps the earlier one
# exit: i == len(xs), so best is the first largest of the whole list
def argmax(xs):
    best = 0
    for i in range(1, len(xs)):
        if xs[i] > xs[best]:
            best = i
    return best""",
        pythonic="""def argmax(xs):
    return max(range(len(xs)), key=lambda i: xs[i])""",
        notes="`max` with a key returns the first of several equal winners, the same tie rule as the strict `>`.",
    ),
    "max-records": Exercise(
        spec={"sig": "records(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S2,
        prompt="Write `records(xs)`: how many items are strictly larger than everything before them. The first item always counts, and an empty list has none: `records([3, 1, 4, 4, 5])` is `3`.",
        how="One thing changes: the start, chosen so the first item needs no special case. Meaning line and three answers first.",
        setup="",
        tests=f"""assert records([3, 1, 4, 4, 5]) == 3

assert records([5, 4, 3]) == 1

assert records([-3, -2, -1]) == 3

assert records([-5]) == 1

assert records([2, 2, 2]) == 1

assert records([]) == 0

against(records, lambda xs: sum(all(x > y for y in xs[:i]) for i, x in enumerate(xs)), {LISTS})""",
        solution="""# meaning: best is the largest item read so far (-inf if none), and n counts the records among them
# start: nothing read; best is -inf, which loses to everything, and n is 0
# step: x is a record exactly when it beats best; then it becomes best and n goes up
# exit: everything read, so n is the answer
def records(xs):
    best = float("-inf")
    n = 0
    for x in xs:
        if x > best:
            best = x
            n += 1
    return n""",
        notes="With `-inf` as the start, the first item beats it like any other record, and an empty list falls out as 0. A start of 0 would miss every record in an all-negative list.",
    ),
    "max-smallest-or": Exercise(
        spec={"sig": "smallest_or(xs: list[float], default: int) -> float", "where": ["0 <= len(xs) <= 10", {"text": "-10 <= xs[i] <= 10, or xs[i] is float('inf')", "check": "all(-10 <= x <= 10 or x == float('inf') for x in xs)"}, "-10 <= default <= 10"]},
        rating=2,
        section=S2,
        prompt="Write `smallest_or(xs, default)`: the smallest item of `xs`, or `default` when `xs` is empty. No `min()`.",
        how="One thing changes: the caller must never get the start value back, so decide how the code knows nothing was read. Meaning line and three answers first.",
        setup="",
        tests=f"""assert smallest_or([3, 1, 2], 0) == 1

assert smallest_or([], 7) == 7

assert smallest_or([5], 0) == 5

assert smallest_or([4, 9], 0) == 4

assert smallest_or([-2, -8], 0) == -8

assert smallest_or([float("inf")], 0) == float("inf")

assert unchanged(smallest_or, [3, 1, 2], 0) == 1

against(smallest_or, lambda xs, default: min(xs, default=default), {WITH_DEFAULT})""",
        solution="""# meaning: best is the smallest item read so far, or None if nothing has been read
# start: nothing read, so best is None
# step: x becomes best if it's the first item or smaller than best
# exit: everything read; best is None only for an empty list, and then the answer is default
def smallest_or(xs, default):
    best = None
    for x in xs:
        if best is None or x < best:
            best = x
    return default if best is None else best""",
        pythonic="""def smallest_or(xs, default):
    return min(xs, default=default)""",
        notes="`None` says nothing was read, and no item can be mistaken for it. Starting from `default` would let it win against larger items, and testing for `inf` at the end breaks on a list that holds `inf`.",
    ),
    "max-rise": Exercise(
        spec={"sig": "max_rise(prices: list[int]) -> int", "where": ["0 <= len(prices) <= 10", "-10 <= prices[i] <= 10"]},
        rating=3,
        section=S2,
        prompt="`prices` holds one price per day. Write `max_rise(prices)`: the largest `prices[j] - prices[i]` with `i < j` (buy, then sell later), or `0` if no pair rises. `max_rise([7, 1, 5, 3, 6])` is `5`.",
        how="Two values are carried now, so write a meaning line for each, then the three answers.",
        setup="",
        tests=f"""assert max_rise([7, 1, 5, 3, 6]) == 5

assert max_rise([5, 4, 3]) == 0

assert max_rise([1, 2]) == 1

assert max_rise([2, 1]) == 0

assert max_rise([2, 9, 1, 3]) == 7

assert max_rise([3]) == 0

assert max_rise([]) == 0

assert unchanged(max_rise, [1, 5, 2]) == 4

against(max_rise, lambda ps: max([ps[j] - ps[i] for i in range(len(ps)) for j in range(i + 1, len(ps))] + [0]), {LISTS})""",
        solution="""# meaning (low): low is the smallest price read so far (inf if none)
# meaning (best): best is the largest rise between two prices read so far, or 0
# start: nothing read; low is inf and best is 0
# step: the best sale that ends today buys at low, so compare p - low with best; then p may become low
# exit: everything read, so best is the answer
def max_rise(prices):
    low = float("inf")
    best = 0
    for p in prices:
        if p - low > best:
            best = p - low
        if p < low:
            low = p
    return best""",
        notes="For a sale on a given day, the best day to have bought is the lowest price before it, so that one number stands in for every earlier price. `[2, 9, 1, 3]` is the case to keep in mind: the lowest price comes after the best sale.",
    ),
    # ---------- 3. Prefix sums ----------
    "pfx-build": Exercise(
        spec={"sig": "prefix_sums(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S3,
        prompt="Write `prefix_sums(xs)`: a list `prefix` of length `len(xs) + 1` in which `prefix[i]` is the sum of `xs[:i]`. `[3, 1, 4]` gives `[0, 3, 4, 8]`.",
        how="Use the loop above. Meaning line and three answers first.",
        setup="",
        tests=f"""assert prefix_sums([3, 1, 4]) == [0, 3, 4, 8]

assert prefix_sums([5]) == [0, 5]

assert prefix_sums([-1, 1]) == [0, -1, 0]

assert prefix_sums([]) == [0]

assert unchanged(prefix_sums, [3, 1, 4]) == [0, 3, 4, 8]

against(prefix_sums, lambda xs: [sum(xs[:i]) for i in range(len(xs) + 1)], {LISTS})""",
        solution="""# meaning: for every j <= i, prefix[j] is the sum of xs[:j]
# start: i = 0; only prefix[0] is covered, and the sum of no items is 0
# step: xs[:i + 1] is xs[:i] plus xs[i], so prefix[i + 1] = prefix[i] + xs[i]
# exit: i == n, so every slot from 0 to n holds its sum
def prefix_sums(xs):
    n = len(xs)
    prefix = [0] * (n + 1)
    for i in range(n):
        prefix[i + 1] = prefix[i] + xs[i]
    return prefix""",
        pythonic="""from itertools import accumulate

def prefix_sums(xs):
    return list(accumulate(xs, initial=0))""",
        notes="`initial=0` is the extra slot: the total before anything is read.",
        contract="`prefix_sums(xs)` returns a list `p` of length `len(xs) + 1` in which `p[i]` is the sum of `xs[:i]`",
    ),
    "pfx-span": Exercise(
        spec={"sig": "span_sum(prefix: list[int], lo: int, hi: int) -> int", "where": ["1 <= len(prefix) <= 10", "prefix[0] == 0", "-100 <= prefix[i] <= 100", "0 <= lo <= hi < len(prefix)"]},
        rating=1,
        section=S3,
        prompt="`prefix` is the prefix-sum list of some `xs`. Write `span_sum(prefix, lo, hi)`: the sum of `xs[lo:hi]`, without seeing `xs`. No loop.",
        how="Before the code, write one comment saying what `prefix[hi]` and `prefix[lo]` each hold.",
        setup=PREFIX_SETUP,
        tests="""assert span_sum(prefix, 0, 5) == 14

assert span_sum(prefix, 1, 3) == 5

assert span_sum(prefix, 0, 1) == 3

assert span_sum(prefix, 4, 5) == 5

assert span_sum(prefix, 2, 2) == 0

assert span_sum(prefix, 0, 0) == 0

assert span_sum([0], 0, 0) == 0

assert span_sum([0, -2, 1, -4], 1, 3) == -2

assert all(span_sum(prefix, lo, hi) == sum(xs[lo:hi]) for lo in range(6) for hi in range(lo, 6))""",
        solution="""# prefix[hi] is the sum of xs[:hi] and prefix[lo] is the sum of xs[:lo]; what's left is xs[lo:hi]
def span_sum(prefix, lo, hi):
    return prefix[hi] - prefix[lo]""",
        notes="No special case for `lo = 0` and none for an empty range: `prefix[0]` is 0, and `prefix[lo] - prefix[lo]` is 0.",
    ),
    "pfx-closed": Exercise(
        spec={"sig": "closed_span_sum(prefix: list[int], lo: int, hi: int) -> int", "where": ["2 <= len(prefix) <= 10", "prefix[0] == 0", "-100 <= prefix[i] <= 100", "0 <= lo <= hi < len(prefix) - 1"]},
        rating=1,
        section=S3,
        prompt="Same `prefix`. Write `closed_span_sum(prefix, lo, hi)`: the sum of `xs[lo]` through `xs[hi]`, both included.",
        how="One thing changes: the range is closed, as in 03. Convert it to boundaries in a comment first, then subtract.",
        setup=PREFIX_SETUP,
        tests="""assert closed_span_sum(prefix, 0, 4) == 14

assert closed_span_sum(prefix, 1, 2) == 5

assert closed_span_sum(prefix, 2, 2) == 4

assert closed_span_sum(prefix, 0, 0) == 3

assert closed_span_sum(prefix, 4, 4) == 5

assert closed_span_sum([0, 5], 0, 0) == 5

assert closed_span_sum([0, -2, 1, -4], 1, 2) == -2

assert all(closed_span_sum(prefix, lo, hi) == sum(xs[lo:hi + 1]) for lo in range(5) for hi in range(lo, 5))""",
        solution="""# the closed range [lo, hi] is the half-open [lo, hi + 1): everything before hi + 1, minus everything before lo
def closed_span_sum(prefix, lo, hi):
    return prefix[hi + 1] - prefix[lo]""",
        notes="The `+ 1` belongs to the conversion from a closed range to boundaries, and it's written once, where the range comes in. The subtraction itself doesn't change.",
    ),
    "pfx-window": Exercise(
        spec={"sig": "best_window(xs: list[int], k: int) -> int", "where": ["1 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "1 <= k <= len(xs)"]},
        rating=3,
        section=S3,
        requires=("pfx-build",),
        prompt="Write `best_window(xs, k)`: the largest sum of `k` items in a row. `best_window([1, 5, 2, 6, 1], 2)` is `8`.",
        how="Build the prefix sums once, and then each window is one subtraction; a window can start at any `lo` that leaves room for `k` items. Meaning line and three answers first, and say what the last `lo` is and why.",
        setup="",
        tests=f"""assert best_window([1, 5, 2, 6, 1], 2) == 8

assert best_window([1, 2, 3], 3) == 6

assert best_window([4], 1) == 4

assert best_window([-3, -1, -2], 1) == -1

assert best_window([-3, -1, -2], 2) == -3

assert best_window([1, 2, 3, 10], 1) == 10

assert best_window([10, 1, 1], 2) == 11

assert unchanged(best_window, [1, 5, 2], 2) == 7

against(best_window, lambda xs, k: max(sum(xs[lo:lo + k]) for lo in range(len(xs) - k + 1)), {WINDOWS})""",
        solution="""# meaning: best is the largest sum among the windows that start before lo
# start: lo = 1, and best is the window at 0, which exists because k <= n
# step: the window at lo is xs[lo:lo + k], and its sum is prefix[lo + k] - prefix[lo]
# exit: lo == n - k + 1; the last window starts at n - k, because lo + k can be at most n
def best_window(xs, k):
    prefix = prefix_sums(xs)
    n = len(xs)
    best = prefix[k] - prefix[0]
    for lo in range(1, n - k + 1):
        s = prefix[lo + k] - prefix[lo]
        if s > best:
            best = s
    return best""",
        pythonic="""def best_window(xs, k):
    return max(sum(xs[lo:lo + k]) for lo in range(len(xs) - k + 1))""",
        notes="It's section 2's running max over section 3's range sums, started from the first window instead of 0 so that all-negative input works. The Pythonic form adds up every window again, `k` steps each; the prefix list makes each one a single subtraction.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("running-sums", "running-max-min", "prefix-sums")
