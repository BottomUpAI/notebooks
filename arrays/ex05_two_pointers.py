"""Notebook 05: two pointers from the ends. Source of truth for 05-two-pointers.ipynb
(regenerate with: python tools/dsa_sync.py arrays/05-two-pointers.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 5: two pointers from the ends"

INTRO = """\
Two pointers start at the ends and walk toward each other until they meet. One atom, and one composition built from it: in-place reversal, which is the same loop with a swap inside. A last section changes one property: each step moves only one end.

The meaning line is always about the closed range `[lo, hi]` between the pointers, the middle that isn't settled yet. Everything outside it is done. Write the meaning line and the three answers from 03 as comments before the code.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When a check fails, go back to your meaning line, not the symptom."""

S1, S2, S3 = ("1. Two pointers from the ends", "2. In-place reversal", "3. One end at a time")

SECTIONS = {
    S1: """\
`lo` starts at the first index and `hi` at the last. The closed range `[lo, hi]` is the middle still to look at; everything outside it is settled.

```python
def is_mirror(xs):
    lo, hi = 0, len(xs) - 1
    while lo < hi:        # meaning: every pair outside [lo, hi] matches
        if xs[lo] != xs[hi]:
            return False
        lo += 1
        hi -= 1
    return True
```

The three questions:

1. **Start.** Nothing is outside `[0, len(xs) - 1]`, so the meaning holds with nothing checked.
2. **Step.** `xs[lo]` and `xs[hi]` match, so moving both in keeps every pair outside matching.
3. **Exit.** `lo >= hi`: the middle has one item (`lo == hi`) or none (`lo == hi + 1`), and one item mirrors itself, so it's `True`.

The test is `lo < hi`, not `lo <= hi`, because a middle item has no partner. When the middle item matters, the exit answer says where it is.""",
    S2: """\
Reversal is the same loop with a swap inside: the outermost pair trades places, then both pointers move in.

```python
lo, hi = 0, len(xs) - 1
while lo < hi:            # meaning: outside [lo, hi], every item is in its final place
    xs[lo], xs[hi] = xs[hi], xs[lo]
    lo += 1
    hi -= 1
```

At the exit, the middle has one item or none, and one item is already where it belongs. Nothing is built: the list changes in place, and the function returns `None`.""",
    S3: """\
So far both ends moved every step. Here each step settles only one end, and a test decides which. The input is sorted, which is what makes dropping an end safe.

```python
def has_pair_sum(xs, t):  # xs is sorted
    lo, hi = 0, len(xs) - 1
    while lo < hi:        # meaning: no pair using an index outside [lo, hi] sums to t
        s = xs[lo] + xs[hi]
        if s == t:
            return True
        if s < t:
            lo += 1
        else:
            hi -= 1
    return False
```

The step is the interesting question. If `s < t`, then `xs[lo]` plus anything in `[lo, hi]` is at most `xs[lo] + xs[hi] < t`, so no pair with `lo` can work: `lo` is settled. If `s > t`, the same argument settles `hi`.

At the exit, fewer than two indices are left, so no pair is left either.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. In section 3, dropping an end for good is safe only because the list is sorted. Find an unsorted list where `has_pair_sum` gives the wrong answer, and say which step's reasoning broke.
2. `while lo < hi` or `while lo <= hi`: for each loop here, what does the middle item need, and how does the meaning line tell you?"""

BITS = "lambda r: ([r.randint(0, 1) for _ in range(r.randint(0, 7))],)"
LISTS = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 9))],)"
HALF = "lambda r: (xs := [r.randint(-9, 9) for _ in range(r.randint(0, 10))], lo := r.randint(0, len(xs)), r.randint(lo, len(xs)))"
SORTED = "lambda r: (sorted(r.randint(-9, 9) for _ in range(r.randint(0, 8))), r.randint(-12, 12))"
PAIRS = "(xs[i] + xs[j] for i in range(len(xs)) for j in range(i + 1, len(xs)))"

