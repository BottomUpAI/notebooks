"""Notebook 06: the write pointer. Source of truth for 06-write-pointer.ipynb
(regenerate with: python tools/dsa_sync.py arrays/06-write-pointer.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 6: the write pointer"

INTRO = """\
Two atoms: fast and slow pointers moving the same direction, and the write pointer, which uses them to compact a list in place. Each pointer gets its own meaning line, and the code follows from the pair.

For every loop here, write both meaning lines and the three answers (start, step, exit) as comments *before* the code. The checks test values only, so the comments are for you.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When a check fails, look at the failing input and ask which meaning line the code broke."""

S1, S2 = ("1. Fast and slow pointers", "2. The write pointer: compact in place")

SECTIONS = {
    S1: """\
Two indices walk the same way. The fast one moves every pass; the slow one moves only when something happens.

Each gets its own meaning line, and both stay true together. Here `j` reads `xs` and `i` counts how much of `sub` has been found, in order:

```python
# meaning (j): xs[:j] has been read
# meaning (i): sub[:i] appears in xs[:j], in order
# start: i = j = 0; both stretches are empty
# step: if xs[j] matches sub[i], i += 1; then j += 1
# exit: i == len(sub) (all found) or j == len(xs) (xs used up)
i = j = 0
while i < len(sub) and j < len(xs):
    if xs[j] == sub[i]:
        i += 1
    j += 1
```

The slow pointer never passes the fast one, because it moves at most once per pass. That fact is what the write pointer stands on.""",
    S2: """\
The write pointer is fast and slow on one list. The read pointer `r` visits every item; the write pointer `w` marks where the next kept item goes.

```python
# meaning (r): xs[:r] has been read
# meaning (w): xs[:w] holds the kept items of xs[:r], in order
# start: r = w = 0; nothing read, nothing kept
# step: if xs[r] is kept, copy it to xs[w] and w += 1; then r += 1
# exit: r == len(xs), so xs[:w] holds every kept item
w = 0
for r in range(len(xs)):
    if keep(xs[r]):
        xs[w] = xs[r]
        w += 1
return w
```

Since `w <= r`, a write only lands on a slot that's already been read, so nothing unread is lost. The function returns `w`, the new length; what's left in `xs[w:]` doesn't matter unless the prompt says so.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. Why can the write pointer overwrite `xs[w]` without losing anything? What would break if `w` could get ahead of `r`?
2. Compacting in place versus building a new list with the kept items: what does each cost, and when would you pick the new list anyway?"""

SUBSEQ = "lambda r: ([r.choice([1, 2, 3]) for _ in range(r.randint(0, 4))], [r.choice([1, 2, 3]) for _ in range(r.randint(0, 8))])"
SORTED = "lambda r: (sorted(r.choice([1, 2, 3, 4]) for _ in range(r.randint(0, 10))),)"
SIGNS = "lambda r: ([r.randint(-3, 3) for _ in range(r.randint(0, 10))],)"
ZEROS = "lambda r: ([r.choice([0, 0, 1, 2, 3]) for _ in range(r.randint(0, 10))],)"


def _kept(fn: str) -> str:
    """A lambda that runs fn on xs in place and returns (k, xs[:k]), for against()."""
    return f"lambda xs, *rest: (lambda k: (k, xs[:k]))({fn}(xs, *rest))"


EXERCISES = {
    # ---------- 1. Fast and slow pointers ----------
    "fs-subsequence": Exercise(
        spec={"sig": "is_subsequence(sub: list[int], xs: list[int]) -> bool", "where": ["0 <= len(sub) <= 10", "-10 <= sub[i] <= 10", "0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=3,
        section=S1,
        prompt="Write `is_subsequence(sub, xs)`: `True` if the items of `sub` appear in `xs` in the same order, not necessarily next to each other.",
        how="Both meaning lines and the three answers first, like the example above.",
        setup="",
        tests=f"""assert is_subsequence([1, 3], [1, 2, 3]) is True

assert is_subsequence([3, 1], [1, 2, 3]) is False

assert is_subsequence([2, 2], [2, 1]) is False

assert is_subsequence([], [1, 2]) is True

assert is_subsequence([1], []) is False

assert is_subsequence([-1, 2], [-1, 0, 2]) is True

against(is_subsequence, lambda sub, xs: (lambda it: all(x in it for x in sub))(iter(xs)), {SUBSEQ})""",
        solution="""# meaning (j): xs[:j] has been read
