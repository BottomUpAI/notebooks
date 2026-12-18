"""Notebook 03: ranges. Source of truth for 03-ranges.ipynb
(regenerate with: python tools/dsa_sync.py arrays/03-ranges.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 3: ranges"

INTRO = """\
Three atoms: saying what a loop index means (and answering three questions about it), half-open ranges `[lo, hi)`, and closed ranges `[lo, hi]`. They're one idea seen three ways: a boundary is specified once, in one line, and the start, the loop test and the answer all follow from it.

For every loop here, write the meaning line and the three answers as comments *before* the code. The checks test values only, so the comments are for you, and they're the point.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When a check fails, go back to your meaning line, not the symptom."""

S1, S2, S3 = ("1. Three questions for a loop index", "2. Half-open ranges", "3. Closed ranges")

SECTIONS = {
    S1: """\
A loop index needs one line saying what it means: a claim about the stretch on one side of it. Write that line first, then answer three questions:

1. **Start.** Why is the meaning true before the first pass? Usually because the stretch is empty.
2. **Step.** Why does one pass keep it true?
3. **Exit.** What do you know when the loop test fails? The meaning plus the failed test is the answer.

Here's `trimmed_length` from 02, with its answers:

```python
# meaning: s[j:] is all spaces
# start: j = len(s); s[len(s):] is empty, so it's true without checking anything
# step: s[j - 1] is a space, so after j -= 1, s[j:] is still all spaces
# exit: s[j:] is all spaces, and j == 0 or s[j - 1] isn't a space; so s[:j] is the trimmed string, and its length is j
def trimmed_length(s):
    j = len(s)
    while j > 0 and s[j - 1] == " ":
        j -= 1
    return j
```

In 02 this one started at `len(s) - 1`. The start comes from the meaning line, not from where the last item is: `len(s)` is where "everything from `j` on is a space" holds with nothing to check. And at the exit, `j` isn't "the first space", because with no trailing spaces there isn't one; the exit fact is the meaning plus the failed test.

The test-current form puts the stretch *after* `j` instead. In `trailing_nines` the meaning is "everything after `j` is a 9", true at `len(digits) - 1` for the same reason: nothing is after it. At the exit, `j == -1` or `digits[j]` isn't a 9, so the nines are `digits[j + 1:]`, and there are `len(digits) - 1 - j` of them.

If you find yourself adding `+ 1` to a return to make a check pass, the meaning line and the code disagree somewhere. Find where, and fix that one line.""",
    S2: """\
A half-open range `[lo, hi)` holds `lo` up to but not including `hi`. It's what `range(lo, hi)` and `xs[lo:hi]` mean, and what `j` marked in 02: the run was `xs[i:j]`.

- length: `hi - lo`
- empty: `lo == hi` (so `[i, i)` is the empty stretch a loop starts from)
- split at any `m` with `lo <= m <= hi`: `[lo, m)` and `[m, hi)`, with no overlap and nothing lost

```python
t, i = 0, lo
while i < hi:       # meaning: t is the sum of xs[lo:i]
    t += xs[i]
    i += 1
```

That's why it's Python's default: lengths are one subtraction, and pieces join end to start.""",
    S3: """\
A closed range `[lo, hi]` includes both ends. Problem statements ("days 3 through 7") and binary search often use it.

- length: `hi - lo + 1`
- empty: `lo > hi` (and `[lo, lo]` holds one item)
- in Python: `range(lo, hi + 1)` and `xs[lo:hi + 1]`
- split at `m`: `[lo, m]` and `[m + 1, hi]`

```python
t, i = 0, lo
while i <= hi:      # meaning: t is the sum of xs[lo:i]
    t += xs[i]
    i += 1
```

Only the loop test changed. Decide which kind a range is when you write its meaning line, then keep it: the `+ 1`s belong where the range is converted, nowhere else.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. Why is half-open Python's default, and when is a closed range the more natural way to say something?
2. Pick a boundary slip you've made. Which of the three questions would have caught it, and when?"""

ZEROS = "lambda r: ([r.choice([0, 0, 1, 2]) for _ in range(r.randint(0, 10))],)"
WITH_X = "lambda r: ([r.choice([0, 1, 1, 2]) for _ in range(r.randint(0, 10))], 1)"
HALF = "lambda r: (xs := [r.randint(-9, 9) for _ in range(r.randint(0, 10))], lo := r.randint(0, len(xs)), r.randint(lo, len(xs)))"
CLOSED = "lambda r: (xs := [r.randint(-9, 9) for _ in range(r.randint(0, 10))], lo := r.randint(0, len(xs)), r.randint(lo - 1, len(xs) - 1))"
PAIRS = "lambda r: ((a := r.randint(0, 9), r.randint(a, 10)), (b := r.randint(0, 9), r.randint(b, 10)))"

EXERCISES = {
    # ---------- 1. Three questions for a loop index ----------
    "three-leading": Exercise(
        spec={"sig": "leading_zeros(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `leading_zeros(xs)`: how many zeros `xs` starts with.",
        how="First, as comments: the meaning line (`# meaning: xs[:j] is all zeros`), then start, step and exit, like the example above. Then the loop.",
        setup="",
        tests=f"""assert leading_zeros([0, 0, 3, 0]) == 2

assert leading_zeros([4, 0]) == 0

assert leading_zeros([0, 0]) == 2

assert leading_zeros([]) == 0

against(leading_zeros, lambda xs: next((i for i, x in enumerate(xs) if x != 0), len(xs)), {ZEROS})""",
        solution="""# meaning: xs[:j] is all zeros
# start: j = 0; xs[:0] is empty
# step: xs[j] is 0, so after j += 1, xs[:j] is still all zeros
# exit: xs[:j] is all zeros, and j == len(xs) or xs[j] isn't 0; so j is the count
def leading_zeros(xs):
    j = 0
    while j < len(xs) and xs[j] == 0:
        j += 1
    return j""",
        notes="The forward version of the example: the stretch is before `j`, so it starts empty at 0. The answer is `j` itself, with no arithmetic.",
    ),
    "three-strip": Exercise(
        spec={"sig": "strip_len(xs: list[int], x: int) -> int", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10", "0 <= x <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `strip_len(xs, x)`: the length of `xs` with its trailing copies of `x` removed.",
        how="Peek at the item before `j`. Meaning line and three answers first.",
        setup="",
        tests=f"""assert strip_len([1, 2, 1, 1], 1) == 2

assert strip_len([1, 2], 1) == 2

assert strip_len([1, 1], 1) == 0

assert strip_len([], 1) == 0

against(strip_len, lambda xs, x: max([i + 1 for i, v in enumerate(xs) if v != x], default=0), {WITH_X})""",
        solution="""# meaning: xs[j:] is all x
# start: j = len(xs); xs[len(xs):] is empty
# step: xs[j - 1] is x, so after j -= 1, xs[j:] is still all x
# exit: xs[j:] is all x, and j == 0 or xs[j - 1] isn't x; so xs[:j] is what's left, and its length is j
def strip_len(xs, x):
    j = len(xs)
    while j > 0 and xs[j - 1] == x:
        j -= 1
    return j""",
        notes="`trimmed_length` with any value in place of the space. Same meaning line, so the same start, test and return.",
    ),
    "three-count-trailing": Exercise(
        spec={"sig": "count_trailing(xs: list[int], x: int) -> int", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10", "0 <= x <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `count_trailing(xs, x)`: how many copies of `x` `xs` ends with.",
        how="This time test the item you're on (`j >= 0`). Meaning line and three answers first; the return comes from the exit answer.",
        setup="",
        tests=f"""assert count_trailing([1, 2, 1, 1], 1) == 2

assert count_trailing([1, 2], 1) == 0

assert count_trailing([1, 1], 1) == 2

assert count_trailing([], 1) == 0

against(count_trailing, lambda xs, x: len(xs) - max([i + 1 for i, v in enumerate(xs) if v != x], default=0), {WITH_X})""",
        solution="""# meaning: xs[j + 1:] is all x
# start: j = len(xs) - 1; xs[len(xs):] is empty
# step: xs[j] is x, so after j -= 1, xs[j + 1:] is still all x
# exit: xs[j + 1:] is all x, and j == -1 or xs[j] isn't x; so the copies are xs[j + 1:], and there are len(xs) - 1 - j of them
def count_trailing(xs, x):
    j = len(xs) - 1
    while j >= 0 and xs[j] == x:
        j -= 1
    return len(xs) - 1 - j""",
        notes="`trailing_nines` with any value. The `- 1` in the return isn't a patch: it comes from the meaning line, since the stretch starts at `j + 1`.",
    ),
    # ---------- 2. Half-open ranges ----------
    "half-sum": Exercise(
        spec={"sig": "range_sum(xs: list[int], lo: int, hi: int) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "0 <= lo <= hi <= len(xs)"]},
        rating=2,
        section=S2,
        prompt="Write `range_sum(xs, lo, hi)`: the sum of `xs[lo:hi]`. No `sum()`, no slicing. `lo == hi` is the empty range.",
        how="Use the loop above. Meaning line and three answers first.",
        setup="",
        tests=f"""assert range_sum([3, 1, 4, 1, 5], 1, 4) == 6

assert range_sum([3, 1, 4], 0, 3) == 8

assert range_sum([3, 1, 4], 2, 2) == 0

assert range_sum([], 0, 0) == 0

against(range_sum, lambda xs, lo, hi: sum(xs[lo:hi]), {HALF})""",
        solution="""# meaning: t is the sum of xs[lo:i]
# start: i = lo; xs[lo:lo] is empty, and t = 0
# step: add xs[i], then i += 1; t is the sum of xs[lo:i] again
# exit: i == hi, so t is the sum of xs[lo:hi]
def range_sum(xs, lo, hi):
    t, i = 0, lo
    while i < hi:
        t += xs[i]
        i += 1
    return t""",
        pythonic="""def range_sum(xs, lo, hi):
    return sum(xs[lo:hi])""",
        notes="The Pythonic form breaks this exercise's rule on purpose. The meaning line uses a half-open range itself: `xs[lo:i]`.",
    ),
    "half-overlap": Exercise(
        spec={"sig": "overlap(a: tuple[int, int], b: tuple[int, int]) -> int", "where": ["0 <= a[0] <= a[1] <= 10", "0 <= b[0] <= b[1] <= 10"]},
        rating=2,
        section=S2,
        prompt="`a` and `b` are half-open ranges, each a `(lo, hi)` pair. Write `overlap(a, b)`: how many integers are in both. No loop.",
        how="Work it out from the ends.",
        setup="",
        tests=f"""assert overlap((0, 5), (3, 8)) == 2

assert overlap((0, 5), (5, 8)) == 0

assert overlap((2, 4), (0, 10)) == 2

assert overlap((0, 3), (6, 9)) == 0

assert overlap((4, 4), (0, 9)) == 0

against(overlap, lambda a, b: len(set(range(*a)) & set(range(*b))), {PAIRS})""",
        solution="""def overlap(a, b):
    lo = max(a[0], b[0])
    hi = min(a[1], b[1])
    return max(0, hi - lo)""",
        notes="The overlap is [max of the los, min of the his). Its length is `hi - lo`, which goes negative when the ranges don't meet; `max(0, ...)` is the empty case. Touching ranges like [0, 5) and [5, 8) share nothing.",
    ),
    "half-chunks": Exercise(
        spec={"sig": "chunks(n: int, k: int) -> list[tuple[int, int]]", "where": ["0 <= n <= 20", "1 <= k <= 5"]},
        rating=2,
        section=S2,
        prompt="Write `chunks(n, k)`: split `[0, n)` into half-open pieces of length `k` (the last one may be shorter), as a list of `(lo, hi)` pairs. For `chunks(7, 3)` that's `[(0, 3), (3, 6), (6, 7)]`.",
        how="Meaning line and three answers first.",
        setup="",
        tests="""assert chunks(7, 3) == [(0, 3), (3, 6), (6, 7)]

assert chunks(6, 3) == [(0, 3), (3, 6)]

assert chunks(2, 5) == [(0, 2)]

assert chunks(0, 3) == []

against(chunks, lambda n, k: [(i, min(i + k, n)) for i in range(0, n, k)], lambda r: (r.randint(0, 20), r.randint(1, 5)))""",
        solution="""# meaning: the pieces so far cover [0, lo), end to start
# start: lo = 0; [0, 0) is empty, and so is the list
# step: add [lo, hi) with hi = min(lo + k, n), then lo = hi; they cover [0, lo) again
# exit: lo == n, so they cover [0, n)
def chunks(n, k):
    out = []
    lo = 0
    while lo < n:
        hi = min(lo + k, n)
        out.append((lo, hi))
        lo = hi
    return out""",
        pythonic="""def chunks(n, k):
    return [(lo, min(lo + k, n)) for lo in range(0, n, k)]""",
        notes="Each piece starts where the last one ended, with no `+ 1` anywhere: that's the half-open payoff. `min(lo + k, n)` keeps the last piece inside [0, n).",
    ),
    # ---------- 3. Closed ranges ----------
    "closed-sum": Exercise(
        spec={"sig": "closed_sum(xs: list[int], lo: int, hi: int) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "0 <= lo <= len(xs)", "lo - 1 <= hi < len(xs)"]},
        rating=2,
        section=S3,
        prompt="Write `closed_sum(xs, lo, hi)`: the sum of `xs[lo]` through `xs[hi]`, both included. No `sum()`, no slicing. `lo > hi` is the empty range.",
        how="Use the loop above. Meaning line and three answers first.",
        setup="",
        tests=f"""assert closed_sum([3, 1, 4, 1, 5], 1, 3) == 6

assert closed_sum([3, 1, 4], 0, 2) == 8

assert closed_sum([3, 1, 4], 2, 2) == 4

assert closed_sum([3, 1, 4], 2, 1) == 0

against(closed_sum, lambda xs, lo, hi: sum(xs[lo:hi + 1]), {CLOSED})""",
        solution="""# meaning: t is the sum of xs[lo:i]
# start: i = lo; xs[lo:lo] is empty, and t = 0
# step: add xs[i], then i += 1; t is the sum of xs[lo:i] again
# exit: i == hi + 1, so t is the sum of xs[lo:hi + 1], which is xs[lo] through xs[hi]
def closed_sum(xs, lo, hi):
    t, i = 0, lo
    while i <= hi:
        t += xs[i]
        i += 1
    return t""",
        pythonic="""def closed_sum(xs, lo, hi):
    return sum(xs[lo:hi + 1])""",
        notes="The range you were given is closed; the one the meaning line talks about is still half-open. The `+ 1` shows up exactly once, where they meet.",
    ),
    "closed-overlap": Exercise(
        spec={"sig": "closed_overlap(a: tuple[int, int], b: tuple[int, int]) -> int", "where": ["0 <= a[0] <= a[1] <= 10", "0 <= b[0] <= b[1] <= 10"]},
        rating=2,
        section=S3,
        prompt="`a` and `b` are closed ranges, each a `(lo, hi)` pair. Write `closed_overlap(a, b)`: how many integers are in both. No loop.",
        setup="",
        tests=f"""assert closed_overlap((0, 5), (3, 8)) == 3

assert closed_overlap((0, 5), (5, 8)) == 1

assert closed_overlap((2, 4), (0, 10)) == 3

assert closed_overlap((0, 3), (6, 9)) == 0

assert closed_overlap((0, 3), (4, 9)) == 0

against(closed_overlap, lambda a, b: len(set(range(a[0], a[1] + 1)) & set(range(b[0], b[1] + 1))), {PAIRS})""",
        solution="""def closed_overlap(a, b):
    lo = max(a[0], b[0])
    hi = min(a[1], b[1])
    return max(0, hi - lo + 1)""",
        notes="Same ends as the half-open overlap; only the length formula changes. Touching closed ranges like [0, 5] and [5, 8] share one integer.",
    ),
    "closed-halves": Exercise(
        spec={"sig": "halves(lo: int, hi: int) -> tuple[tuple[int, int], tuple[int, int]]", "where": ["-10 <= lo <= hi <= 10"]},
        rating=1,
        section=S3,
        prompt="Write `halves(lo, hi)` for a closed range `[lo, hi]`: split it at `mid = (lo + hi) // 2` into two closed ranges that cover it with no overlap, `mid` in the first. Return them as `((lo, a), (b, hi))`.",
        setup="",
        tests="""assert halves(0, 9) == ((0, 4), (5, 9))

assert halves(3, 4) == ((3, 3), (4, 4))

assert halves(5, 5) == ((5, 5), (6, 5))

against(halves, lambda lo, hi: ((lo, (lo + hi) // 2), ((lo + hi) // 2 + 1, hi)), lambda r: (lo := r.randint(-5, 5), r.randint(lo, 10)))""",
        solution="""def halves(lo, hi):
    mid = (lo + hi) // 2
    return (lo, mid), (mid + 1, hi)""",
        notes="Closed pieces don't join end to start: the second starts at `mid + 1`. With one item, the second half is empty, and `lo > hi` says so. This is binary search's split.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("three-questions", "half-open", "closed-range")
