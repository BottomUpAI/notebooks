"""Notebook 13: running maxima from both ends (trapped rain water). Source of truth for
13-maxima-both-ends.ipynb (regenerate with: python tools/dsa_sync.py arrays/13-maxima-both-ends.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 13: running maxima from both ends (trapped rain water)"

INTRO = """\
The fifth trick notebook. The job: `heights` is a row of walls, each one unit wide, and `heights[i]` is how tall the wall at position `i` is. Rain falls on the row and runs off both ends. How much water stays? `[3, 0, 2]` holds 2 units, all of it above the middle position.

**What decides the water.** Water above position `i` is held in by the tallest wall on its left and the tallest wall on its right, and it rises to the *lower* of those two. That height is the **level** at `i`. The water above `i` is the level minus the wall that is already standing there.

**Why the trick is sound.** Keep two carried values: `left`, the tallest wall among the positions settled from the left end, and `right`, the same from the right end. When `left <= right`, the next position from the left has a wall at least as tall as `left` somewhere on its right. So only its left side can be the lower one, and that side is already known.

That gives the invariant: **the side with the smaller carried maximum is the side whose next position can be settled now.** Each pass settles one position and moves one end inward, so `n` passes settle the whole row.

Section 1 finds the tallest wall on each side of one position by reading the row again. Section 2 turns that into water, the plain way, and says what it costs. Section 3 pays for two lists to stop the rereading.

Section 4 walks in from both ends with two carried maxima. Section 5 is the trick: the water in one pass, with no lists. Section 6 is a case where the trick doesn't apply.

**Before the code, say what each thing holds.** One comment line for each list, carried value or index your solution keeps: what it holds, which items it covers, and its starting value. Write them in your own words and your own convention. The Reference shows one convention, not the only one.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When a check fails, go back to those lines before you touch an index: either a line is wrong, or the code doesn't do what the line says."""

S1, S2, S3, S4, S5, S6 = (
    "1. The tallest wall on each side",
    "2. The water, the plain way",
    "3. Both sides, kept in lists",
    "4. Walking in from both ends",
    "5. The water in one pass",
    "6. When the trick doesn't apply",
)

