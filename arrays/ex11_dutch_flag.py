"""Notebook 11: three groups in one pass (the Dutch flag). Source of truth for
11-dutch-flag.ipynb (regenerate with: python tools/dsa_sync.py arrays/11-dutch-flag.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 11: three groups in one pass (the Dutch flag)"

INTRO = """\
The third trick notebook. The job: put the items of a list into three groups, in place and in one pass. With the colors 0, 1 and 2, `[2, 0, 1, 2, 0]` becomes `[0, 0, 1, 2, 2]`. The name is Dijkstra's: the Dutch flag has three bands.

**Why the trick is sound.** Keep the list as four stretches, in this order: the 0s found so far, the 1s found so far, the items not yet read, and the 2s found so far. At the start the three groups are empty and the unread stretch is the whole list, so that description is true.

Each pass reads the first unread item and moves it into its group with at most one swap, in a way that leaves all four stretches as described. The unread stretch is one item shorter after every pass. When it is empty, the list is the 0s, then the 1s, then the 2s.

Section 1 makes two groups with a group that grows at the front: 06's write pointer, with a swap in place of the copy. Section 2 grows a group at the back, where the swap brings back an item that hasn't been read. Section 3 makes three groups the plain ways and says what each costs.

Section 4 is the trick: a front group and a back group in the same pass. Section 5 is a case where the trick doesn't apply.

**Before the code, say what each thing holds.** One comment line for each list, carried value or index your solution keeps: what it holds, which items it covers, and its starting value. Write them in your own words and your own convention. The Reference shows one convention, not the only one.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When a check fails, go back to those lines before you touch an index: either a line is wrong, or the code doesn't do what the line says."""

S1, S2, S3, S4, S5 = (
    "1. Two groups in place: a group that grows at the front",
    "2. A group that grows at the back",
    "3. Three groups, the plain ways",
    "4. Three groups in one pass",
    "5. When the trick doesn't apply",
)

