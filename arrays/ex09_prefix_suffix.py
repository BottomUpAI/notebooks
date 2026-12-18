"""Notebook 09: prefix and suffix values. Source of truth for 09-prefix-suffix.ipynb
(regenerate with: python tools/dsa_sync.py arrays/09-prefix-suffix.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 9: prefix and suffix values"

INTRO = """\
The first trick notebook. The job: know something about *every item except this one*. Sometimes the item can be taken back out of the whole. The trick is for when it can't: keep what's before it and what's after it, and combine the two.

**Why the trick is sound.** Everything except `xs[i]` is two stretches, `xs[:i]` and `xs[i + 1:]`. They don't overlap and only `xs[i]` is missing, so combining what's known about the first with what's known about the second counts every other item exactly once.

Section 1 builds the mirror image of 08's prefix sums: values carried from the right. Section 2 gets everything except one item by taking the item back out of the whole. Section 3 is where that fails, which is where the trick comes from. Section 4 does the same job with one output list and one carried value.

**Before the code, say what each thing holds.** One comment line for each list, carried value or index your solution keeps: what it holds, which items it covers, and its starting value. Write them in your own words and your own convention. The Reference shows one convention, not the only one. A line that would only repeat the code doesn't belong.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When a check fails, go back to those lines before you touch an index: either a line is wrong, or the code doesn't do what the line says."""

S1, S2, S3, S4 = (
    "1. Values carried from the right",
    "2. Everything except one item: take it back out",
    "3. Everything except one item: never put it in",
    "4. One output list, two passes",
)

SECTIONS = {
    S1: """\
08's prefix list answered "what's before this boundary?" A suffix list answers "what's from this boundary on?"

```python
# suffix[i] = sum of xs[i:], for i from 0 to n      so suffix[n] = 0, and there are n + 1 slots
def suffix_sums(xs):
    n = len(xs)
    suffix = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suffix[i] = suffix[i + 1] + xs[i]
    return suffix
```

That one line settles the rest. `xs[n:]` is a stretch too, the empty one, so it gets a slot. And `xs[i:]` is `xs[i]` followed by `xs[i + 1:]`, so slot `i` needs slot `i + 1` first and the loop runs from the right.