SECTIONS = {
    S1: """\
Take `heights = [3, 0, 2]` and position 1. The tallest wall at or left of it is 3, and the tallest at or right of it is 2. Water there rises to 2, the lower of the two, and would spill over the right wall if it went higher.

Each side *includes* position `i` itself. A wall can't hold water below its own top, so the level at `i` is never under `heights[i]`. Counting the position on both sides builds that in, and the water never comes out negative.

The left side is 08's running max over the stretch `heights[:i + 1]`:

```python
# best = the tallest of the walls read so far, among positions 0 to i; starts at 0
def tallest_upto(heights, i):
    best = 0
    for j in range(i + 1):
        if heights[j] > best:
            best = heights[j]
    return best
```

A height is never negative, so 0 is a safe start: it can tie a wall and it can't beat one. The range stops at `i + 1` because the stretch includes position `i`.""",
    S2: """\
With the level in hand, the water above one position is one subtraction:

```python
def water_at(heights, i):
    return level_at(heights, i) - heights[i]
```

For `[3, 0, 2]` that is 0, 2 and 0: the two outer walls hold nothing above themselves. The total for the row is the sum over every position.

**What this costs.** Each call to `level_at` reads the whole row once: the left stretch and the right stretch together cover it. Doing that for every position reads the row `n` times, which is `n * n` reads for `n` walls. The answers are right, and nearly all of that reading is repeated.""",
    S3: """\
The repeated work is the two maxima. The tallest wall at or left of position `i` is the tallest at or left of `i - 1`, or `heights[i]` when that is taller. So one pass from the left can write all of them down, the way 08 kept running sums:

```python
# out[i] = the tallest of heights[:i + 1]; slots [0, i) are filled; starts as n zeros
# best   = the tallest of heights[:i]; 0 while there are none
def left_tallest(heights):
    n = len(heights)
    out = [0] * n
    best = 0
    for i in range(n):
        if heights[i] > best:
            best = heights[i]
        out[i] = best
    return out
```

`left_tallest([3, 0, 2])` is `[3, 3, 3]`. The same pass from the right end gives the other side, `[3, 2, 2]`, and that is 09's suffix maximum.

With both lists made, the level at `i` is the smaller of two lookups. That is three passes over the row in place of `n`, and the price is two lists as long as the row.""",
    S4: """\
Do we need both lists? Each one is read once, slot by slot, and then thrown away. A carried value could stand in for a list if the positions were settled in an order that only ever needs the value carried so far.

Start with the walk itself: two ends moving inward, as in 05, each with its own running max.

```python
# lo    = the next position from the left: heights[:lo] has been read; starts at 0
# hi    = where the right group starts: heights[hi:] has been read; starts at n
# left  = the tallest of heights[:lo]; 0 while there are none
# right = the tallest of heights[hi:]; 0 while there are none
def tallest_by_ends(heights):
    lo, hi = 0, len(heights)
    left = right = 0
    while lo < hi:
        if left <= right:
            if heights[lo] > left:
                left = heights[lo]
            lo += 1
        else:
            hi -= 1
            if heights[hi] > right:
                right = heights[hi]
    if left > right:
        return left
    return right
```

The rule is the part to keep: **the side with the smaller carried maximum moves.** On the right, `hi` steps first and the read comes second, as in 11, because `hi` is where the read group starts and slot `hi - 1` is the next unread one.

**Why that rule finds a level.** Say `left <= right`, and look at position `lo`. Its left side is `left` or its own wall, whichever is taller. Its right side has a wall of height `right` in it, which is at least `left`, and it has its own wall too. So its right side can't be the lower one, and its level is the taller of `left` and `heights[lo]`.""",
    S5: """\
Section 4's walk knows the level of each position at the moment it reads it. So the water can be added up on the way, and no list is needed at all.

```python
# lo    = the next position from the left: heights[:lo] is settled; starts at 0
# hi    = where the settled right group starts: heights[hi:] is settled; starts at n
# left  = the tallest of heights[:lo]; 0 while there are none
# right = the tallest of heights[hi:]; 0 while there are none
# total = the water above the settled positions; starts at 0
def trapped(heights):
    lo, hi = 0, len(heights)
    left = right = 0
    total = 0
    while lo < hi:
        if left <= right:
            if heights[lo] > left:
                left = heights[lo]
            total += left - heights[lo]
            lo += 1
        else:
            hi -= 1
            if heights[hi] > right:
                right = heights[hi]
            total += right - heights[hi]
    return total
```

After the update, `left` is the level at `lo`, so `left - heights[lo]` is the water above it. A wall that just became the tallest adds `left - left`, which is 0.

**Watch out!** The update comes before the subtraction. Subtracting first uses the tallest wall *before* position `lo`, which leaves out the position's own wall and can come out negative.

Every pass settles one position and makes the unsettled stretch one shorter, so there are exactly `n` passes. An empty row never enters the loop and returns 0.""",
    S6: """\
The trick rests on one fact about a running max: it only grows. A wall that has been read stays counted for every position after it, and here that is exactly what the level needs.

Now change the rule. Water above position `i` is held only by walls within `k` positions of it: the tallest of positions `i - k` to `i` on the left, and the tallest of `i` to `i + k` on the right. A far wall no longer helps.

A carried max can't do this. When a tall wall falls out of reach it has to stop counting, and one number can't say what the next tallest was. The plain way still works, and it is section 1's shape with shorter stretches:

```python
# left  = the tallest of positions max(i - k, 0) to i; starts at 0
# right = the tallest of positions i to min(i + k, n - 1); starts at 0
def level_near(heights, i, k):
    n = len(heights)
    left = 0
    for j in range(max(i - k, 0), i + 1):
        if heights[j] > left:
            left = heights[j]
    right = 0
    for j in range(i, min(i + k + 1, n)):
        if heights[j] > right:
            right = heights[j]
    if left < right:
        return left
    return right
```

**Watch out!** The left stretch needs `max(i - k, 0)`. A start of `i - k` below 0 would read `heights[-1]` and its neighbors, which are walls at the far end of the row.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. `trapped` moves the left end when `left <= right`. Say why the code is still right with `left < right` there, so that a tie moves the right end. Which sentence of section 4's argument has to hold for both?

2. In `trapped`, the update of `left` comes before the subtraction. Find the shortest row that gives a wrong total when the two lines trade places, and say which comment line stops being true.

3. Section 6 says one carried number can't forget a wall that has fallen out of reach. What would you have to carry so that it could? Say what it holds in words, without writing the code."""

HEIGHTS = "lambda r: ([r.randint(0, 6) for _ in range(r.randint(0, 9))],)"
HEIGHTS_I = "lambda r: (lambda hs: (hs, r.randrange(len(hs))))([r.randint(0, 6) for _ in range(r.randint(1, 9))])"
HEIGHTS_K = "lambda r: ([r.randint(0, 6) for _ in range(r.randint(0, 9))], r.randint(0, 4))"
HEIGHTS_I_K = "lambda r: (lambda hs: (hs, r.randrange(len(hs)), r.randint(0, 4)))([r.randint(0, 6) for _ in range(r.randint(1, 9))])"

# Reference helpers for the tests, given as each exercise's setup (it runs before the learner's cell).
_REFS = """def _want_level(hs, i):
    return min(max(hs[:i + 1]), max(hs[i:]))

def _want_trapped(hs):
    return sum(_want_level(hs, i) - hs[i] for i in range(len(hs)))

def _want_near(hs, i, k):
    return min(max(hs[max(i - k, 0):i + 1]), max(hs[i:i + k + 1]))
"""

EXERCISES = {
    # ---------- 1. The tallest wall on each side ----------
    "side-left": Exercise(
        spec={"sig": "tallest_upto(heights: list[int], i: int) -> int", "where": ["1 <= len(heights) <= 10", {"text": "0 <= heights[j] <= 10", "check": "all(0 <= v <= 10 for v in heights)"}, "0 <= i < len(heights)"]},
        rating=2,
        section=S1,
        prompt="`heights` is a list of wall heights. Write `tallest_upto(heights, i)`: the tallest wall among positions 0 to `i`, with position `i` included. No `max()`.",
        how="Use the loop above. First, one line for `best`: which walls it covers and its starting value.",
        setup=_REFS,
        tests=f"""assert tallest_upto([3, 0, 2], 1) == 3
assert tallest_upto([3, 0, 2], 0) == 3
assert tallest_upto([1, 4, 2, 5], 2) == 4
assert tallest_upto([1, 4, 2, 5], 3) == 5
assert tallest_upto([2, 7], 0) == 2
assert tallest_upto([0, 0], 1) == 0
assert tallest_upto([6], 0) == 6

assert unchanged(tallest_upto, [1, 5, 2], 1) == 5

against(tallest_upto, lambda hs, i: max(hs[:i + 1]), {HEIGHTS_I})""",
        solution="""# best = the tallest of the walls read so far, among positions 0 to i; starts at 0
def tallest_upto(heights, i):
    best = 0
    for j in range(i + 1):
        if heights[j] > best:
            best = heights[j]
    return best""",
        pythonic="""def tallest_upto(heights, i):
    return max(heights[:i + 1])""",
        notes="The Pythonic form fits because the stretch is one slice, and it is never empty: it always holds position `i`. `[2, 7]` at `i = 0` is the case that catches a loop that reads one wall too many.",
        contract="`tallest_upto(heights, i)` returns the tallest wall among positions 0 to `i`, with `i` included",
    ),
    "side-right": Exercise(
        spec={"sig": "tallest_from(heights: list[int], i: int) -> int", "where": ["1 <= len(heights) <= 10", {"text": "0 <= heights[j] <= 10", "check": "all(0 <= v <= 10 for v in heights)"}, "0 <= i < len(heights)"]},
        rating=2,
        section=S1,
        prompt="Write `tallest_from(heights, i)`: the tallest wall among positions `i` to the end, with position `i` included. `tallest_from([3, 0, 2], 1)` is 2. No `max()`.",
        how="One thing changes: the side. First, one line for `best`.",
        setup=_REFS,
        tests=f"""assert tallest_from([3, 0, 2], 1) == 2
assert tallest_from([3, 0, 2], 0) == 3
assert tallest_from([3, 0, 2], 2) == 2
assert tallest_from([1, 4, 2, 5], 1) == 5
assert tallest_from([7, 2], 1) == 2
assert tallest_from([0, 0], 0) == 0
assert tallest_from([6], 0) == 6

assert unchanged(tallest_from, [1, 5, 2], 1) == 5

against(tallest_from, lambda hs, i: max(hs[i:]), {HEIGHTS_I})""",
        solution="""# best = the tallest of the walls read so far, among positions i to n - 1; starts at 0
def tallest_from(heights, i):
    best = 0
    for j in range(i, len(heights)):
        if heights[j] > best:
            best = heights[j]
    return best""",
        pythonic="""def tallest_from(heights, i):
    return max(heights[i:])""",
        notes="The range starts at `i`, not `i + 1`, because the position counts on both sides. `[7, 2]` at `i = 1` is the case that catches a range that starts one position early.",
        contract="`tallest_from(heights, i)` returns the tallest wall among positions `i` to the end, with `i` included",
    ),
    "side-level": Exercise(
        spec={"sig": "level_at(heights: list[int], i: int) -> int", "where": ["1 <= len(heights) <= 10", {"text": "0 <= heights[j] <= 10", "check": "all(0 <= v <= 10 for v in heights)"}, "0 <= i < len(heights)"]},
        rating=2,
        section=S1,
        prompt="Write `level_at(heights, i)`: the height water rises to above position `i`, which is the lower of the tallest wall at or left of `i` and the tallest wall at or right of `i`. `level_at([3, 0, 2], 1)` is 2. No `min()`.",
        how="One thing changes: both sides are used, and the smaller one is the answer. First, one line each for the two values you compare.",
        setup=_REFS,
        requires=("side-left", "side-right"),
        tests=f"""assert level_at([3, 0, 2], 1) == 2
assert level_at([3, 0, 2], 0) == 3
assert level_at([3, 0, 2], 2) == 2
assert level_at([2, 0, 3], 1) == 2
assert level_at([1, 4, 2, 5], 2) == 4
assert level_at([1, 2, 3], 1) == 2
assert level_at([5], 0) == 5

assert unchanged(level_at, [3, 0, 2], 1) == 2

against(level_at, _want_level, {HEIGHTS_I})""",
        solution="""# left  = the tallest wall at or left of i
# right = the tallest wall at or right of i
def level_at(heights, i):
    left = tallest_upto(heights, i)
    right = tallest_from(heights, i)
    if left < right:
        return left
    return right""",
        pythonic="""def level_at(heights, i):
    return min(tallest_upto(heights, i), tallest_from(heights, i))""",
        notes="The Pythonic form fits: the answer is the smaller of two values, which is what `min` is for. `[1, 2, 3]` is the case to keep: every level there is the wall's own height, because nothing to the left is taller.",
        contract="`level_at(heights, i)` returns the height water rises to above position `i`: the lower of the tallest wall at or left of `i` and the tallest at or right of `i`",
    ),
    # ---------- 2. The water, the plain way ----------
    "plain-at": Exercise(
        spec={"sig": "water_at(heights: list[int], i: int) -> int", "where": ["1 <= len(heights) <= 10", {"text": "0 <= heights[j] <= 10", "check": "all(0 <= v <= 10 for v in heights)"}, "0 <= i < len(heights)"]},
        rating=1,
        section=S2,
        prompt="Write `water_at(heights, i)`: how much water stands above position `i`, which is the level there minus the wall already standing there. `water_at([3, 0, 2], 1)` is 2, and `water_at([3, 0, 2], 0)` is 0.",
        how="First, one line saying why the result is never negative.",
        setup=_REFS,
        requires=("side-level",),
        tests=f"""assert water_at([3, 0, 2], 1) == 2
assert water_at([3, 0, 2], 0) == 0
assert water_at([3, 0, 2], 2) == 0
assert water_at([4, 1, 0, 3], 1) == 2
assert water_at([4, 1, 0, 3], 2) == 3
assert water_at([1, 2, 3], 1) == 0
assert water_at([5], 0) == 0

assert unchanged(water_at, [3, 0, 2], 1) == 2

against(water_at, lambda hs, i: _want_level(hs, i) - hs[i], {HEIGHTS_I})""",
        solution="""# the level at i is at least heights[i], because both sides include position i, so the result is 0 or more
def water_at(heights, i):
    return level_at(heights, i) - heights[i]""",
        notes="There is no shorter form: it is one subtraction. The water is 0 wherever the wall is the tallest on one of its sides, and that includes both ends of the row.",
        contract="`water_at(heights, i)` returns how much water stands above position `i`: the level there minus `heights[i]`",
    ),
    "plain-total": Exercise(
        spec={"sig": "trapped_plain(heights: list[int]) -> int", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10"]},
        rating=2,
        section=S2,
        prompt="Write `trapped_plain(heights)`: the total water the row holds, by adding up the water above every position. `trapped_plain([3, 0, 2])` is 2, and an empty row holds 0.",
        how="One thing changes: the answer is for the whole row. First, one line for the carried total.",
        setup=_REFS,
        requires=("plain-at",),
        tests=f"""assert trapped_plain([3, 0, 2]) == 2
assert trapped_plain([4, 1, 0, 3]) == 5
assert trapped_plain([2, 0, 2, 0, 2]) == 4
assert trapped_plain([0, 1, 0, 2, 1, 0, 1, 3]) == 5
assert trapped_plain([1, 2, 3]) == 0
assert trapped_plain([3, 2, 1]) == 0
assert trapped_plain([5, 5]) == 0
assert trapped_plain([7]) == 0
assert trapped_plain([]) == 0

assert unchanged(trapped_plain, [3, 0, 2]) == 2

against(trapped_plain, _want_trapped, {HEIGHTS})""",
        solution="""# total = the water above the positions read so far; starts at 0
def trapped_plain(heights):
    total = 0
    for i in range(len(heights)):
        total += water_at(heights, i)
    return total""",
        pythonic="""def trapped_plain(heights):
    return sum(water_at(heights, i) for i in range(len(heights)))""",
        notes="The Pythonic form fits: the total is a sum of one value per position. Both forms read the row again for every position, and section 3 removes that.",
    ),
    # ---------- 3. Both sides, kept in lists ----------
    "lists-left": Exercise(
        spec={"sig": "left_tallest(heights: list[int]) -> list[int]", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10"]},
        rating=2,
        section=S3,
        prompt="Write `left_tallest(heights)`: a new list the same length as `heights`, in which item `i` is the tallest wall among positions 0 to `i`. `left_tallest([1, 4, 2, 5])` is `[1, 4, 4, 5]`.",
        how="Use the loop above. First, one line for `out[i]` and one for the value you carry.",
        setup=_REFS,
        tests=f"""assert left_tallest([3, 0, 2]) == [3, 3, 3]
assert left_tallest([1, 4, 2, 5]) == [1, 4, 4, 5]
assert left_tallest([5, 4, 3]) == [5, 5, 5]
assert left_tallest([0, 0, 1]) == [0, 0, 1]
assert left_tallest([6]) == [6]
assert left_tallest([]) == []

assert unchanged(left_tallest, [1, 5, 2]) == [1, 5, 5]

hs = [2]
assert left_tallest(hs) is not hs

against(left_tallest, lambda hs: [max(hs[:i + 1]) for i in range(len(hs))], {HEIGHTS})""",
        solution="""# out[i] = the tallest of heights[:i + 1]; slots [0, i) are filled; starts as n zeros
# best   = the tallest of heights[:i]; 0 while there are none
def left_tallest(heights):
    n = len(heights)
    out = [0] * n
    best = 0
    for i in range(n):
        if heights[i] > best:
            best = heights[i]
        out[i] = best
    return out""",
        pythonic="""from itertools import accumulate

def left_tallest(heights):
    return list(accumulate(heights, max))""",
        notes="The Pythonic form fits because `accumulate` carries one value along the list and keeps every step, which is what the loop does. The compare comes before the write, so `out[i]` includes wall `i` itself.",
        contract="`left_tallest(heights)` returns a new list in which item `i` is the tallest wall among positions 0 to `i`",
    ),
    "lists-right": Exercise(
        spec={"sig": "right_tallest(heights: list[int]) -> list[int]", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10"]},
        rating=2,
        section=S3,
        prompt="Write `right_tallest(heights)`: a new list the same length as `heights`, in which item `i` is the tallest wall among positions `i` to the end. `right_tallest([1, 4, 2, 5])` is `[5, 5, 5, 5]`, and `right_tallest([3, 0, 2])` is `[3, 2, 2]`.",
        how="One thing changes: the side, so the pass runs from the right end. First, the same two lines.",
        setup=_REFS,
        tests=f"""assert right_tallest([3, 0, 2]) == [3, 2, 2]
assert right_tallest([1, 4, 2, 5]) == [5, 5, 5, 5]
assert right_tallest([5, 4, 3]) == [5, 4, 3]
assert right_tallest([1, 0, 0]) == [1, 0, 0]
assert right_tallest([6]) == [6]
assert right_tallest([]) == []

assert unchanged(right_tallest, [1, 5, 2]) == [5, 5, 2]

hs = [2]
assert right_tallest(hs) is not hs

against(right_tallest, lambda hs: [max(hs[i:]) for i in range(len(hs))], {HEIGHTS})""",
        solution="""# out[i] = the tallest of heights[i:]; slots (i, n - 1] are filled; starts as n zeros
# best   = the tallest of heights[i + 1:]; 0 while there are none
def right_tallest(heights):
    n = len(heights)
    out = [0] * n
    best = 0
    for i in range(n - 1, -1, -1):
        if heights[i] > best:
            best = heights[i]
        out[i] = best
    return out""",
        pythonic="""from itertools import accumulate

def right_tallest(heights):
    return list(accumulate(reversed(heights), max))[::-1]""",
        notes="The Pythonic form reverses twice: once to read from the right, and once to put the answers back in position order. `[5, 4, 3]` is the case that catches a pass that still runs from the left.",
        contract="`right_tallest(heights)` returns a new list in which item `i` is the tallest wall among positions `i` to the end",
    ),
    "lists-levels": Exercise(
        spec={"sig": "levels(heights: list[int]) -> list[int]", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10"]},
        rating=3,
        section=S3,
        prompt="Write `levels(heights)`: a new list in which item `i` is the level at position `i`, made from the two lists with no rereading of the row. `levels([3, 0, 2])` is `[3, 2, 2]`, and `levels([4, 1, 0, 3])` is `[4, 3, 3, 3]`.",
        how="One thing changes: two lists are read side by side, and the smaller item goes into a third. First, one line for the new list.",
        setup=_REFS,
        requires=("lists-left", "lists-right"),
        tests=f"""assert levels([3, 0, 2]) == [3, 2, 2]
assert levels([4, 1, 0, 3]) == [4, 3, 3, 3]
assert levels([2, 0, 2, 0, 2]) == [2, 2, 2, 2, 2]
assert levels([1, 2, 3]) == [1, 2, 3]
assert levels([3, 2, 1]) == [3, 2, 1]
assert levels([6]) == [6]
assert levels([]) == []

assert unchanged(levels, [3, 0, 2]) == [3, 2, 2]

against(levels, lambda hs: [_want_level(hs, i) for i in range(len(hs))], {HEIGHTS})""",
        solution="""# left[i], right[i] = the tallest wall at or left of i, and at or right of i
# out[i] = the smaller of left[i] and right[i]; slots [0, i) are filled; starts as n zeros
def levels(heights):
    n = len(heights)
    left = left_tallest(heights)
    right = right_tallest(heights)
    out = [0] * n
    for i in range(n):
        if left[i] < right[i]:
            out[i] = left[i]
        else:
            out[i] = right[i]
    return out""",
        pythonic="""def levels(heights):
    return [min(a, b) for a, b in zip(left_tallest(heights), right_tallest(heights))]""",
        notes="The Pythonic form fits: each slot depends on one item from each list, and `zip` reads them side by side. A row that only rises or only falls has every level equal to its own wall, so it holds no water.",
        contract="`levels(heights)` returns a new list in which item `i` is the level at position `i`",
    ),
    "lists-total": Exercise(
        spec={"sig": "trapped_lists(heights: list[int]) -> int", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10"]},
        rating=2,
        section=S3,
        prompt="Write `trapped_lists(heights)`: the total water the row holds, from the list of levels. It gives what `trapped_plain` gives, in a handful of passes over the row.",
        how="One thing changes: the answer is one number again. First, one line for the carried total.",
        setup=_REFS,
        requires=("lists-levels",),
        tests=f"""assert trapped_lists([3, 0, 2]) == 2
assert trapped_lists([4, 1, 0, 3]) == 5
assert trapped_lists([2, 0, 2, 0, 2]) == 4
assert trapped_lists([0, 1, 0, 2, 1, 0, 1, 3]) == 5
assert trapped_lists([1, 2, 3]) == 0
assert trapped_lists([3, 2, 1]) == 0
assert trapped_lists([7]) == 0
assert trapped_lists([]) == 0

assert unchanged(trapped_lists, [3, 0, 2]) == 2

against(trapped_lists, _want_trapped, {HEIGHTS})""",
        solution="""# level = the level at every position
# total = the water above the positions read so far; starts at 0
def trapped_lists(heights):
    level = levels(heights)
    total = 0
    for i in range(len(heights)):
        total += level[i] - heights[i]
    return total""",
        pythonic="""def trapped_lists(heights):
    return sum(level - h for level, h in zip(levels(heights), heights))""",
        notes="The Pythonic form fits: it is a sum over two lists read side by side. The reading is down from `n` passes to a few, and the cost has moved into room for the lists.",
    ),
    # ---------- 4. Walking in from both ends ----------
    "ends-walk": Exercise(
        spec={"sig": "tallest_by_ends(heights: list[int]) -> int", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10"]},
        rating=3,
        section=S4,
        prompt="Write `tallest_by_ends(heights)`: the tallest wall of the row, or 0 for an empty row, found by walking in from both ends. Two ends move inward, each carries its own running max, and the side with the smaller one moves. No `max()`.",
        how="This is the walk above. First, one line each for `lo`, `hi`, `left` and `right`.",
        setup=_REFS,
        tests=f"""assert tallest_by_ends([3, 0, 2]) == 3
assert tallest_by_ends([1, 4, 2, 5]) == 5
assert tallest_by_ends([5, 1, 1]) == 5
assert tallest_by_ends([1, 1, 5]) == 5
assert tallest_by_ends([2, 6, 2]) == 6
assert tallest_by_ends([0, 0]) == 0
assert tallest_by_ends([4]) == 4
assert tallest_by_ends([]) == 0

assert unchanged(tallest_by_ends, [1, 5, 2]) == 5

against(tallest_by_ends, lambda hs: max(hs, default=0), {HEIGHTS})""",
        solution="""# lo    = the next position from the left: heights[:lo] has been read; starts at 0
# hi    = where the right group starts: heights[hi:] has been read; starts at n
# left  = the tallest of heights[:lo]; 0 while there are none
# right = the tallest of heights[hi:]; 0 while there are none
def tallest_by_ends(heights):
    lo, hi = 0, len(heights)
    left = right = 0
    while lo < hi:
        if left <= right:
            if heights[lo] > left:
                left = heights[lo]
            lo += 1
        else:
            hi -= 1
            if heights[hi] > right:
                right = heights[hi]
    if left > right:
        return left
    return right""",
        notes="No clean Pythonic form for the walk: which end moves depends on values carried between passes. `max(heights, default=0)` gives the same number, and the point here is the walk. The loop ends when `lo == hi`, so the two read groups cover the whole row and every wall is in `left` or `right`.",
    ),
    "ends-levels": Exercise(
        spec={"sig": "levels_by_ends(heights: list[int]) -> list[int]", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10"]},
        rating=3,
        section=S4,
        prompt="Write `levels_by_ends(heights)`: the list of levels that `levels` gives, made with the walk and no `left_tallest` or `right_tallest`. `levels_by_ends([4, 1, 0, 3])` is `[4, 3, 3, 3]`.",
        how="Preallocate, and fill each slot at the moment its position is read.\n\nOne thing changes: each pass writes the level of the position it reads. First, the same four lines, and one for the new list.",
        setup=_REFS,
        tests=f"""assert levels_by_ends([3, 0, 2]) == [3, 2, 2]
assert levels_by_ends([4, 1, 0, 3]) == [4, 3, 3, 3]
assert levels_by_ends([2, 0, 3]) == [2, 2, 3]
assert levels_by_ends([2, 0, 2, 0, 2]) == [2, 2, 2, 2, 2]
assert levels_by_ends([1, 2, 3]) == [1, 2, 3]
assert levels_by_ends([3, 2, 1]) == [3, 2, 1]
assert levels_by_ends([1, 5, 1]) == [1, 5, 1]
assert levels_by_ends([6]) == [6]
assert levels_by_ends([]) == []

assert unchanged(levels_by_ends, [3, 0, 2]) == [3, 2, 2]

against(levels_by_ends, lambda hs: [_want_level(hs, i) for i in range(len(hs))], {HEIGHTS})""",
        solution="""# lo    = the next position from the left: heights[:lo] has been read; starts at 0
# hi    = where the right group starts: heights[hi:] has been read; starts at n
# left  = the tallest of heights[:lo]; 0 while there are none
# right = the tallest of heights[hi:]; 0 while there are none
# out[i] = the level at position i; slots [0, lo) and [hi, n) are filled; starts as n zeros
def levels_by_ends(heights):
    n = len(heights)
    out = [0] * n
    lo, hi = 0, n
    left = right = 0
    while lo < hi:
        if left <= right:
            if heights[lo] > left:
                left = heights[lo]
            out[lo] = left
            lo += 1
        else:
            hi -= 1
            if heights[hi] > right:
                right = heights[hi]
            out[hi] = right
    return out""",
        notes="No clean Pythonic form: the order the slots are filled in depends on the carried values. The write uses the carried max *after* its update, because the level includes the position's own wall. `[2, 0, 3]` is the case that catches the rule turned around: with the larger side moving, the middle slot gets 3.",
    ),
    # ---------- 5. The water in one pass ----------
    "pass-total": Exercise(
        spec={"sig": "trapped(heights: list[int]) -> int", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10"]},
        rating=4,
        section=S5,
        prompt="Write `trapped(heights)`: the total water the row holds, in one pass and with no lists. `trapped([4, 1, 0, 3])` is 5, and an empty row holds 0.",
        how="Use the loop above. First, one line each for `lo`, `hi`, `left`, `right` and `total`.",
        setup=_REFS,
        tests=f"""assert trapped([3, 0, 2]) == 2
assert trapped([2, 0, 3]) == 2
assert trapped([4, 1, 0, 3]) == 5
assert trapped([2, 0, 2, 0, 2]) == 4
assert trapped([0, 1, 0, 2, 1, 0, 1, 3]) == 5
assert trapped([5, 0, 0, 1, 0, 5]) == 19
assert trapped([1, 2, 3]) == 0
assert trapped([3, 2, 1]) == 0
assert trapped([1, 5, 1]) == 0
assert trapped([5, 5]) == 0
assert trapped([7]) == 0
assert trapped([]) == 0

assert unchanged(trapped, [3, 0, 2]) == 2

against(trapped, _want_trapped, {HEIGHTS})""",
        solution="""# lo    = the next position from the left: heights[:lo] is settled; starts at 0
# hi    = where the settled right group starts: heights[hi:] is settled; starts at n
# left  = the tallest of heights[:lo]; 0 while there are none
# right = the tallest of heights[hi:]; 0 while there are none
# total = the water above the settled positions; starts at 0
def trapped(heights):
    lo, hi = 0, len(heights)
    left = right = 0
    total = 0
    while lo < hi:
        if left <= right:
            if heights[lo] > left:
                left = heights[lo]
            total += left - heights[lo]
            lo += 1
        else:
            hi -= 1
            if heights[hi] > right:
                right = heights[hi]
            total += right - heights[hi]
    return total""",
        notes="No clean Pythonic form: one pass, with four values carried between passes. `[2, 0, 3]` and `[3, 0, 2]` together catch a rule that moves the wrong side. `[1, 5, 1]` catches a subtraction taken before the update, which comes out negative there.",
    ),
    "pass-deepest": Exercise(
        spec={"sig": "deepest(heights: list[int]) -> int", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10"]},
        rating=4,
        section=S5,
        prompt="Write `deepest(heights)`: the most water standing above any one position, or 0 when the row holds none. `deepest([4, 1, 0, 3])` is 3, the water above position 2. One pass and no lists.",
        how="One thing changes: what is carried along with the walk is a largest value, not a total. First, the same four lines, and one for the value that replaces `total`.",
        setup=_REFS,
        tests=f"""assert deepest([4, 1, 0, 3]) == 3
assert deepest([3, 0, 2]) == 2
assert deepest([2, 0, 3]) == 2
assert deepest([2, 0, 2, 1, 2]) == 2
assert deepest([5, 0, 0, 1, 0, 5]) == 5
assert deepest([1, 2, 3]) == 0
assert deepest([1, 5, 1]) == 0
assert deepest([7]) == 0
assert deepest([]) == 0

assert unchanged(deepest, [3, 0, 2]) == 2

against(deepest, lambda hs: max([_want_level(hs, i) - hs[i] for i in range(len(hs))], default=0), {HEIGHTS})""",
        solution="""# lo    = the next position from the left: heights[:lo] is settled; starts at 0
# hi    = where the settled right group starts: heights[hi:] is settled; starts at n
# left  = the tallest of heights[:lo]; 0 while there are none
# right = the tallest of heights[hi:]; 0 while there are none
# best  = the most water above any settled position; starts at 0
def deepest(heights):
    lo, hi = 0, len(heights)
    left = right = 0
    best = 0
    while lo < hi:
        if left <= right:
            if heights[lo] > left:
                left = heights[lo]
            if left - heights[lo] > best:
                best = left - heights[lo]
            lo += 1
        else:
            hi -= 1
            if heights[hi] > right:
                right = heights[hi]
            if right - heights[hi] > best:
                best = right - heights[hi]
    return best""",
        notes="No clean Pythonic form, for the same reason as `trapped`. Water is never negative, so 0 is a safe start for `best`, and it is also the right answer for a row that holds nothing.",
    ),
    "pass-wet": Exercise(
        spec={"sig": "wet_count(heights: list[int]) -> int", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10"]},
        rating=4,
        section=S5,
        prompt="Write `wet_count(heights)`: how many positions have any water above them. `wet_count([4, 1, 0, 3])` is 2, and `wet_count([2, 0, 2, 0, 2])` is 2. One pass and no lists.",
        how="One thing changes: each settled position adds 1 or nothing. First, the same four lines, and one for the count.",
        setup=_REFS,
        tests=f"""assert wet_count([4, 1, 0, 3]) == 2
assert wet_count([2, 0, 2, 0, 2]) == 2
assert wet_count([3, 0, 2]) == 1
assert wet_count([2, 0, 3]) == 1
assert wet_count([5, 0, 0, 1, 0, 5]) == 4
assert wet_count([1, 2, 3]) == 0
assert wet_count([1, 5, 1]) == 0
assert wet_count([7]) == 0
assert wet_count([]) == 0

assert unchanged(wet_count, [3, 0, 2]) == 1

against(wet_count, lambda hs: sum(_want_level(hs, i) > hs[i] for i in range(len(hs))), {HEIGHTS})""",
        solution="""# lo    = the next position from the left: heights[:lo] is settled; starts at 0
# hi    = where the settled right group starts: heights[hi:] is settled; starts at n
# left  = the tallest of heights[:lo]; 0 while there are none
# right = the tallest of heights[hi:]; 0 while there are none
# count = how many settled positions have water above them; starts at 0
def wet_count(heights):
    lo, hi = 0, len(heights)
    left = right = 0
    count = 0
    while lo < hi:
        if left <= right:
            if heights[lo] > left:
                left = heights[lo]
            if left > heights[lo]:
                count += 1
            lo += 1
        else:
            hi -= 1
            if heights[hi] > right:
                right = heights[hi]
            if right > heights[hi]:
                count += 1
    return count""",
        notes="No clean Pythonic form. A position is wet exactly when its level is above its own wall, so the test is a strict `>`. A wall that just became the tallest on its side is level with itself and counts for nothing.",
    ),
    # ---------- 6. When the trick doesn't apply ----------
    "near-level": Exercise(
        spec={"sig": "level_near(heights: list[int], i: int, k: int) -> int", "where": ["1 <= len(heights) <= 10", {"text": "0 <= heights[j] <= 10", "check": "all(0 <= v <= 10 for v in heights)"}, "0 <= i < len(heights)", "0 <= k <= 10"]},
        rating=3,
        section=S6,
        prompt="Write `level_near(heights, i, k)`: the level at position `i` when only walls within `k` positions count. The left side is the tallest of positions `i - k` to `i`, the right side is the tallest of `i` to `i + k`, and a position off the row is left out.",
        how="Use the loops above. First, one line for each side: which positions it covers.",
        setup=_REFS,
        tests=f"""assert level_near([5, 0, 0, 1, 0, 5], 2, 1) == 0
assert level_near([5, 0, 0, 1, 0, 5], 2, 2) == 1
assert level_near([5, 0, 0, 1, 0, 5], 2, 3) == 5
assert level_near([5, 0, 0, 1, 0, 5], 4, 1) == 1
assert level_near([3, 0, 2], 1, 1) == 2
assert level_near([3, 0, 2], 1, 0) == 0
assert level_near([3, 0, 2], 0, 5) == 3
assert level_near([0, 3, 4], 0, 1) == 0
assert level_near([6], 0, 2) == 6

assert unchanged(level_near, [3, 0, 2], 1, 1) == 2

against(level_near, _want_near, {HEIGHTS_I_K})""",
        solution="""# left  = the tallest of positions max(i - k, 0) to i; starts at 0
# right = the tallest of positions i to min(i + k, n - 1); starts at 0
def level_near(heights, i, k):
    n = len(heights)
    left = 0
    for j in range(max(i - k, 0), i + 1):
        if heights[j] > left:
            left = heights[j]
    right = 0
    for j in range(i, min(i + k + 1, n)):
        if heights[j] > right:
            right = heights[j]
    if left < right:
        return left
    return right""",
        pythonic="""def level_near(heights, i, k):
    return min(max(heights[max(i - k, 0):i + 1]), max(heights[i:i + k + 1]))""",
        notes="The Pythonic form fits because each side is one slice. A slice forgives a stop past the end, but not a negative start, so the left one keeps its `max(i - k, 0)`. `[0, 3, 4]` at `i = 0` with `k = 1` is the case that catches a start below 0: it reads the 4 at the far end as a left wall.",
        contract="`level_near(heights, i, k)` returns the level at position `i` when only walls within `k` positions of it count",
    ),
    "near-total": Exercise(
        spec={"sig": "trapped_near(heights: list[int], k: int) -> int", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10", "0 <= k <= 10"]},
        rating=3,
        section=S6,
        prompt="Write `trapped_near(heights, k)`: the total water the row holds under the same rule, where each position is held in only by walls within `k` positions of it. `trapped_near([5, 0, 0, 1, 0, 5], 1)` is 1, and with `k = 5` it is 19.",
        how="One thing changes: the answer is for the whole row. First, one line for the carried total.",
        setup=_REFS,
        requires=("near-level",),
        tests=f"""assert trapped_near([5, 0, 0, 1, 0, 5], 1) == 1
assert trapped_near([5, 0, 0, 1, 0, 5], 2) == 3
assert trapped_near([5, 0, 0, 1, 0, 5], 5) == 19
assert trapped_near([3, 0, 2], 1) == 2
assert trapped_near([3, 0, 2], 0) == 0
assert trapped_near([1, 2, 3], 2) == 0
assert trapped_near([7], 3) == 0
assert trapped_near([], 2) == 0

assert unchanged(trapped_near, [3, 0, 2], 1) == 2

against(trapped_near, lambda hs, k: sum(_want_near(hs, i, k) - hs[i] for i in range(len(hs))), {HEIGHTS_K})""",
        solution="""# total = the water above the positions read so far; starts at 0
def trapped_near(heights, k):
    total = 0
    for i in range(len(heights)):
        total += level_near(heights, i, k) - heights[i]
    return total""",
        pythonic="""def trapped_near(heights, k):
    return sum(level_near(heights, i, k) - heights[i] for i in range(len(heights)))""",
        notes="The Pythonic form fits: a sum of one value per position. Each position reads up to `2 * k + 1` walls, so the cost grows with `k`. Doing better needs something that can forget a wall, and that comes later, with the monotonic stack.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("tallest-each-side", "water-plain", "tallest-lists", "smaller-side-moves", "trapped-one-pass", "max-cannot-forget")
