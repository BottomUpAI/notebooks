"""Notebook 14: the index as a hash, in place (the smallest missing positive). Source of truth for
14-index-as-hash.ipynb (regenerate with: python tools/dsa_sync.py arrays/14-index-as-hash.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 14: the index as a hash, in place (the smallest missing positive)"

INTRO = """\
The sixth trick notebook. The job: `xs` is a list of integers in any order, with repeats, zeros and negatives allowed. What is the smallest positive integer that is not in it? For `[3, 4, -1, 1]` the answer is 2, for `[1, 2, 3]` it is 4, and for `[7, 8]` it is 1.

**What a slot stands for.** A list of `n` items has the slots 0 to `n - 1`. Let slot `i` stand for the value `i + 1`, so the slots stand for the values 1 to `n`. Going the other way, the value `v` belongs in slot `v - 1`, and that slot is its **home**.

**Why the trick is sound.** Move each value into its home slot with swaps. A swap happens only when the home slot doesn't already hold its own value, so every swap puts one more value at home and never takes one out. That gives the invariant: **a slot that holds its own value keeps it.**

There are `n` slots, so there are at most `n` swaps. When no swap is left, slot `v - 1` holds `v` exactly when `v` was in the list. The first slot that doesn't hold its own value names the answer.

Section 1 finds the answer the plain way and says what it costs. Section 2 pays for a second list of flags, where the value picks the slot. Section 3 does one swap toward home in the list itself, and section 4 repeats it until the slot is settled.

Section 5 settles every slot, scans, and assembles the answer. Section 6 asks other questions of the same slots. Section 7 is a case where the trick doesn't apply.

**Before the code, say what each thing holds.** One comment line for each list, carried value or index your solution keeps: what it holds, which items it covers, and its starting value. Write them in your own words and your own convention. The Reference shows one convention, not the only one.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When a check fails, go back to those lines before you touch an index: either a line is wrong, or the code doesn't do what the line says."""

S1, S2, S3, S4, S5, S6, S7 = (
    "1. The smallest missing positive, the plain way",
    "2. A list of flags: the value picks the slot",
    "3. One swap toward home",
    "4. Until the slot is settled",
    "5. Every slot, then the scan",
    "6. The same slots, other questions",
    "7. When the trick doesn't apply",
)

