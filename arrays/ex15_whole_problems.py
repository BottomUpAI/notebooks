"""Notebook 15: whole problems for arrays. Source of truth for
15-whole-problems.ipynb (regenerate with: python tools/dsa_sync.py arrays/15-whole-problems.ipynb).

No new atom and no sections: nine problems built only from rows of docs/dsa-atoms.md that
notebooks 01 to 14 drilled. Nothing in a heading or prompt says which atom to use; each
Reference ends with a "Built from" line naming the atoms and their notebooks.
"""

from teach import Exercise

TITLE = "Arrays 15: whole problems"

INTRO = """\
This notebook has no new atom. It has nine whole problems, and every one can be solved with what notebooks 01 to 14 drilled.

**What is new is the choosing.** Until now a section heading said which tool to use. Here nothing does: you read the problem, decide what to keep track of, and pick the loop yourself.

**Being stuck is expected.** It is the part being practiced, and it doesn't mean something is missing. When it happens, try these in order:

1. Write the definition lines anyway: one comment line for each list, carried value or index you think you need, saying what it holds.

2. Solve it the plain way first, even when that means a loop inside a loop. A plain answer that passes is an answer.

3. Ask which notebook the problem reminds you of, and what was kept track of there.

The checks test values only. A slower answer that is right passes, and you can come back for a faster one.

Problems 1, 2 and 4 are short. Problem 9 is the longest.

**The Reference names the tools.** The closed **Reference** under each cell ends with a **Built from** line: the atoms it used and the notebook each came from. When a problem doesn't give way, that line says which notebook to go back to.

**Before the code, say what each thing holds.** One comment line for each list, carried value or index your solution keeps: what it holds, which items it covers, and its starting value. Write them in your own words and your own convention. The Reference shows one convention, not the only one.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed. When a check fails, go back to those lines before you touch an index: either a line is wrong, or the code doesn't do what the line says.

**Say how it went.** The first time a problem passes, add one word after its id: `%%try ridge alone` if you solved it alone, `hint` if a hint or a notebook got you there, `reference` if you needed the Reference. The word goes to a private log, so the ratings can be checked against how problems really go."""

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. Which problem's tool was hardest to see? Find the words in its statement that should have given it away, and say what you would look for next time.

2. In the ring road, suppose the van starts at stop `s` and first runs dry on the leg out of stop `i`. Argue that no stop from `s` to `i` can be the answer. Then say what that does to the loop inside a loop.

3. *Sold twice* said the list may be rearranged, and *One more* said the list must be left as it was. For each, say which tools that sentence rules in and which it rules out."""

RIDGE = ("lambda r: ((lambda a, b: (sorted(r.sample(range(9), a)) + sorted(r.sample(range(9), b), reverse=True),))"
         "(r.randint(0, 4), r.randint(0, 4)) if r.random() < 0.6 else ([r.randint(0, 3) for _ in range(r.randint(0, 6))],))")
DIGITS = "lambda r: ([r.choice([1, 4, 9, 9])] + [r.choice([0, 3, 9, 9]) for _ in range(r.randint(0, 5))],)"
CHANGES = "lambda r: ([r.randint(-5, 5) for _ in range(r.randint(1, 7))],)"
NUMS = "lambda r: (sorted(r.sample(range(-4, 9), r.randint(0, 8))),)"
POLES = "lambda r: ([r.randint(0, 6) for _ in range(r.randint(0, 7))],)"
ARRANGE = "lambda r: ([r.randint(1, 4) for _ in range(r.randint(0, 5))],)"
ROAD = "lambda r: (lambda n: ([r.randint(0, 4) for _ in range(n)], [r.randint(0, 4) for _ in range(n)]))(r.randint(0, 6))"
SCORES = "lambda r: ([r.randint(0, 4) for _ in range(r.randint(0, 8))],)"

# Reference helpers for the tests, given as each exercise's setup (it runs before the learner's cell).
# Each is written a different way from the exercise's own Reference.
_REFS = """def _want_ridge(h):
    n = len(h)
    return any(all(h[j] < h[j + 1] for j in range(p)) and all(h[j] > h[j + 1] for j in range(p, n - 1))
               for p in range(1, n - 1))