# meaning (i): sub[:i] appears in xs[:j], in order
# start: i = j = 0; both stretches are empty
# step: if xs[j] matches sub[i], i += 1; then j += 1
# exit: i == len(sub) (all found) or j == len(xs) (xs used up)
def is_subsequence(sub, xs):
    i = j = 0
    while i < len(sub) and j < len(xs):
        if xs[j] == sub[i]:
            i += 1
        j += 1
    return i == len(sub)""",
        pythonic="""def is_subsequence(sub, xs):
    it = iter(xs)
    return all(x in it for x in sub)""",
        notes="The Pythonic form hides the fast pointer inside an iterator: each `x in it` consumes items up to and including the match, so the next search starts after it. Neat, but the loop is the atom.",
    ),
    "fs-matched": Exercise(
        spec={"sig": "matched(sub: list[int], xs: list[int]) -> int", "where": ["0 <= len(sub) <= 10", "-10 <= sub[i] <= 10", "0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=3,
        section=S1,
        prompt="Write `matched(sub, xs)`: how many items from the start of `sub` can be found in `xs` in order. For `matched([1, 2, 3], [1, 3, 2])` that's 2.",
        how="Both meaning lines and three answers first; the return comes from the exit answer.",
        setup="",
        tests=f"""assert matched([1, 2, 3], [1, 3, 2]) == 2

assert matched([1, 2], [2, 1]) == 1

assert matched([1, 2], [1, 2, 3]) == 2

assert matched([], [1]) == 0

assert matched([1], []) == 0

assert matched([-2, 5], [-2, -3]) == 1

against(matched, lambda sub, xs: next((k for k in range(len(sub), -1, -1) if (lambda it: all(x in it for x in sub[:k]))(iter(xs)))), {SUBSEQ})""",
        solution="""# meaning (j): xs[:j] has been read
# meaning (i): sub[:i] appears in xs[:j], in order
# start: i = j = 0; both stretches are empty
# step: if xs[j] matches sub[i], i += 1; then j += 1
# exit: i == len(sub) or j == len(xs); either way sub[:i] is everything found, so i is the count
def matched(sub, xs):
    i = j = 0
    while i < len(sub) and j < len(xs):
        if xs[j] == sub[i]:
            i += 1
        j += 1
    return i""",
        notes="Same loop as `is_subsequence`; only the return changed. The slow pointer's meaning line already says what it counts, so the answer is `i` itself.",
    ),
    "fs-distinct-sorted": Exercise(
        spec={"sig": "count_distinct(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "xs[i] <= xs[i + 1]"]},
        rating=2,
        section=S1,
        prompt="Write `count_distinct(xs)`: how many different values it holds, with no set.",
        how="Keep a slow index `s` on the last new value you've seen, and move it when the fast index finds a different one. Both meaning lines and three answers first.",
        setup="",
        tests=f"""assert count_distinct([1, 1, 2, 3, 3]) == 3

assert count_distinct([4, 4, 4]) == 1

assert count_distinct([1, 2, 3]) == 3

assert count_distinct([7]) == 1

assert count_distinct([]) == 0

assert count_distinct([-3, -3, 0]) == 2

against(count_distinct, lambda xs: len(set(xs)), {SORTED})""",
        solution="""# meaning (f): xs[:f] has been read
# meaning (s): xs[s] is the newest distinct value in xs[:f], and count is how many there are
# start: f = 1, s = 0, count = 1; xs[:1] holds one value (empty xs is handled first)
# step: if xs[f] differs from xs[s], it's new: s = f and count += 1; then f += 1
# exit: f == len(xs), so count covers all of xs
def count_distinct(xs):
    if not xs:
        return 0
    s, count = 0, 1
    for f in range(1, len(xs)):
        if xs[f] != xs[s]:
            s = f
            count += 1
    return count""",
        pythonic="""def count_distinct(xs):
    return len(set(xs))""",
        notes="Because `xs` is sorted, equal values sit together, so a value is new exactly when it differs from the last new value: count the first item and each such change (0 for an empty list). The set version works sorted or not.",
    ),
    "fs-first-gap": Exercise(
        spec={"sig": "first_missing(xs: list[int], ys: list[int]) -> int | None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "xs[i] <= xs[i + 1]", "0 <= len(ys) <= 10", "-10 <= ys[i] <= 10", "ys[i] <= ys[i + 1]"]},
        rating=3,
        section=S1,
        prompt="Write `first_missing(xs, ys)`: the first value in `xs` that isn't anywhere in `ys`, or `None` if every one is.",
        how="Walk both with their own index, moving whichever points at the smaller value. Meaning lines and three answers first.",
        setup="",
        tests=f"""assert first_missing([1, 3, 5], [1, 2, 3, 4]) == 5

