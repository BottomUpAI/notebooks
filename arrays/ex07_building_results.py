"""Notebook 07: building results. Source of truth for 07-building-results.ipynb
(regenerate with: python tools/dsa_sync.py arrays/07-building-results.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 7: building results"

INTRO = """\
Three ways to build a new list. Append grows it one item at a time, in the order you produce them. Preallocating makes every slot first and fills each by index, in any order. The composition fills a preallocated list from the back while two pointers read from the ends.

The meaning line is now about the output: what `out` holds so far, and which part of the input that covers. Write the meaning line and the three answers (start, step, exit) as comments before the code.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When a check fails, go back to your meaning line, not the symptom."""

S1, S2, S3, S4 = ("1. Build by append", "2. Preallocate and fill by index", "3. Fill from both ends", "4. Rungs, added 2026-12-25")

SECTIONS = {
    S1: """\
`out` starts empty and grows by one item per `append`. You don't need to know the final length, and the results come out in the order you produce them.

```python
def evens(xs):
    out = []
    for x in xs:          # meaning: out holds the even items read so far, in order
        if x % 2 == 0:
            out.append(x)
    return out
```

The three questions:

1. **Start.** Nothing has been read, and `out` is empty.
2. **Step.** If `x` is kept, `append` puts it after everything kept before it, so the order holds.
3. **Exit.** Everything has been read, so `out` is the answer.

Two properties to notice, because the next section changes both. The length of `out` isn't known until the end. And where an item lands is decided by *when* you append it, never by an index.""",
    S2: """\
When you know the final length, and where each result goes, make the whole list first and write each slot by index. The order you write in no longer matters.

```python
def twice(xs):
    n = len(xs)
    out = [0] * (2 * n)
    for i in range(n):    # meaning: for every j < i, out[j] and out[j + n] hold xs[j]
        out[i] = xs[i]
        out[i + n] = xs[i]
    return out
```

The three questions:

1. **Start.** `i = 0`: no `j` is below it, so there's nothing to check.
2. **Step.** The pass writes `out[i]` and `out[i + n]`, item `i`'s two slots and nobody else's.
3. **Exit.** `i == n`, and every index in `[0, 2n)` is either some `j < n` or some `j + n`, so every slot is filled.

The exit answer is where preallocating can go wrong. An append can't leave a hole; a fill can, and it can write one slot twice. So the exit answer has to say which slots the loop covered, and that it's all of them, once each.

One trap in the first line. `[0] * n` is one value repeated `n` times, which is fine for numbers and strings. For a list of lists it's the same inner list `n` times: `[[0] * 3] * 2` is one row, twice. Build each row separately.""",
    S3: """\
Two pointers read from the ends, as in 05, and a write index fills a preallocated list from the back. The input is sorted and may hold negatives, so the largest square is at one of the two ends, never in the middle.

```python
def sorted_squares(xs):   # xs is sorted
    n = len(xs)
    out = [0] * n
    lo, hi = 0, n - 1
    w = n - 1
    while lo <= hi:
        # meaning: out[w + 1:] holds the squares of the items outside [lo, hi], in final order,
        #          and none of them is smaller than any square still inside
        if abs(xs[lo]) > abs(xs[hi]):
            out[w] = xs[lo] ** 2
            lo += 1
        else:
            out[w] = xs[hi] ** 2
            hi -= 1
        w -= 1
    return out
```

The three questions:

1. **Start.** Nothing is outside `[0, n - 1]`, and `out[n:]` is empty.
2. **Step.** `xs` is sorted, so the item farthest from zero inside `[lo, hi]` is at `lo` or at `hi`; its square goes at `w`, just in front of the bigger ones, and that end is settled.
3. **Exit.** `lo > hi`: nothing is inside, so `out[w + 1:]` is everything, and `w` is `-1`.

The test is `lo <= hi` here, not `lo < hi`. In 05 a middle item had no partner and needed nothing; here it still needs a slot.

`w` isn't a free choice either. The items not yet read number `hi - lo + 1`, the slots not yet filled number `w + 1`, and the two are always equal. If `w` ever seems to need its own adjustment, that line is the one to recheck.""",
    S4: """\
A **rung** is a smaller step toward one of this notebook's cards: it does one piece of the card's work, and the next rung, or the card itself, adds one change. One card has a ladder here, smallest step first: `runs`.

A **run** is a stretch of equal neighbors that can't be made longer. `[4, 4, 5, 4]` has three: `[4, 4]`, `[5]` and `[4]`.

They were added after the notebook was finished, and don't reopen it. Each one's Reference says which change takes it up to the next step.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. Go through section 2 and ask of each function: could append have built it? What would you have had to know, or do in a different order? Which one can't be done by append at all without extra work?
2. In `sorted_squares`, why is the largest square always at an end? Name an input property that would break it. Then: what goes wrong in `merge_into` if you fill from the front instead of the back?"""