def _want_more(digits):
    return [int(c) for c in str(int("".join(str(d) for d in digits)) + 1)]

def _want_stretch(changes):
    n = len(changes)
    return max(sum(changes[i:j]) for i in range(n) for j in range(i + 1, n + 1))

def _want_spans(nums):
    out = []
    for v in nums:
        if out and out[-1][1] == v - 1:
            out[-1] = (out[-1][0], v)
        else:
            out.append((v, v))
    return out

def _want_banner(poles):
    n = len(poles)
    return max([(j - i) * min(poles[i], poles[j]) for i in range(n) for j in range(i + 1, n)], default=0)

def _want_twice(tickets):
    return sorted(v for v in range(1, len(tickets) + 1) if tickets.count(v) == 2)

def _gen_tickets(r):
    n = r.randint(0, 8)
    vals = r.sample(range(1, n + 1), n)
    k = r.randint(0, n // 2)
    xs = vals[:k] * 2 + vals[k:n - k]
    r.shuffle(xs)
    return (xs,)

def _want_next(xs):
    from itertools import permutations
    perms = sorted(set(permutations(xs)))
    return list(perms[(perms.index(tuple(xs)) + 1) % len(perms)])

def _want_start(fuel, need):
    n = len(fuel)
    for s in range(n):
        tank, ok = 0, True
        for k in range(n):
            tank += fuel[(s + k) % n] - need[(s + k) % n]
            ok = ok and tank >= 0
        if ok:
            return s
    return None

def _want_bonuses(scores):
    n = len(scores)
    out = [1] * n
    moved = True
    while moved:
        moved = False
        for i in range(n):
            for j in (i - 1, i + 1):
                if 0 <= j < n and scores[i] > scores[j] and out[i] <= out[j]:
                    out[i] = out[j] + 1
                    moved = True
    return sum(out)
"""

EXERCISES = {
    "ridge": Exercise(
        spec={"sig": "is_ridge(heights: list[int]) -> bool", "where": ["0 <= len(heights) <= 10", "0 <= heights[i] <= 10"]},
        rating=4,
        prompt=f"""### 1. The ridge

Write `is_ridge(heights)`: `True` when the list climbs to one highest item and then descends to the end, and `False` otherwise. Every step on the way up is strictly higher, every step on the way down is strictly lower, and there is at least one step of each.

`is_ridge([1, 3, 2])` is `True`. `[1, 2, 3]`, `[3, 2, 1]`, `[1, 2, 2, 1]` and `[1, 3, 2, 4]` are all `False`, and so is any list of fewer than three items.""",
        setup=_REFS,
        tests=f"""assert is_ridge([1, 3, 2]) is True
assert is_ridge([0, 2, 5, 4, 1]) is True
assert is_ridge([1, 2, 3]) is False
assert is_ridge([3, 2, 1]) is False
assert is_ridge([1, 2, 2, 1]) is False
assert is_ridge([1, 3, 3]) is False
assert is_ridge([1, 3, 2, 4]) is False
assert is_ridge([2, 1, 3]) is False
assert is_ridge([4, 4, 4]) is False
assert is_ridge([1, 2]) is False
assert is_ridge([7]) is False
assert is_ridge([]) is False

assert unchanged(is_ridge, [1, 3, 2]) is True

against(is_ridge, _want_ridge, {RIDGE})""",
        solution="""# i = the position reached: the walk from position 0 to i went strictly up, then strictly down; starts at 0
# top = where the climb stopped
def is_ridge(heights):
    n = len(heights)
    i = 0
    while i + 1 < n and heights[i] < heights[i + 1]:
        i += 1
    top = i
    while i + 1 < n and heights[i] > heights[i + 1]:
        i += 1
    return 0 < top < n - 1 and i == n - 1""",
        notes="""No clean Pythonic form: two walks share one index, and where the first stops is part of the answer. `top` is tested against both ends because a list that only climbs, or only descends, has one walk of no steps. `[1, 2, 2, 1]` is the case that catches a walk that steps over equal neighbors.

**Built from:** advance while a condition holds (02), neighbors by index (04), and the exit fact as the answer: where the index stopped, plus the failed test (03).""",
    ),
    "one-more": Exercise(
        spec={"sig": "one_more(digits: list[int]) -> list[int]", "where": ["1 <= len(digits) <= 10", "0 <= digits[i] <= 9", {"text": "digits has no leading zero unless it is [0]", "check": "digits[0] != 0 or digits == [0]"}]},
        rating=4,
        prompt=f"""### 2. One more

`digits` is a whole number written as a list of its digits, most significant first: `[1, 2, 9]` is 129.

Write `one_more(digits)`: a new list holding the digits of that number plus one. `one_more([1, 2, 9])` is `[1, 3, 0]`, and `one_more([9, 9])` is `[1, 0, 0]`. Work on the digits, with no conversion to an `int`.""",
        setup=_REFS,
        tests=f"""assert one_more([1, 2, 9]) == [1, 3, 0]
assert one_more([9, 9]) == [1, 0, 0]
assert one_more([4, 0, 7]) == [4, 0, 8]
assert one_more([1, 9, 9]) == [2, 0, 0]
assert one_more([9, 0, 9]) == [9, 1, 0]
assert one_more([0]) == [1]
assert one_more([9]) == [1, 0]
assert one_more([8]) == [9]

assert unchanged(one_more, [1, 9, 9]) == [2, 0, 0]

against(one_more, _want_more, {DIGITS})""",
        solution="""# out = a copy of digits that becomes the answer
# j = the position being looked at: every digit after j was a 9 and is now 0; starts at the last position
def one_more(digits):
    out = list(digits)
    j = len(out) - 1
    while j >= 0 and out[j] == 9:
        out[j] = 0
        j -= 1
    if j < 0:
        return [1] + out
    out[j] += 1
    return out""",
        notes="""No clean Pythonic form that stays on the digits. The loop is 02's `trailing_nines` with a write added: each trailing 9 becomes 0, and the digit where the walk stops goes up by one. When the walk runs off the front, every digit was a 9, and the answer is one digit longer.

**Built from:** move left, testing the current item (02), writing by index (01), a copy so the caller's list is left alone (07).""",
    ),
    "best-stretch": Exercise(
        spec={"sig": "best_stretch(changes: list[int]) -> int", "where": ["1 <= len(changes) <= 10", "-10 <= changes[i] <= 10"]},
        rating=5,
        prompt=f"""### 3. The best stretch

`changes` holds one number per day: how much an account went up or down that day. Write `best_stretch(changes)`: the largest total of any stretch of one or more days in a row.

`best_stretch([2, -5, 3, 1, -1, 4])` is 7, from the last four days. `best_stretch([-3, -1, -2])` is -1, because a stretch has at least one day.""",
        setup=_REFS,
        tests=f"""assert best_stretch([2, -5, 3, 1, -1, 4]) == 7
assert best_stretch([-3, -1, -2]) == -1
assert best_stretch([1, 2, 3]) == 6
assert best_stretch([5, -9, 4]) == 5
assert best_stretch([4, -1, 4]) == 7
assert best_stretch([-2, 6, -1]) == 6
assert best_stretch([0]) == 0
assert best_stretch([-7]) == -7
assert best_stretch([3, 3]) == 6

assert unchanged(best_stretch, [2, -5, 3, 1, -1, 4]) == 7

against(best_stretch, _want_stretch, {CHANGES})""",
        solution="""# total = the sum of the days read so far; starts at 0
# low = the smallest value total had before the current day, its starting 0 included; starts at 0
# best = the largest total of a stretch that ends on a day read so far; starts as the first day alone
def best_stretch(changes):
    total = 0
    low = 0
    best = changes[0]
    for x in changes:
        total += x
        if total - low > best:
            best = total - low
        if total < low:
            low = total
    return best""",
        notes="""The total of a stretch is one prefix sum minus an earlier one, as in 08. So the best stretch that ends today is today's prefix sum minus the lowest prefix sum before it, which is `max_rise` asked of the prefix sums. `best` starts as the first day and not as 0, because a stretch has at least one day. `[-3, -1, -2]` is the case that catches a start at 0.

**Built from:** running sums and a range sum as a difference of prefix sums (08), a running min paired with a later item, as in `max_rise` (08).""",
    ),
    "spans": Exercise(
        spec={"sig": "spans(nums: list[int]) -> list[tuple[int, int]]", "where": ["0 <= len(nums) <= 10", "-10 <= nums[i] <= 10", "nums[i] < nums[i + 1]"]},
        rating=4,
        prompt=f"""### 4. Spans

Write `spans(nums)`: a list of `(first, last)` pairs, one for each stretch of numbers that go up by exactly 1, in order. A number with no neighbor one above or one below it is a stretch on its own.

`spans([1, 2, 3, 7, 9, 10])` is `[(1, 3), (7, 7), (9, 10)]`, and `spans([])` is `[]`.""",
        setup=_REFS,
        tests=f"""assert spans([1, 2, 3, 7, 9, 10]) == [(1, 3), (7, 7), (9, 10)]
assert spans([4, 5, 6]) == [(4, 6)]
assert spans([2, 4, 6]) == [(2, 2), (4, 4), (6, 6)]
assert spans([-2, -1, 0, 1, 5]) == [(-2, 1), (5, 5)]
assert spans([0, 3, 4]) == [(0, 0), (3, 4)]
assert spans([8]) == [(8, 8)]
assert spans([]) == []

assert unchanged(spans, [1, 2, 3, 7, 9, 10]) == [(1, 3), (7, 7), (9, 10)]

against(spans, _want_spans, {NUMS})""",
        solution="""# out = one (first, last) pair for each stretch that ends before i; starts empty
# i = where the stretch being read begins; starts at 0
# j = the last position known to be in that stretch: nums[i] to nums[j] go up by exactly 1
def spans(nums):
    out = []
    i = 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append((nums[i], nums[j]))
        i = j + 1
    return out""",
        notes="""No clean Pythonic form: how far each stretch runs depends on the data. It is the jumping loop of 02's `compress` with one change, the test for staying in the run. Here the next number is one more than this one, where 02 asked for an equal one. `j` stops on the last number of the stretch, so the pair is closed at both ends and the next stretch begins at `j + 1`.

**Built from:** advance while a condition holds and the run-length loop (02), closed ranges (03), append (07).""",
    ),
    "banner": Exercise(
        spec={"sig": "biggest_banner(poles: list[int]) -> int", "where": ["0 <= len(poles) <= 10", "0 <= poles[i] <= 10"]},
        rating=6,
        prompt=f"""### 5. The banner

`poles` is a list of pole heights, and the poles stand one step apart. A banner hangs between two different poles. Its width is the number of steps between them, and its height is the height of the shorter pole.

Write `biggest_banner(poles)`: the largest area, width times height, of any banner. `biggest_banner([3, 1, 2, 4])` is 9, from the first and last poles. With fewer than two poles it is 0.""",
        setup=_REFS,
        tests=f"""assert biggest_banner([3, 1, 2, 4]) == 9
assert biggest_banner([1, 5, 4, 1]) == 4
assert biggest_banner([1, 6, 6, 1]) == 6
assert biggest_banner([2, 9, 1, 1, 9]) == 27
assert biggest_banner([5, 5]) == 5
assert biggest_banner([0, 7]) == 0
assert biggest_banner([4, 4, 4]) == 8
assert biggest_banner([6]) == 0
assert biggest_banner([]) == 0

assert unchanged(biggest_banner, [3, 1, 2, 4]) == 9

against(biggest_banner, _want_banner, {POLES})""",
        solution="""# lo, hi = the two poles being measured: every banner with a pole outside lo to hi is already counted in best
# best = the largest area measured so far; starts at 0
def biggest_banner(poles):
    lo, hi = 0, len(poles) - 1
    best = 0
    while lo < hi:
        height = poles[lo] if poles[lo] < poles[hi] else poles[hi]
        area = (hi - lo) * height
        if area > best:
            best = area
        if poles[lo] < poles[hi]:
            lo += 1
        else:
            hi -= 1
    return best""",
        notes="""No clean Pythonic form. Why the end with the shorter pole moves: every other banner on that pole is narrower and no taller, so the one just measured is the best that pole will ever do. That is 13's argument for moving the smaller side, used on a different quantity. Measuring every pair also passes, with about `n * n` banners.

**Built from:** two pointers from the ends (05), the smaller side moves (13), running max (08).""",
    ),
    "sold-twice": Exercise(
        spec={"sig": "sold_twice(tickets: list[int]) -> list[int]", "where": ["0 <= len(tickets) <= 10", "1 <= tickets[i] <= len(tickets)", {"text": "each number in tickets appears once or twice", "check": "all(tickets.count(v) <= 2 for v in tickets)"}], "in_place": ["tickets"]},
        rating=5,
        prompt=f"""### 6. Sold twice

`tickets` is a list of ticket numbers. Write `sold_twice(tickets)`: a list of the numbers that appear twice.

`sold_twice([2, 5, 1, 2, 4, 5])` holds 2 and 5. The result can be in any order, and `tickets` may be rearranged.""",
        setup=_REFS,
        tests=f"""same_items(sold_twice([2, 5, 1, 2, 4, 5]), [2, 5])
same_items(sold_twice([1, 1]), [1])
same_items(sold_twice([2, 2]), [2])
same_items(sold_twice([3, 3, 1, 1]), [1, 3])
same_items(sold_twice([4, 3, 2, 1]), [])
same_items(sold_twice([3, 1, 3]), [3])
same_items(sold_twice([1]), [])
same_items(sold_twice([]), [])

against(lambda tickets: sorted(sold_twice(tickets)), _want_twice, _gen_tickets)""",
        solution="""# slot i stands for the number i + 1, so the number v belongs in slot v - 1
# h = the slot where the number now in slot i belongs
# after the first loop: slot v - 1 holds v for every v in tickets, and every other slot holds a second copy
# out = the second copies found so far; starts empty
def sold_twice(tickets):
    n = len(tickets)
    for i in range(n):
        h = tickets[i] - 1
        while tickets[h] != tickets[i]:
            tickets[i], tickets[h] = tickets[h], tickets[i]
            h = tickets[i] - 1
    out = []
    for i in range(n):
        if tickets[i] != i + 1:
            out.append(tickets[i])
    return out""",
        notes="""This is 14's `all_missing` read the other way. After every slot is settled, a slot that is not at home holds a second copy, and the second copies are exactly the numbers that appear twice. No bounds test is needed, because the contract says every number is one of 1 to `n`. A list of flags or counts also passes, at the price of a second list.

**Built from:** the index as a hash (14): the value `v` belongs in slot `v - 1`, settle every slot, then scan. Append (07).""",
    ),
    "next-arrangement": Exercise(
        spec={"sig": "next_arrangement(digits: list[int]) -> None", "where": ["0 <= len(digits) <= 10", "0 <= digits[i] <= 10"], "in_place": ["digits"]},
        rating=6,
        prompt=f"""### 7. The next arrangement

The arrangements of `digits` can be put in dictionary order, comparing item by item from the left: `[1, 2, 3]`, then `[1, 3, 2]`, then `[2, 1, 3]`, and so on up to `[3, 2, 1]`. Write `next_arrangement(digits)`: rearrange the list into the next one in that order.

`[2, 4, 3, 1]` becomes `[3, 1, 2, 4]`, and `[1, 5, 5]` becomes `[5, 1, 5]`. The last arrangement wraps around to the first, so `[3, 2, 1]` becomes `[1, 2, 3]`.""",
        setup=_REFS,
        tests=f"""xs = [2, 4, 3, 1]
assert next_arrangement(xs) is None
assert xs == [3, 1, 2, 4]

xs = [1, 2, 3]
next_arrangement(xs)
assert xs == [1, 3, 2]

xs = [1, 3, 2]
next_arrangement(xs)
assert xs == [2, 1, 3]

xs = [3, 2, 1]
next_arrangement(xs)
assert xs == [1, 2, 3]

xs = [1, 5, 5]
next_arrangement(xs)
assert xs == [5, 1, 5]

xs = [2, 2, 1]
next_arrangement(xs)
assert xs == [1, 2, 2]

xs = [1, 4, 4, 3]
next_arrangement(xs)
assert xs == [3, 1, 4, 4]

xs = [4, 3]
next_arrangement(xs)
assert xs == [3, 4]

xs = [6, 6]
next_arrangement(xs)
assert xs == [6, 6]

xs = [0, 1]
next_arrangement(xs)
assert xs == [1, 0]

xs = [7]
next_arrangement(xs)
assert xs == [7]

xs = []
next_arrangement(xs)
assert xs == []

against(lambda xs: (next_arrangement(xs), xs), lambda xs: (None, _want_next(xs)), {ARRANGE})""",
        solution="""# i = where the tail begins: digits[i:] never rises; starts at the last position
# after the first loop, digits[i - 1] is the last item with a larger item somewhere after it, if i > 0
# j = the last item of the tail that is larger than digits[i - 1]
# lo, hi = the ends of the part of the tail still to be reversed
def next_arrangement(digits):
    n = len(digits)
    i = n - 1
    while i > 0 and digits[i - 1] >= digits[i]:
        i -= 1
    if i > 0:
        j = n - 1
        while digits[j] <= digits[i - 1]:
            j -= 1
        digits[i - 1], digits[j] = digits[j], digits[i - 1]
    lo, hi = i, n - 1
    while lo < hi:
        digits[lo], digits[hi] = digits[hi], digits[lo]
        lo += 1
        hi -= 1""",
        notes="""No clean Pythonic form: it is three steps in place. The tail that never rises is already the last arrangement of its own items, so the change has to come just before it: that item is swapped for the smallest tail item above it. The tail still never rises after the swap, so reversing it gives its first arrangement. `[1, 5, 5]` is the case that catches a walk that stops on equal neighbors.

**Built from:** move left, peeking at the item before (02), swaps (04), in-place reversal of a stretch (05 and 10).""",
    ),
    "ring-road": Exercise(
        spec={"sig": "first_start(fuel: list[int], need: list[int]) -> int | None", "where": ["0 <= len(fuel) <= 10", "len(need) == len(fuel)", "0 <= fuel[i] <= 10", "0 <= need[i] <= 10"]},
        rating=6,
        prompt=f"""### 8. The ring road

A delivery van drives a ring road with `n` stops, from stop 0 up to stop `n - 1` and then around to stop 0 again. At stop `i` there are `fuel[i]` liters waiting, and the leg from stop `i` to the next stop burns `need[i]`. The van starts with an empty tank, takes all the fuel at every stop it reaches, and can't drive a leg it doesn't have the fuel for.

Write `first_start(fuel, need)`: the smallest stop from which the van can drive all the way around, back to where it started, or `None` when there is no such stop. `first_start([1, 4, 2], [3, 2, 2])` is 1. With no stops it is `None`.""",
        setup=_REFS,
        tests=f"""assert first_start([1, 4, 2], [3, 2, 2]) == 1
assert first_start([3, 1, 1], [1, 2, 2]) == 0
assert first_start([1, 1, 4], [2, 2, 2]) == 2
assert first_start([2, 2], [2, 2]) == 0
assert first_start([1, 2], [2, 2]) is None
assert first_start([0, 3, 0, 3], [1, 1, 2, 2]) == 1
assert first_start([0, 5, 0], [1, 1, 3]) == 1
assert first_start([4], [4]) == 0
assert first_start([3], [4]) is None
assert first_start([], []) is None

assert unchanged(first_start, [1, 4, 2], [3, 2, 2]) == 1

against(first_start, _want_start, {ROAD})""",
        solution="""# s = the stop being tried: the van can't get around from any stop before s; starts at 0
# k = how many legs the van has driven from s; starts at 0
# tank = the fuel left after those k legs; starts at 0
def first_start(fuel, need):
    n = len(fuel)
    for s in range(n):
        tank = 0
        k = 0
        while k < n and tank >= 0:
            i = (s + k) % n
            tank += fuel[i] - need[i]
            k += 1
        if tank >= 0:
            return s
    return None""",
        notes="""No clean Pythonic form. This is the plain way: try each stop, and from each one drive up to `n` legs with a running sum that wraps around. It takes about `n * n` steps, and it passes. One pass is possible, and the second closing question is about how.

**Built from:** running sums (08), wraparound with `%` (04), a loop that stops on a condition (02).""",
    ),
    "bonuses": Exercise(
        spec={"sig": "least_bonuses(scores: list[int]) -> int", "where": ["0 <= len(scores) <= 10", "0 <= scores[i] <= 10"]},
        rating=7,
        prompt=f"""### 9. Bonuses

`scores` holds one score per person, for people sitting in a row. Everyone gets a bonus of at least 1. Anyone with a higher score than a person sitting next to them must get a bigger bonus than that person.

Write `least_bonuses(scores)`: the smallest total of bonuses that keeps both rules. `least_bonuses([3, 5, 4, 2])` is 7, from the bonuses 1, 3, 2 and 1. Equal scores owe each other nothing, so `least_bonuses([2, 2, 2])` is 3, and an empty row is 0.""",
        setup=_REFS,
        tests=f"""assert least_bonuses([3, 5, 4, 2]) == 7
assert least_bonuses([2, 2, 2]) == 3
assert least_bonuses([1, 2, 3]) == 6
assert least_bonuses([3, 2, 1]) == 6
assert least_bonuses([1, 2, 3, 1]) == 7
assert least_bonuses([1, 3, 2, 1]) == 7
assert least_bonuses([1, 2, 2]) == 4
assert least_bonuses([2, 2, 1]) == 4
assert least_bonuses([1, 0, 2]) == 5
assert least_bonuses([9]) == 1
assert least_bonuses([]) == 0

assert unchanged(least_bonuses, [3, 5, 4, 2]) == 7

against(least_bonuses, _want_bonuses, {SCORES})""",
        solution="""# out[i] after the first loop = the least bonus that keeps the rule between person i and the person on their left
# out[i] after the second loop = the least bonus that keeps the rule with both neighbors
# total = the sum of the bonuses read so far; starts at 0
def least_bonuses(scores):
    n = len(scores)
    out = [1] * n
    for i in range(1, n):
        if scores[i] > scores[i - 1]:
            out[i] = out[i - 1] + 1
    for i in range(n - 2, -1, -1):
        if scores[i] > scores[i + 1] and out[i] < out[i + 1] + 1:
            out[i] = out[i + 1] + 1
    total = 0
    for b in out:
        total += b
    return total""",
        notes="""No clean Pythonic form for the two passes. Each pass looks at one neighbor only, and it raises a bonus only as far as that neighbor forces. The second pass keeps the larger of the two demands, which is 09's two-pass fill with `max` as the way the sides combine. `[1, 2, 3, 1]` is the case that catches a second pass that overwrites the first.

Problems of this shape are usually rated hard.

**Built from:** neighbors by index (04), preallocate and fill by index (07), a pass from each end with the two results combined (09), running sums (08).""",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
# This notebook has no sections, so every exercise shares the one unnamed section and the one tag.
ATOMS = ("arrays-whole-problems",)

SHOW_RATINGS = False   # working out how hard a problem is is part of these; the Reference says
LOG_ATTEMPTS = True     # %%try <id> alone|hint|reference logs how each first pass went, privately