SECTIONS = {
    S1: """\
06's write pointer keeps some items and loses the rest: `xs[w] = xs[r]` writes over whatever was in slot `w`. That is fine when only the kept items matter. Here both groups have to survive, so the copy becomes a swap.

```python
# w = where the next even goes: xs[:w] are the evens read so far; starts at 0
# r = the item being read: xs[w:r] are the odds read so far, and xs[r:] is unread
def evens_first(xs):
    w = 0
    for r in range(len(xs)):
        if xs[r] % 2 == 0:
            xs[w], xs[r] = xs[r], xs[w]
            w += 1
    return w
```

**Why the swap is safe.** Slot `w` is the first slot after the evens. So it holds an odd that has been read, or no odd has been read yet, `w == r`, and it holds `xs[r]` itself. Either way, what lands in slot `r` is an odd that has been read, or nothing moves at all.

The function returns `w`, the **boundary**: `xs[:w]` is one group and `xs[w:]` is the other. The evens keep their order. The odds may not, because a swap can carry the first odd past the ones behind it.""",
    S2: """\
A group can grow at the back instead. Read from the left as before, and keep a second index at the front edge of the back group.

```python
# r  = the item being read: xs[:r] has been read and holds nothing above t; starts at 0
# hi = where the back group starts: xs[hi:] are all above t; starts at n, an empty group
# xs[r:hi] is unread
def large_last(xs, t):
    r, hi = 0, len(xs)
    while r < hi:
        if xs[r] > t:
            hi -= 1
            xs[r], xs[hi] = xs[hi], xs[r]
        else:
            r += 1
    return hi
```

`hi` moves first and the swap comes second. Slot `hi - 1` is the last unread slot, so stepping `hi` onto it is what makes room in the back group, and the swap fills that room.

**Watch out!** After the swap, `r` stays where it is. The item that came back from slot `hi` was unread, so slot `r` has to be read again. In section 1 the item that came back had already been read, which is why `r` could move on every pass.

That is also why this is a `while` loop: `r` doesn't move on every pass. Each pass still makes the unread stretch one item shorter, by moving `r` up or `hi` down, so there are exactly `n` passes.""",
    S3: """\
Now three groups: every item is 0, 1 or 2, and the list should end up as the 0s, then the 1s, then the 2s. Two plain ways come first.

**Count, then write.** Count how many items there are of each color, then write that many 0s, 1s and 2s over the list.

```python
# counts[c] = how many items of xs are the color c, for c in 0, 1, 2
# i = the next slot to write; starts at 0, and the slots before it are final
def sort_colors_count(xs):
    counts = [0, 0, 0]
    for x in xs:
        counts[x] += 1
    i = 0
    for c in range(3):
        for _ in range(counts[c]):
            xs[i] = c
            i += 1
```

This doesn't move any item. It writes new 0s, 1s and 2s, which is right only when an item is nothing but its color. If each item were a `(color, name)` pair, the counts couldn't say which name goes where.

**Partition twice.** Section 1's swap does move the items, so it works for pairs too. One pass puts the 0s in front, and a second pass over the rest puts the 1s before the 2s. The cost is the second pass: every item that isn't a 0 is read twice.""",
    S4: """\
One pass can do both jobs if it keeps a front group and a back group at the same time. The list is four stretches:

- `xs[:lo]` are all 0s
- `xs[lo:mid]` are all 1s
- `xs[mid:hi]` is unread
- `xs[hi:]` are all 2s

`mid` is the item being read. A 1 is already next to the 1s, so `mid` moves past it. A 0 goes to the front group with section 1's swap, and a 2 goes to the back group with section 2's.

```python
# lo  = where the next 0 goes: xs[:lo] are all 0s; starts at 0
# mid = the item being read: xs[lo:mid] are all 1s; starts at 0
# hi  = where the 2s start: xs[hi:] are all 2s; starts at n, an empty group
# xs[mid:hi] is unread
def sort_colors(xs):
    lo, mid, hi = 0, 0, len(xs)
    while mid < hi:
        if xs[mid] == 0:
            xs[lo], xs[mid] = xs[mid], xs[lo]
            lo += 1
            mid += 1
        elif xs[mid] == 1:
            mid += 1
        else:
            hi -= 1
            xs[mid], xs[hi] = xs[hi], xs[mid]
```

**Why `mid` moves after a 0 and not after a 2.** Slot `lo` is the first slot after the 0s, so it holds a 1 that has been read, or `lo == mid` and it holds `xs[mid]` itself. Either way, what lands in slot `mid` has been read. Slot `hi`, after its step down, held an unread item, so what lands in slot `mid` from there still has to be read.

The loop ends when `mid == hi`, which says the unread stretch is empty. Then the other three lines describe the whole list: 0s, then 1s, then 2s.""",
    S5: """\
The trick buys two things, one pass and no second list, and it pays for them with order. A swap to the back group brings an item forward from the far end, past everything in between. `sort_pairs` turns `[(2, "a"), (1, "b"), (1, "c")]` into `[(1, "c"), (1, "b"), (2, "a")]`: the two 1s have traded places.

A grouping is **stable** when the items inside each group stay in the order they came in. When the contract asks for that, the swaps are out. The direct way is 07's append: one list per group, filled in reading order, then joined.

```python
# zeros, ones, twos = the pairs of each color read so far, each in reading order
def grouped_in_order(pairs):
    zeros, ones, twos = [], [], []
    for p in pairs:
        if p[0] == 0:
            zeros.append(p)
        elif p[0] == 1:
            ones.append(p)
        else:
            twos.append(p)
    return zeros + ones + twos
```

This takes room for a second list. Keeping the order in place is possible, but not with one swap per item.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. In `sort_colors`, `mid` moves after a 0 is swapped to the front and stays after a 2 is swapped to the back. Say exactly what can be in slot `mid` after each swap. Then find the shortest list that comes out wrong if `mid` moves after both.

2. The Reference keeps `hi` as "where the 2s start" and loops `while mid < hi`. Most solutions you'll see keep `hi` as "the last unread slot" and loop `while mid <= hi`. Rewrite the four lines for that convention, and say what else in the code has to change and what stays.

3. Section 5 says keeping the order in place is possible, but not with one swap per item. Notebook 10's `rotate` moves a whole block past another without changing the order inside either. How would you use it to move one 0 to the front group and keep every order, and what would that cost?"""

LISTS = "lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 8))],)"
LISTS_T = "lambda r: ([r.randint(0, 6) for _ in range(r.randint(0, 8))], r.randint(-1, 7))"
STRETCH_T = "lambda r: (lambda xs: (lambda lo: (xs, lo, r.randint(lo, len(xs)), r.randint(-1, 7)))(r.randint(0, len(xs))))([r.randint(0, 6) for _ in range(r.randint(0, 8))])"
SMALL = "lambda r: ([r.randint(0, 3) for _ in range(r.randint(0, 8))],)"
COLORS = "lambda r: ([r.randint(0, 2) for _ in range(r.randint(0, 9))],)"
PAIRS = "lambda r: ([(r.randint(0, 2), r.choice('abcd')) for _ in range(r.randint(0, 8))],)"

EXERCISES = {
    # ---------- 1. A group that grows at the front ----------
    "two-evens": Exercise(
        spec={"sig": "evens_first(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S1,
        prompt="Write `evens_first(xs)`: in place, move the even items in front of the odd ones, and return the boundary `w`. After `w = evens_first(xs)`, `xs[:w]` holds every even item and `xs[w:]` every odd one, and no item is lost. The order inside a group isn't checked.",
        how="Use the loop above. First, one line for `w` and one for `r`, each saying what its stretch holds.",
        setup="",
        tests=f"""xs = [1, 2, 3, 4, 5]
w = evens_first(xs)
assert w == 2
assert sorted(xs[:w]) == [2, 4]
assert sorted(xs[w:]) == [1, 3, 5]

xs = [2, 4, 6]
assert evens_first(xs) == 3
assert sorted(xs) == [2, 4, 6]

xs = [1, 3]
assert evens_first(xs) == 0
assert sorted(xs) == [1, 3]

xs = [3, 8]
assert evens_first(xs) == 1
assert xs == [8, 3]

xs = [7]
assert evens_first(xs) == 0
assert xs == [7]

xs = []
assert evens_first(xs) == 0
assert xs == []

xs = [-3, -2, 5]
assert evens_first(xs) == 1
assert xs[0] == -2
assert sorted(xs[1:]) == [-3, 5]

against(lambda xs: (lambda w: (w, sorted(xs[:w]), sorted(xs[w:])))(evens_first(xs)), lambda xs: (sum(x % 2 == 0 for x in xs), sorted(x for x in xs if x % 2 == 0), sorted(x for x in xs if x % 2 == 1)), {LISTS})""",
        solution="""# w = where the next even goes: xs[:w] are the evens read so far; starts at 0
# r = the item being read: xs[w:r] are the odds read so far, and xs[r:] is unread
def evens_first(xs):
    w = 0
    for r in range(len(xs)):
        if xs[r] % 2 == 0:
            xs[w], xs[r] = xs[r], xs[w]
            w += 1
    return w""",
        notes="No clean Pythonic form does this in place in one pass. `xs.sort(key=lambda x: x % 2)` gives the same two groups and keeps both orders, and it does a full sort's work to get them.",
    ),
    "two-below": Exercise(
        spec={"sig": "below_first(xs: list[int], t: int) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "-10 <= t <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S1,
        prompt="Write `below_first(xs, t)`: in place, move the items below `t` in front of the others, and return the boundary. `[5, 1, 4, 2]` with `t = 3` can become `[1, 2, 4, 5]`, with a return of 2. The order inside a group isn't checked.",
        how="One thing changes: the test comes from an argument. First, one line for the write index and one for the read index.",
        setup="",
        tests=f"""xs = [5, 1, 4, 2]
w = below_first(xs, 3)
assert w == 2
assert sorted(xs[:w]) == [1, 2]
assert sorted(xs[w:]) == [4, 5]

xs = [3, 3, 1]
w = below_first(xs, 3)
assert w == 1
assert xs == [1, 3, 3]

xs = [1, 2]
assert below_first(xs, 9) == 2
assert sorted(xs) == [1, 2]

xs = [1, 2]
assert below_first(xs, 0) == 0
assert sorted(xs) == [1, 2]

xs = []
assert below_first(xs, 3) == 0
assert xs == []

xs = [-1, 4, -6]
assert below_first(xs, -2) == 1
assert xs[0] == -6
assert sorted(xs[1:]) == [-1, 4]

against(lambda xs, t: (lambda w: (w, sorted(xs[:w]), sorted(xs[w:])))(below_first(xs, t)), lambda xs, t: (sum(x < t for x in xs), sorted(x for x in xs if x < t), sorted(x for x in xs if x >= t)), {LISTS_T})""",
        solution="""# w = where the next small item goes: xs[:w] are the items below t read so far; starts at 0
# r = the item being read: xs[w:r] are the items not below t read so far, and xs[r:] is unread
def below_first(xs, t):
    w = 0
    for r in range(len(xs)):
        if xs[r] < t:
            xs[w], xs[r] = xs[r], xs[w]
            w += 1
    return w""",
        notes="Only the test changed. An item equal to `t` is not below it, so it stays in the back group. The line for `w` says which group the test is for.",
    ),
    "two-below-in": Exercise(
        spec={"sig": "below_first_in(xs: list[int], lo: int, hi: int, t: int) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "0 <= lo <= hi <= len(xs)", "-10 <= t <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S1,
        prompt="Write `below_first_in(xs, lo, hi, t)`: do the same to the half-open stretch `xs[lo:hi]` only, and leave the rest of `xs` alone. Return the index where the stretch's other items start. That is an index into `xs`, somewhere from `lo` to `hi`.",
        how="One thing changes: the stretch doesn't have to start at 0 or end at `n`. First, one line for the write index and one for the read index; each needs its starting value.",
        setup="",
        tests=f"""xs = [9, 5, 1, 4, 2, 0]
w = below_first_in(xs, 1, 5, 3)
assert w == 3
assert xs[0] == 9 and xs[5] == 0
assert sorted(xs[1:w]) == [1, 2]
assert sorted(xs[w:5]) == [4, 5]

xs = [5, 1, 4, 2]
w = below_first_in(xs, 0, 4, 3)
assert w == 2
assert sorted(xs[:w]) == [1, 2]

xs = [5, 1, 4, 2]
assert below_first_in(xs, 2, 2, 9) == 2
assert xs == [5, 1, 4, 2]

xs = [5, 1, 4, 2]
assert below_first_in(xs, 1, 3, 9) == 3
assert xs == [5, 1, 4, 2]

xs = [5, 1, 4, 2]
assert below_first_in(xs, 2, 4, 0) == 2
assert xs[:2] == [5, 1]

xs = []
assert below_first_in(xs, 0, 0, 3) == 0

xs = [-5, 3, -1, -8]
assert below_first_in(xs, 1, 4, 0) == 3
assert xs == [-5, -1, -8, 3]

against(lambda xs, lo, hi, t: (lambda w: (w, xs[:lo], sorted(xs[lo:w]), sorted(xs[w:hi]), xs[hi:]))(below_first_in(xs, lo, hi, t)), lambda xs, lo, hi, t: (lo + sum(x < t for x in xs[lo:hi]), xs[:lo], sorted(x for x in xs[lo:hi] if x < t), sorted(x for x in xs[lo:hi] if x >= t), xs[hi:]), {STRETCH_T})""",
        solution="""# w = where the next small item goes: xs[lo:w] are the items below t read so far; starts at lo
# r = the item being read: xs[w:r] are the others read so far, and xs[r:hi] is unread; starts at lo
def below_first_in(xs, lo, hi, t):
    w = lo
    for r in range(lo, hi):
        if xs[r] < t:
            xs[w], xs[r] = xs[r], xs[w]
            w += 1
    return w""",
        notes="**Watch out!** The return is `w`, not `w - lo`. The contract asks for an index into `xs`, and the line for `w` already says it is one: the front group is `xs[lo:w]`.",
        contract="`below_first_in(xs, lo, hi, t)` rearranges only the stretch `xs[lo:hi]`, in place, so that its items below `t` come first, and returns the index where its other items start",
    ),
    # ---------- 2. A group that grows at the back ----------
    "back-large": Exercise(
        spec={"sig": "large_last(xs: list[int], t: int) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "-10 <= t <= 10"], "in_place": ["xs"]},
        rating=3,
        section=S2,
        prompt="Write `large_last(xs, t)`: in place, move the items above `t` behind the others, and return the index where they start. After `hi = large_last(xs, t)`, `xs[hi:]` holds every item above `t` and `xs[:hi]` holds the rest. The order inside a group isn't checked.",
        how="Use the loop above. First, one line for `r`, one for `hi` and one for the stretch between them.",
        setup="",
        tests=f"""xs = [5, 1, 6, 2]
hi = large_last(xs, 4)
assert hi == 2
assert sorted(xs[:hi]) == [1, 2]
assert sorted(xs[hi:]) == [5, 6]

xs = [5, 1, 6]
hi = large_last(xs, 4)
assert hi == 1
assert xs[:hi] == [1]

xs = [4, 4]
assert large_last(xs, 4) == 2
assert xs == [4, 4]

xs = [7, 8]
assert large_last(xs, 4) == 0
assert sorted(xs) == [7, 8]

xs = [9]
assert large_last(xs, 4) == 0
assert xs == [9]

xs = []
assert large_last(xs, 4) == 0
assert xs == []

xs = [-2, 3, -7]
assert large_last(xs, -3) == 1
assert xs == [-7, 3, -2]

against(lambda xs, t: (lambda hi: (hi, sorted(xs[:hi]), sorted(xs[hi:])))(large_last(xs, t)), lambda xs, t: (sum(x <= t for x in xs), sorted(x for x in xs if x <= t), sorted(x for x in xs if x > t)), {LISTS_T})""",
        solution="""# r  = the item being read: xs[:r] has been read and holds nothing above t; starts at 0
# hi = where the back group starts: xs[hi:] are all above t; starts at n, an empty group
# xs[r:hi] is unread
def large_last(xs, t):
    r, hi = 0, len(xs)
    while r < hi:
        if xs[r] > t:
            hi -= 1
            xs[r], xs[hi] = xs[hi], xs[r]
        else:
            r += 1
    return hi""",
        notes="No clean Pythonic form: the read index has to stay put on some passes, and a `for` loop can't do that. When `r` is the last unread slot and its item is large, `hi` steps onto `r` and the swap is a slot with itself.",
    ),
    "back-zeros": Exercise(
        spec={"sig": "zeros_last(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=3,
        section=S2,
        prompt="Write `zeros_last(xs)`: in place, move every 0 behind the other items, and return the index where the zeros start. The others don't have to keep their order.",
        how="One thing changes: the test. First, one line for the read index, one for the back group's index and one for the stretch between them.",
        setup="",
        tests=f"""xs = [0, 1, 0, 2]
hi = zeros_last(xs)
assert hi == 2
assert sorted(xs[:hi]) == [1, 2]
assert xs[hi:] == [0, 0]

xs = [0, 0, 5]
hi = zeros_last(xs)
assert hi == 1
assert xs == [5, 0, 0]

xs = [0, 1, 0]
hi = zeros_last(xs)
assert hi == 1
assert xs == [1, 0, 0]

xs = [1, 2]
assert zeros_last(xs) == 2
assert sorted(xs) == [1, 2]

xs = [0, 0]
assert zeros_last(xs) == 0
assert xs == [0, 0]

xs = []
assert zeros_last(xs) == 0
assert xs == []

xs = [0, -4, 0, -1]
assert zeros_last(xs) == 2
assert xs == [-1, -4, 0, 0]

against(lambda xs: (lambda hi: (hi, sorted(xs[:hi]), xs[hi:]))(zeros_last(xs)), lambda xs: (sum(x != 0 for x in xs), sorted(x for x in xs if x != 0), [0] * xs.count(0)), {SMALL})""",
        solution="""# r  = the item being read: xs[:r] has been read and holds no 0; starts at 0
# hi = where the zeros start: xs[hi:] are all 0s; starts at n, an empty group
# xs[r:hi] is unread
def zeros_last(xs):
    r, hi = 0, len(xs)
    while r < hi:
        if xs[r] == 0:
            hi -= 1
            xs[r], xs[hi] = xs[hi], xs[r]
        else:
            r += 1
    return hi""",
        notes="06's `zeros_to_end` did this job and kept the others in order, with a compaction and then a second loop to write the zeros. This one is a single loop of swaps, and the others can come out in a different order. `[0, 1, 0]` is the case to look at: a 0 comes back from the far end, so slot `r` has to be read again.",
    ),
    # ---------- 3. Three groups, the plain ways ----------
    "three-count": Exercise(
        spec={"sig": "sort_colors_count(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 2"], "in_place": ["xs"]},
        rating=2,
        section=S3,
        prompt="Write `sort_colors_count(xs)`: in place, make it the 0s, then the 1s, then the 2s, by counting and then writing. It doesn't call `sort` or `sorted`.",
        how="Use the loops above. First, one line for `counts` and one for the slot being written.",
        setup="",
        tests=f"""xs = [2, 0, 1, 2, 0]
sort_colors_count(xs)
assert xs == [0, 0, 1, 2, 2]

xs = [1, 1, 1]
sort_colors_count(xs)
assert xs == [1, 1, 1]

xs = [2, 0]
sort_colors_count(xs)
assert xs == [0, 2]

xs = [2, 1, 0]
sort_colors_count(xs)
assert xs == [0, 1, 2]

xs = []
sort_colors_count(xs)
assert xs == []

assert sort_colors_count([1, 0]) is None

against(lambda xs: (sort_colors_count(xs), xs), lambda xs: (None, sorted(xs)), {COLORS})""",
        solution="""# counts[c] = how many items of xs are the color c, for c in 0, 1, 2
# i = the next slot to write; starts at 0, and the slots before it are final
def sort_colors_count(xs):
    counts = [0, 0, 0]
    for x in xs:
        counts[x] += 1
    i = 0
    for c in range(3):
        for _ in range(counts[c]):
            xs[i] = c
            i += 1""",
        pythonic="""def sort_colors_count(xs):
    counts = [xs.count(c) for c in range(3)]
    xs[:] = [c for c in range(3) for _ in range(counts[c])]""",
        notes="The color is used as an index into `counts`, which works because the colors are exactly 0, 1 and 2. The Pythonic form reads the list three times to count and builds a second list before copying it back.",
    ),
    "three-twice": Exercise(
        spec={"sig": "sort_colors_twice(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 2"], "in_place": ["xs"]},
        rating=3,
        section=S3,
        prompt="Write `sort_colors_twice(xs)`: the same result, by calling your `below_first_in` twice.",
        how="One thing changes: the items are moved, not rewritten. First, one line saying what the first call leaves in `xs` and what it returns, and one naming the stretch the second call works on.",
        setup="",
        requires=("two-below-in",),
        tests=f"""xs = [2, 0, 1, 2, 0]
sort_colors_twice(xs)
assert xs == [0, 0, 1, 2, 2]

xs = [1, 1, 1]
sort_colors_twice(xs)
assert xs == [1, 1, 1]

xs = [2, 0]
sort_colors_twice(xs)
assert xs == [0, 2]

xs = [2, 1, 0]
sort_colors_twice(xs)
assert xs == [0, 1, 2]

xs = [2, 2, 1]
sort_colors_twice(xs)
assert xs == [1, 2, 2]

xs = []
sort_colors_twice(xs)
assert xs == []

assert sort_colors_twice([1, 0]) is None

against(lambda xs: (sort_colors_twice(xs), xs), lambda xs: (None, sorted(xs)), {COLORS})""",
        solution="""# after the first call: xs[:w] are the 0s, and xs[w:] the 1s and 2s in some order; w is where they start
# the second call works on xs[w:n] only, and puts its 1s in front of its 2s
def sort_colors_twice(xs):
    n = len(xs)
    w = below_first_in(xs, 0, n, 1)
    below_first_in(xs, w, n, 2)""",
        notes="The first call's return is the second call's `lo`: with half-open stretches, where one group ends is where the rest begins. The second pass reads every 1 and every 2 again.",
    ),
    # ---------- 4. Three groups in one pass ----------
    "flag-colors": Exercise(
        spec={"sig": "sort_colors(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 2"], "in_place": ["xs"]},
        rating=4,
        section=S4,
        prompt="Write `sort_colors(xs)`: in place, make it the 0s, then the 1s, then the 2s, in one pass. It uses no counting, no `sort` or `sorted`, and no second list.",
        how="Use the loop above. First, one line each for `lo`, `mid` and `hi`, and one for the unread stretch.",
        setup="",
        tests=f"""xs = [2, 0, 1, 2, 0]
sort_colors(xs)
assert xs == [0, 0, 1, 2, 2]

xs = [2, 0, 1]
sort_colors(xs)
assert xs == [0, 1, 2]

xs = [1, 0, 2, 0]
sort_colors(xs)
assert xs == [0, 0, 1, 2]

xs = [2, 2, 0]
sort_colors(xs)
assert xs == [0, 2, 2]

xs = [1, 2, 0]
sort_colors(xs)
assert xs == [0, 1, 2]

xs = [1, 1]
sort_colors(xs)
assert xs == [1, 1]

xs = [2]
sort_colors(xs)
assert xs == [2]

xs = []
sort_colors(xs)
assert xs == []

assert sort_colors([1, 0]) is None

against(lambda xs: (sort_colors(xs), xs), lambda xs: (None, sorted(xs)), {COLORS})""",
        solution="""# lo  = where the next 0 goes: xs[:lo] are all 0s; starts at 0
# mid = the item being read: xs[lo:mid] are all 1s; starts at 0
# hi  = where the 2s start: xs[hi:] are all 2s; starts at n, an empty group
# xs[mid:hi] is unread
def sort_colors(xs):
    lo, mid, hi = 0, 0, len(xs)
    while mid < hi:
        if xs[mid] == 0:
            xs[lo], xs[mid] = xs[mid], xs[lo]
            lo += 1
            mid += 1
        elif xs[mid] == 1:
            mid += 1
        else:
            hi -= 1
            xs[mid], xs[hi] = xs[hi], xs[mid]""",
        notes="No clean Pythonic form: `mid` has to stay put after a 2. `[1, 2, 0]` is the case that catches a `mid` that moves after the swap to the back: the 0 that comes back is never read.",
    ),
    "flag-bounds": Exercise(
        spec={"sig": "color_bounds(xs: list[int]) -> tuple[int, int]", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 2"], "in_place": ["xs"]},
        rating=3,
        section=S4,
        prompt="Write `color_bounds(xs)`: sort it in place in one pass, as `sort_colors` does, and return `(lo, hi)` so that `xs[lo:hi]` is exactly the 1s. `[2, 0, 1, 2, 0]` becomes `[0, 0, 1, 2, 2]` and the return is `(2, 3)`.",
        how="One thing changes: what it returns. First, the same four lines; the return comes straight from them.",
        setup="",
        tests=f"""xs = [2, 0, 1, 2, 0]
assert color_bounds(xs) == (2, 3)
assert xs == [0, 0, 1, 2, 2]

xs = [1, 1]
assert color_bounds(xs) == (0, 2)
assert xs == [1, 1]

xs = [2, 0]
assert color_bounds(xs) == (1, 1)
assert xs == [0, 2]

xs = [0, 0]
assert color_bounds(xs) == (2, 2)
assert xs == [0, 0]

xs = [2, 2]
assert color_bounds(xs) == (0, 0)
assert xs == [2, 2]

xs = []
assert color_bounds(xs) == (0, 0)
assert xs == []

against(lambda xs: (color_bounds(xs), xs), lambda xs: ((xs.count(0), xs.count(0) + xs.count(1)), sorted(xs)), {COLORS})""",
        solution="""# lo  = where the next 0 goes: xs[:lo] are all 0s; starts at 0
# mid = the item being read: xs[lo:mid] are all 1s; starts at 0
# hi  = where the 2s start: xs[hi:] are all 2s; starts at n, an empty group
# xs[mid:hi] is unread; when it is empty, mid == hi and the 1s are xs[lo:hi]
def color_bounds(xs):
    lo, mid, hi = 0, 0, len(xs)
    while mid < hi:
        if xs[mid] == 0:
            xs[lo], xs[mid] = xs[mid], xs[lo]
            lo += 1
            mid += 1
        elif xs[mid] == 1:
            mid += 1
        else:
            hi -= 1
            xs[mid], xs[hi] = xs[hi], xs[mid]
    return lo, hi""",
        notes="At the end `mid == hi`, so `(lo, mid)` is the same pair. Nothing is adjusted on the way out: `lo` is where the 1s start and `hi` is where they stop, because that is what the lines say they are.",
    ),
    "flag-pivot": Exercise(
        spec={"sig": "three_way(xs: list[int], t: int) -> tuple[int, int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "-10 <= t <= 10"], "in_place": ["xs"]},
        rating=3,
        section=S4,
        prompt="Write `three_way(xs, t)`: in place and in one pass, put the items below `t` first, then the items equal to `t`, then the items above `t`. Return `(lo, hi)` so that `xs[lo:hi]` is exactly the items equal to `t`. The order inside the first and last groups isn't checked.",
        how="One thing changes: the three groups come from comparing with `t`, not from the colors 0, 1 and 2. First, the four lines, reworded for these groups.",
        setup="",
        tests=f"""xs = [5, 1, 3, 6, 3, 2]
lo, hi = three_way(xs, 3)
assert (lo, hi) == (2, 4)
assert sorted(xs[:lo]) == [1, 2]
assert xs[lo:hi] == [3, 3]
assert sorted(xs[hi:]) == [5, 6]

xs = [4, 1]
assert three_way(xs, 3) == (1, 1)
assert xs == [1, 4]

xs = [3, 3]
assert three_way(xs, 3) == (0, 2)
assert xs == [3, 3]

xs = [1, 2]
assert three_way(xs, 9) == (2, 2)
assert sorted(xs) == [1, 2]

xs = [7, 8, 1]
lo, hi = three_way(xs, 0)
assert (lo, hi) == (0, 0)
assert sorted(xs) == [1, 7, 8]

xs = []
assert three_way(xs, 3) == (0, 0)

xs = [-1, -5, 2, -5]
assert three_way(xs, -5) == (0, 2)
assert xs == [-5, -5, 2, -1]

against(lambda xs, t: (lambda b: (b, sorted(xs[:b[0]]), xs[b[0]:b[1]], sorted(xs[b[1]:])))(three_way(xs, t)), lambda xs, t: ((sum(x < t for x in xs), sum(x <= t for x in xs)), sorted(x for x in xs if x < t), [t] * xs.count(t), sorted(x for x in xs if x > t)), {LISTS_T})""",
        solution="""# lo  = where the next small item goes: xs[:lo] are all below t; starts at 0
# mid = the item being read: xs[lo:mid] are all equal to t; starts at 0
# hi  = where the large items start: xs[hi:] are all above t; starts at n, an empty group
# xs[mid:hi] is unread
def three_way(xs, t):
    lo, mid, hi = 0, 0, len(xs)
    while mid < hi:
        if xs[mid] < t:
            xs[lo], xs[mid] = xs[mid], xs[lo]
            lo += 1
            mid += 1
        elif xs[mid] == t:
            mid += 1
        else:
            hi -= 1
            xs[mid], xs[hi] = xs[hi], xs[mid]
    return lo, hi""",
        notes="The same loop with three different tests. `t` doesn't have to be in the list: then the middle group is empty and `lo == hi`. This is the three-way split a quicksort uses when many items are equal.",
    ),
    "flag-pairs": Exercise(
        spec={"sig": "sort_pairs(pairs: list[tuple[int, str]]) -> None", "where": ["0 <= len(pairs) <= 10", "0 <= pairs[i][0] <= 2"], "in_place": ["pairs"]},
        rating=3,
        section=S4,
        prompt="`pairs` holds `(color, name)` pairs. Write `sort_pairs(pairs)`: in place and in one pass, put the pairs with color 0 first, then color 1, then color 2. Every pair must still be in the list, whole.",
        how="One thing changes: an item is more than its color, so nothing can be rewritten from a count. First, the four lines.",
        setup="",
        tests=f"""ps = [(2, "a"), (0, "b"), (1, "c"), (0, "d")]
sort_pairs(ps)
assert [c for c, _ in ps] == [0, 0, 1, 2]
assert sorted(ps) == [(0, "b"), (0, "d"), (1, "c"), (2, "a")]

ps = [(1, "x"), (1, "y")]
sort_pairs(ps)
assert sorted(ps) == [(1, "x"), (1, "y")]

ps = [(2, "x"), (2, "y"), (0, "z")]
sort_pairs(ps)
assert [c for c, _ in ps] == [0, 2, 2]
assert sorted(ps) == [(0, "z"), (2, "x"), (2, "y")]

ps = [(1, "q")]
sort_pairs(ps)
assert ps == [(1, "q")]

ps = []
sort_pairs(ps)
assert ps == []

assert sort_pairs([(1, "a"), (0, "b")]) is None

against(lambda ps: (sort_pairs(ps), [c for c, _ in ps], sorted(ps)), lambda ps: (None, sorted(c for c, _ in ps), sorted(ps)), {PAIRS})""",
        solution="""# lo  = where the next color-0 pair goes: pairs[:lo] all have color 0; starts at 0
# mid = the pair being read: pairs[lo:mid] all have color 1; starts at 0
# hi  = where the color-2 pairs start: pairs[hi:] all have color 2; starts at n, an empty group
# pairs[mid:hi] is unread
def sort_pairs(pairs):
    lo, mid, hi = 0, 0, len(pairs)
    while mid < hi:
        color = pairs[mid][0]
        if color == 0:
            pairs[lo], pairs[mid] = pairs[mid], pairs[lo]
            lo += 1
            mid += 1
        elif color == 1:
            mid += 1
        else:
            hi -= 1
            pairs[mid], pairs[hi] = pairs[hi], pairs[mid]""",
        notes="The test reads the color and the swap moves the whole pair, so every name travels with its color. `pairs.sort(key=lambda p: p[0])` gives the groups too, with a full sort's work.",
    ),
    # ---------- 5. When the trick doesn't apply ----------
    "keep-order": Exercise(
        spec={"sig": "grouped_in_order(pairs: list[tuple[int, str]]) -> list[tuple[int, str]]", "where": ["0 <= len(pairs) <= 10", "0 <= pairs[i][0] <= 2"]},
        rating=3,
        section=S5,
        prompt="`pairs` holds `(color, name)` pairs. Write `grouped_in_order(pairs)`: a *new* list with the color-0 pairs first, then color 1, then color 2. Inside each color the pairs keep the order they had in `pairs`.",
        how="Use the three lists above. First, one line saying what the three lists hold.",
        setup="",
        tests=f"""ps = [(2, "a"), (1, "b"), (1, "c")]
assert grouped_in_order(ps) == [(1, "b"), (1, "c"), (2, "a")]

ps = [(2, "a"), (0, "b"), (2, "c"), (0, "d"), (1, "e"), (2, "f")]
assert grouped_in_order(ps) == [(0, "b"), (0, "d"), (1, "e"), (2, "a"), (2, "c"), (2, "f")]

assert grouped_in_order([(1, "x"), (1, "y")]) == [(1, "x"), (1, "y")]

assert grouped_in_order([]) == []

assert unchanged(grouped_in_order, [(2, "a"), (0, "b")]) == [(0, "b"), (2, "a")]

ps = [(0, "a")]
assert grouped_in_order(ps) is not ps

against(grouped_in_order, lambda ps: sorted(ps, key=lambda p: p[0]), {PAIRS})""",
        solution="""# zeros, ones, twos = the pairs of each color read so far, each in reading order
def grouped_in_order(pairs):
    zeros, ones, twos = [], [], []
    for p in pairs:
        if p[0] == 0:
            zeros.append(p)
        elif p[0] == 1:
            ones.append(p)
        else:
            twos.append(p)
    return zeros + ones + twos""",
        pythonic="""def grouped_in_order(pairs):
    return sorted(pairs, key=lambda p: p[0])""",
        notes="The Pythonic form fits because Python's sort is stable: pairs with equal keys keep their order. It compares more than three appends need to, and it says the same thing in one line.",
    ),
    "keep-pivot": Exercise(
        spec={"sig": "stable_three_way(xs: list[int], t: int) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "-10 <= t <= 10"]},
        rating=3,
        section=S5,
        prompt="Write `stable_three_way(xs, t)`: a *new* list with the items below `t` first, then the items equal to `t`, then the items above `t`, each group in the order it had in `xs`. `stable_three_way([5, 1, 4, 2, 3], 3)` is `[1, 2, 3, 5, 4]`.",
        how="One thing changes: the groups come from comparing with `t`. First, one line saying what the three lists hold.",
        setup="",
        tests=f"""assert stable_three_way([5, 1, 4, 2, 3], 3) == [1, 2, 3, 5, 4]

assert stable_three_way([9, 8, 7], 8) == [7, 8, 9]

assert stable_three_way([2, 1], 0) == [2, 1]

assert stable_three_way([2, 1], 9) == [2, 1]

assert stable_three_way([3, 3], 3) == [3, 3]

assert stable_three_way([], 3) == []

assert unchanged(stable_three_way, [5, 1, 4], 4) == [1, 4, 5]

xs = [1]
assert stable_three_way(xs, 1) is not xs

assert stable_three_way([-2, 4, -7, 0], 0) == [-2, -7, 0, 4]

against(stable_three_way, lambda xs, t: [x for x in xs if x < t] + [x for x in xs if x == t] + [x for x in xs if x > t], {LISTS_T})""",
        solution="""# below, equal, above = the items of each group read so far, each in reading order
def stable_three_way(xs, t):
    below, equal, above = [], [], []
    for x in xs:
        if x < t:
            below.append(x)
        elif x == t:
            equal.append(x)
        else:
            above.append(x)
    return below + equal + above""",
        pythonic="""def stable_three_way(xs, t):
    return [x for x in xs if x < t] + [x for x in xs if x == t] + [x for x in xs if x > t]""",
        notes="The Pythonic form reads the list three times, once per group, and each comprehension keeps reading order on its own. `[5, 1, 4, 2, 3]` is the case to compare with `three_way`: there the 5 and the 4 can come out either way round.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("partition-front", "partition-back", "three-groups-plain", "dutch-flag", "stable-groups")
