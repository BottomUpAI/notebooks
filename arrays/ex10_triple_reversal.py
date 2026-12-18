"""Notebook 10: rotating in place with three reversals. Source of truth for
10-triple-reversal.ipynb (regenerate with: python tools/dsa_sync.py arrays/10-triple-reversal.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 10: rotating in place (three reversals)"

INTRO = """\
The second trick notebook. The job: **rotate** a list in place, so every item moves `k` places to the right and the ones pushed off the end come back in at the front. `[1, 2, 3, 4, 5]` rotated by 2 is `[4, 5, 1, 2, 3]`.

**Why the trick is sound.** Call the first `n - k` items block A and the last `k` items block B, so the list reads A then B and the job is B then A. Reversing the whole list sends index `i` to `n - 1 - i` (04's mirror index). So B's items land in front of A's, and inside each block the order is flipped.

The blocks are now in the right places, each one backwards. Reversing each block on its own flips its inside a second time, and two flips put it back. Every item has moved, nothing was copied to a second list, and the only tool was 05's `reverse_part`.

Section 1 rotates by one, the plain way, and shows what it costs to repeat. Section 2 is what a reversal does to a stretch and to two blocks. Section 3 is the trick.

Section 4 is the same idea with many blocks. Section 5 is a case where the trick buys nothing.

**Before the code, say what each thing holds.** One comment line for each list, carried value or index your solution keeps: what it holds, which items it covers, and its starting value. Write them in your own words and your own convention. The Reference shows one convention, not the only one.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When a check fails, go back to those lines before you touch an index: either a line is wrong, or the code doesn't do what the line says."""

S1, S2, S3, S4, S5 = (
    "1. Rotate by one, in place",
    "2. What a reversal does to two blocks",
    "3. Three reversals",
    "4. Many blocks: the words of a sentence",
    "5. When the trick doesn't apply",
)

SECTIONS = {
    S1: """\
To **rotate right by one**, every item moves one slot to the right and the last item goes to slot 0. `[1, 2, 3, 4]` becomes `[4, 1, 2, 3]`.

```python
# last = the item that was in the last slot, held while the others move
# slot i takes the item from slot i - 1, for i from n - 1 down to 1
def rotate_one(xs):
    n = len(xs)
    if n == 0:
        return
    last = xs[n - 1]
    for i in range(n - 1, 0, -1):
        xs[i] = xs[i - 1]
    xs[0] = last
```

**Watch out!** The loop runs from the right. Slot `i` is written from slot `i - 1`, so slot `i - 1` must still hold its old item when it's read. From the left, slot 0's item would be copied into every slot.

One rotation moves all `n` items. Rotating by `k` this way is `k` rotations, about `n * k` moves, and every item is moved `k` times to end up `k` places over. That repeated work is what the trick removes.""",
    S2: """\
05's `reverse_part` reverses one half-open stretch and leaves the rest alone. It is the only tool the trick uses, so it gets written again here.

```python
# xs[lo:hi] is the stretch to reverse; i and j walk the closed range [lo, hi - 1]
# outside [i, j], every item of the stretch is in its final place
def reverse_part(xs, lo, hi):
    i, j = lo, hi - 1
    while i < j:
        xs[i], xs[j] = xs[j], xs[i]
        i += 1
        j -= 1
```

Now read a list as two blocks that share a boundary `m`: `xs[:m]` and `xs[m:]`. `[1, 2, 3, 4, 5]` with `m = 2` is the blocks `1 2` and `3 4 5`.

Reversing the whole list gives `[5, 4, 3, 2, 1]`: the block `3 4 5` is now in front, backwards, and `1 2` is behind it, backwards. The boundary moved too. The front block has 3 items, so it now sits at `n - m`.

Reversing each block on its own does the other half: the blocks stay where they are and only their insides flip. `[1, 2, 3, 4, 5]` with `m = 2` becomes `[2, 1, 5, 4, 3]`.""",
    S3: """\
Put the two halves of section 2 together. Reverse the whole list, and the two blocks trade places with their insides backwards. Reverse each block, and its inside reads forwards again.

```python
# k = how many items move from the back to the front, wrapped so 0 <= k < n
# after the whole reversal: xs[:k] = the old last k items, backwards
#                           xs[k:] = the old first n - k items, backwards
# after the two block reversals: both blocks read forwards
def rotate(xs, k):
    n = len(xs)
    if n == 0:
        return
    k %= n
    reverse_part(xs, 0, n)
    reverse_part(xs, 0, k)
    reverse_part(xs, k, n)
```

The result is the list 04's `rotated` builds: the old last `k` items, then the old first `n - k`, each block in its original order, as the comment lines above say. Each reversal swaps about half its stretch, so the three together make about `n` swaps whatever `k` is.

**Watch out!** `k %= n` comes after the empty check. With `n = 0` there is nothing to wrap around, and `k % 0` raises `ZeroDivisionError`.

**Note:** when `k` is 0 after wrapping, the front block is empty and the last two reversals undo the first. No special case is needed.""",
    S4: """\
The trick isn't about two blocks. Reverse a whole list and *every* block in it changes places with its mirror block, insides backwards. Reverse each block and the insides are restored. The result is the blocks in the opposite order.

A sentence held as a list of characters is blocks of letters with one space between them. This loop finds each word and reverses it where it stands.

```python
# start = index of the first letter of the current word
# end   = index just past its last letter: a space, or n
def reverse_each_word(chars):
    n = len(chars)
    start = 0
    while start < n:
        end = start
        while end < n and chars[end] != " ":
            end += 1
        reverse_part(chars, start, end)
        start = end + 1
```

`list("the sky")` becomes `list("eht yks")`: the words stay in their places and their letters flip. The inner loop is 02's advance-while, and `[start, end)` is the half-open stretch `reverse_part` asks for.""",
    S5: """\
The trick buys one thing: no second list. When a second sequence has to be built anyway, there is nothing to save, and the direct way is shorter.

A Python string can't be changed in place, so a rotated string is always a new one. Cut it where the back block starts and put the two pieces down in the other order.

```python
# k   = how many characters move from the back to the front, wrapped so 0 <= k < n
# cut = n - k: the index where the back block starts
def rotated_text(s, k):
    n = len(s)
    if n == 0:
        return s
    k %= n
    cut = n - k
    return s[cut:] + s[:cut]
```

`rotated_text("abcde", 2)` is `"deabc"`. The same holds for a list the caller wants left alone: the contract already asks for a second list, so build it directly.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. `rotate` reverses the whole list first and `rotate_parts_first` reverses it last, and they give the same list. The split index is different in the two. Why does it have to be, and what would each one do with the other's split?

2. Section 1's rotation moves every item `k` times; the trick swaps every item about twice. There is a third way that moves each item exactly once, straight to index `(i + k) % n`, holding one item at a time. What goes wrong with it when `n = 6` and `k = 2`, and what would fix it?

3. Section 5 says the trick buys nothing when a second list is built anyway. `rotate` and 04's `rotated` both touch every item about once. So what exactly is the difference between them, and when would it matter to you?"""

LISTS = "lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 8))],)"
LISTS_K = "lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 8))], r.randint(0, 20))"
LISTS_ANY_K = "lambda r: ([r.randint(0, 9) for _ in range(r.randint(0, 8))], r.randint(-10, 20))"
HALF = "lambda r: (lambda xs: (lambda lo: (xs, lo, r.randint(lo, len(xs))))(r.randint(0, len(xs))))([r.randint(0, 9) for _ in range(r.randint(0, 8))])"
UP_TO_N = "lambda r: (lambda xs: (xs, r.randint(0, len(xs))))([r.randint(0, 9) for _ in range(r.randint(0, 8))])"
WORDS = "lambda r: (list(' '.join(''.join(r.choice('abc') for _ in range(r.randint(1, 3))) for _ in range(r.randint(0, 4)))),)"
TEXT_K = "lambda r: (''.join(r.choice('abcd') for _ in range(r.randint(0, 7))), r.randint(-10, 20))"

RIGHT_REF = "[xs[(i - k) % len(xs)] for i in range(len(xs))]"
LEFT_REF = "[xs[(i + k) % len(xs)] for i in range(len(xs))]"

EXERCISES = {
    # ---------- 1. Rotate by one ----------
    "one-right": Exercise(
        spec={"sig": "rotate_one(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S1,
        prompt="Write `rotate_one(xs)`: in place, move every item one slot to the right and the last item to slot 0. `[1, 2, 3, 4]` becomes `[4, 1, 2, 3]`.",
        how="Use the loop above. First, one line for the held item and one for what the loop does to slot `i`.",
        setup="",
        tests=f"""xs = [1, 2, 3, 4]
rotate_one(xs)
assert xs == [4, 1, 2, 3]

xs = [1, 2]
rotate_one(xs)
assert xs == [2, 1]

xs = [7]
rotate_one(xs)
assert xs == [7]

xs = []
rotate_one(xs)
assert xs == []

assert rotate_one([1, 2, 3]) is None

against(lambda xs: (rotate_one(xs), xs), lambda xs: (None, xs[-1:] + xs[:-1]), {LISTS})""",
        solution="""# last = the item that was in the last slot, held while the others move
# slot i takes the item from slot i - 1, for i from n - 1 down to 1
def rotate_one(xs):
    n = len(xs)
    if n == 0:
        return
    last = xs[n - 1]
    for i in range(n - 1, 0, -1):
        xs[i] = xs[i - 1]
    xs[0] = last""",
        notes="No clean Pythonic form changes the list in place without building another: `xs[:] = xs[-1:] + xs[:-1]` makes a second list first. `xs.insert(0, xs.pop())` is in place and does the same shifting inside `insert`.",
        contract="`rotate_one(xs)` moves every item of `xs` one slot to the right, in place, with the last item going to slot 0; it returns nothing",
    ),
    "one-left": Exercise(
        spec={"sig": "rotate_one_left(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S1,
        prompt="Write `rotate_one_left(xs)`: in place, move every item one slot to the left and the first item to the last slot. `[1, 2, 3, 4]` becomes `[2, 3, 4, 1]`.",
        how="One thing changes: the direction the items move. First, one line for the held item and one for what the loop does to slot `i`. The second line decides which way the loop runs.",
        setup="",
        tests=f"""xs = [1, 2, 3, 4]
rotate_one_left(xs)
assert xs == [2, 3, 4, 1]

xs = [1, 2]
rotate_one_left(xs)
assert xs == [2, 1]

xs = [7]
rotate_one_left(xs)
assert xs == [7]

xs = []
rotate_one_left(xs)
assert xs == []

assert rotate_one_left([1, 2, 3]) is None

against(lambda xs: (rotate_one_left(xs), xs), lambda xs: (None, xs[1:] + xs[:1]), {LISTS})""",
        solution="""# first = the item that was in slot 0, held while the others move
# slot i takes the item from slot i + 1, for i from 0 up to n - 2
def rotate_one_left(xs):
    n = len(xs)
    if n == 0:
        return
    first = xs[0]
    for i in range(n - 1):
        xs[i] = xs[i + 1]
    xs[n - 1] = first""",
        notes="Slot `i` reads slot `i + 1`, so slot `i + 1` must still hold its old item, and the loop runs from the left. The direction of the loop follows from which neighbor is read.",
    ),
    "one-slow": Exercise(
        spec={"sig": "rotate_slow(xs: list[int], k: int) -> None", "where": ["0 <= len(xs) <= 50", "0 <= xs[i] <= 50", "0 <= k <= 2 * 10**9"], "in_place": ["xs"]},
        rating=2,
        section=S1,
        prompt="Write `rotate_slow(xs, k)`: rotate `xs` right by `k`, in place, by calling your `rotate_one` the right number of times. `[1, 2, 3, 4, 5]` with `k = 2` becomes `[4, 5, 1, 2, 3]`.",
        how="One thing changes: the rotation is repeated. First, one line saying how many calls are needed and why that number is enough.",
        setup="",
        requires=("one-right",),
        tests=f"""xs = [1, 2, 3, 4, 5]
rotate_slow(xs, 2)
assert xs == [4, 5, 1, 2, 3]

xs = [1, 2, 3]
rotate_slow(xs, 0)
assert xs == [1, 2, 3]

xs = [1, 2, 3]
rotate_slow(xs, 3)
assert xs == [1, 2, 3]

xs = [1, 2, 3]
rotate_slow(xs, 7)
assert xs == [3, 1, 2]

xs = []
rotate_slow(xs, 4)
assert xs == []

xs = list(range(50))
rotate_slow(xs, 10 ** 9 + 1)
assert xs == [49] + list(range(49))

against(lambda xs, k: (rotate_slow(xs, k), xs), lambda xs, k: (None, {RIGHT_REF}), {LISTS_K})""",
        solution="""# n rotations by one bring every item back to its own slot, so only k % n of them change anything
# an empty list has nothing to rotate, and k % 0 would raise
def rotate_slow(xs, k):
    n = len(xs)
    if n == 0:
        return
    for _ in range(k % n):
        rotate_one(xs)""",
        notes="Each call moves all `n` items, so this is about `n * (k % n)` moves. For `k` near `n` that is close to `n * n`, to put each item `k` places over.",
    ),
    # ---------- 2. What a reversal does to two blocks ----------
    "blk-part": Exercise(
        spec={"sig": "reverse_part(xs: list[int], lo: int, hi: int) -> None", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10", "0 <= lo <= hi <= len(xs)"], "in_place": ["xs"]},
        rating=2,
        section=S2,
        prompt="Write `reverse_part(xs, lo, hi)` again: reverse the half-open stretch `xs[lo:hi]` in place and leave the rest alone.",
        how="Use the loop above. First, one line for the stretch and the two indices that walk it, and one for what's true outside them.",
        setup="",
        tests=f"""xs = [1, 2, 3, 4, 5]
reverse_part(xs, 1, 4)
assert xs == [1, 4, 3, 2, 5]

xs = [1, 2, 3]
reverse_part(xs, 0, 3)
assert xs == [3, 2, 1]

xs = [1, 2, 3]
reverse_part(xs, 2, 2)
assert xs == [1, 2, 3]

xs = []
reverse_part(xs, 0, 0)
assert xs == []

assert reverse_part([1, 2], 0, 2) is None

against(lambda xs, lo, hi: (reverse_part(xs, lo, hi), xs), lambda xs, lo, hi: (None, xs[:lo] + xs[lo:hi][::-1] + xs[hi:]), {HALF})""",
        solution="""# xs[lo:hi] is the stretch to reverse; i and j walk the closed range [lo, hi - 1]
# outside [i, j], every item of the stretch is in its final place
def reverse_part(xs, lo, hi):
    i, j = lo, hi - 1
    while i < j:
        xs[i], xs[j] = xs[j], xs[i]
        i += 1
        j -= 1""",
        pythonic="""def reverse_part(xs, lo, hi):
    xs[lo:hi] = xs[lo:hi][::-1]""",
        notes="The `- 1` appears once, where the half-open stretch becomes the closed range the two indices walk. The Pythonic form is in place for the caller, and it builds the reversed stretch as a second list on the way.",
        contract="`reverse_part(xs, lo, hi)` reverses the half-open stretch `xs[lo:hi]` in place and leaves the rest of `xs` alone; it returns nothing",
    ),
    "blk-last": Exercise(
        spec={"sig": "reverse_last(xs: list[int], k: int) -> None", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10", "0 <= k <= len(xs)"], "in_place": ["xs"]},
        rating=2,
        section=S2,
        prompt="Write `reverse_last(xs, k)`: in place, reverse the last `k` items and leave the rest alone. `[1, 2, 3, 4, 5]` with `k = 3` becomes `[1, 2, 5, 4, 3]`.",
        how="Call your `reverse_part`. One thing changes: the stretch is named by its length from the end, not by two indices. First, one line saying which half-open stretch the last `k` items are.",
        setup="",
        requires=("blk-part",),
        tests=f"""xs = [1, 2, 3, 4, 5]
reverse_last(xs, 3)
assert xs == [1, 2, 5, 4, 3]

xs = [1, 2, 3]
reverse_last(xs, 3)
assert xs == [3, 2, 1]

xs = [1, 2, 3]
reverse_last(xs, 0)
assert xs == [1, 2, 3]

xs = [1, 2, 3]
reverse_last(xs, 1)
assert xs == [1, 2, 3]

xs = []
reverse_last(xs, 0)
assert xs == []

against(lambda xs, k: (reverse_last(xs, k), xs), lambda xs, k: (None, xs[:len(xs) - k] + xs[len(xs) - k:][::-1]), {UP_TO_N})""",
        solution="""# the last k items are xs[n - k:n]: n - k items come before them
def reverse_last(xs, k):
    n = len(xs)
    reverse_part(xs, n - k, n)""",
        notes="**Watch out!** The stretch starts at `n - k`, not `n - k - 1` or `n - 1 - k`. With `k = 0` it is `xs[n:n]`, which is empty, and that settles it.",
    ),
    "blk-sides": Exercise(
        spec={"sig": "reverse_sides(xs: list[int], m: int) -> None", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10", "0 <= m <= len(xs)"], "in_place": ["xs"]},
        rating=2,
        section=S2,
        prompt="Write `reverse_sides(xs, m)`: in place, reverse `xs[:m]` and reverse `xs[m:]`, each on its own. `[1, 2, 3, 4, 5]` with `m = 2` becomes `[2, 1, 5, 4, 3]`.",
        how="Call your `reverse_part`. One thing changes: two stretches, sharing one boundary. First, one line naming each stretch as a half-open range.",
        setup="",
        requires=("blk-part",),
        tests=f"""xs = [1, 2, 3, 4, 5]
reverse_sides(xs, 2)
assert xs == [2, 1, 5, 4, 3]

xs = [1, 2, 3, 4]
reverse_sides(xs, 0)
assert xs == [4, 3, 2, 1]

xs = [1, 2, 3, 4]
reverse_sides(xs, 4)
assert xs == [4, 3, 2, 1]

xs = [1, 2, 3]
reverse_sides(xs, 1)
assert xs == [1, 3, 2]

xs = []
reverse_sides(xs, 0)
assert xs == []

against(lambda xs, m: (reverse_sides(xs, m), xs), lambda xs, m: (None, xs[:m][::-1] + xs[m:][::-1]), {UP_TO_N})""",
        solution="""# the front block is xs[0:m] and the back block is xs[m:n]; m is past the end of one and the start of the other
def reverse_sides(xs, m):
    n = len(xs)
    reverse_part(xs, 0, m)
    reverse_part(xs, m, n)""",
        notes="With half-open stretches the same `m` ends one block and starts the next, with no `+ 1` between them. The blocks keep their places; only their insides flip.",
    ),
    # ---------- 3. Three reversals ----------
    "rot-right": Exercise(
        spec={"sig": "rotate(xs: list[int], k: int) -> None", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10", "-20 <= k <= 20"], "in_place": ["xs"]},
        rating=4,
        section=S3,
        prompt="Write `rotate(xs, k)`: in place and with no second list, move the item at index `i` to index `(i + k) % n`. `[1, 2, 3, 4, 5]` with `k = 2` becomes `[4, 5, 1, 2, 3]`.",
        how="Use the three reversals above. First, one line for `k` after wrapping and one for what `xs[:k]` and `xs[k:]` hold after the whole reversal.",
        setup="",
        requires=("blk-part",),
        tests=f"""xs = [1, 2, 3, 4, 5]
rotate(xs, 2)
assert xs == [4, 5, 1, 2, 3]

xs = [1, 2, 3, 4]
rotate(xs, 1)
assert xs == [4, 1, 2, 3]

xs = [1, 2, 3]
rotate(xs, 0)
assert xs == [1, 2, 3]

xs = [1, 2, 3]
rotate(xs, 3)
assert xs == [1, 2, 3]

xs = [1, 2, 3]
rotate(xs, 7)
assert xs == [3, 1, 2]

xs = [1, 2, 3, 4]
rotate(xs, -1)
assert xs == [2, 3, 4, 1]

xs = []
rotate(xs, 3)
assert xs == []

assert rotate([1, 2, 3], 1) is None

against(lambda xs, k: (rotate(xs, k), xs), lambda xs, k: (None, {RIGHT_REF}), {LISTS_ANY_K})""",
        solution="""# k = how many items move from the back to the front, wrapped so 0 <= k < n
# after the whole reversal: xs[:k] = the old last k items, backwards
#                           xs[k:] = the old first n - k items, backwards
# after the two block reversals: both blocks read forwards
def rotate(xs, k):
    n = len(xs)
    if n == 0:
        return
    k %= n
    reverse_part(xs, 0, n)
    reverse_part(xs, 0, k)
    reverse_part(xs, k, n)""",
        pythonic="""def rotate(xs, k):
    n = len(xs)
    if n == 0:
        return
    cut = n - k % n
    xs[:] = xs[cut:] + xs[:cut]""",
        notes="The Pythonic form changes the caller's list, and it builds a whole second list to do it. The three reversals don't, which is the reason the trick exists.",
        contract="`rotate(xs, k)` moves the item at index `i` of `xs` to index `(i + k) % n`, in place; it returns nothing",
    ),
    "rot-left": Exercise(
        spec={"sig": "rotate_left(xs: list[int], k: int) -> None", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10", "-20 <= k <= 20"], "in_place": ["xs"]},
        rating=4,
        section=S3,
        prompt="Write `rotate_left(xs, k)`: in place and with no second list, move the item at index `i` to index `(i - k) % n`. `[1, 2, 3, 4, 5]` with `k = 2` becomes `[3, 4, 5, 1, 2]`. No call to `rotate`.",
        how="Three calls to your `reverse_part`. One thing changes: the direction, so the block that moves is the *first* `k` items. First, one line for `k` after wrapping and one for where the two blocks sit after the whole reversal.",
        setup="",
        requires=("blk-part",),
        tests=f"""xs = [1, 2, 3, 4, 5]
rotate_left(xs, 2)
assert xs == [3, 4, 5, 1, 2]

xs = [1, 2, 3, 4]
rotate_left(xs, 1)
assert xs == [2, 3, 4, 1]

xs = [1, 2, 3]
rotate_left(xs, 0)
assert xs == [1, 2, 3]

xs = [1, 2, 3]
rotate_left(xs, 3)
assert xs == [1, 2, 3]

xs = [1, 2, 3]
rotate_left(xs, 7)
assert xs == [2, 3, 1]

xs = [1, 2, 3, 4]
rotate_left(xs, -1)
assert xs == [4, 1, 2, 3]

xs = []
rotate_left(xs, 3)
assert xs == []

against(lambda xs, k: (rotate_left(xs, k), xs), lambda xs, k: (None, {LEFT_REF}), {LISTS_ANY_K})""",
        solution="""# k = how many items move from the front to the back, wrapped so 0 <= k < n
# after the whole reversal: xs[:n - k] = the old last n - k items, backwards
#                           xs[n - k:] = the old first k items, backwards
def rotate_left(xs, k):
    n = len(xs)
    if n == 0:
        return
    k %= n
    reverse_part(xs, 0, n)
    reverse_part(xs, 0, n - k)
    reverse_part(xs, n - k, n)""",
        notes="The whole reversal puts the old *back* block in front, so the split is at that block's length. Going right the back block has `k` items; going left it has `n - k`.",
    ),
    "rot-parts-first": Exercise(
        spec={"sig": "rotate_parts_first(xs: list[int], k: int) -> None", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10", "-20 <= k <= 20"], "in_place": ["xs"]},
        rating=4,
        section=S3,
        prompt="Write `rotate_parts_first(xs, k)`: the same result as `rotate`, with the whole reversal *last*: reverse each block where it stands, then reverse everything. Three calls to your `reverse_part`.",
        how="One thing changes: the order of the reversals, and with it where the blocks are when you split them. First, one line for `k` after wrapping and one for which two stretches the blocks are *before* anything has moved.",
        setup="",
        requires=("blk-part",),
        tests=f"""xs = [1, 2, 3, 4, 5]
rotate_parts_first(xs, 2)
assert xs == [4, 5, 1, 2, 3]

xs = [1, 2, 3, 4]
rotate_parts_first(xs, 1)
assert xs == [4, 1, 2, 3]

xs = [1, 2, 3]
rotate_parts_first(xs, 0)
assert xs == [1, 2, 3]

xs = [1, 2, 3]
rotate_parts_first(xs, 7)
assert xs == [3, 1, 2]

xs = [1, 2, 3, 4]
rotate_parts_first(xs, -1)
assert xs == [2, 3, 4, 1]

xs = []
rotate_parts_first(xs, 3)
assert xs == []

against(lambda xs, k: (rotate_parts_first(xs, k), xs), lambda xs, k: (None, {RIGHT_REF}), {LISTS_ANY_K})""",
        solution="""# k = how many items move from the back to the front, wrapped so 0 <= k < n
# before anything moves: xs[:n - k] is the block that ends up behind, xs[n - k:] the block that ends up in front
# after the two block reversals each is backwards in its old place; the whole reversal trades them and flips them back
def rotate_parts_first(xs, k):
    n = len(xs)
    if n == 0:
        return
    k %= n
    reverse_part(xs, 0, n - k)
    reverse_part(xs, n - k, n)
    reverse_part(xs, 0, n)""",
        notes="**Watch out!** The split is `n - k` here and `k` in `rotate`. The blocks are split where they are at that moment: before the whole reversal the back block starts at `n - k`, and after it that block is the first `k` slots.",
    ),
    # ---------- 4. Many blocks ----------
    "wrd-each": Exercise(
        spec={"sig": "reverse_each_word(chars: list[str]) -> None", "where": ["0 <= len(chars) <= 20", "len(chars[i]) == 1", {"text": "chars spells words of letters with one space between words and none at either end", "check": "all(c == ' ' or c.isalpha() for c in chars) and ' '.join(''.join(chars).split()) == ''.join(chars)"}], "in_place": ["chars"]},
        rating=3,
        section=S4,
        prompt="Write `reverse_each_word(chars)`: in place, reverse the letters of each word and leave the words where they are. `list(\"the sky\")` becomes `list(\"eht yks\")`.",
        how="Use the loop above. First, one line for `start` and one for `end`.",
        setup="",
        requires=("blk-part",),
        tests=f"""xs = list("the sky")
reverse_each_word(xs)
assert xs == list("eht yks")

xs = list("a bc def")
reverse_each_word(xs)
assert xs == list("a cb fed")

xs = list("word")
reverse_each_word(xs)
assert xs == list("drow")

xs = []
reverse_each_word(xs)
assert xs == []

assert reverse_each_word(list("ab cd")) is None

against(lambda cs: (reverse_each_word(cs), cs), lambda cs: (None, list(" ".join(w[::-1] for w in "".join(cs).split(" ")))), {WORDS})""",
        solution="""# start = index of the first letter of the current word
# end   = index just past its last letter: a space, or n
def reverse_each_word(chars):
    n = len(chars)
    start = 0
    while start < n:
        end = start
        while end < n and chars[end] != " ":
            end += 1
        reverse_part(chars, start, end)
        start = end + 1""",
        notes="`start = end + 1` steps over the one space. After the last word `end` is `n`, so `start` becomes `n + 1` and the outer test ends the loop.",
        contract="`reverse_each_word(chars)` reverses the letters of each word of `chars` in place and leaves the words and spaces where they are; it returns nothing",
    ),
    "wrd-order": Exercise(
        spec={"sig": "reverse_words(chars: list[str]) -> None", "where": ["0 <= len(chars) <= 20", "len(chars[i]) == 1", {"text": "chars spells words of letters with one space between words and none at either end", "check": "all(c == ' ' or c.isalpha() for c in chars) and ' '.join(''.join(chars).split()) == ''.join(chars)"}], "in_place": ["chars"]},
        rating=3,
        section=S4,
        prompt="Write `reverse_words(chars)`: in place, put the words in the opposite order, each word still reading forwards. `list(\"the sky is blue\")` becomes `list(\"blue is sky the\")`.",
        how="Call your `reverse_part` and your `reverse_each_word`. One thing changes from `rotate`: there are many blocks, and their boundaries aren't given. First, one line for what the list holds after the whole reversal.",
        setup="",
        requires=("blk-part", "wrd-each"),
        tests=f"""xs = list("the sky is blue")
reverse_words(xs)
assert xs == list("blue is sky the")

xs = list("a bc def")
reverse_words(xs)
assert xs == list("def bc a")

xs = list("word")
reverse_words(xs)
assert xs == list("word")

xs = list("ab ab")
reverse_words(xs)
assert xs == list("ab ab")

xs = []
reverse_words(xs)
assert xs == []

against(lambda cs: (reverse_words(cs), cs), lambda cs: (None, list(" ".join("".join(cs).split(" ")[::-1]))), {WORDS})""",
        solution="""# after the whole reversal: the words are in the opposite order, each one backwards, still one space apart
# reversing each word where it stands makes it read forwards again
def reverse_words(chars):
    reverse_part(chars, 0, len(chars))
    reverse_each_word(chars)""",
        notes="A single space is its own mirror image, so the whole reversal leaves one space between words and none at the ends. That is why `reverse_each_word`'s promise about spaces still holds for its input here.",
    ),
    # ---------- 5. When the trick doesn't apply ----------
    "new-text": Exercise(
        spec={"sig": "rotated_text(s: str, k: int) -> str", "where": ["0 <= len(s) <= 10", "-20 <= k <= 20"]},
        rating=2,
        section=S5,
        prompt="Write `rotated_text(s, k)`: a new string in which the character at index `i` of `s` sits at index `(i + k) % n`. `rotated_text(\"abcde\", 2)` is `\"deabc\"`.",
        how="Use the cut above. First, one line for `k` after wrapping and one for `cut`.",
        setup="",
        tests=f"""assert rotated_text("abcde", 2) == "deabc"

assert rotated_text("abcd", 1) == "dabc"

assert rotated_text("abc", 0) == "abc"

assert rotated_text("abc", 3) == "abc"

assert rotated_text("abc", 7) == "cab"

assert rotated_text("abcd", -1) == "bcda"

assert rotated_text("", 5) == ""

against(rotated_text, lambda s, k: "".join(s[(i - k) % len(s)] for i in range(len(s))), {TEXT_K})""",
        solution="""# k   = how many characters move from the back to the front, wrapped so 0 <= k < n
# cut = n - k: the index where the back block starts
def rotated_text(s, k):
    n = len(s)
    if n == 0:
        return s
    k %= n
    cut = n - k
    return s[cut:] + s[:cut]""",
        notes="The slices are already the short form, so there's no separate Pythonic one. With `k = 0` the cut is `n`: `s[n:]` is empty and `s[:n]` is everything.",
    ),
    "new-list": Exercise(
        spec={"sig": "rotated_copy(xs: list[int], k: int) -> list[int]", "where": ["0 <= len(xs) <= 10", "0 <= xs[i] <= 10", "-20 <= k <= 20"]},
        rating=2,
        section=S5,
        prompt="Write `rotated_copy(xs, k)`: a *new* list in which the item at index `i` of `xs` sits at index `(i + k) % n`. `rotated_copy([1, 2, 3, 4, 5], 2)` is `[4, 5, 1, 2, 3]`.",
        how="One thing changes: a list could be changed in place, and the contract says not to. First, one line for what `out[j]` holds.",
        setup="",
        tests=f"""assert rotated_copy([1, 2, 3, 4, 5], 2) == [4, 5, 1, 2, 3]

assert rotated_copy([1, 2, 3, 4], 1) == [4, 1, 2, 3]

assert rotated_copy([1, 2, 3], 0) == [1, 2, 3]

assert rotated_copy([1, 2, 3], 7) == [3, 1, 2]

assert rotated_copy([1, 2, 3, 4], -1) == [2, 3, 4, 1]

assert rotated_copy([], 3) == []

assert unchanged(rotated_copy, [1, 2, 3], 1) == [3, 1, 2]

xs = [1, 2, 3]
assert rotated_copy(xs, 0) is not xs

against(rotated_copy, lambda xs, k: {RIGHT_REF}, {LISTS_ANY_K})""",
        solution="""# out[j] = the item of xs that belongs at index j: out[(i + k) % n] = xs[i] for every i
def rotated_copy(xs, k):
    n = len(xs)
    out = [None] * n
    for i in range(n):
        out[(i + k) % n] = xs[i]
    return out""",
        pythonic="""def rotated_copy(xs, k):
    n = len(xs)
    if n == 0:
        return []
    cut = n - k % n
    return xs[cut:] + xs[:cut]""",
        notes="This is 04's `rotated`. Each item goes straight to its slot, once. Copying the list and calling `rotate` on the copy is also right, and it does the same work plus the swaps.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("rotate-by-one", "reverse-blocks", "triple-reversal", "reverse-words", "rotate-new")