EXERCISES = {
    # ---------- 1. Two pointers from the ends ----------
    "ends-mirror": Exercise(
        spec={"sig": "is_mirror(xs: list[int]) -> bool", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `is_mirror(xs)`: whether `xs` reads the same forwards and backwards. No slicing.",
        how="Use the loop above. Meaning line and three answers first.",
        setup="",
        tests=f"""assert is_mirror([1, 2, 3, 2, 1]) is True

assert is_mirror([1, 2, 2, 1]) is True

assert is_mirror([1, 2, 3]) is False

assert is_mirror([7]) is True

assert is_mirror([]) is True

assert is_mirror([-1, 0, -1]) is True

assert unchanged(is_mirror, [1, 2, 1]) is True

against(is_mirror, lambda xs: xs == xs[::-1], {BITS})""",
        solution="""# meaning: every pair outside [lo, hi] matches
# start: lo, hi = 0, len(xs) - 1; nothing is outside, so nothing to check
# step: xs[lo] == xs[hi], so after lo += 1 and hi -= 1, every pair outside still matches
# exit: lo >= hi, so one item or none is left, and one item mirrors itself
def is_mirror(xs):
    lo, hi = 0, len(xs) - 1
    while lo < hi:
        if xs[lo] != xs[hi]:
            return False
        lo += 1
        hi -= 1
    return True""",
        pythonic="""def is_mirror(xs):
    return xs == xs[::-1]""",
        notes="The Pythonic form builds a reversed copy and compares all of it. Fine here; the loop is the atom, and it stops at the first mismatch.",
    ),
    "ends-depth": Exercise(
        spec={"sig": "mirror_depth(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `mirror_depth(xs)`: how many pairs match, counting from the outside in, before the first pair that doesn't. For `[1, 2, 3, 4, 1]` that's 1.",
        how="Meaning line and three answers first; the return comes from the exit answer.",
        setup="",
        tests=f"""assert mirror_depth([1, 2, 3, 4, 1]) == 1

assert mirror_depth([1, 2, 3, 2, 1]) == 2

assert mirror_depth([1, 2]) == 0

assert mirror_depth([5]) == 0

assert mirror_depth([]) == 0

assert mirror_depth([-2, 3, 4, -2]) == 1

against(mirror_depth, lambda xs: next((i for i in range(len(xs) // 2) if xs[i] != xs[-1 - i]), len(xs) // 2), {BITS})""",
        solution="""# meaning: every pair outside [lo, hi] matches, and there are lo of them
# start: lo, hi = 0, len(xs) - 1; no pairs outside, and lo is 0
# step: xs[lo] == xs[hi], so one more pair matches, and lo += 1 counts it
# exit: lo >= hi, or the pair at lo doesn't match; either way lo pairs matched first
def mirror_depth(xs):
    lo, hi = 0, len(xs) - 1
    while lo < hi and xs[lo] == xs[hi]:
        lo += 1
        hi -= 1
    return lo""",
        notes="The count is `lo` itself, because `lo` also counts the pairs outside. When every pair matches, `lo` stops at `len(xs) // 2` for odd and even lengths alike.",
    ),
    "ends-count": Exercise(
        spec={"sig": "count_mismatches(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `count_mismatches(xs)`: how many of the outside-in pairs don't match.",
        how="No early exit this time. Meaning line and three answers first.",
        setup="",
        tests=f"""assert count_mismatches([1, 2, 3, 4, 1]) == 1

assert count_mismatches([1, 2, 3, 4]) == 2

assert count_mismatches([1, 2, 1]) == 0

assert count_mismatches([]) == 0

assert count_mismatches([-1, 1]) == 1

against(count_mismatches, lambda xs: sum(xs[i] != xs[-1 - i] for i in range(len(xs) // 2)), {BITS})""",
        solution="""# meaning: n counts the pairs outside [lo, hi] that don't match
# start: lo, hi = 0, len(xs) - 1; no pairs outside, and n = 0
# step: count the pair at lo and hi if it differs, then move both in
# exit: lo >= hi, so every pair is outside, and n counts them all
def count_mismatches(xs):
    n = 0
    lo, hi = 0, len(xs) - 1
    while lo < hi:
        if xs[lo] != xs[hi]:
            n += 1
        lo += 1
        hi -= 1
    return n""",
        pythonic="""def count_mismatches(xs):
    return sum(xs[i] != xs[-1 - i] for i in range(len(xs) // 2))""",
        notes="The Pythonic form uses the mirror index `-1 - i` in place of `hi`, and `len(xs) // 2` as the number of pairs.",
    ),
    "ends-fold": Exercise(
        spec={"sig": "fold(xs: list[int]) -> list[int]", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `fold(xs)`: the sums of the outside-in pairs, outermost first, as a new list. If there's a middle item, it goes last, on its own. For `[1, 2, 3]` that's `[4, 2]`.",
        how="Meaning line and three answers first; the middle item is an exit question.",
        setup="",
        tests=f"""assert fold([1, 2, 3, 4]) == [5, 5]

assert fold([1, 2, 3]) == [4, 2]

assert fold([7]) == [7]

assert fold([]) == []

assert unchanged(fold, [1, 2, 3]) == [4, 2]

against(fold, lambda xs: [xs[i] + xs[-1 - i] for i in range(len(xs) // 2)] + xs[len(xs) // 2:len(xs) // 2 + len(xs) % 2], {LISTS})""",
        solution="""# meaning: out holds the sums of the pairs outside [lo, hi], outermost first
# start: lo, hi = 0, len(xs) - 1; no pairs outside, and out is empty
# step: append xs[lo] + xs[hi], then move both in
# exit: lo >= hi; if lo == hi, xs[lo] is the middle item, still unused
def fold(xs):
    out = []
    lo, hi = 0, len(xs) - 1
    while lo < hi:
        out.append(xs[lo] + xs[hi])
        lo += 1
        hi -= 1
    if lo == hi:
        out.append(xs[lo])
    return out""",
        notes="The `if` after the loop isn't a patch: the exit answer names the two cases, and only `lo == hi` leaves an item over.",
    ),
    # ---------- 2. In-place reversal ----------
    "rev-whole": Exercise(
        spec={"sig": "reverse_in_place(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S2,
        prompt="Write `reverse_in_place(xs)`: reverse `xs` in place. No slicing, no `reverse()`.",
        how="Use the loop above. Meaning line and three answers first.",
        setup="",
        tests=f"""xs = [1, 2, 3, 4]
reverse_in_place(xs)
assert xs == [4, 3, 2, 1]

xs = [1, 2, 3]
reverse_in_place(xs)
assert xs == [3, 2, 1]

xs = []
reverse_in_place(xs)
assert xs == []

assert reverse_in_place([1]) is None

against(lambda xs: (reverse_in_place(xs), xs), lambda xs: (None, xs[::-1]), {LISTS})""",
        solution="""# meaning: outside [lo, hi], every item is in its final place
# start: lo, hi = 0, len(xs) - 1; nothing is outside
# step: swap xs[lo] and xs[hi], which puts both in their final places, then move both in
# exit: lo >= hi, so one item or none is left, and one item is already in place
def reverse_in_place(xs):
    lo, hi = 0, len(xs) - 1
    while lo < hi:
        xs[lo], xs[hi] = xs[hi], xs[lo]
        lo += 1
        hi -= 1""",
        pythonic="""def reverse_in_place(xs):
    xs.reverse()""",
        notes="`xs[:] = xs[::-1]` also works in place. `xs = xs[::-1]` doesn't: it rebinds the name, and the caller's list is unchanged, the same trap as rebinding a parameter.",
    ),
    "rev-part": Exercise(
        spec={"sig": "reverse_part(xs: list[int], lo: int, hi: int) -> None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "0 <= lo <= hi <= len(xs)"], "in_place": ["xs"]},
        rating=2,
        section=S2,
        prompt="Write `reverse_part(xs, lo, hi)`: reverse the half-open stretch `xs[lo:hi]` in place, leaving the rest alone.",
        how="The pointers walk a closed range, so convert once, at the start. Meaning line and three answers first.",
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

against(lambda xs, lo, hi: (reverse_part(xs, lo, hi), xs), lambda xs, lo, hi: (None, xs[:lo] + xs[lo:hi][::-1] + xs[hi:]), {HALF})""",
        solution="""# meaning: inside xs[lo:hi], every item outside [i, j] is in its final place
# start: i, j = lo, hi - 1 (the half-open end becomes a closed one, once); nothing is outside
# step: swap xs[i] and xs[j], then move both in
# exit: i >= j, so one item or none is left
def reverse_part(xs, lo, hi):
    i, j = lo, hi - 1
    while i < j:
        xs[i], xs[j] = xs[j], xs[i]
        i += 1
        j -= 1""",
        pythonic="""def reverse_part(xs, lo, hi):
    xs[lo:hi] = xs[lo:hi][::-1]""",
        notes="The `- 1` appears once, where the half-open range you were given becomes the closed range the pointers walk. An empty stretch gives `i > j`, so the loop never runs.",
    ),
    "rev-fill": Exercise(
        spec={"sig": "mirror_fill(xs: list[int]) -> None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10"], "in_place": ["xs"]},
        rating=2,
        section=S2,
        prompt="Write `mirror_fill(xs)`: in place, copy each left item over its partner on the right, so `xs` reads the same both ways (`[1, 2, 3, 4]` becomes `[1, 2, 2, 1]`).",
        how="Meaning line and three answers first.",
        setup="",
        tests=f"""xs = [1, 2, 3, 4]
mirror_fill(xs)
assert xs == [1, 2, 2, 1]

xs = [1, 2, 3, 4, 5]
mirror_fill(xs)
assert xs == [1, 2, 3, 2, 1]

xs = []
mirror_fill(xs)
assert xs == []

assert mirror_fill([1]) is None

against(lambda xs: (mirror_fill(xs), xs), lambda xs: (None, xs[:(len(xs) + 1) // 2] + xs[:len(xs) // 2][::-1]), {LISTS})""",
        solution="""# meaning: every pair outside [lo, hi] matches, and the left items are unchanged
# start: lo, hi = 0, len(xs) - 1; nothing is outside
# step: copy xs[lo] onto xs[hi], so that pair matches, then move both in
# exit: lo >= hi, so one item or none is left, and a middle item stays as it is
def mirror_fill(xs):
    lo, hi = 0, len(xs) - 1
    while lo < hi:
        xs[hi] = xs[lo]
        lo += 1
        hi -= 1""",
        notes="Reversal with the swap replaced by a one-way copy: the loop is the same. No clean Pythonic form; the slice version needs the same index arithmetic the loop does.",
    ),
    # ---------- 3. One end at a time ----------
    "one-has-pair": Exercise(
        spec={"sig": "has_pair_sum(xs: list[int], t: int) -> bool", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "xs[i] <= xs[i + 1]", "-20 <= t <= 20"]},
        rating=3,
        section=S3,
        prompt="Write `has_pair_sum(xs, t)`: whether two items at different indices sum to `t`.",
        how="Use the loop above. Meaning line and three answers first, with the step answer for both branches.",
        setup="",
        tests=f"""assert has_pair_sum([1, 3, 4, 6], 7) is True

assert has_pair_sum([1, 3, 4, 6], 2) is False

assert has_pair_sum([2, 2], 4) is True

assert has_pair_sum([2], 4) is False

assert has_pair_sum([], 0) is False

against(has_pair_sum, lambda xs, t: any(s == t for s in {PAIRS}), {SORTED})""",
        solution="""# meaning: no pair using an index outside [lo, hi] sums to t
# start: lo, hi = 0, len(xs) - 1; nothing is outside
# step: if s < t, xs[lo] plus anything in [lo, hi] is at most s < t, so lo is settled: lo += 1
#       if s > t, xs[hi] plus anything in [lo, hi] is at least s > t, so hi is settled: hi -= 1
# exit: lo >= hi, so fewer than two indices are left, and no pair is either
def has_pair_sum(xs, t):
    lo, hi = 0, len(xs) - 1
    while lo < hi:
        s = xs[lo] + xs[hi]
        if s == t:
            return True
        if s < t:
            lo += 1
        else:
            hi -= 1
    return False""",
        notes="No clean Pythonic form: checking every pair is one line, but it's O(n²), and it throws away the sortedness that makes this O(n).",
    ),
    "one-best": Exercise(
        spec={"sig": "best_under(xs: list[int], t: int) -> int | None", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "xs[i] <= xs[i + 1]", "-20 <= t <= 20"]},
        rating=3,
        section=S3,
        prompt="Write `best_under(xs, t)`: the largest sum of two items at different indices that's at most `t`, or `None` if no pair qualifies.",
        how="Meaning line and three answers first; say why each branch settles its end.",
        setup="",
        tests=f"""assert best_under([1, 3, 4, 6], 8) == 7

assert best_under([1, 3, 4, 6], 7) == 7

assert best_under([1, 3, 4, 6], 3) is None

assert best_under([5], 9) is None

against(best_under, lambda xs, t: max((s for s in {PAIRS} if s <= t), default=None), {SORTED})""",
        solution="""# meaning: best is the largest qualifying sum among pairs using an index outside [lo, hi] (None if none)
# start: lo, hi = 0, len(xs) - 1; nothing is outside, and best is None
# step: if s <= t, xs[hi] is lo's largest partner left, so s is lo's best: keep the larger, lo += 1
#       if s > t, xs[hi] plus anything in [lo, hi] is at least s > t: hi -= 1
# exit: lo >= hi, so no pair is left, and best covers them all
def best_under(xs, t):
    best = None
    lo, hi = 0, len(xs) - 1
    while lo < hi:
        s = xs[lo] + xs[hi]
        if s <= t:
            if best is None or s > best:
                best = s
            lo += 1
        else:
            hi -= 1
    return best""",
        notes="The pointers move as in the pair-sum search; what changes is what the step carries. The `s <= t` branch settles `lo` because nothing larger than `xs[hi]` is left for it.",
    ),
    "one-count": Exercise(
        spec={"sig": "count_pairs_under(xs: list[int], t: int) -> int", "where": ["0 <= len(xs) <= 10", "-10 <= xs[i] <= 10", "xs[i] <= xs[i + 1]", "-20 <= t <= 20"]},
        rating=3,
        section=S3,
        prompt="Write `count_pairs_under(xs, t)`: how many pairs of indices `i < j` with `xs[i] + xs[j] < t`.",
        how="When `xs[lo]` works with `xs[hi]`, how many partners does it work with? Meaning line and three answers first.",
        setup="",
        tests=f"""assert count_pairs_under([1, 2, 3, 4], 6) == 4

assert count_pairs_under([1, 2, 3, 4], 3) == 0

assert count_pairs_under([0, 0, 0], 1) == 3

assert count_pairs_under([], 5) == 0

against(count_pairs_under, lambda xs, t: sum(s < t for s in {PAIRS}), {SORTED})""",
        solution="""# meaning: n counts the qualifying pairs that use an index outside [lo, hi]
# start: lo, hi = 0, len(xs) - 1; nothing is outside, and n = 0
# step: if s < t, xs[lo] works with every index in (lo, hi], since none is bigger than xs[hi]:
#       that's hi - lo pairs, and lo is settled: lo += 1
#       otherwise xs[hi] plus anything in [lo, hi) is at least s >= t, so hi is settled: hi -= 1
# exit: lo >= hi, so no pair is left, and n counts them all
def count_pairs_under(xs, t):
    n = 0
    lo, hi = 0, len(xs) - 1
    while lo < hi:
        if xs[lo] + xs[hi] < t:
            n += hi - lo
            lo += 1
        else:
            hi -= 1
    return n""",
        notes="`hi - lo` is the length of the range (lo, hi], written [lo + 1, hi + 1): one subtraction, no `+ 1`. One step settles a whole batch of pairs, which is why this is O(n) and not O(n²).",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("two-pointers-ends", "in-place-reversal", "one-end-at-a-time")