LISTS = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 9))],)"
SORTED = "lambda r: (sorted(r.randint(-9, 9) for _ in range(r.randint(0, 9))),)"
TWO_SORTED = "lambda r: (sorted(r.randint(-9, 9) for _ in range(r.randint(0, 6))), sorted(r.randint(-9, 9) for _ in range(r.randint(0, 6))))"
SAME_LEN = "lambda r: (lambda n: ([r.randint(0, 9) for _ in range(n)], [r.randint(10, 19) for _ in range(n)]))(r.randint(0, 6))"
PERM = "lambda r: (lambda n: ([r.randint(0, 9) for _ in range(n)], r.sample(range(n), n)))(r.randint(0, 7))"
PAIRS = "lambda r: ([(r.choice('abc'), r.randint(0, 3)) for _ in range(r.randint(0, 5))],)"
CHUNKS = "lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 10))], r.randint(1, 4))"
RUNNY = "lambda r: ([r.choice([1, 1, 2]) for _ in range(r.randint(0, 9))],)"
RUNNY_NONEMPTY = "lambda r: ([r.choice([1, 1, 2]) for _ in range(r.randint(1, 9))],)"
SLOTS = "lambda r: (lambda a, b: (a + [0] * len(b), len(a), b))(sorted(r.randint(-9, 9) for _ in range(r.randint(0, 6))), sorted(r.randint(-9, 9) for _ in range(r.randint(0, 6))))"