SECTIONS = {
    S1: """\
Take `xs = [3, 4, -1, 1]`. Is 1 in it? Yes. Is 2 in it? No, so the answer is 2. The plain way asks about each candidate in turn, starting from 1:

```python
# v = the candidate: every value from 1 to v - 1 is in xs; starts at 1
def first_missing_plain(xs):
    v = 1
    while v in xs:
        v += 1
    return v
```

At the start no value is below 1, so the line for `v` is true. When the test fails, `v` is not in `xs` and everything below it is, which is the answer.

**How far the candidates go.** A list of `n` items holds at most `n` different values. The candidates 1, 2, ..., `n + 1` are `n + 1` different values, so at least one of them is missing. The answer is never above `n + 1`, and it is `n + 1` only when the list is exactly the values 1 to `n` in some order.

**What this costs.** Each `v in xs` reads the list from the front, and there can be `n + 1` candidates. That is about `n * n` reads for `n` items. The answers are right, and nearly all of that reading is repeated.""",
    S2: """\
The repeated work is the question "is `v` in the list?". One pass can answer it for every candidate at once, if each candidate has a place to keep its answer.

Say what a slot stands for before any arithmetic. With `n = 4`:

```
slot         0  1  2  3
stands for   1  2  3  4
```

Slot `i` stands for the value `i + 1`. Read the same table upward and the value `v` belongs in slot `v - 1`. That slot is the value's **home**.

Not every value has one. With `n = 4`, the value 5 would go to slot 4 and the value 0 to slot -1, and neither is a slot of the list. Section 1 says the answer is found among 1 to `n + 1`, so a value outside 1 to `n` can't be the reason a candidate is present, and it is ignored.

```python
def home(v, n):
    h = v - 1
    if 0 <= h < n:
        return h
    return None
```

The test is the ordinary one for an index, `0 <= h < n`, asked of the slot. There is one subtraction, and it comes from the table.

**Watch out!** `h < n` alone is not enough. For `v = 0` the slot is -1, and Python reads `xs[-1]` as the last item without complaint.

With `home`, a list of `n` flags records which of the values 1 to `n` are present, and a scan of the flags finds the first one that isn't. That is two passes in place of `n`, and the price is a second list as long as the first.""",
    S3: """\
The flags spend `n` slots to say yes or no. The list has `n` slots of its own. Let a slot say yes by holding the value it stands for:

```
slot         0  1  2  3
stands for   1  2  3  4
xs           1  2  5  4
```

Slots 0, 1 and 3 hold their own values. Slot 2 stands for 3 and holds 5, so 3 is missing. A slot that holds its own value is **at home**.

To get there, take the item in slot `i` and swap it into its home slot:

```python
# h = the slot where the value xs[i] belongs
def send_home(xs, i):
    h = xs[i] - 1
    if 0 <= h < len(xs) and xs[h] != xs[i]:
        xs[i], xs[h] = xs[h], xs[i]
```

The test has two parts. `0 <= h < len(xs)` asks whether the value has a home at all. `xs[h] != xs[i]` asks whether that home still needs it.

The second part is false in two cases. The item is already at home, so `h == i`. Or another copy of the same value got to slot `h` first. Either way there is nothing to gain, and nothing moves.

**Watch out!** Name `h` before the swap. In `xs[i], xs[xs[i] - 1] = xs[xs[i] - 1], xs[i]` the left side is assigned from left to right. By the time Python works out the second slot, `xs[i]` already holds the new item, and the old one lands in the wrong place.""",
    S4: """\
One swap puts one value at home. The item that comes back to slot `i` has not been looked at, and it may have a home of its own. This is 11's back group again: what comes back is unread, so slot `i` is read again.

So the `if` becomes a `while`:

```python
# h = the slot where the value now in slot i belongs
# slot i is settled when that value has no home, or its home already holds it
def settle(xs, i):
    h = xs[i] - 1
    while 0 <= h < len(xs) and xs[h] != xs[i]:
        xs[i], xs[h] = xs[h], xs[i]
        h = xs[i] - 1
```

`settle([3, 4, -1, 1], 1)` leaves `[1, -1, 3, 4]`. Three values went home through slot 1, and the -1 that ended up there has no home.

**Why it ends.** Every swap puts a value into a home slot that did not hold it. The test refuses to swap into a slot that is at home, so a slot at home stays that way. There are `n` slots, so there are at most `n` swaps.

**Watch out!** The test compares values, `xs[h] != xs[i]`, not slots. With `h != i` as the test, `[1, 1]` at slot 1 never ends. The second 1 belongs in slot 0, slot 0 hands back another 1, and the two trade places forever.""",
    S5: """\
Settle every slot, from left to right. The `while` sits inside a `for`:

```python
# i = the slot being settled: slots [0, i) are settled; starts at 0
def settle_all(xs):
    n = len(xs)
    for i in range(n):
        h = xs[i] - 1
        while 0 <= h < n and xs[h] != xs[i]:
            xs[i], xs[h] = xs[h], xs[i]
            h = xs[i] - 1
```

A loop inside a loop is not `n * n` work here. Section 4's count covers the whole list: each swap fills one home, so all the passes of the `while` together make at most `n` swaps.

**What is true afterward.** Slot `v - 1` holds `v` exactly when `v` was in the list. Any other slot holds a value with no home, or a spare copy of a value that is at home.

For `[3, 4, -1, 1]` the list becomes `[1, -1, 3, 4]`. Slot 1 stands for 2 and holds -1, so the answer is 2. For the general form, scan for the first slot that is not at home:

```python
# i = the slot being checked: slots [0, i) are all at home; starts at 0
def first_away(xs):
    for i in range(len(xs)):
        if xs[i] != i + 1:
            return i
    return len(xs)
```

Slot `i` stands for the value `i + 1`, so the answer is `first_away(xs) + 1`. On `[1, -1, 3, 4]` that is 1 + 1 = 2, as expected. When every slot is at home the scan returns `n`, and the same line gives `n + 1`.""",
    S6: """\
After `settle_all`, the list answers more than one question. Which of the values 1 to `n` are missing? Every slot that is not at home names one:

```python
# out = the missing values found so far, in rising order; starts empty
def all_missing(xs):
    settle_all(xs)
    out = []
    for i in range(len(xs)):
        if xs[i] != i + 1:
            out.append(i + 1)
    return out
```

`all_missing([2, 2, 5, 9])` is `[1, 3, 4]`. Only slot 1 ends up at home, and slots 0, 2 and 3 stand for 1, 3 and 4.

The slots can also stand for something else. If the question is about the values 0, 1, 2 and so on, let slot `i` stand for the value `i`. Then the value `v` belongs in slot `v`, and every line that used `i + 1` or `v - 1` is written again from that sentence.

**Watch out!** Write the table again; don't adjust the old answer. `first_missing(xs) - 1` is not the smallest missing value counted from 0. For `[1, 2]` it gives 2, and the right answer is 0.""",
    S7: """\
The trick rests on two things. Every value that matters has a slot, because the answer lies among 1 to `n + 1`. And the list may be rearranged, because nobody needs its order afterward.

Take away the first. `xs` holds any integers, and the question is: reading from the left, which is the first item that equals an item before it? For `[5, 1000000000, 5]` the answer is 5. A value like 1000000000 has no slot in a list of three, so there is no home to send it to.

The plain way still works:

```python
# i = the item being tested: no item of xs[:i] equals one before it; starts at 0
# j = an earlier position: xs[j] is compared with xs[i]
def first_repeat(xs):
    for i in range(len(xs)):
        for j in range(i):
            if xs[j] == xs[i]:
                return xs[i]
    return None
```

That is about `n * n` compares. Doing better needs a way to give any value a slot, which is what a hash table does, and it comes later with hashing.

Take away the second and the fix is already in section 2. When the caller needs the list left as it was, a list of flags does the same job, and it costs the room the trick saved.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. `settle` tests `xs[h] != xs[i]`. Say the two different situations in which that test is false. Then say which of the two the test `h != i` misses, and what the shortest list is that never finishes with it.

2. `settle_all` has a `while` inside a `for`, and section 5 says it is still about `n` steps of work. Make the argument in your own words: what does each swap use up, and why can't it be used twice?

3. `first_missing` returns `first_away(xs) + 1`, and `first_missing_zero` returns its scan result with nothing added. Neither has a special case for a list that is all at home. Say why, starting from what a slot stands for in each one."""

INTS = "lambda r: ([r.randint(-2, 7) for _ in range(r.randint(0, 7))],)"
INTS_I = "lambda r: (lambda xs: (xs, r.randrange(len(xs))))([r.randint(-2, 7) for _ in range(r.randint(1, 7))])"
INTS_K = "lambda r: ([r.randint(-2, 7) for _ in range(r.randint(0, 7))], r.randint(-3, 6))"
V_N = "lambda r: (r.randint(-3, 9), r.randint(0, 6))"
ONE_TO_N = "lambda r: (lambda n: ([r.randint(1, n) for _ in range(n)],))(r.randint(0, 7))"

# Reference helpers for the tests, given as each exercise's setup (it runs before the learner's cell).
_REFS = """def _want_first(xs, start=1):
    v = start
    while v in xs:
        v += 1
    return v

def _want_send(xs, i):
    h = xs[i] - 1
    if 0 <= h < len(xs) and xs[h] != xs[i]:
        xs[i], xs[h] = xs[h], xs[i]
        return True
    return False

def _want_settle(xs, i):
    count = 0
    while _want_send(xs, i):
        count += 1
    return count

def _homes(xs):
    return [xs[i] == i + 1 for i in range(len(xs))]

def _want_homes(xs):
    return [i + 1 in xs for i in range(len(xs))]

def _want_repeat(xs):
    for i in range(len(xs)):
        if xs[i] in xs[:i]:
            return xs[i]
    return None
"""

_SETTLE_ALL_TESTS = """xs = [3, 4, -1, 1]
assert {call} is None
assert _homes(xs) == [True, False, True, True]
assert sorted(xs) == [-1, 1, 3, 4]

xs = [2, 2, 5, 9]
{call}
assert _homes(xs) == [False, True, False, False]
assert sorted(xs) == [2, 2, 5, 9]

xs = [2, 3, 4, 1]
{call}
assert xs == [1, 2, 3, 4]

xs = [1, 1]
{call}
assert xs == [1, 1]

xs = [0, 5]
{call}
assert xs == [0, 5]

xs = [4, 0, 0, 2]
{call}
assert _homes(xs) == [False, True, False, True]
assert sorted(xs) == [0, 0, 2, 4]

xs = []
{call}
assert xs == []
"""

EXERCISES = {
    # ---------- 1. The smallest missing positive, the plain way ----------
    "plain-first": Exercise(
        spec={"sig": "first_missing_plain(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `first_missing_plain(xs)`: the smallest positive integer that is not in `xs`.",
        how="Use the loop above. First, one line for `v`: what is known about the values below it, and its starting value.",
        setup=_REFS,
        tests=f"""assert first_missing_plain([3, 4, -1, 1]) == 2
assert first_missing_plain([1, 2, 3]) == 4
assert first_missing_plain([7, 8]) == 1
assert first_missing_plain([2, 1]) == 3
assert first_missing_plain([1, 1]) == 2
assert first_missing_plain([0]) == 1
assert first_missing_plain([-5]) == 1
assert first_missing_plain([1]) == 2
assert first_missing_plain([]) == 1

assert unchanged(first_missing_plain, [3, 4, -1, 1]) == 2

against(first_missing_plain, _want_first, {INTS})""",
        solution="""# v = the candidate: every value from 1 to v - 1 is in xs; starts at 1
def first_missing_plain(xs):
    v = 1
    while v in xs:
        v += 1
    return v""",
        pythonic="""from itertools import count

def first_missing_plain(xs):
    return next(v for v in count(1) if v not in xs)""",
        notes="The Pythonic form fits: it is the first candidate that passes a test, which is what `next` over a generator gives. `[0]` and `[-5]` are the cases that catch a candidate that starts anywhere but 1.",
        contract="`first_missing_plain(xs)` returns the smallest positive integer that is not in `xs`",
    ),
    "plain-above": Exercise(
        spec={"sig": "first_missing_above(xs: list[int], k: int) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "-10 <= k <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `first_missing_above(xs, k)`: the smallest integer above `k` that is not in `xs`. `first_missing_above([3, 4, -1, 1], 2)` is 5, and with `k = 0` it is 2.",
        how="One thing changes: where the candidates start. First, one line for the candidate.",
        setup=_REFS,
        tests=f"""assert first_missing_above([3, 4, -1, 1], 2) == 5
assert first_missing_above([3, 4, -1, 1], 0) == 2
assert first_missing_above([3, 4, -1, 1], -2) == 0
assert first_missing_above([3, 4, -1, 1], 4) == 5
assert first_missing_above([6, 7], 5) == 8
assert first_missing_above([6, 7], 9) == 10
assert first_missing_above([], 5) == 6

assert unchanged(first_missing_above, [3, 4, -1, 1], 2) == 5

against(first_missing_above, lambda xs, k: _want_first(xs, k + 1), {INTS_K})""",
        solution="""# v = the candidate: every value from k + 1 to v - 1 is in xs; starts at k + 1
def first_missing_above(xs, k):
    v = k + 1
    while v in xs:
        v += 1
    return v""",
        pythonic="""from itertools import count

def first_missing_above(xs, k):
    return next(v for v in count(k + 1) if v not in xs)""",
        notes="Only the starting value changed. \"Above `k`\" leaves `k` itself out, so the first candidate is `k + 1`, and the line for `v` says so. `[3, 4, -1, 1]` with `k = 4` is the case that catches a start at `k`.",
    ),
    # ---------- 2. A list of flags: the value picks the slot ----------
    "flags-home": Exercise(
        spec={"sig": "home(v: int, n: int) -> int | None", "where": ["-10 <= v <= 10", "0 <= n <= 10"]},
        rating=1,
        section=S2,
        prompt="Slot `i` of a list of `n` items stands for the value `i + 1`. Write `home(v, n)`: the slot where the value `v` belongs, or `None` when `v` has no slot in a list of `n` items. `home(1, 4)` is 0, `home(4, 4)` is 3, and `home(5, 4)` is `None`.",
        how="Work it out as above. First, one line for `h`.",
        setup=_REFS,
        tests=f"""assert home(1, 4) == 0
assert home(4, 4) == 3
assert home(3, 4) == 2
assert home(5, 4) is None
assert home(0, 4) is None
assert home(-3, 4) is None
assert home(1, 1) == 0
assert home(2, 1) is None
assert home(1, 0) is None

against(home, lambda v, n: v - 1 if 1 <= v <= n else None, {V_N})""",
        solution="""# h = the slot where the value v belongs: slot i stands for i + 1, so v goes in slot v - 1
def home(v, n):
    h = v - 1
    if 0 <= h < n:
        return h
    return None""",
        pythonic="""def home(v, n):
    return v - 1 if 1 <= v <= n else None""",
        notes="The Pythonic form asks the same question of the value: `1 <= v <= n` says exactly what `0 <= v - 1 < n` says. `home(0, 4)` is the case that catches a test with no lower bound: slot -1 is not a slot.",
        contract="`home(v, n)` returns the slot where the value `v` belongs in a list of `n` items, which is `v - 1`, or `None` when `v` is not one of 1 to `n`",
    ),
    "flags-seen": Exercise(
        spec={"sig": "seen_flags(xs: list[int]) -> list[bool]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S2,
        prompt="Write `seen_flags(xs)`: a new list of `n` booleans, where `n` is `len(xs)`, in which item `i` is `True` when the value `i + 1` is in `xs`. `seen_flags([3, 4, -1, 1])` is `[True, False, True, True]`. One pass over `xs`.",
        how="One thing changes: each value's slot is used to write a flag. First, one line for the new list.",
        setup=_REFS,
        requires=("flags-home",),
        tests=f"""assert seen_flags([3, 4, -1, 1]) == [True, False, True, True]
assert seen_flags([1, 2, 3]) == [True, True, True]
assert seen_flags([7, 8]) == [False, False]
assert seen_flags([1, 1]) == [True, False]
assert seen_flags([0, 5]) == [False, False]
assert seen_flags([2]) == [False]
assert seen_flags([]) == []

assert unchanged(seen_flags, [3, 4, -1, 1]) == [True, False, True, True]

against(seen_flags, _want_homes, {INTS})""",
        solution="""# seen[i] = True when the value i + 1 is among the items read so far; starts as n Falses
def seen_flags(xs):
    n = len(xs)
    seen = [False] * n
    for v in xs:
        h = home(v, n)
        if h is not None:
            seen[h] = True
    return seen""",
        pythonic="""def seen_flags(xs):
    present = set(xs)
    return [i + 1 in present for i in range(len(xs))]""",
        notes="The Pythonic form uses a set, which is the general tool for \"is this value here?\" and comes later with hashing. `[0, 5]` is the case that catches a value sent to a slot it doesn't have. **Watch out!** Test `h is not None`, not `if h:`, because slot 0 is a real slot and 0 is falsy.",
        contract="`seen_flags(xs)` returns a new list of `len(xs)` booleans in which item `i` is `True` when the value `i + 1` is in `xs`",
    ),
    "flags-first": Exercise(
        spec={"sig": "first_missing_flags(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=3,
        section=S2,
        prompt="Write `first_missing_flags(xs)`: the smallest positive integer that is not in `xs`, found by scanning the flags. It gives what `first_missing_plain` gives, in two passes.",
        how="One thing changes: the flags are read, and a slot is turned back into the value it stands for. First, one line for the slot being checked, and one saying what the answer is when every flag is `True`.",
        setup=_REFS,
        requires=("flags-seen",),
        tests=f"""assert first_missing_flags([3, 4, -1, 1]) == 2
assert first_missing_flags([1, 2, 3]) == 4
assert first_missing_flags([7, 8]) == 1
assert first_missing_flags([2, 1]) == 3
assert first_missing_flags([1, 1]) == 2
assert first_missing_flags([0]) == 1
assert first_missing_flags([1]) == 2
assert first_missing_flags([]) == 1

assert unchanged(first_missing_flags, [3, 4, -1, 1]) == 2

against(first_missing_flags, _want_first, {INTS})""",
        solution="""# seen[i] = True when the value i + 1 is in xs
# i = the slot being checked: the values 1 to i are all in xs; starts at 0
# when every flag is True, the values 1 to n are all in xs, and the answer is n + 1
def first_missing_flags(xs):
    seen = seen_flags(xs)
    for i in range(len(seen)):
        if not seen[i]:
            return i + 1
    return len(seen) + 1""",
        pythonic="""def first_missing_flags(xs):
    seen = seen_flags(xs)
    return next((i + 1 for i in range(len(seen)) if not seen[i]), len(seen) + 1)""",
        notes="The Pythonic form fits: the first slot that passes a test, with a default. Both returns come from the table. Slot `i` stands for `i + 1`, and `n` true flags say the values 1 to `n` are all present.",
    ),
    # ---------- 3. One swap toward home ----------
    "swap-once": Exercise(
        spec={"sig": "send_home(xs: list[int], i: int) -> None", "where": ["1 <= len(xs) <= 10", {"text": "-10 <= xs[j] <= 10", "check": "all(-10 <= v <= 10 for v in xs)"}, "0 <= i < len(xs)"], "in_place": ["xs"]},
        rating=2,
        section=S3,
        prompt="Write `send_home(xs, i)`: swap the item in slot `i` into its home slot. Nothing moves when the item has no home, or when its home slot already holds that value. It makes at most one swap.",
        how="Use the code above. First, one line for `h`.",
        setup=_REFS,
        tests=f"""xs = [3, 4, -1, 1]
assert send_home(xs, 0) is None
assert xs == [-1, 4, 3, 1]

xs = [3, 4, -1, 1]
send_home(xs, 1)
assert xs == [3, 1, -1, 4]

xs = [3, 4, -1, 1]
send_home(xs, 2)
assert xs == [3, 4, -1, 1]

xs = [3, 4, -1, 1]
send_home(xs, 3)
assert xs == [1, 4, -1, 3]

xs = [1, 2]
send_home(xs, 1)
assert xs == [1, 2]

xs = [1, 1]
send_home(xs, 1)
assert xs == [1, 1]

xs = [0, 1]
send_home(xs, 0)
assert xs == [0, 1]

xs = [7]
send_home(xs, 0)
assert xs == [7]

against(lambda xs, i: (send_home(xs, i), xs), lambda xs, i: (_want_send(xs, i), None)[1:] + (xs,), {INTS_I})""",
        solution="""# h = the slot where the value xs[i] belongs
def send_home(xs, i):
    h = xs[i] - 1
    if 0 <= h < len(xs) and xs[h] != xs[i]:
        xs[i], xs[h] = xs[h], xs[i]""",
        notes="No Pythonic form: it is one test and one swap in place. `[3, 4, -1, 1]` at slot 1 is the case that catches a swap written without naming `h` first. `[0, 1]` at slot 0 catches a test with no lower bound, which reads slot -1 as the last item.",
        contract="`send_home(xs, i)` swaps the item in slot `i` into its home slot, in place, unless it has no home or its home already holds that value",
    ),
    "swap-report": Exercise(
        spec={"sig": "sent_home(xs: list[int], i: int) -> bool", "where": ["1 <= len(xs) <= 10", {"text": "-10 <= xs[j] <= 10", "check": "all(-10 <= v <= 10 for v in xs)"}, "0 <= i < len(xs)"], "in_place": ["xs"]},
        rating=2,
        section=S3,
        prompt="Write `sent_home(xs, i)`: do what `send_home` does, and return `True` when it swapped and `False` when nothing moved.",
        how="One thing changes: it reports what it did. First, one line for `h`.",
        setup=_REFS,
        tests=f"""xs = [3, 4, -1, 1]
assert sent_home(xs, 1) is True
assert xs == [3, 1, -1, 4]

xs = [3, 4, -1, 1]
assert sent_home(xs, 2) is False
assert xs == [3, 4, -1, 1]

xs = [1, 2]
assert sent_home(xs, 0) is False
assert xs == [1, 2]

xs = [1, 1]
assert sent_home(xs, 1) is False
assert xs == [1, 1]

xs = [2, 1]
assert sent_home(xs, 0) is True
assert xs == [1, 2]

xs = [0, 1]
assert sent_home(xs, 0) is False
assert xs == [0, 1]

against(lambda xs, i: (sent_home(xs, i), xs), lambda xs, i: (_want_send(xs, i), xs), {INTS_I})""",
        solution="""# h = the slot where the value xs[i] belongs
def sent_home(xs, i):
    h = xs[i] - 1
    if 0 <= h < len(xs) and xs[h] != xs[i]:
        xs[i], xs[h] = xs[h], xs[i]
        return True
    return False""",
        notes="No Pythonic form, for the same reason. A `False` says slot `i` is settled: its value has no home, or its home already holds that value. Section 4 keeps going until that is so.",
    ),
    # ---------- 4. Until the slot is settled ----------
    "settle-slot": Exercise(
        spec={"sig": "settle(xs: list[int], i: int) -> None", "where": ["1 <= len(xs) <= 10", {"text": "-10 <= xs[j] <= 10", "check": "all(-10 <= v <= 10 for v in xs)"}, "0 <= i < len(xs)"], "in_place": ["xs"]},
        rating=3,
        section=S4,
        prompt="Write `settle(xs, i)`: keep swapping the item in slot `i` into its home slot until the item in slot `i` has no home or its home already holds that value. `settle([3, 4, -1, 1], 1)` leaves `[1, -1, 3, 4]`.",
        how="Use the loop above. First, one line for `h`, and one saying when slot `i` is settled.",
        setup=_REFS,
        tests=f"""xs = [3, 4, -1, 1]
assert settle(xs, 1) is None
assert xs == [1, -1, 3, 4]

xs = [3, 4, -1, 1]
settle(xs, 0)
assert xs == [-1, 4, 3, 1]

xs = [3, 4, -1, 1]
settle(xs, 2)
assert xs == [3, 4, -1, 1]

xs = [2, 3, 1]
settle(xs, 0)
assert xs == [1, 2, 3]

xs = [1, 1]
settle(xs, 1)
assert xs == [1, 1]

xs = [2, 2]
settle(xs, 0)
assert xs == [2, 2]

xs = [0, 1]
settle(xs, 0)
assert xs == [0, 1]

xs = [0, 1]
settle(xs, 1)
assert xs == [1, 0]

xs = [5]
settle(xs, 0)
assert xs == [5]

against(lambda xs, i: (settle(xs, i), xs), lambda xs, i: (_want_settle(xs, i), None)[1:] + (xs,), {INTS_I})""",
        solution="""# h = the slot where the value now in slot i belongs
# slot i is settled when that value has no home, or its home already holds it
def settle(xs, i):
    h = xs[i] - 1
    while 0 <= h < len(xs) and xs[h] != xs[i]:
        xs[i], xs[h] = xs[h], xs[i]
        h = xs[i] - 1""",
        notes="No clean Pythonic form: the swaps are in place, and how many there are depends on what comes back. `h` is worked out again after each swap because slot `i` holds a different value then. `[1, 1]` and `[2, 2]` are the cases that never finish when the test compares slots.",
        contract="`settle(xs, i)` keeps swapping the item in slot `i` into its home slot, in place, until the item there has no home or its home already holds that value",
    ),
    "settle-count": Exercise(
        spec={"sig": "settle_count(xs: list[int], i: int) -> int", "where": ["1 <= len(xs) <= 10", {"text": "-10 <= xs[j] <= 10", "check": "all(-10 <= v <= 10 for v in xs)"}, "0 <= i < len(xs)"], "in_place": ["xs"]},
        rating=3,
        section=S4,
        prompt="Write `settle_count(xs, i)`: do what `settle` does, and return how many swaps it made. `settle_count([3, 4, -1, 1], 1)` is 3.",
        how="One thing changes: a count is carried along. First, the same two lines, and one for the count.",
        setup=_REFS,
        tests=f"""xs = [3, 4, -1, 1]
assert settle_count(xs, 1) == 3
assert xs == [1, -1, 3, 4]

xs = [3, 4, -1, 1]
assert settle_count(xs, 0) == 1
assert xs == [-1, 4, 3, 1]

xs = [3, 4, -1, 1]
assert settle_count(xs, 2) == 0
assert xs == [3, 4, -1, 1]

xs = [2, 3, 1]
assert settle_count(xs, 0) == 2
assert xs == [1, 2, 3]

xs = [1, 1]
assert settle_count(xs, 1) == 0

xs = [5]
assert settle_count(xs, 0) == 0

against(lambda xs, i: (settle_count(xs, i), xs), lambda xs, i: (_want_settle(xs, i), xs), {INTS_I})""",
        solution="""# h = the slot where the value now in slot i belongs
# slot i is settled when that value has no home, or its home already holds it
# count = the swaps made so far, each of which put one value at home; starts at 0
def settle_count(xs, i):
    count = 0
    h = xs[i] - 1
    while 0 <= h < len(xs) and xs[h] != xs[i]:
        xs[i], xs[h] = xs[h], xs[i]
        count += 1
        h = xs[i] - 1
    return count""",
        notes="No clean Pythonic form. The count is also the number of slots that came to be at home during the call, since each swap fills exactly one. That is why it can never be more than `n`.",
    ),
    # ---------- 5. Every slot, then the scan ----------
    "all-settle": Exercise(
        spec={"sig": "settle_all(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=3,
        section=S5,
        prompt="Write `settle_all(xs)`: settle every slot from left to right. Afterward slot `v - 1` holds `v` for every `v` from 1 to `n` that was in `xs`, and no item is lost.",
        how="Use the loops above. First, one line for `i` and one for `h`.",
        setup=_REFS,
        tests=_SETTLE_ALL_TESTS.format(call="settle_all(xs)") + f"""
against(lambda xs: (settle_all(xs), _homes(xs), sorted(xs)), lambda xs: (None, _want_homes(xs), sorted(xs)), {INTS})""",
        solution="""# i = the slot being settled: slots [0, i) are settled; starts at 0
# h = the slot where the value now in slot i belongs
def settle_all(xs):
    n = len(xs)
    for i in range(n):
        h = xs[i] - 1
        while 0 <= h < n and xs[h] != xs[i]:
            xs[i], xs[h] = xs[h], xs[i]
            h = xs[i] - 1""",
        notes="No clean Pythonic form: every step is a swap in place. A settled slot stays settled. If it is at home it is never swapped, and if it holds a value with nowhere to go, the only thing that can replace that value is the slot's own.",
        contract="`settle_all(xs)` rearranges `xs` in place so that slot `v - 1` holds `v` for every `v` from 1 to `len(xs)` that is in `xs`",
    ),
    "all-away": Exercise(
        spec={"sig": "first_away(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S5,
        prompt="Write `first_away(xs)`: the first slot that is not at home, which is the first `i` where `xs[i]` is not `i + 1`, or `n` when every slot is at home. `first_away([1, 2, 5, 4])` is 2, and `first_away([1, 2, 3])` is 3.",
        how="One thing changes: the list is read, not rearranged. First, one line for the slot being checked.",
        setup=_REFS,
        tests=f"""assert first_away([1, 2, 5, 4]) == 2
assert first_away([1, -1, 3, 4]) == 1
assert first_away([1, 2, 3]) == 3
assert first_away([2, 1]) == 0
assert first_away([0]) == 0
assert first_away([1]) == 1
assert first_away([]) == 0

assert unchanged(first_away, [1, 2, 5, 4]) == 2

against(first_away, lambda xs: ([xs[i] == i + 1 for i in range(len(xs))] + [False]).index(False), {INTS})""",
        solution="""# i = the slot being checked: slots [0, i) are all at home; starts at 0
def first_away(xs):
    for i in range(len(xs)):
        if xs[i] != i + 1:
            return i
    return len(xs)""",
        pythonic="""def first_away(xs):
    return next((i for i, x in enumerate(xs) if x != i + 1), len(xs))""",
        notes="The Pythonic form fits: the first position that passes a test, with a default. The return is a slot, not a value, and the default `n` is the slot just past the end.",
        contract="`first_away(xs)` returns the first slot `i` where `xs[i]` is not `i + 1`, or `len(xs)` when there is none",
    ),
    "all-first": Exercise(
        spec={"sig": "first_missing(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-1000000000 <= xs[i] <= 1000000000"], "in_place": ["xs"]},
        rating=4,
        section=S5,
        prompt="Write `first_missing(xs)`: the smallest positive integer that is not in `xs`, with no second list.",
        how="Settle every slot, find the first one that is not at home, and return the value that slot stands for.\n\nOne thing changes: the two pieces are put together. First, one line saying what is true of `xs` after `settle_all`, and one saying which value slot `i` stands for.",
        setup=_REFS,
        requires=("all-settle", "all-away"),
        tests=f"""assert first_missing([3, 4, -1, 1]) == 2
assert first_missing([1, 2, 3]) == 4
assert first_missing([7, 8]) == 1
assert first_missing([2, 1]) == 3
assert first_missing([1, 1]) == 2
assert first_missing([2, 2]) == 1
assert first_missing([1, 2, 2, 4]) == 3
assert first_missing([1000000000, 1]) == 2
assert first_missing([0]) == 1
assert first_missing([-5]) == 1
assert first_missing([1]) == 2
assert first_missing([]) == 1

against(first_missing, _want_first, {INTS})""",
        solution="""# after settle_all: slot v - 1 holds v exactly when v was in xs
# slot i stands for the value i + 1, and a scan result of n stands for n + 1
def first_missing(xs):
    settle_all(xs)
    return first_away(xs) + 1""",
        notes="There is no shorter form: two calls and one addition. The `+ 1` turns a slot into the value it stands for, and it covers the all-at-home case with no extra line. `[1, 1]` and `[2, 2]` are the cases to keep: a spare copy is neither at home nor missing.",
        contract="`first_missing(xs)` returns the smallest positive integer that is not in `xs`, and may rearrange `xs`",
    ),
    # ---------- 6. The same slots, other questions ----------
    "other-all": Exercise(
        spec={"sig": "all_missing(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=3,
        section=S6,
        prompt="Write `all_missing(xs)`: a list of every value from 1 to `n` that is not in `xs`, in rising order, where `n` is `len(xs)`. `all_missing([2, 2, 5, 9])` is `[1, 3, 4]`.",
        how="Use the code above. First, one line for the list you build.",
        setup=_REFS,
        requires=("all-settle",),
        tests=f"""assert all_missing([2, 2, 5, 9]) == [1, 3, 4]
assert all_missing([3, 4, -1, 1]) == [2]
assert all_missing([1, 2, 3]) == []
assert all_missing([3, 3, 3]) == [1, 2]
assert all_missing([1, 1]) == [2]
assert all_missing([7]) == [1]
assert all_missing([]) == []

against(all_missing, lambda xs: [v for v in range(1, len(xs) + 1) if v not in xs], {INTS})""",
        solution="""# out = the missing values found so far, in rising order; starts empty
def all_missing(xs):
    settle_all(xs)
    out = []
    for i in range(len(xs)):
        if xs[i] != i + 1:
            out.append(i + 1)
    return out""",
        pythonic="""def all_missing(xs):
    settle_all(xs)
    return [i + 1 for i, x in enumerate(xs) if x != i + 1]""",
        notes="The Pythonic form fits: a filter over the slots, keeping the value each one stands for. The values come out in rising order because the slots are read in order.",
    ),
    "other-zero": Exercise(
        spec={"sig": "first_missing_zero(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=4,
        section=S6,
        prompt="Write `first_missing_zero(xs)`: the smallest of 0, 1, 2 and so on that is not in `xs`. `first_missing_zero([0, 1, 3])` is 2, and `first_missing_zero([1, 2])` is 0. No second list.",
        how="One thing changes: what a slot stands for. First, one line saying which value slot `i` stands for now and which slot the value `v` belongs in. Write the code from that line, not from `first_missing`.",
        setup=_REFS,
        tests=f"""assert first_missing_zero([0, 1, 3]) == 2
assert first_missing_zero([1, 2]) == 0
assert first_missing_zero([0, 1, 2]) == 3
assert first_missing_zero([2, 0, 1]) == 3
assert first_missing_zero([0, 0]) == 1
assert first_missing_zero([1, 1]) == 0
assert first_missing_zero([-1, 0]) == 1
assert first_missing_zero([5]) == 0
assert first_missing_zero([0]) == 1
assert first_missing_zero([]) == 0

against(first_missing_zero, lambda xs: _want_first(xs, 0), {INTS})""",
        solution="""# slot i stands for the value i, so the value v belongs in slot v
# i = the slot being settled, then the slot being checked
# h = the slot where the value now in slot i belongs
def first_missing_zero(xs):
    n = len(xs)
    for i in range(n):
        h = xs[i]
        while 0 <= h < n and xs[h] != xs[i]:
            xs[i], xs[h] = xs[h], xs[i]
            h = xs[i]
    for i in range(n):
        if xs[i] != i:
            return i
    return n""",
        notes="No clean Pythonic form. Three places changed, and each one follows from the first comment line: `h` is `xs[i]`, at home is `xs[i] == i`, and the answer is the slot itself. `[1, 2]` is the case that catches the old code with 1 taken off its answer.",
    ),
    # ---------- 7. When the trick doesn't apply ----------
    "none-repeat": Exercise(
        spec={"sig": "first_repeat(xs: list[int]) -> int | None", "where": ["0 <= len(xs) <= 10", "-1000000000 <= xs[i] <= 1000000000"]},
        rating=2,
        section=S7,
        prompt="Write `first_repeat(xs)`: reading from the left, the first item that equals an item before it, or `None` when no item repeats. `first_repeat([5, 1000000000, 5])` is 5, and `first_repeat([1, 2, 2, 1])` is 2.",
        how="Use the loops above. First, one line for `i` and one for `j`.",
        setup=_REFS,
        tests=f"""assert first_repeat([5, 1000000000, 5]) == 5
assert first_repeat([1, 2, 2, 1]) == 2
assert first_repeat([3, 1, 3, 1]) == 3
assert first_repeat([-4, 0, -4]) == -4
assert first_repeat([7, 7]) == 7
assert first_repeat([0, 0]) == 0
assert first_repeat([1, 2, 3]) is None
assert first_repeat([9]) is None
assert first_repeat([]) is None

assert unchanged(first_repeat, [1, 2, 2, 1]) == 2

against(first_repeat, _want_repeat, {INTS})""",
        solution="""# i = the item being tested: no item of xs[:i] equals one before it; starts at 0
# j = an earlier position: xs[j] is compared with xs[i]
def first_repeat(xs):
    for i in range(len(xs)):
        for j in range(i):
            if xs[j] == xs[i]:
                return xs[i]
    return None""",
        pythonic="""def first_repeat(xs):
    return next((x for i, x in enumerate(xs) if x in xs[:i]), None)""",
        notes="The Pythonic form does the same `n * n` work: `x in xs[:i]` is the inner loop. `[1, 2, 2, 1]` is the case that catches the loops the wrong way around, which finds the 1 first.",
    ),
    "none-small": Exercise(
        spec={"sig": "first_repeat_small(xs: list[int]) -> int | None", "where": ["0 <= len(xs) <= 10", "1 <= xs[i] <= len(xs)"]},
        rating=3,
        section=S7,
        prompt="Write `first_repeat_small(xs)`: the same answer as `first_repeat`, in one pass, with a list of flags.",
        how="One thing changes: every value has a slot again. First, one line for the flags: what `seen[i]` says, and about which value.",
        setup=_REFS,
        tests=f"""assert first_repeat_small([2, 3, 2, 1]) == 2
assert first_repeat_small([1, 2, 2, 1]) == 2
assert first_repeat_small([3, 1, 3, 1]) == 3
assert first_repeat_small([3, 3, 1]) == 3
assert first_repeat_small([1, 1]) == 1
assert first_repeat_small([2, 1, 3]) is None
assert first_repeat_small([1]) is None
assert first_repeat_small([]) is None

assert unchanged(first_repeat_small, [1, 2, 2, 1]) == 2

against(first_repeat_small, _want_repeat, {ONE_TO_N})""",
        solution="""# seen[i] = True when the value i + 1 is among the items read so far; starts as n Falses
def first_repeat_small(xs):
    seen = [False] * len(xs)
    for v in xs:
        if seen[v - 1]:
            return v
        seen[v - 1] = True
    return None""",
        notes="No clean Pythonic form: the pass stops early and writes a flag as it goes. No bounds test is needed here, because the contract says every value is one of 1 to `n`. `[3, 3, 1]` is the case that catches `seen[v]`: the value 3 has no slot 3 in a list of three.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("missing-plain", "value-picks-slot", "swap-toward-home", "settle-slot", "settle-all-scan", "slots-other-questions", "no-slot-for-value")
