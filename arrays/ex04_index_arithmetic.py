"""Notebook 04: index arithmetic. Source of truth for 04-index-arithmetic.ipynb
(regenerate with: python tools/dsa_sync.py arrays/04-index-arithmetic.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 4: index arithmetic"

INTRO = """\
Five small atoms that compute one index from another: the neighbor before (`i - 1`), the mirror (`n - 1 - i`), the middle, the wraparound (`% n`), and the swap, which trades two of them. Two-pointer problems are mostly these, combined.

Every `range(...)` here gets a **range line** as a comment before the loop: the half-open range `i` covers, and why it starts and stops there. It's the meaning line from 03, for a `for` loop. When a check fails, go back to that line, not the symptom.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits)."""

S1, S2, S3, S4, S5, S6 = (
    "1. Neighbors by index",
    "2. The mirror index",
    "3. Midpoints",
    "4. Wraparound with %",
    "5. Swaps",
    "6. Rungs, added 2026-12-25",
)

SECTIONS = {
    S1: """\
In 01 you read neighbors with `zip(xs, xs[1:])`. The index form reaches the same pairs, and it can also *write* to them:

```python
# range line: i runs over [1, n), so every i has a left neighbor, i - 1
for i in range(1, len(xs)):
    if xs[i] > xs[i - 1]:
        ...
```

The range starts at 1 because index 0 has no left neighbor. With an empty or one-item list the range is empty, and the loop does nothing, which is usually what you want.""",
    S2: """\
The mirror of index `i` in a list of length `n` is `n - 1 - i`: 0 pairs with `n - 1`, 1 with `n - 2`, and so on inward.

```python
n = len(xs)
# range line: i runs over [0, n // 2), the left half; each i pairs with n - 1 - i
for i in range(n // 2):
    left, right = xs[i], xs[n - 1 - i]
```

`n // 2` stops before the middle: with odd `n`, the middle item is its own mirror and has no partner to check.""",
    S3: """\
The middle of a closed range `[lo, hi]` is `(lo + hi) // 2`. With an even count there are two middles, and `//` picks the left one.

```python
mid = (lo + hi) // 2
```

The same formula on a half-open range `[lo, hi)` picks the *right* middle of an even count, since `hi` sits one past the end. Say which kind of range you mean, then the formula's answer follows.""",
    S4: """\
`%` wraps an index around a circle: `(i + 1) % n` is the next index, and the one after `n - 1` is 0.

```python
n = len(xs)
# range line: i runs over [0, n); every i has a next, (i + 1) % n
for i in range(n):
    if xs[(i + 1) % n] > xs[i]:
        ...
```

Python's `%` takes the sign of the divisor, so `-1 % n` is `n - 1`, and stepping backward wraps too. Things that count from 1 (clock hours, days of the month) wrap after shifting to 0, then shift back.""",
    S5: """\
Python swaps two items in one line, with no temporary variable:

```python
xs[i], xs[j] = xs[j], xs[i]
```

The right side is evaluated first, into a pair, then assigned left to right. Work out `i` and `j` *before* the swap line: if an index is computed inside it, it may be computed after the first assignment has already changed the list.""",
    S6: """\
A **rung** is a smaller step toward one of this notebook's cards: it does one piece of the card's work, and the next rung, or the card itself, adds one change. Two cards have ladders here, each under its own heading, smallest step first: `longest_climb` and `split_half`.

They were added after the notebook was finished, and don't reopen it. Each one's Reference says which change takes it up to the next step.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. `range(1, n)` with `xs[i - 1]`, or `range(n - 1)` with `xs[i + 1]`: they visit the same pairs. When would you pick one over the other?
2. Is wraparound with `%` a range at all? What do the start, step and exit questions from 03 become on a circle?"""

INTS = "lambda r: ([r.randint(-5, 5) for _ in range(r.randint(0, 10))],)"
SMALL = "lambda r: ([r.randint(0, 3) for _ in range(r.randint(0, 10))],)"
NONEMPTY = "lambda r: ([r.randint(-5, 5) for _ in range(r.randint(1, 10))],)"
PALS = "lambda r: ((h := [r.randint(0, 2) for _ in range(r.randint(0, 5))]) + [r.randint(0, 2)] * r.randint(0, 1) + h[::-1] if r.random() < 0.5 else [r.randint(0, 2) for _ in range(r.randint(0, 9))],)"

EXERCISES = {
    # ---------- 1. Neighbors by index ----------
    "nbr-rises": Exercise(
        spec={"sig": "rises(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `rises(xs)`: how many items are bigger than the one before them.",
        how="Use `for i in range(1, len(xs))` and compare `xs[i]` with `xs[i - 1]`. Range line first.",
        setup="",
        tests=f"""assert rises([1, 3, 2, 5]) == 2

assert rises([5, 4, 3]) == 0

assert rises([7]) == 0

assert rises([]) == 0

against(rises, lambda xs: sum(b > a for a, b in zip(xs, xs[1:])), {INTS})""",
        solution="""# range line: i runs over [1, n), so every i has a left neighbor, i - 1
def rises(xs):
    count = 0
    for i in range(1, len(xs)):
        if xs[i] > xs[i - 1]:
            count += 1
    return count""",
        pythonic="""def rises(xs):
    return sum(b > a for a, b in zip(xs, xs[1:]))""",
        notes="Starting at 0 would compare `xs[0]` with `xs[-1]`, the *last* item: Python's negative index makes that silently wrap instead of failing.",
    ),
    "nbr-first-drop": Exercise(
        spec={"sig": "first_drop(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `first_drop(xs)`: the index of the first item that's smaller than the one before it, or `-1` if there isn't one.",
        how="Range line first.",
        setup="",
        tests=f"""assert first_drop([1, 3, 2, 5, 4]) == 2

assert first_drop([1, 2, 2, 3]) == -1

assert first_drop([4, 1]) == 1

assert first_drop([]) == -1

against(first_drop, lambda xs: next((i for i in range(1, len(xs)) if xs[i] < xs[i - 1]), -1), {INTS})""",
        solution="""# range line: i runs over [1, n), so every i has a left neighbor, i - 1
def first_drop(xs):
    for i in range(1, len(xs)):
        if xs[i] < xs[i - 1]:
            return i
    return -1""",
        notes="The answer is `i`, the smaller item: the one that drops. Returning `i - 1` would name the item before the drop, a different question.",
    ),
    "nbr-diffs": Exercise(
        spec={"sig": "diffs(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `diffs(xs)`: a new list of each item minus the one before it. For `[1, 4, 6]` that's `[3, 2]`, one shorter than `xs`.",
        how="Range line first.",
        setup="",
        tests=f"""assert diffs([1, 4, 6]) == [3, 2]

assert diffs([5, 5, 2]) == [0, -3]

assert diffs([9]) == []

assert diffs([]) == []

against(diffs, lambda xs: [b - a for a, b in zip(xs, xs[1:])], {INTS})""",
        solution="""# range line: i runs over [1, n), so every i has a left neighbor, i - 1
def diffs(xs):
    out = []
    for i in range(1, len(xs)):
        out.append(xs[i] - xs[i - 1])
    return out""",
        pythonic="""def diffs(xs):
    return [b - a for a, b in zip(xs, xs[1:])]""",
        notes="There are `n - 1` neighbor pairs, and [1, n) has exactly `n - 1` indices, so the length comes out right with nothing added or subtracted.",
    ),
    "nbr-running-total": Exercise(
        spec={"sig": "running_total(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S1,
        prompt="Write `running_total(xs)`: in place, replace each item with the sum of itself and everything before it. `[1, 2, 3]` becomes `[1, 3, 6]`.",
        how="Range line first.",
        setup="",
        tests=f"""xs = [1, 2, 3]
assert running_total(xs) is None
assert xs == [1, 3, 6]

xs = [5]
running_total(xs)
assert xs == [5]

xs = []
running_total(xs)
assert xs == []

against(lambda xs: (running_total(xs), xs)[1], lambda xs: [sum(xs[:i + 1]) for i in range(len(xs))], {INTS})""",
        solution="""# range line: i runs over [1, n); xs[i - 1] already holds the total up to i - 1
def running_total(xs):
    for i in range(1, len(xs)):
        xs[i] += xs[i - 1]""",
        notes="It works left to right because `xs[i - 1]` has already been updated when you read it. Going right to left would add the old values instead.",
    ),
    # ---------- 2. The mirror index ----------
    "mirror-palindrome": Exercise(
        spec={"sig": "is_palindrome(xs: list[int]) -> bool", "where": ["0 <= len(xs) <= 20", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S2,
        prompt="Write `is_palindrome(xs)`: whether `xs` reads the same backwards.",
        how="Compare `xs[i]` with `xs[n - 1 - i]` over the left half, and stop at the first mismatch. Range line first.",
        setup="",
        tests=f"""assert is_palindrome([1, 2, 1]) is True

assert is_palindrome([1, 2, 2, 1]) is True

assert is_palindrome([1, 2, 3]) is False

assert is_palindrome([7]) is True

assert is_palindrome([]) is True

assert is_palindrome([-1, 2, -1]) is True

against(is_palindrome, lambda xs: xs == xs[::-1], {PALS})""",
        solution="""# range line: i runs over [0, n // 2), the left half; each i pairs with n - 1 - i
def is_palindrome(xs):
    n = len(xs)
    for i in range(n // 2):
        if xs[i] != xs[n - 1 - i]:
            return False
    return True""",
        pythonic="""def is_palindrome(xs):
    return xs == xs[::-1]""",
        notes="The Pythonic form builds a reversed copy and compares all of it. The loop checks half and stops early, which is the shape two-pointer problems need.",
    ),
    "mirror-mismatches": Exercise(
        spec={"sig": "mismatches(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 20", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S2,
        prompt="Write `mismatches(xs)`: how many mirrored pairs differ. That's how many items you'd have to change to make `xs` a palindrome.",
        how="Range line first.",
        setup="",
        tests=f"""assert mismatches([1, 2, 3, 1]) == 1

assert mismatches([1, 2, 3, 4]) == 2

assert mismatches([1, 9, 1]) == 0

assert mismatches([]) == 0

assert mismatches([-1, 2, 1]) == 1

against(mismatches, lambda xs: sum(a != b for a, b in zip(xs, xs[::-1])) // 2, {PALS})""",
        solution="""# range line: i runs over [0, n // 2), the left half; each pair is counted once
def mismatches(xs):
    n = len(xs)
    count = 0
    for i in range(n // 2):
        if xs[i] != xs[n - 1 - i]:
            count += 1
    return count""",
        notes="Looping over all of [0, n) would visit every pair twice, once from each end, and count each mismatch twice.",
    ),
    "mirror-pairs": Exercise(
        spec={"sig": "mirror_pairs(xs: list[int]) -> list[tuple[int, int]]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S2,
        prompt="Write `mirror_pairs(xs)`: a list of `(left, right)` pairs from the outside in. For `[1, 2, 3, 4, 5]` that's `[(1, 5), (2, 4)]`; the middle item has no pair.",
        how="Range line first.",
        setup="",
        tests=f"""assert mirror_pairs([1, 2, 3, 4, 5]) == [(1, 5), (2, 4)]

assert mirror_pairs([1, 2, 3, 4]) == [(1, 4), (2, 3)]

assert mirror_pairs([1]) == []

assert mirror_pairs([]) == []

against(mirror_pairs, lambda xs: list(zip(xs, xs[::-1]))[:len(xs) // 2], {INTS})""",
        solution="""# range line: i runs over [0, n // 2), the left half; the middle of an odd list is left out
def mirror_pairs(xs):
    n = len(xs)
    out = []
    for i in range(n // 2):
        out.append((xs[i], xs[n - 1 - i]))
    return out""",
        pythonic="""def mirror_pairs(xs):
    n = len(xs)
    return [(xs[i], xs[n - 1 - i]) for i in range(n // 2)]""",
        notes="`(n + 1) // 2` would include the middle of an odd list, paired with itself.",
    ),
    # ---------- 3. Midpoints ----------
    "mid-middle": Exercise(
        spec={"sig": "middle(xs: list[int]) -> int", "where": ["1 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=1,
        section=S3,
        prompt="Write `middle(xs)`: the middle item, the left one when there are two.",
        how="The indices are the closed range `[0, len(xs) - 1]`, so use `(lo + hi) // 2`.",
        setup="",
        tests=f"""assert middle([1, 2, 3]) == 2

assert middle([1, 2, 3, 4]) == 2

assert middle([7]) == 7

assert middle([7, 8]) == 7

against(middle, lambda xs: xs[(len(xs) - 1) // 2], {NONEMPTY})""",
        solution="""def middle(xs):
    lo, hi = 0, len(xs) - 1  # closed: both ends are indices
    return xs[(lo + hi) // 2]""",
        notes="With `lo = 0` and `hi = len(xs) - 1`, this is `xs[(len(xs) - 1) // 2]`. Naming `lo` and `hi` first keeps the kind of range visible.",
    ),
    "mid-right": Exercise(
        spec={"sig": "right_middle(xs: list[int]) -> int", "where": ["1 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=1,
        section=S3,
        prompt="Write `right_middle(xs)`: the middle item, the *right* one when there are two.",
        how="Use the half-open range of indices this time.",
        setup="",
        tests=f"""assert right_middle([1, 2, 3]) == 2

assert right_middle([1, 2, 3, 4]) == 3

assert right_middle([7]) == 7

assert right_middle([7, 8]) == 8

against(right_middle, lambda xs: xs[len(xs) // 2], {NONEMPTY})""",
        solution="""def right_middle(xs):
    lo, hi = 0, len(xs)  # half-open: hi is one past the end
    return xs[(lo + hi) // 2]""",
        notes="With the half-open range `lo = 0`, `hi = len(xs)`, the middle `(lo + hi) // 2` is `len(xs) // 2`: for 4 items that's index 2, the right of the two middles. With an odd count it's the same item as `(len(xs) - 1) // 2`.",
    ),
    "mid-split": Exercise(
        spec={"sig": "split_half(xs: list[int]) -> tuple[list[int], list[int]]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S3,
        prompt="Write `split_half(xs)`: return `(front, back)`, two new lists that together are `xs`, with the extra item in `front` when the length is odd. Build them with loops, no slicing.",
        how="Work out the split index first, as a comment saying which range each half covers.",
        setup="",
        tests=f"""assert split_half([1, 2, 3, 4, 5]) == ([1, 2, 3], [4, 5])

assert split_half([1, 2, 3, 4]) == ([1, 2], [3, 4])

assert split_half([1]) == ([1], [])

assert split_half([]) == ([], [])

against(split_half, lambda xs: (xs[:(len(xs) + 1) // 2], xs[(len(xs) + 1) // 2:]), {INTS})""",
        solution="""# m = (n + 1) // 2: front is [0, m), back is [m, n); front gets the extra when n is odd
def split_half(xs):
    n = len(xs)
    m = (n + 1) // 2
    front, back = [], []
    for i in range(m):
        front.append(xs[i])
    for i in range(m, n):
        back.append(xs[i])
    return front, back""",
        pythonic="""def split_half(xs):
    m = (len(xs) + 1) // 2
    return xs[:m], xs[m:]""",
        notes="`m` is one past the left middle: `(n - 1) // 2 + 1`, which simplifies to `(n + 1) // 2`. The halves meet at `m` with nothing lost, a half-open split.",
    ),
    # ---------- 4. Wraparound with % ----------
    "wrap-circular-rises": Exercise(
        spec={"sig": "circular_rises(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S4,
        prompt="The list is a circle: after the last item comes the first. Write `circular_rises(xs)`: how many items are smaller than the one after them.",
        how="Use `xs[(i + 1) % n]`. Range line first.",
        setup="",
        tests=f"""assert circular_rises([3, 1, 2]) == 2

assert circular_rises([3, 2, 1]) == 1

assert circular_rises([5, 5]) == 0

assert circular_rises([4]) == 0

assert circular_rises([]) == 0

against(circular_rises, lambda xs: sum(b > a for a, b in zip(xs, xs[1:] + xs[:1])), {INTS})""",
        solution="""# range line: i runs over [0, n); every i has a next, (i + 1) % n, including the last
def circular_rises(xs):
    n = len(xs)
    count = 0
    for i in range(n):
        if xs[(i + 1) % n] > xs[i]:
            count += 1
    return count""",
        notes="On a circle there are `n` neighbor pairs, not `n - 1`: the extra one is last-to-first. With one item, it's its own next.",
    ),
    "wrap-rotated": Exercise(
        spec={"sig": "rotated(xs: list[int], k: int) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "-20 <= k <= 20"]},
        rating=2,
        section=S4,
        prompt="Write `rotated(xs, k)`: a new list where the item at index `i` moves to index `(i + k) % n`.",
        setup="",
        tests=f"""assert rotated([1, 2, 3, 4], 1) == [4, 1, 2, 3]

assert rotated([1, 2, 3, 4], 6) == [3, 4, 1, 2]

assert rotated([1, 2, 3, 4], -1) == [2, 3, 4, 1]

assert rotated([], 3) == []

assert rotated([-1, 2], 1) == [2, -1]

against(rotated, lambda xs, k: [xs[(i - k) % len(xs)] for i in range(len(xs))], lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 8))], r.randint(-10, 10)))""",
        solution="""def rotated(xs, k):
    n = len(xs)
    out = [None] * n
    for i in range(n):
        out[(i + k) % n] = xs[i]
    return out""",
        notes="Filling by index lets each item go straight to its spot; appending would need the target order worked out first. Python's `%` keeps the result in [0, n) even for negative `k`.",
    ),
    "wrap-clock": Exercise(
        spec={"sig": "clock(h: int, d: int) -> int", "where": ["1 <= h <= 12", "-50 <= d <= 50"]},
        rating=1,
        section=S4,
        prompt="Write `clock(h, d)`: the hour on a 12-hour clock `d` hours after hour `h`. Hours run 1 to 12. No loop.",
        setup="",
        tests="""assert clock(3, 4) == 7

assert clock(11, 2) == 1

assert clock(12, 12) == 12

assert clock(1, -1) == 12

against(clock, lambda h, d: [12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11][(h + d) % 12], lambda r: (r.randint(1, 12), r.randint(-30, 30)))""",
        solution="""def clock(h, d):
    return (h - 1 + d) % 12 + 1  # shift to 0..11, wrap, shift back""",
        notes="`%` wraps into [0, 12), but hours live in [1, 12]. `(h + d) % 12` gets every hour right except 12, which comes out as 0: shift down first, wrap, then shift back.",
    ),
    "wrap-circle-sums": Exercise(
        spec={"sig": "circle_sums(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S4,
        prompt="The list is a circle again. Write `circle_sums(xs)`: a new list where each item is replaced by itself plus its two neighbors on the circle.",
        how="Range line first.",
        setup="",
        tests=f"""assert circle_sums([1, 2, 3, 4]) == [7, 6, 9, 8]

assert circle_sums([1, 2]) == [5, 4]

assert circle_sums([5]) == [15]

assert circle_sums([]) == []

against(circle_sums, lambda xs: [xs[i - 1] + xs[i] + xs[(i + 1) % len(xs)] for i in range(len(xs))], {INTS})""",
        solution="""# range line: i runs over [0, n); the neighbors are (i - 1) % n and (i + 1) % n
def circle_sums(xs):
    n = len(xs)
    out = []
    for i in range(n):
        out.append(xs[(i - 1) % n] + xs[i] + xs[(i + 1) % n])
    return out""",
        pythonic="""def circle_sums(xs):
    n = len(xs)
    return [xs[i - 1] + xs[i] + xs[(i + 1) % n] for i in range(n)]""",
        notes="`xs[i - 1]` already wraps at `i = 0`, since `xs[-1]` is the last item; the right side needs `%` because `xs[n]` fails. Writing `%` on both sides says on purpose what the left side does by accident.",
    ),
    # ---------- 5. Swaps ----------
    "swap-ends": Exercise(
        spec={"sig": "swap_ends(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=1,
        section=S5,
        prompt="Write `swap_ends(xs)`: in place, swap the first and last items. A list with fewer than two items stays as it is.",
        how="Swap with `xs[i], xs[j] = xs[j], xs[i]`.",
        setup="",
        tests=f"""xs = [1, 2, 3]
assert swap_ends(xs) is None
assert xs == [3, 2, 1]

xs = [1, 2]
swap_ends(xs)
assert xs == [2, 1]

xs = [7]
swap_ends(xs)
assert xs == [7]

xs = []
swap_ends(xs)
assert xs == []

against(lambda xs: (swap_ends(xs), xs)[1], lambda xs: xs[-1:] + xs[1:-1] + xs[:1] if len(xs) > 1 else xs, {INTS})""",
        solution="""def swap_ends(xs):
    if len(xs) > 1:
        i, j = 0, len(xs) - 1
        xs[i], xs[j] = xs[j], xs[i]""",
        notes="With one item, `i` and `j` are both 0 and the swap does nothing, so only the empty list needs the guard; the guard here covers both. Two plain assignments (`xs[0] = xs[-1]`, then `xs[-1] = xs[0]`) would copy one value over the other.",
    ),
    "swap-pairs": Exercise(
        spec={"sig": "swap_pairs(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S5,
        prompt="Write `swap_pairs(xs)`: in place, swap items 0 and 1, then 2 and 3, and so on. An odd item left at the end stays put.",
        how="Range line first: which indices does your loop visit?",
        setup="",
        tests=f"""xs = [1, 2, 3, 4]
assert swap_pairs(xs) is None
assert xs == [2, 1, 4, 3]

xs = [1, 2, 3]
swap_pairs(xs)
assert xs == [2, 1, 3]

xs = [1]
swap_pairs(xs)
assert xs == [1]

xs = []
swap_pairs(xs)
assert xs == []

against(lambda xs: (swap_pairs(xs), xs)[1], lambda xs: [xs[i ^ 1] if i ^ 1 < len(xs) else xs[i] for i in range(len(xs))], {INTS})""",
        solution="""# range line: i runs over the odd indices in [1, n); each pairs with its left neighbor, i - 1
def swap_pairs(xs):
    for i in range(1, len(xs), 2):
        xs[i - 1], xs[i] = xs[i], xs[i - 1]""",
        notes="Visiting the right item of each pair means every `i` has a partner, so an odd leftover is never touched. `range(0, n, 2)` with `xs[i + 1]` needs `n - 1` as its stop to say the same thing.",
    ),
    "swap-min-front": Exercise(
        spec={"sig": "min_to_front(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S5,
        prompt="Write `min_to_front(xs)`: in place, swap the smallest item (its first occurrence) with the item at index 0. An empty list stays empty.",
        setup="",
        tests=f"""xs = [4, 2, 5, 2]
assert min_to_front(xs) is None
assert xs == [2, 4, 5, 2]

xs = [1, 3]
min_to_front(xs)
assert xs == [1, 3]

xs = []
min_to_front(xs)
assert xs == []

xs = [0, -3, 2]
min_to_front(xs)
assert xs == [-3, 0, 2]

against(lambda xs: (min_to_front(xs), xs)[1], lambda xs: xs if not xs else (i := xs.index(min(xs)), xs[i:i + 1] + xs[1:i] + xs[:1] + xs[i + 1:] if i else xs)[1], {SMALL})""",
        solution="""def min_to_front(xs):
    if not xs:
        return
    best = 0
    for i in range(1, len(xs)):
        if xs[i] < xs[best]:
            best = i
    xs[0], xs[best] = xs[best], xs[0]""",
        notes="Find the index first, then swap. `xs[0], xs[xs.index(m)] = m, xs[0]` looks right but fails: `xs[0]` is assigned before `xs.index(m)` runs, so the index search finds the new value at 0.",
    ),
    "swap-bubble-pass": Exercise(
        spec={"sig": "bubble_pass(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S5,
        prompt="Write `bubble_pass(xs)`: walk once from left to right, and wherever an item is bigger than the one after it, swap them. Return how many swaps you made. After one pass the biggest item is at the end.",
        how="Range line first.",
        setup="",
        tests=f"""xs = [3, 1, 2]
assert bubble_pass(xs) == 2
assert xs == [1, 2, 3]

xs = [1, 2, 3]
assert bubble_pass(xs) == 0
assert xs == [1, 2, 3]

xs = [2, 3, 1]
assert bubble_pass(xs) == 1
assert xs == [2, 1, 3]

xs = []
assert bubble_pass(xs) == 0

xs = [-1, -4, 0]
assert bubble_pass(xs) == 1
assert xs == [-4, -1, 0]

def _one_pass(xs):
    count = 0
    for a in range(len(xs) - 1):
        if xs[a] > xs[a + 1]:
            xs[a], xs[a + 1] = xs[a + 1], xs[a]
            count += 1
    return count, xs
against(lambda xs: (bubble_pass(xs), xs), _one_pass, {SMALL})""",
        solution="""# range line: i runs over [1, n); each i is compared with its left neighbor, i - 1
def bubble_pass(xs):
    count = 0
    for i in range(1, len(xs)):
        if xs[i - 1] > xs[i]:
            xs[i - 1], xs[i] = xs[i], xs[i - 1]
            count += 1
    return count""",
        notes="Neighbors by index plus a swap: the big item is carried right because each comparison sees the value the previous swap moved there.",
    ),
    # ---------- 6. Rungs, added 2026-12-25 ----------
    "rung-climb-lengths": Exercise(
        spec={"sig": "climb_lengths(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S6,
        rung="longest_climb",
        prompt="### Toward `longest_climb`\n\nA **climb** is a stretch of neighbors in which each item is bigger than the one before it; one item alone is a climb of 1. Write `climb_lengths(xs)`: a new list whose item `i` is the length of the longest climb ending at `xs[i]`. `[1, 2, 0, 3, 4]` gives `[1, 2, 1, 2, 3]`.",
        how="Item 0 has no left neighbor, so its climb is 1. For the rest, range line first: each `i` either extends the climb that ends at `i - 1` or starts a new one.",
        setup="",
        tests=f"""assert climb_lengths([1, 2, 0, 3, 4]) == [1, 2, 1, 2, 3]

assert climb_lengths([5, 4, 3]) == [1, 1, 1]

assert climb_lengths([2, 2]) == [1, 1]

assert climb_lengths([7]) == [1]

assert climb_lengths([]) == []

assert unchanged(climb_lengths, [-3, -1, 0, -5]) == [1, 2, 3, 1]

against(climb_lengths, lambda xs: [next(k for k in range(i + 1, 0, -1) if all(xs[j] > xs[j - 1] for j in range(i - k + 2, i + 1))) for i in range(len(xs))], {INTS})""",
        solution="""# range line: i runs over [1, n), so every i has a left neighbor, i - 1
def climb_lengths(xs):
    if not xs:
        return []
    out = [1]
    for i in range(1, len(xs)):
        if xs[i] > xs[i - 1]:
            out.append(out[i - 1] + 1)
        else:
            out.append(1)
    return out""",
        notes="Each item looks only at its left neighbor and at the length just before its own: bigger extends that climb by one, anything else starts over at 1. `longest_climb` is the largest of these lengths.",
    ),
    "rung-climb-at-end": Exercise(
        spec={"sig": "climb_at_end(xs: list[int]) -> int", "where": ["1 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S6,
        rung="longest_climb",
        prompt="Write `climb_at_end(xs)`: the length of the longest climb that ends at the last item, carrying one number through the loop and building no list. `climb_at_end([1, 2, 0, 3, 4])` is 3.",
        how="Carry `run`, the length of the climb ending at `xs[i]`: the newest item of `climb_lengths`, with the older ones dropped. Range line first.",
        setup="",
        tests=f"""assert climb_at_end([1, 2, 0, 3, 4]) == 3

assert climb_at_end([1, 2, 3, 0]) == 1

assert climb_at_end([2, 2]) == 1

assert climb_at_end([7]) == 1

assert climb_at_end([-3, -1, 0]) == 3

against(climb_at_end, lambda xs: next(k for k in range(len(xs), 0, -1) if all(xs[j] > xs[j - 1] for j in range(len(xs) - k + 1, len(xs)))), {NONEMPTY})""",
        solution="""# range line: i runs over [1, n), so every i has a left neighbor, i - 1
def climb_at_end(xs):
    run = 1
    for i in range(1, len(xs)):
        if xs[i] > xs[i - 1]:
            run += 1
        else:
            run = 1
    return run""",
        notes="`run` is the newest entry of `climb_lengths`. `longest_climb` keeps one more number beside it, the largest `run` so far, and gives the empty list, which has no climb at all, its 0.",
    ),
    "rung-front-size": Exercise(
        spec={"sig": "front_size(n: int) -> int", "where": ["0 <= n <= 10"]},
        rating=1,
        section=S6,
        rung="split_half",
        prompt="### Toward `split_half`\n\nWrite `front_size(n)`: how many items the front half of a list of length `n` holds, when the front takes the extra item for odd `n`. `front_size(5)` is 3 and `front_size(4)` is 2.",
        how="The front is `[0, m)`, so `m` is one past the left middle of `[0, n - 1]`. Write that first, then simplify.",
        setup="",
        tests=f"""assert front_size(5) == 3

assert type(front_size(5)) is int

assert front_size(4) == 2

assert front_size(1) == 1

assert front_size(0) == 0

assert front_size(10) == 5

against(front_size, lambda n: (n + 1) // 2, lambda r: (r.randint(0, 10),))""",
        solution="""# front is [0, m), back is [m, n); m is one past the left middle: (n - 1) // 2 + 1
def front_size(n):
    return (n + 1) // 2""",
        notes="Caution: `n // 2` gives the extra item to the back, 2 of 5. `(n + 1) // 2` rounds up instead, so an odd length puts its middle item in front; for an even `n` the two agree. Next: `copy_range` copies any `[lo, hi)`, so a half is one call with `front_size` as its end.",
    ),
    "rung-copy-range": Exercise(
        spec={"sig": "copy_range(xs: list[int], lo: int, hi: int) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "0 <= lo <= hi <= len(xs)"]},
        rating=2,
        section=S6,
        rung="split_half",
        prompt="Write `copy_range(xs, lo, hi)`: a new list of the items at indices `[lo, hi)`, in order, built with a loop and no slicing. `copy_range([5, 6, 7, 8], 1, 3)` is `[6, 7]`.",
        how="Range line first: which `i` the loop covers, and why it stops where it does.",
        setup="",
        tests=f"""assert copy_range([5, 6, 7, 8], 1, 3) == [6, 7]

assert copy_range([5, 6, 7, 8], 0, 4) == [5, 6, 7, 8]

assert copy_range([5, 6], 1, 1) == []

assert copy_range([], 0, 0) == []

assert unchanged(copy_range, [-1, 2, -3], 2, 3) == [-3]

against(copy_range, lambda xs, lo, hi: xs[lo:hi], lambda r: (lambda xs: (lambda lo: (xs, lo, r.randint(lo, len(xs))))(r.randint(0, len(xs))))([r.randint(-5, 5) for _ in range(r.randint(0, 10))]))""",
        solution="""# range line: i runs over [lo, hi): lo is the first index copied, hi the first one not
def copy_range(xs, lo, hi):
    out = []
    for i in range(lo, hi):
        out.append(xs[i])
    return out""",
        pythonic="""def copy_range(xs, lo, hi):
    return xs[lo:hi]""",
        notes="`split_half` is two of these meeting at `m = front_size(n)`: `[0, m)` and `[m, n)`. Two half-open ranges that share an end cover every index once, with nothing between them to lose.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("neighbors-by-index", "mirror-index", "midpoint", "wraparound", "swap")