EXERCISES = {
    # ---------- 1. Build by append ----------
    "app-evens": Exercise(
        spec={"sig": "evens(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `evens(xs)`: a new list of the even items of `xs`, in order.",
        how="Use the loop above. Meaning line and three answers first.",
        setup="",
        tests=f"""assert evens([1, 2, 3, 4, 6]) == [2, 4, 6]

assert evens([1, 3]) == []

assert evens([0, -2]) == [0, -2]

assert evens([]) == []

assert unchanged(evens, [1, 2, 3]) == [2]

against(evens, lambda xs: [x for x in xs if x % 2 == 0], {LISTS})""",
        solution="""# meaning: out holds the even items read so far, in order
# start: nothing read, out is empty
# step: an even x is appended after everything kept before it, so the order holds
# exit: everything read, so out is the answer
def evens(xs):
    out = []
    for x in xs:
        if x % 2 == 0:
            out.append(x)
    return out""",
        pythonic="""def evens(xs):
    return [x for x in xs if x % 2 == 0]""",
        notes="The comprehension is the same loop with the append left unsaid. It fits when each item is kept or dropped on its own, with no state carried between items.",
    ),
    "app-expand": Exercise(
        spec={"sig": "expand(pairs: list[tuple[str, int]]) -> list[str]", "where": ["0 <= len(pairs) <= 5", "0 <= pairs[i][1] <= 5"]},
        rating=2,
        section=S1,
        prompt="`pairs` holds `(value, count)` pairs. Write `expand(pairs)`: a new list with each value repeated `count` times, in order. `[('a', 2), ('b', 0), ('c', 1)]` gives `['a', 'a', 'c']`.",
        how="One item in can now mean any number out. Meaning line and three answers first.",
        setup="",
        tests=f"""assert expand([("a", 2), ("b", 0), ("c", 1)]) == ["a", "a", "c"]

assert expand([("x", 3)]) == ["x", "x", "x"]

assert expand([("x", 0)]) == []

assert expand([]) == []

against(expand, lambda pairs: [x for x, n in pairs for _ in range(n)], {PAIRS})""",
        solution="""# meaning: out holds the expansion of the pairs read so far, in order
# start: no pairs read, out is empty
# step: append x n times; they land after everything from earlier pairs
# exit: every pair read, so out is the whole expansion
def expand(pairs):
    out = []
    for x, n in pairs:
        for _ in range(n):
            out.append(x)
    return out""",
        pythonic="""def expand(pairs):
    return [x for x, n in pairs for _ in range(n)]""",
        notes="`out.extend([x] * n)` does the inner loop in one call. The length of `out` is the sum of the counts, which nothing knows until the end: the case append is for.",
    ),
    "app-chunk": Exercise(
        spec={"sig": "chunk(xs: list[int], k: int) -> list[list[int]]", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10", "1 <= k <= 5"]},
        rating=3,
        section=S1,
        prompt="Write `chunk(xs, k)`: `xs` split into lists of `k` items, in order, as a list of lists; the last may be short. `chunk([1, 2, 3, 4, 5], 2)` gives `[[1, 2], [3, 4], [5]]`. Build each chunk by append, with no slicing.",
        how="There are two lists growing now, so write a meaning line for each, then the three answers; a short last chunk is an exit question.",
        setup="",
        tests=f"""assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]

assert chunk([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]

assert chunk([1, 2], 5) == [[1, 2]]

assert chunk([1, 2, 3], 1) == [[1], [2], [3]]

assert chunk([], 3) == []

against(chunk, lambda xs, k: [xs[lo:lo + k] for lo in range(0, len(xs), k)], {CHUNKS})""",
        solution="""# meaning (out): out holds the full chunks of the items read so far
# meaning (row): row holds the items read since the last full chunk, fewer than k of them
# start: nothing read; out and row are empty
# step: append x to row; if row now has k items, it's a full chunk: append it to out and start a new row
# exit: everything read; row is the leftover, and if it isn't empty it's the short last chunk
def chunk(xs, k):
    out = []
    row = []
    for x in xs:
        row.append(x)
        if len(row) == k:
            out.append(row)
            row = []
    if row:
        out.append(row)
    return out""",
        pythonic="""def chunk(xs, k):
    return [xs[lo:lo + k] for lo in range(0, len(xs), k)]""",
        notes="`row = []` makes a new list. `row.clear()` would empty the list that's already inside `out`, because `out` holds the list itself, not a copy. The Pythonic form is the half-open chunking, `range(0, n, k)`, with a slice for each.",
    ),
    "app-merge": Exercise(
        spec={"sig": "merge(xs: list[int], ys: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "xs[i] <= xs[i + 1]", "0 <= len(ys) <= 10", "-10 <= ys[i] <= 10", "ys[i] <= ys[i + 1]"]},
        rating=3,
        section=S1,
        prompt="Write `merge(xs, ys)`: a new sorted list holding every item of both. No `sort` or `sorted`, and no loop inside a loop.",
        how="Walk each with its own index, as in 06, and append the smaller. Meaning line for the pair of indices and three answers first; what's left when the loop ends is an exit question.",
        setup="",
        tests=f"""assert merge([1, 4, 6], [2, 3, 7]) == [1, 2, 3, 4, 6, 7]

assert merge([1, 2], [1, 2]) == [1, 1, 2, 2]

assert merge([5], []) == [5]

assert merge([], [5, 6]) == [5, 6]

assert merge([], []) == []

against(merge, lambda xs, ys: sorted(xs + ys), {TWO_SORTED})""",
        solution="""# meaning (i, j): out holds xs[:i] and ys[:j] merged, in order, and nothing in out is bigger than anything left
# start: i = j = 0; out is empty
# step: the smaller of xs[i] and ys[j] is the smallest item left, so it goes next; its index moves
# exit: one list is used up; the rest of the other is sorted and no smaller than out, so it goes on the end as it is
def merge(xs, ys):
    out = []
    i = j = 0
    while i < len(xs) and j < len(ys):
        if xs[i] <= ys[j]:
            out.append(xs[i])
            i += 1
        else:
            out.append(ys[j])
            j += 1
    while i < len(xs):
        out.append(xs[i])
        i += 1
    while j < len(ys):
        out.append(ys[j])
        j += 1
    return out""",
        pythonic="""def merge(xs, ys):
    return sorted(xs + ys)""",
        notes="At most one of the two tail loops runs, and the exit answer says which. `sorted(xs + ys)` passes, but it throws away what you were told about the inputs; the loop is what carries over to merging linked lists and files.",
    ),
    # ---------- 2. Preallocate and fill by index ----------
    "pre-twice": Exercise(
        spec={"sig": "twice(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S2,
        prompt="Write `twice(xs)`: a new list holding `xs` followed by `xs` again, preallocated and filled by index. No `+` or `*` on `xs` itself.",
        how="Use the loop above. Meaning line and three answers first.",
        setup="",
        tests=f"""assert twice([1, 2, 3]) == [1, 2, 3, 1, 2, 3]

assert twice([7]) == [7, 7]

assert twice([]) == []

assert unchanged(twice, [1, 2]) == [1, 2, 1, 2]

against(twice, lambda xs: xs + xs, {LISTS})""",
        solution="""# meaning: for every j < i, out[j] and out[j + n] hold xs[j]
# start: i = 0; no j is below it
# step: write out[i] and out[i + n], item i's two slots
# exit: i == n; every index in [0, 2n) is some j or some j + n, so every slot is filled
def twice(xs):
    n = len(xs)
    out = [0] * (2 * n)
    for i in range(n):
        out[i] = xs[i]
        out[i + n] = xs[i]
    return out""",
        pythonic="""def twice(xs):
    return xs + xs""",
        notes="The Pythonic form is the right one in real code. The loop is here for the atom: a slot's index worked out from the item's index.",
    ),
    "pre-reversed": Exercise(
        spec={"sig": "reversed_copy(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S2,
        prompt="Write `reversed_copy(xs)`: a new list with the items of `xs` in reverse order, preallocated and filled by index. No slicing.",
        how="Meaning line and three answers first; the exit answer says why no slot is missed.",
        setup="",
        tests=f"""assert reversed_copy([1, 2, 3]) == [3, 2, 1]

assert reversed_copy([1, 2, 3, 4]) == [4, 3, 2, 1]

assert reversed_copy([7]) == [7]

assert reversed_copy([]) == []

assert unchanged(reversed_copy, [1, 2, 3]) == [3, 2, 1]

against(reversed_copy, lambda xs: xs[::-1], {LISTS})""",
        solution="""# meaning: for every j < i, out[n - 1 - j] holds xs[j]
# start: i = 0; no j is below it
# step: write out[n - 1 - i], item i's mirror slot
# exit: i == n; as j runs over [0, n), n - 1 - j runs over [0, n) too, backwards, so every slot is filled once
def reversed_copy(xs):
    n = len(xs)
    out = [0] * n
    for i in range(n):
        out[n - 1 - i] = xs[i]
    return out""",
        pythonic="""def reversed_copy(xs):
    return xs[::-1]""",
        notes="The mirror index, used to pick a slot. Reading forwards and writing backwards is the same result as reading backwards and appending; preallocating lets you choose.",
    ),
    "pre-interleave": Exercise(
        spec={"sig": "interleave(xs: list[int], ys: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "len(ys) == len(xs)", "0 <= xs[i] <= 50", "0 <= ys[i] <= 50"]},
        rating=2,
        section=S2,
        prompt="Write `interleave(xs, ys)`: a new list `[xs[0], ys[0], xs[1], ys[1], ...]`, preallocated and filled by index.",
        how="Meaning line and three answers first: say which slot each item gets.",
        setup="",
        tests=f"""assert interleave([1, 2, 3], [10, 20, 30]) == [1, 10, 2, 20, 3, 30]

assert interleave([1], [2]) == [1, 2]

assert interleave([], []) == []

against(interleave, lambda xs, ys: [v for pair in zip(xs, ys) for v in pair], {SAME_LEN})""",
        solution="""# meaning: for every j < i, out[2 * j] holds xs[j] and out[2 * j + 1] holds ys[j]
# start: i = 0; no j is below it
# step: write out[2 * i] and out[2 * i + 1], pair i's two slots
# exit: i == n; the even indices below 2n are the 2 * j and the odd ones are the 2 * j + 1, so every slot is filled
def interleave(xs, ys):
    n = len(xs)
    out = [0] * (2 * n)
    for i in range(n):
        out[2 * i] = xs[i]
        out[2 * i + 1] = ys[i]
    return out""",
        pythonic="""def interleave(xs, ys):
    return [v for pair in zip(xs, ys) for v in pair]""",
        notes="Append works here too (append `xs[i]`, then `ys[i]`), because the visit order happens to be the output order. The index form says where each item goes without leaning on that.",
    ),
    "pre-place": Exercise(
        spec={"sig": "place(xs: list[int | str], where: list[int]) -> list[int | str]", "where": ["0 <= len(xs) <= 10", {"text": "where is a permutation of 0..len(xs) - 1", "check": "sorted(where) == list(range(len(xs)))"}]},
        rating=2,
        section=S2,
        prompt="Write `place(xs, where)`: a new list in which `xs[i]` sits at index `where[i]`. `place(['a', 'b', 'c'], [2, 0, 1])` gives `['b', 'c', 'a']`.",
        how="The slot now comes from data, not arithmetic. Meaning line and three answers first; the exit answer needs the fact you were given about `where`.",
        setup="",
        tests=f"""assert place(["a", "b", "c"], [2, 0, 1]) == ["b", "c", "a"]

assert place([5, 6], [0, 1]) == [5, 6]

assert place([5, 6], [1, 0]) == [6, 5]

assert place([], []) == []

assert unchanged(place, [1, 2, 3], [1, 2, 0]) == [3, 1, 2]

against(place, lambda xs, where: [x for _, x in sorted(zip(where, xs))], {PERM})""",
        solution="""# meaning: for every j < i, out[where[j]] holds xs[j]
# start: i = 0; no j is below it
# step: write out[where[i]], item i's slot
# exit: i == n; where holds every index exactly once, so every slot was written, once
def place(xs, where):
    out = [None] * len(xs)
    for i in range(len(xs)):
        out[where[i]] = xs[i]
    return out""",
        notes="This one append can't do: the items arrive in an order that isn't the output order. `None` is a better filler than 0 when the items aren't numbers, since a missed slot then stands out. No clean Pythonic form; sorting the pairs by slot works but costs a sort.",
    ),
    "pre-identity": Exercise(
        spec={"sig": "identity(n: int) -> list[list[int]]", "where": ["0 <= n <= 5"]},
        rating=2,
        section=S2,
        prompt="Write `identity(n)`: an `n` by `n` grid (a list of `n` rows, each a list of `n` numbers) that's all 0 except for a 1 at `[i][i]` in every row. Preallocate each row.",
        how="Meaning line and three answers first.",
        setup="",
        tests="""assert identity(3) == [[1, 0, 0], [0, 1, 0], [0, 0, 1]]

assert identity(2) == [[1, 0], [0, 1]]

assert identity(1) == [[1]]

assert identity(0) == []

g = identity(3)
g[0][2] = 9
assert g[1] == [0, 1, 0]""",
        solution="""# meaning: out holds rows 0 to i - 1, each its own list with its 1 in place
# start: i = 0; out is empty
# step: make a new row of n zeros, set row[i] = 1, append it
# exit: i == n, so out holds all n rows
def identity(n):
    out = []
    for i in range(n):
        row = [0] * n
        row[i] = 1
        out.append(row)
    return out""",
        pythonic="""def identity(n):
    return [[1 if i == j else 0 for j in range(n)] for i in range(n)]""",
        notes="`[[0] * n] * n` would be one row, `n` times, and setting any `[i][i]` would set that column in every row. `[0] * n` is safe inside the loop because it runs again for each row. The outer list is built by append, the inner ones preallocated: both tools in one function.",
    ),
    # ---------- 3. Fill from both ends ----------
    "both-squares": Exercise(
        spec={"sig": "sorted_squares(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "xs[i] <= xs[i + 1]"]},
        rating=3,
        section=S3,
        prompt="Write `sorted_squares(xs)`: a new list of the squares, sorted. No `sort` or `sorted`.",
        how="Use the loop above. Meaning line and three answers first, and say how `w` is tied to `lo` and `hi`.",
        setup="",
        tests=f"""assert sorted_squares([-4, -1, 0, 3, 10]) == [0, 1, 9, 16, 100]

assert sorted_squares([-3, -2, -1]) == [1, 4, 9]

assert sorted_squares([1, 2, 3]) == [1, 4, 9]

assert sorted_squares([-2, 2]) == [4, 4]

assert sorted_squares([5]) == [25]

assert sorted_squares([]) == []

assert unchanged(sorted_squares, [-2, 1]) == [1, 4]

against(sorted_squares, lambda xs: sorted(x * x for x in xs), {SORTED})""",
        solution="""# meaning: out[w + 1:] holds the squares of the items outside [lo, hi], in final order,
#          and none of them is smaller than any square still inside
# start: lo, hi = 0, n - 1 and w = n - 1; nothing is outside, and out[n:] is empty
# step: the item farthest from zero inside [lo, hi] is at lo or hi (xs is sorted); its square goes at w,
#       that end moves in, and w -= 1
# exit: lo > hi, so nothing is inside, and out[w + 1:] is all of out (w == -1)
# w: unread items are hi - lo + 1, unfilled slots are w + 1, and the two stay equal
def sorted_squares(xs):
    n = len(xs)
    out = [0] * n
    lo, hi = 0, n - 1
    w = n - 1
    while lo <= hi:
        if abs(xs[lo]) > abs(xs[hi]):
            out[w] = xs[lo] ** 2
            lo += 1
        else:
            out[w] = xs[hi] ** 2
            hi -= 1
        w -= 1
    return out""",
        pythonic="""def sorted_squares(xs):
    return sorted(x * x for x in xs)""",
        notes="The Pythonic form sorts again, O(n log n), and ignores that `xs` came sorted. The loop is O(n) because sortedness already says where the next largest is.",
    ),
    "both-desc": Exercise(
        spec={"sig": "squares_descending(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "xs[i] <= xs[i + 1]"]},
        rating=3,
        section=S3,
        prompt="Write `squares_descending(xs)`: a new list of the squares from largest to smallest. No `sort` or `sorted`.",
        how="One thing changes: which end of `out` you fill from. Meaning line and three answers first; the meaning line now talks about a different part of `out`.",
        setup="",
        tests=f"""assert squares_descending([-4, -1, 0, 3, 10]) == [100, 16, 9, 1, 0]

assert squares_descending([-3, -2, -1]) == [9, 4, 1]

assert squares_descending([1, 2]) == [4, 1]

assert squares_descending([5]) == [25]

assert squares_descending([]) == []

against(squares_descending, lambda xs: sorted((x * x for x in xs), reverse=True), {SORTED})""",
        solution="""# meaning: out[:w] holds the squares of the items outside [lo, hi], largest first,
#          and none of them is smaller than any square still inside
# start: lo, hi = 0, n - 1 and w = 0; nothing is outside, and out[:0] is empty
# step: the larger square of the two ends goes at w, that end moves in, and w += 1
# exit: lo > hi, so nothing is inside, and out[:w] is all of out (w == n)
def squares_descending(xs):
    n = len(xs)
    out = [0] * n
    lo, hi = 0, n - 1
    w = 0
    while lo <= hi:
        if abs(xs[lo]) > abs(xs[hi]):
            out[w] = xs[lo] ** 2
            lo += 1
        else:
            out[w] = xs[hi] ** 2
            hi -= 1
        w += 1
    return out""",
        notes="Filling from the front in order is what append does, so `out = []` and `out.append(...)` would work here with no `w` at all. Filling from the back is the case that needs the preallocated list.",
    ),
    "both-split": Exercise(
        spec={"sig": "split_parity(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=3,
        section=S3,
        prompt="Write `split_parity(xs)`: a new list of the same length, with the even items at the front in their original order and the odd items at the back, the first odd one last. `[1, 2, 3, 4, 5]` gives `[2, 4, 5, 3, 1]`.",
        how="Now the two pointers are on the *output*, one writing from each end, and the input is read front to back. A meaning line for each write pointer and three answers first; the exit answer says why no slot is left empty.",
        setup="",
        tests=f"""assert split_parity([1, 2, 3, 4, 5]) == [2, 4, 5, 3, 1]

assert split_parity([2, 4]) == [2, 4]

assert split_parity([1, 3]) == [3, 1]

assert split_parity([7]) == [7]

assert split_parity([]) == []

assert unchanged(split_parity, [1, 2]) == [2, 1]

against(split_parity, lambda xs: [x for x in xs if x % 2 == 0] + [x for x in xs if x % 2 != 0][::-1], {LISTS})""",
        solution="""# meaning (f): out[:f] holds the even items read so far, in order
# meaning (b): out[b + 1:] holds the odd items read so far, the first one last
# start: f = 0, b = n - 1; nothing read, and both stretches are empty
# step: an even x goes at f, and f += 1; an odd x goes at b, and b -= 1
# exit: n items read and each filled one slot, so f + (n - 1 - b) == n: f == b + 1, and the stretches meet with no gap
def split_parity(xs):
    n = len(xs)
    out = [0] * n
    f, b = 0, n - 1
    for x in xs:
        if x % 2 == 0:
            out[f] = x
            f += 1
        else:
            out[b] = x
            b -= 1
    return out""",
        notes="The back half comes out reversed because the first odd item takes the last slot. The two write pointers never collide for the same reason `w` was tied to `lo` and `hi`: slots left always equals items left.",
    ),
    "both-merge-back": Exercise(
        spec={"sig": "merge_into(xs: list[int], m: int, ys: list[int]) -> None", "where": ["0 <= m <= 10", "0 <= len(ys) <= 10", "len(xs) == m + len(ys)", "-10 <= xs[i] <= 10", {"text": "xs[:m] is sorted", "check": "xs[:m] == sorted(xs[:m])"}, "-10 <= ys[i] <= 10", "ys[i] <= ys[i + 1]"], "in_place": ["xs"]},
        rating=3,
        section=S3,
        prompt="The last `len(ys)` slots of `xs` are spare. Write `merge_into(xs, m, ys)`: in place, make `xs` the sorted merge of its first `m` items and `ys`, making no new list.",
        how="Fill `xs` from the back, taking the larger of the two last unused items. Meaning lines and three answers first, and say why a write never lands on an item of `xs` you haven't read yet.",
        setup="",
        tests=f"""xs = [1, 3, 5, 0, 0, 0]
assert merge_into(xs, 3, [2, 4, 6]) is None
assert xs == [1, 2, 3, 4, 5, 6]

xs = [4, 5, 0, 0]
merge_into(xs, 2, [1, 2])
assert xs == [1, 2, 4, 5]

xs = [0]
merge_into(xs, 0, [1])
assert xs == [1]

xs = [1]
merge_into(xs, 1, [])
assert xs == [1]

against(lambda xs, m, ys: (merge_into(xs, m, ys), xs), lambda xs, m, ys: (None, sorted(xs[:m] + ys)), {SLOTS})""",
        solution="""# meaning (i, j): xs[:i + 1] and ys[:j + 1] are the items not yet placed
# meaning (w): xs[w + 1:] holds every placed item, in final order, and none is smaller than any unplaced one
# start: i = m - 1, j = len(ys) - 1, w = len(xs) - 1; nothing placed
# step: the largest unplaced item is xs[i] or ys[j]; it goes at w, its index moves down, and w -= 1
# exit: j < 0, so all of ys is placed; what's left of xs[:i + 1] is already where it belongs
# w: unplaced items are (i + 1) + (j + 1) and unfilled slots are w + 1, so w == i + j + 1 >= i:
#    a write lands at or past i, never on an unread item before it
def merge_into(xs, m, ys):
    i, j = m - 1, len(ys) - 1
    w = len(xs) - 1
    while j >= 0:
        if i >= 0 and xs[i] > ys[j]:
            xs[w] = xs[i]
            i -= 1
        else:
            xs[w] = ys[j]
            j -= 1
        w -= 1""",
        notes="The loop runs on `j` alone: once `ys` is used up, `w == i` and the rest of `xs` is already in place. This is the write pointer's safety argument turned around: there the write stayed behind the read, here it stays ahead of it. No clean Pythonic form that stays in place without a second list.",
    ),
    # ---------- 4. Rungs, added 2026-12-25 ----------
    "rung-run-last-indices": Exercise(
        spec={"sig": "run_last_indices(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S4,
        rung="runs",
        prompt="### Toward `runs`\n\nWrite `run_last_indices(xs)`: a new list of the last index of each run, in order. `[4, 4, 5, 4]` gives `[1, 2, 3]`: its runs are `[4, 4]`, `[5]` and `[4]`.",
        how="Index `i` ends a run when nothing equal comes right after it: it's the last index, or `xs[i + 1]` differs. Meaning line and three answers first.",
        setup="",
        tests=f"""assert run_last_indices([4, 4, 5, 4]) == [1, 2, 3]

assert run_last_indices([7, 7, 7]) == [2]

assert run_last_indices([1, 2, 3]) == [0, 1, 2]

assert run_last_indices([5]) == [0]

assert run_last_indices([]) == []

assert unchanged(run_last_indices, [-1, -1, 2]) == [1, 2]

against(run_last_indices, lambda xs: [i for i in range(len(xs)) if i + 1 == len(xs) or xs[i + 1] != xs[i]], {RUNNY})""",
        solution="""# meaning: out holds, in order, the indices in [0, i) where a run ends
# start: i = 0, nothing read, out is empty
# step: i ends a run if it's the last index or xs[i + 1] differs; if so, append i
# exit: i == len(xs), so out holds every run's end
def run_last_indices(xs):
    out = []
    for i in range(len(xs)):
        if i + 1 == len(xs) or xs[i + 1] != xs[i]:
            out.append(i)
    return out""",
        pythonic="""def run_last_indices(xs):
    return [i for i in range(len(xs)) if i + 1 == len(xs) or xs[i + 1] != xs[i]]""",
        notes="The last index always ends a run, so the test asks about it first, and `xs[i + 1]` is read only when it exists (`or` stops at the first true side). Watch out: `xs[i] != xs[i - 1]` finds where runs *start*, and a start comes before its run's count is known. Note: this is the last index of a run, not one past it as `run_end` in Arrays 2 gives. Next: `first_run` counts the items up to the first of these indices.",
    ),
    "rung-first-run": Exercise(
        spec={"sig": "first_run(xs: list[int]) -> tuple[int, int]", "where": ["1 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S4,
        rung="runs",
        prompt="Write `first_run(xs)`: the pair `(value, count)` for the run that starts `xs`. `first_run([4, 4, 5, 4])` is `(4, 2)`, and `first_run([7, 7, 7])` is `(7, 3)`.",
        how="Count `n` items while you read, and return at the first index that ends a run, by `run_last_indices`'s test. A meaning line for `n` first.",
        setup="",
        tests=f"""assert first_run([4, 4, 5, 4]) == (4, 2)

assert first_run([7, 7, 7]) == (7, 3)

assert first_run([1, 2, 3]) == (1, 1)

assert first_run([5]) == (5, 1)

assert unchanged(first_run, [-1, -1, 2]) == (-1, 2)

against(first_run, lambda xs: (xs[0], len(list(next(__import__("itertools").groupby(xs))[1]))), {RUNNY_NONEMPTY})""",
        solution="""# meaning: n is how many items of xs[:i] there are, all in the first run
# start: i = 0, n = 0; nothing counted yet
# step: n += 1 for xs[i], so n counts xs[:i + 1]; if i ends a run (the last index, or xs[i + 1] differs), that run is the first one, so return it
# exit: the return; the last index always ends a run, so the loop never runs out
def first_run(xs):
    n = 0
    for i in range(len(xs)):
        n += 1
        if i + 1 == len(xs) or xs[i + 1] != xs[i]:
            return (xs[i], n)""",
        notes="This stops at the first run's end. `runs` goes on past it: it appends the pair where this returns, starts the next run's count at 0, and keeps reading, so every run gets its pair, the last one included.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("append", "preallocate", "fill-both-ends")