It's the same boundary picture as `prefix`, read from the other side: `prefix[i]` is everything left of boundary `i`, and `suffix[i]` is everything right of it. For any `i`, `prefix[i] + suffix[i]` is the whole sum.""",
    S2: """\
The job in this section and the next: for every index `i`, combine every item of `xs` except `xs[i]`. Combining *everything* is one pass, so the first question is whether `xs[i]` can be taken back out of the whole.

An operation **can be undone** when a second operation takes any one item back out of the result. Subtracting does that for adding.

```python
# total  = sum of every item
# out[i] = total - xs[i]: the sum without xs[i], because subtracting takes exactly that item back out
def others_sum(xs):
    total = 0
    for x in xs:
        total += x
    out = []
    for x in xs:
        out.append(total - x)
    return out
```

The second line carries the whole solution. The next rep changes the operation, and that line is the one to check.""",
    S3: """\
Take away the promise that no item is 0 and the undo fails. In `[0, 2, 3]` the total is 0, there is nothing to divide by for the first slot, and that slot's answer is 6. For a max there is nothing to try: the largest of everything doesn't say what the largest of the rest is when `xs[i]` is the largest.

If `xs[i]` can't be taken out, it must never go in. What's left without it is two stretches, `xs[:i]` and `xs[i + 1:]`, and each one is anchored at an end of the list. Those are the stretches you already know how to build for every `i` in one pass: from the left (08) and from the right (section 1).

```python
# before[i] = product of xs[:i]          so before[0] = 1
# after[i]  = product of xs[i + 1:]      so after[n - 1] = 1
# out[i]    = before[i] * after[i]
def others_product(xs):
    n = len(xs)
    before = [1] * n
    for i in range(1, n):
        before[i] = before[i - 1] * xs[i - 1]
    after = [1] * n
    for i in range(n - 2, -1, -1):
        after[i] = after[i + 1] * xs[i + 1]
    out = [1] * n
    for i in range(n):
        out[i] = before[i] * after[i]
    return out
```

The product of no items is 1, the value that changes nothing when you multiply by it, as 0 is for a sum.

**Note:** here both lists are indexed by item: slot `i` holds what's on one side of item `i`. That's a choice.

If `after[i]` held the product of `xs[i:]`, indexed by boundary as `suffix` is in section 1, the list would need `n + 1` slots and the last line would read `before[i] * after[i + 1]`. Both are right. What has to agree is the line saying what a slot holds and the code that fills and reads it.""",
    S4: """\
The two side lists are only ever read once each, so they don't need to exist. Put the left side straight into `out`, then walk back from the right carrying the right side in one variable.

```python
# after the first loop: out[i] = product of xs[:i]       so out[0] = 1
# right = product of xs[i + 1:]                          so it starts at 1
# after the second loop: out[i] = product of xs[:i] * product of xs[i + 1:]
def product_except_self(xs):
    n = len(xs)
    out = [1] * n
    for i in range(1, n):
        out[i] = out[i - 1] * xs[i - 1]
    right = 1
    for i in range(n - 1, -1, -1):
        out[i] *= right
        right *= xs[i]
    return out
```

**Watch out!** In the second loop, `right` is read before `xs[i]` goes into it. Its line says it holds `xs[i + 1:]`, and `xs[i]` isn't in that stretch. Swap the two statements and every slot gets its own item back.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. `others_product` can also be written as one pass and an undo, if the pass carries more than one number: how many zeros there are, and the product of the items that aren't zero. Work out what each slot gets for no zeros, one zero and two.

2. Section 3 says that if `xs[i]` can't be taken out, it must never go in. What exactly was forced there, and what was a choice? Is there a version of this for max?

3. In `product_except_self`, the first loop starts at 1 and the second at `n - 1`. One of them could have been written the other way round (left side carried in a variable, right side stored in `out`). Would anything change besides the direction of the loops?"""

LISTS = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 9))],)"
SMALL = "lambda r: ([r.randint(-3, 3) for _ in range(r.randint(0, 7))],)"
TWO_PLUS = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(2, 9))],)"
NONZERO = "lambda r: ([r.choice([-3, -2, -1, 1, 2, 3]) for _ in range(r.randint(0, 7))],)"

PROD_REF = "lambda xs: [__import__('math').prod(xs[:i] + xs[i + 1:]) for i in range(len(xs))]"
MAX_REF = "lambda xs: [max(xs[:i] + xs[i + 1:]) for i in range(len(xs))]"