assert first_missing([2, 4], [1, 2, 3]) == 4

assert first_missing([1, 2], [1, 2]) is None

assert first_missing([1], []) == 1

assert first_missing([], [1]) is None

assert first_missing([-4, -2], [-4]) == -2

against(first_missing, lambda xs, ys: next((x for x in xs if x not in ys), None), lambda r: (sorted(r.randint(1, 6) for _ in range(r.randint(0, 6))), sorted(r.randint(1, 6) for _ in range(r.randint(0, 6)))))""",
        solution="""# meaning (i): every value in xs[:i] is in ys
# meaning (j): every value in ys[:j] is smaller than xs[i]
# start: i = j = 0; both stretches are empty
# step: if ys[j] < xs[i], j += 1; if they're equal, xs[i] is found, so i += 1; if ys[j] > xs[i], xs[i] can't be in ys, so it's the answer
# exit: i == len(xs) (all found), or j == len(ys) (xs[i] has nothing left to match)
def first_missing(xs, ys):
    i = j = 0
    while i < len(xs):
        if j == len(ys) or ys[j] > xs[i]:
            return xs[i]
        if ys[j] == xs[i]:
            i += 1
        else:
            j += 1
    return None""",
        notes="Two lists, two pointers, both forward. When `xs[i]` equals `ys[j]`, only `i` moves, so a repeated value in `xs` can match the same `ys` item again. The early return is the third case of the step.",
    ),
    # ---------- 2. The write pointer ----------
    "wp-keep-positive": Exercise(
        spec={"sig": "keep_positive(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S2,
        prompt="Write `keep_positive(xs)`: in place, move the items greater than 0 to the front, in their original order, and return how many there are. With `k = keep_positive(xs)`, `xs[:k]` is the kept items. No new list.",
        how="Both meaning lines and the three answers first.",
        setup="",
        tests=f"""xs = [3, -1, 0, 4, -2, 5]
k = keep_positive(xs)
assert (k, xs[:k]) == (3, [3, 4, 5])

xs = [-1, -2]
k = keep_positive(xs)
assert (k, xs[:k]) == (0, [])

xs = [1, 2]
k = keep_positive(xs)
assert (k, xs[:k]) == (2, [1, 2])

xs = []
assert keep_positive(xs) == 0

against({_kept("keep_positive")}, lambda xs: (len(p := [x for x in xs if x > 0]), p), {SIGNS})""",
        solution="""# meaning (r): xs[:r] has been read
# meaning (w): xs[:w] holds the kept items of xs[:r], in order
# start: r = w = 0; nothing read, nothing kept
# step: if xs[r] > 0, copy it to xs[w] and w += 1; then r += 1
# exit: r == len(xs), so xs[:w] holds every kept item, and w is how many
def keep_positive(xs):
    w = 0
    for r in range(len(xs)):
        if xs[r] > 0:
            xs[w] = xs[r]
            w += 1
    return w""",
        pythonic="""def keep_positive(xs):
    xs[:] = [x for x in xs if x > 0]
    return len(xs)""",
        notes="The `for` loop moves the read pointer for you; only the write pointer is manual. The Pythonic form passes the checks but builds a whole new list and then copies it back, which is the extra space the write pointer exists to avoid.",
    ),
    "wp-drop-value": Exercise(
        spec={"sig": "drop_value(xs: list[int], x: int) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "-10 <= x <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S2,
        prompt="Write `drop_value(xs, x)`: in place, remove every copy of `x`, keeping the rest in order at the front, and return how many are left. No new list.",
        how="Meaning lines and three answers first.",
        setup="",
        tests=f"""xs = [3, 2, 2, 3]
k = drop_value(xs, 3)
assert (k, xs[:k]) == (2, [2, 2])

xs = [1, 2, 3]
k = drop_value(xs, 9)
assert (k, xs[:k]) == (3, [1, 2, 3])

xs = [4, 4]
assert drop_value(xs, 4) == 0

assert drop_value([], 1) == 0

xs = [-1, 2, -1]
k = drop_value(xs, -1)
assert (k, xs[:k]) == (1, [2])

against({_kept("drop_value")}, lambda xs, x: (len(p := [v for v in xs if v != x]), p), lambda r: ([r.choice([1, 2, 3]) for _ in range(r.randint(0, 10))], r.choice([1, 2, 3])))""",
        solution="""# meaning (r): xs[:r] has been read