EXERCISES = {
    # ---------- 1. Values carried from the right ----------
    "sfx-build": Exercise(
        spec={"sig": "suffix_sums(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `suffix_sums(xs)`: a list `suffix` of length `len(xs) + 1` in which `suffix[i]` is the sum of `xs[i:]`. `[3, 1, 4]` gives `[8, 5, 4, 0]`.",
        how="Use the loop above. First, one line saying what `suffix[i]` holds and what the last slot is.",
        setup="",
        tests=f"""assert suffix_sums([3, 1, 4]) == [8, 5, 4, 0]

assert suffix_sums([5]) == [5, 0]

assert suffix_sums([-1, 1]) == [0, 1, 0]

assert suffix_sums([]) == [0]

assert unchanged(suffix_sums, [3, 1, 4]) == [8, 5, 4, 0]

against(suffix_sums, lambda xs: [sum(xs[i:]) for i in range(len(xs) + 1)], {LISTS})""",
        solution="""# suffix[i] = sum of xs[i:], for i from 0 to n      so suffix[n] = 0, and there are n + 1 slots
def suffix_sums(xs):
    n = len(xs)
    suffix = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suffix[i] = suffix[i + 1] + xs[i]
    return suffix""",
        pythonic="""from itertools import accumulate

def suffix_sums(xs):
    return list(accumulate(reversed(xs), initial=0))[::-1]""",
        notes="The Pythonic form runs the prefix sums over the reversed list and turns the result back around, which is the mirror image said in code.",
        contract="`suffix_sums(xs)` returns a list `s` of length `len(xs) + 1` in which `s[i]` is the sum of `xs[i:]`",
    ),
    "sfx-max": Exercise(
        spec={"sig": "suffix_max(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `suffix_max(xs)`: a new list the same length as `xs`, in which item `i` is the largest of `xs[i:]`. `[3, 9, 2, 5]` gives `[9, 9, 5, 5]`, and an empty list gives `[]`.",
        how="Two things change: what's carried, and there is no extra slot, because the largest of no items isn't a number you'd want to hand back. First, one line for `out[i]` and one for the value you carry.",
        setup="",
        tests=f"""assert suffix_max([3, 9, 2, 5]) == [9, 9, 5, 5]

assert suffix_max([1, 2, 3]) == [3, 3, 3]

assert suffix_max([3, 2, 1]) == [3, 2, 1]

assert suffix_max([-4, -9]) == [-4, -9]

assert suffix_max([7]) == [7]

assert suffix_max([]) == []

assert unchanged(suffix_max, [1, 5, 2]) == [5, 5, 2]

against(suffix_max, lambda xs: [max(xs[i:]) for i in range(len(xs))], {LISTS})""",
        solution="""# out[i] = largest of xs[i:], for i from 0 to n - 1 (the empty stretch gets no slot)
# best   = largest of the items to the right of i; -inf while there are none
def suffix_max(xs):
    n = len(xs)
    out = [0] * n
    best = float("-inf")
    for i in range(n - 1, -1, -1):
        if xs[i] > best:
            best = xs[i]
        out[i] = best
    return out""",
        pythonic="""from itertools import accumulate

def suffix_max(xs):
    return list(accumulate(reversed(xs), max))[::-1]""",
        notes="`-inf` is the honest start for a max over nothing, and it never reaches `out`, because every slot is written after its own item has been compared.",
    ),
    "sfx-leaders": Exercise(
        spec={"sig": "count_leaders(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="An item is a leader if it's strictly larger than everything after it; the last item always is. Write `count_leaders(xs)`, how many leaders `xs` has: `count_leaders([5, 3, 4, 1])` is `3` (5, 4 and 1). Build no list: keep only a carried value and a count.",
        how="One thing changes: no list is built. First, one line for the carried value and one for the count.",
        setup="",
        tests=f"""assert count_leaders([5, 3, 4, 1]) == 3

assert count_leaders([1, 2, 3]) == 1

assert count_leaders([3, 2, 1]) == 3

assert count_leaders([2, 2]) == 1

assert count_leaders([-1, -5]) == 2

assert count_leaders([4]) == 1

assert count_leaders([]) == 0

against(count_leaders, lambda xs: sum(all(xs[i] > y for y in xs[i + 1:]) for i in range(len(xs))), {LISTS})""",
        solution="""# best = largest of xs[i + 1:]; -inf while that's empty
# n    = how many leaders are in xs[i + 1:]
def count_leaders(xs):
    best = float("-inf")
    n = 0
    for i in range(len(xs) - 1, -1, -1):
        if xs[i] > best:
            best = xs[i]
            n += 1
    return n""",
        notes="It's `records`, the running-max count, read from the other end: a leader is a record of the reversed list. The strict `>` is why only the last of two equal items counts.",
    ),
    # ---------- 2. Take it back out ----------
    "exc-sum": Exercise(
        spec={"sig": "others_sum(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S2,
        prompt="Write `others_sum(xs)`: a new list in which item `i` is the sum of every item of `xs` except `xs[i]`. `[1, 2, 3]` gives `[5, 4, 3]`. No loop inside a loop.",
        how="Use the loops above. First, one line for `total` and one for `out[i]`.",
        setup="",
        tests=f"""assert others_sum([1, 2, 3]) == [5, 4, 3]

assert others_sum([4, 4]) == [4, 4]

assert others_sum([7]) == [0]

assert others_sum([]) == []

assert others_sum([-1, 0, 1]) == [1, 0, -1]

assert unchanged(others_sum, [1, 2, 3]) == [5, 4, 3]

against(others_sum, lambda xs: [sum(xs[:i] + xs[i + 1:]) for i in range(len(xs))], {LISTS})""",
        solution="""# total  = sum of every item
# out[i] = total - xs[i]: the sum without xs[i], because subtracting takes exactly that item back out
def others_sum(xs):
    total = 0
    for x in xs:
        total += x
    out = []
    for x in xs:
        out.append(total - x)
    return out""",
        pythonic="""def others_sum(xs):
    total = sum(xs)
    return [total - x for x in xs]""",
        notes="Item `i` is the total minus `xs[i]`: one pass for the total, one to subtract. A one-item list gives `[0]`: the total is that item, and taking it back out leaves the sum of nothing.",
    ),
    "exc-product-nonzero": Exercise(
        spec={"sig": "others_product_nonzero(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "xs[i] != 0"]},
        rating=2,
        section=S2,
        prompt="Write `others_product_nonzero(xs)`: a new list in which item `i` is the product of every item except `xs[i]`. `[1, 2, 3, 4]` gives `[24, 12, 8, 6]`. Use `//`.",
        how="One thing changes from `others_sum`: the operation. First, one line for `total` and one for `out[i]`. The second one now needs something from the contract, and it should say why `//` is exact.",
        setup="",
        tests=f"""assert others_product_nonzero([1, 2, 3, 4]) == [24, 12, 8, 6]

assert others_product_nonzero([-2, 3]) == [3, -2]

assert others_product_nonzero([5, 5]) == [5, 5]

assert others_product_nonzero([7]) == [1]

assert others_product_nonzero([]) == []

assert unchanged(others_product_nonzero, [1, 2, 3]) == [6, 3, 2]

against(others_product_nonzero, {PROD_REF}, {NONZERO})""",
        solution="""# total  = product of every item; starts from 1
# out[i] = total // xs[i]: xs[i] is never 0 (the contract), and total is a multiple of it, so // is exact
def others_product_nonzero(xs):
    total = 1
    for x in xs:
        total *= x
    out = []
    for x in xs:
        out.append(total // x)
    return out""",
        pythonic="""from math import prod

def others_product_nonzero(xs):
    total = prod(xs)
    return [total // x for x in xs]""",
        notes="For `+`, the line for `out[i]` was true of every number. For `*`, it's true only because the contract rules out 0. Take that promise away and the line is false, which is where the version with both sides starts.",
    ),
    # ---------- 3. Never put it in ----------
    "exc-product": Exercise(
        spec={"sig": "others_product(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=3,
        section=S3,
        prompt="Write `others_product(xs)`: a new list in which item `i` is the product of every item except `xs[i]`. Any item may be 0: `[1, 2, 3, 4]` gives `[24, 12, 8, 6]`, and `[0, 2, 3]` gives `[6, 0, 0]`. No division, and no loop inside a loop.",
        how="First, one line each for the two side lists and for `out[i]`: what a slot holds and where it starts. Use whichever convention you like.",
        setup="",
        tests=f"""assert others_product([1, 2, 3, 4]) == [24, 12, 8, 6]

assert others_product([0, 2, 3]) == [6, 0, 0]

assert others_product([0, 0, 5]) == [0, 0, 0]

assert others_product([-2, 3]) == [3, -2]

assert others_product([7]) == [1]

assert others_product([]) == []

assert unchanged(others_product, [1, 2, 3]) == [6, 3, 2]

against(others_product, {PROD_REF}, {SMALL})""",
        solution="""# before[i] = product of xs[:i]          so before[0] = 1
# after[i]  = product of xs[i + 1:]      so after[n - 1] = 1
# out[i]    = before[i] * after[i]
def others_product(xs):
    n = len(xs)
    before = [1] * n
    for i in range(1, n):
        before[i] = before[i - 1] * xs[i - 1]
    after = [1] * n
    for i in range(n - 2, -1, -1):
        after[i] = after[i + 1] * xs[i + 1]
    out = [1] * n
    for i in range(n):
        out[i] = before[i] * after[i]
    return out""",
        notes="Item `i` is the product of `xs[:i]` times the product of `xs[i + 1:]`; building both sides means a 0 never has to be divided out. A one-item list gives `[1]`: both stretches are empty, each side list holds a single 1, and that works without a special case.",
    ),
    "exc-max": Exercise(
        spec={"sig": "others_max(xs: list[int]) -> list[int]", "where": ["2 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=3,
        section=S3,
        prompt="Write `others_max(xs)`: a new list in which item `i` is the largest of the other items. `[3, 9, 2]` gives `[9, 3, 9]`. `max(a, b)` on two numbers is fine; `max()` on a list or slice isn't. No loop inside a loop.",
        how="One thing changes from `others_product`: the operation, and with it what stands for an empty side. First, the same three lines. One of them has to say why the contract asks for two items.",
        setup="",
        tests=f"""assert others_max([3, 9, 2]) == [9, 3, 9]

assert others_max([5, 5]) == [5, 5]

assert others_max([1, 2]) == [2, 1]

assert others_max([-3, -1, -2]) == [-1, -2, -1]

assert others_max([4, 1, 4, 0]) == [4, 4, 4, 4]

assert unchanged(others_max, [3, 9, 2]) == [9, 3, 9]

against(others_max, {MAX_REF}, {TWO_PLUS})""",
        solution="""# before[i] = largest of xs[:i]; -inf when that's empty
# after[i]  = largest of xs[i + 1:]; -inf when that's empty
# out[i]    = max(before[i], after[i]); with two or more items the two sides are never both empty
def others_max(xs):
    n = len(xs)
    before = [float("-inf")] * n
    for i in range(1, n):
        before[i] = max(before[i - 1], xs[i - 1])
    after = [float("-inf")] * n
    for i in range(n - 2, -1, -1):
        after[i] = max(after[i + 1], xs[i + 1])
    out = [0] * n
    for i in range(n):
        out[i] = max(before[i], after[i])
    return out""",
        notes="Item `i` is the larger of the max of `xs[:i]` and the max of `xs[i + 1:]`, with `-inf` for an empty side. `[5, 5]` is the case to keep in mind: the other item can equal the one left out.",
    ),
    # ---------- 4. One output list, two passes ----------
    "two-product": Exercise(
        spec={"sig": "product_except_self(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=4,
        section=S4,
        prompt="Write `product_except_self(xs)`: the same result as `others_product`, with one output list, one carried value, no side lists and no division.",
        how="Use the two loops above. First, one line for what `out[i]` holds between the two loops and one for the carried value.",
        setup="",
        tests=f"""assert product_except_self([1, 2, 3, 4]) == [24, 12, 8, 6]

assert product_except_self([0, 2, 3]) == [6, 0, 0]

assert product_except_self([0, 0, 5]) == [0, 0, 0]

assert product_except_self([-2, 3]) == [3, -2]

assert product_except_self([7]) == [1]

assert product_except_self([]) == []

assert unchanged(product_except_self, [1, 2, 3]) == [6, 3, 2]

against(product_except_self, {PROD_REF}, {SMALL})""",
        solution="""# after the first loop: out[i] = product of xs[:i]       so out[0] = 1
# right = product of xs[i + 1:]                          so it starts at 1
# after the second loop: out[i] = product of xs[:i] * product of xs[i + 1:]
def product_except_self(xs):
    n = len(xs)
    out = [1] * n
    for i in range(1, n):
        out[i] = out[i - 1] * xs[i - 1]
    right = 1
    for i in range(n - 1, -1, -1):
        out[i] *= right
        right *= xs[i]
    return out""",
        notes="**Watch out!** The first loop reads `xs[i - 1]`, not `xs[i]`. Slot `i` holds the product of `xs[:i]`, and `xs[i]` isn't in that stretch.",
    ),
    "two-max": Exercise(
        spec={"sig": "others_max_lean(xs: list[int]) -> list[int]", "where": ["2 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=4,
        section=S4,
        prompt="Write `others_max_lean(xs)`: the same result as `others_max`, with one output list and one carried value. `max(a, b)` on two numbers is fine.",
        how="One thing changes from `product_except_self`: the operation, and with it what stands for an empty side. First, one line for what `out[i]` holds between the two loops and one for the carried value.",
        setup="",
        tests=f"""assert others_max_lean([3, 9, 2]) == [9, 3, 9]

assert others_max_lean([5, 5]) == [5, 5]

assert others_max_lean([1, 2]) == [2, 1]

assert others_max_lean([-3, -1, -2]) == [-1, -2, -1]

assert others_max_lean([4, 1, 4, 0]) == [4, 4, 4, 4]

assert unchanged(others_max_lean, [3, 9, 2]) == [9, 3, 9]

against(others_max_lean, {MAX_REF}, {TWO_PLUS})""",
        solution="""# after the first loop: out[i] = largest of xs[:i]; -inf for i = 0
# right = largest of xs[i + 1:]; -inf while that's empty
# after the second loop: out[i] = max of the two; with two or more items, never -inf
def others_max_lean(xs):
    n = len(xs)
    out = [float("-inf")] * n
    for i in range(1, n):
        out[i] = max(out[i - 1], xs[i - 1])
    right = float("-inf")
    for i in range(n - 1, -1, -1):
        out[i] = max(out[i], right)
        right = max(right, xs[i])
    return out""",
        notes="The shape is `product_except_self` with `max` for `*` and `-inf` for 1. The two loops lean on two things about `*`: a value that changes nothing, and that a product can be built one item at a time from either end. Any operation with both fits the same two loops.",
    ),
    "two-diff": Exercise(
        spec={"sig": "left_minus_right(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=4,
        section=S4,
        prompt="Write `left_minus_right(xs)`: a new list in which item `i` is the sum of the items before `xs[i]` minus the sum of the items after it. `[10, 4, 8, 3]` gives `[-15, -1, 11, 22]`. One output list, one carried value.",
        how="One thing changes: the two sides aren't combined with the operation that built them. First, one line for what `out[i]` holds between the two loops and one for the carried value.",
        setup="",
        tests=f"""assert left_minus_right([10, 4, 8, 3]) == [-15, -1, 11, 22]

assert left_minus_right([1, 1]) == [-1, 1]

assert left_minus_right([5]) == [0]

assert left_minus_right([]) == []

assert left_minus_right([0, 0, 0]) == [0, 0, 0]

assert unchanged(left_minus_right, [1, 2, 3]) == [-5, -2, 3]

against(left_minus_right, lambda xs: [sum(xs[:i]) - sum(xs[i + 1:]) for i in range(len(xs))], {LISTS})""",
        solution="""# after the first loop: out[i] = sum of xs[:i]           so out[0] = 0
# right = sum of xs[i + 1:]                              so it starts at 0
# after the second loop: out[i] = (sum of xs[:i]) - (sum of xs[i + 1:])
def left_minus_right(xs):
    n = len(xs)
    out = [0] * n
    for i in range(1, n):
        out[i] = out[i - 1] + xs[i - 1]
    right = 0
    for i in range(n - 1, -1, -1):
        out[i] -= right
        right += xs[i]
    return out""",
        notes="Each side is still built by adding; only the combining step is a subtraction. Keeping those two operations apart in your head is the point of this rep.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("suffix-values", "undo-total", "except-self", "two-pass-fill")