# meaning (w): xs[:w] holds the items of xs[:r] that aren't x, in order
# start: r = w = 0; nothing read, nothing kept
# step: if xs[r] != x, copy it to xs[w] and w += 1; then r += 1
# exit: r == len(xs), so xs[:w] is everything that isn't x
def drop_value(xs, x):
    w = 0
    for r in range(len(xs)):
        if xs[r] != x:
            xs[w] = xs[r]
            w += 1
    return w""",
        notes="Only the keep test changed, and now it depends on an argument. Phrase it as what you keep (`!= x`), not what you skip, and the meaning line stays the same shape.",
    ),
    "wp-zeros-to-end": Exercise(
        spec={"sig": "zeros_to_end(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "-20 <= xs[i] <= 20"], "in_place": ["xs"]},
        rating=3,
        section=S2,
        prompt="Write `zeros_to_end(xs)`: in place, move every 0 to the end, keeping the other items in their order.",
        how="Compact first, then deal with the tail. Meaning lines and three answers for the compaction first.",
        setup="",
        tests=f"""xs = [0, 1, 0, 3, 12]
assert zeros_to_end(xs) is None
assert xs == [1, 3, 12, 0, 0]

xs = [0, 0]
zeros_to_end(xs)
assert xs == [0, 0]

xs = [1, 2]
zeros_to_end(xs)
assert xs == [1, 2]

xs = []
zeros_to_end(xs)
assert xs == []

xs = [-1, 0, 2]
zeros_to_end(xs)
assert xs == [-1, 2, 0]

against(lambda xs: (zeros_to_end(xs), xs)[1], lambda xs: [x for x in xs if x != 0] + [0] * xs.count(0), {ZEROS})""",
        solution="""# meaning (r): xs[:r] has been read
# meaning (w): xs[:w] holds the nonzero items of xs[:r], in order
# start: r = w = 0; nothing read, nothing kept
# step: if xs[r] != 0, copy it to xs[w] and w += 1; then r += 1
# exit: xs[:w] holds every nonzero item, so the zeros belong in xs[w:]
def zeros_to_end(xs):
    w = 0
    for r in range(len(xs)):
        if xs[r] != 0:
            xs[w] = xs[r]
            w += 1
    for i in range(w, len(xs)):
        xs[i] = 0""",
        notes="The compaction is unchanged; what changed is that `xs[w:]` now matters. The exit answer says exactly which slots to fill: the half-open range [w, len(xs)).",
    ),
    "wp-dedupe-sorted": Exercise(
        spec={"sig": "dedupe(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "xs[i] <= xs[i + 1]"], "in_place": ["xs"]},
        rating=3,
        section=S2,
        prompt="Write `dedupe(xs)`: in place, keep one copy of each value at the front, in order, and return how many there are.",
        how="The keep test now looks at what you've already written: an item is kept if it differs from the last kept one. Meaning lines and three answers first.",
        setup="",
        tests=f"""xs = [1, 1, 2, 3, 3, 3]
k = dedupe(xs)
assert (k, xs[:k]) == (3, [1, 2, 3])

xs = [5, 5]
k = dedupe(xs)
assert (k, xs[:k]) == (1, [5])

xs = [7]
assert dedupe(xs) == 1

assert dedupe([]) == 0

xs = [-2, -2, 3]
k = dedupe(xs)
assert (k, xs[:k]) == (2, [-2, 3])

against({_kept("dedupe")}, lambda xs: (len(d := sorted(set(xs))), d), {SORTED})""",
        solution="""# meaning (r): xs[:r] has been read
# meaning (w): xs[:w] holds one copy of each value in xs[:r], in order
# start: r = w = 0; nothing read, nothing kept
# step: if w == 0 or xs[r] != xs[w - 1], copy it to xs[w] and w += 1; then r += 1
# exit: r == len(xs), so xs[:w] holds one copy of every value
def dedupe(xs):
    w = 0
    for r in range(len(xs)):
        if w == 0 or xs[r] != xs[w - 1]:
            xs[w] = xs[r]
            w += 1
    return w""",
        notes="The keep test reads `xs[w - 1]`, the last kept item, which the meaning line guarantees is the newest value. `w == 0` is the empty-kept case, not a patch: with nothing kept yet, anything is new. This is `count_distinct` with writing added. No clean Pythonic form keeps it in place.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("fast-slow", "write-pointer")
