"""Notebook 02: while loops. Source of truth for 02-while-loops.ipynb
(regenerate with: python tools/dsa_sync.py arrays/02-while-loops.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 2: while loops"

INTRO = """\
Six atoms: the manual-index `while` loop, advancing while a condition holds, moving left while it holds (two ways), a loop that jumps (run-length), and invariants as asserts. Each section shows the syntax once, then asks for it again without the cue, changing one thing each time.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When something fails, look at the failing input and ask which atom you misused or skipped."""

S1, S2, S3, S4, S5, S6 = ("1. The manual-index while loop", "2. Advance while a condition holds",
                          "3. Move left, testing the current item", "4. Move left, peeking at the item before",
                          "5. A loop that jumps: run-length", "6. Invariants as asserts")

SECTIONS = {
    S1: """\
A `for` loop moves the index for you. A `while` loop makes you do it: set it up, test it, move it.

```python
i = 0
while i < len(xs):
    ...  # use xs[i]
    i += 1
```

Forget the `i += 1` and the loop never ends; the check will say it took too long. A fixed step or a plain scan fits `for` just as well; `while` earns its place when the loop stops on a condition, or when the step changes as you go (you'll see that in section 5).""",
    S2: """\
Often you stand at index `i` and need to skip past everything that belongs together: a run of equal values, a stretch of spaces. Start a second index at `i` and move it while the condition holds.

```python
j = i
while j < len(xs) and xs[j] == xs[i]:
    j += 1
# j is now the first index that doesn't belong
```

When it stops, `j` is one past the end of the stretch, so the stretch is `xs[i:j]` and its length is `j - i`.""",
    S3: """\
Section 2's loop, mirrored: test the item you're standing on, and move left while it still belongs.

```python
j = i
while j >= 0 and xs[j] == xs[i]:
    j -= 1
# j is now one *before* the stretch (or -1)
```

The bounds check is `j >= 0` (the same as `j > -1`), because `xs[j]` must exist. Like section 2, `j` stops one past the stretch, and moving left that means one before it, so the stretch is `xs[j + 1:i + 1]`.""",
    S4: """\
Often you'd rather land *on* the start of the stretch. Then peek at the item before instead of the one you're on.

```python
j = i
while j > 0 and xs[j - 1] == xs[i]:
    j -= 1
# j is now the first index of the stretch
```

Two things change from section 3: you test `xs[j - 1]`, so the bounds check is `j > 0` (`xs[j - 1]` must exist), and `j` stops *on* the stretch's first index, not one before it.

Starting from the end, the two forms start in different places. Testing the current item, `j` points *at* an item, so it starts at the last one, `len(xs) - 1`. Peeking, `j` is a boundary (everything from `j` on belongs to the stretch), so it starts just past the end, `len(xs)`, where `xs[len(xs):]` is empty and that claim is trivially true.""",
    S5: """\
Put advance-while inside an outer loop, and the outer loop can jump: instead of `i += 1`, set `i` to the end of the run you just found.

```python
i = 0
while i < len(xs):
    j = run_end(xs, i)   # xs[i:j] is one run
    ...                  # use the run
    i = j
```

Each index is still visited once, so it's O(n), not O(n²).""",
    S6: """\
An invariant is one line saying what's true at the top of every pass through the loop. Write it as an `assert` right after the `while` line; if the loop is right, it never fires.

```python
t, i = 0, 0
while i < len(xs):
    assert t == sum(xs[:i])   # t is the sum of everything before i
    t += xs[i]
    i += 1
```

When a loop goes wrong, the invariant is usually the thing you were unsure of. The checks test values only, so the assert is for you.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. When would you choose a `while` over a `for`, and when is that the wrong call?
2. What does writing the invariant down buy you when a loop is wrong?"""

INTS = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 12))],)"
NONEMPTY = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(1, 12))],)"
RUNS = "lambda r: ([r.randint(0, 2) for _ in range(r.randint(0, 12))],)"
AT = "lambda r: (xs := [r.randint(0, 2) for _ in range(r.randint(1, 12))], r.randrange(len(xs)))"

EXERCISES = {
    # ---------- 1. The manual-index while loop ----------
    "while-total": Exercise(
        spec={"sig": "total(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 20", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `total(xs)`, the sum of `xs`. No `for`, no `sum()`.",
        how="Use the loop above: `i = 0`, `while i < len(xs):`, add `xs[i]`, then `i += 1`.",
        setup="",
        tests=f"""assert total([3, 1, 4]) == 8

assert total([]) == 0

assert total([5]) == 5

against(total, sum, {INTS})""",
        solution="""def total(xs):
    t = 0
    i = 0
    while i < len(xs):
        t += xs[i]
        i += 1
    return t""",
        pythonic="""def total(xs):
    return sum(xs)""",
        notes="The Pythonic form breaks this exercise's rule on purpose: in real code it's just `sum(xs)`. These first reps are practice for the shape: set up, test, move.",
    ),
    "while-step": Exercise(
        spec={"sig": "sum_every_third(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 20", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `sum_every_third(xs)`: the sum of `xs[0]`, `xs[3]`, `xs[6]`, and so on.",
        setup="",
        tests=f"""assert sum_every_third([1, 2, 3, 4, 5, 6, 7]) == 12

assert sum_every_third([]) == 0

assert sum_every_third([5]) == 5

assert sum_every_third([1, 2]) == 1

against(sum_every_third, lambda xs: sum(xs[::3]), {INTS})""",
        solution="""def sum_every_third(xs):
    t = 0
    i = 0
    while i < len(xs):
        t += xs[i]
        i += 3
    return t""",
        pythonic="""def sum_every_third(xs):
    return sum(xs[::3])""",
        notes="The step is the only change. With `for`, it's `range(0, len(xs), 3)`; with a slice, `xs[::3]`.",
    ),
    "while-stop": Exercise(
        spec={"sig": "first_negative(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 20", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `first_negative(xs)`: the index of the first negative number, or `-1` if there isn't one.",
        how="Put the stopping test in the loop's condition, not in an `if` inside it.",
        setup="",
        tests="""assert first_negative([3, -1, -2]) == 1

assert first_negative([-5]) == 0

assert first_negative([1, 2]) == -1

assert first_negative([]) == -1

against(first_negative, lambda xs: next((i for i, x in enumerate(xs) if x < 0), -1), """ + INTS + ")",
        solution="""def first_negative(xs):
    i = 0
    while i < len(xs) and xs[i] >= 0:
        i += 1
    return i if i < len(xs) else -1""",
        pythonic="""def first_negative(xs):
    return next((i for i, x in enumerate(xs) if x < 0), -1)""",
        notes="The bounds test comes first: `and` stops at the first `False`, so `xs[i]` is never read past the end.",
    ),
    "while-two-lists": Exercise(
        spec={"sig": "matches(a: list[int], b: list[int]) -> int", "where": ["0 <= len(a) <= 10", "0 <= a[i] <= 10", "0 <= len(b) <= 10", "0 <= b[i] <= 10"]},
        rating=2,
        section=S1,
        prompt="Write `matches(a, b)`: how many positions `i` have `a[i] == b[i]`, comparing only as far as the shorter list goes.",
        setup="",
        tests="""assert matches([1, 2, 3], [1, 0, 3, 4]) == 2

assert matches([], [1]) == 0

assert matches([7], [7]) == 1

assert matches([1], []) == 0

against(matches, lambda a, b: sum(x == y for x, y in zip(a, b)), lambda r: ([r.randint(0, 2) for _ in range(r.randint(0, 8))], [r.randint(0, 2) for _ in range(r.randint(0, 8))]))""",
        solution="""def matches(a, b):
    n = 0
    i = 0
    while i < len(a) and i < len(b):
        if a[i] == b[i]:
            n += 1
        i += 1
    return n""",
        pythonic="""def matches(a, b):
    return sum(x == y for x, y in zip(a, b))""",
        notes="Two bounds, one condition. `zip` does the same: it stops at the shorter list.",
    ),
    # ---------- 2. Advance while a condition holds ----------
    "run-end": Exercise(
        spec={"sig": "run_end(xs: list[int], i: int) -> int", "where": ["1 <= len(xs) <= 20", {"text": "0 <= xs[k] <= 10", "check": "all(0 <= v <= 10 for v in xs)"}, "0 <= i < len(xs)"]},
        rating=2,
        section=S2,
        prompt="Write `run_end(xs, i)`: the first index `j` at or after `i` where `xs[j] != xs[i]`, or `len(xs)` if the run goes to the end.",
        how="Use the loop above.",
        setup="",
        tests=f"""assert run_end([1, 1, 2, 2, 2, 3], 0) == 2

assert run_end([1, 1, 2, 2, 2, 3], 2) == 5

assert run_end([1, 1, 2, 2, 2, 3], 5) == 6

assert run_end([4], 0) == 1

assert run_end([5, 5, 5], 1) == 3

against(run_end, lambda xs, i: next((j for j in range(i, len(xs)) if xs[j] != xs[i]), len(xs)), {AT})""",
        solution="""# j: xs[i:j] is all equal to xs[i]; starts at i
def run_end(xs, i):
    j = i
    while j < len(xs) and xs[j] == xs[i]:
        j += 1
    return j""",
        notes="No clean one-liner: it's a scan that stops. This loop is the whole atom, and the next two are built on it.",
        contract="`run_end(xs, i)` returns the first index past the run of equal values that starts at `i` (`len(xs)` if the run reaches the end), so that run is `xs[i:run_end(xs, i)]`",
    ),
    "skip-spaces": Exercise(
        spec={"sig": "next_word_start(s: str, i: int) -> int", "where": ["0 <= len(s) <= 10", {"text": "s holds letters and spaces", "check": "all(c == ' ' or c.isalpha() for c in s)"}, "0 <= i <= len(s)"]},
        rating=2,
        section=S2,
        prompt="Write `next_word_start(s, i)`: from index `i` of the string `s`, the index of the next character that isn't a space, or `len(s)` if there's none.",
        setup="",
        tests="""assert next_word_start("  hi", 0) == 2

assert next_word_start("a b", 1) == 2

assert next_word_start("x", 0) == 0

assert next_word_start("   ", 0) == 3

assert next_word_start("", 0) == 0

against(next_word_start, lambda s, i: next((j for j in range(i, len(s)) if s[j] != " "), len(s)), lambda r: (s := "".join(r.choice(" ab") for _ in range(r.randint(1, 10))), r.randrange(len(s))))""",
        solution="""def next_word_start(s, i):
    while i < len(s) and s[i] == " ":
        i += 1
    return i""",
        notes="The same atom on a string: the condition changes, the shape doesn't. Here `i` is a parameter, so the loop can move it directly.",
    ),
    "digits-end": Exercise(
        spec={"sig": "digits_end(s: str, i: int) -> int", "where": ["1 <= len(s) <= 10", "0 <= i < len(s)"]},
        rating=2,
        section=S2,
        prompt="Write `digits_end(s, i)`: from index `i` of the string `s`, the index just past the run of digits starting there (`i` itself if `s[i]` isn't a digit).",
        setup="",
        tests="""assert digits_end("ab123c", 2) == 5

assert digits_end("123", 0) == 3

assert digits_end("a1", 0) == 0

assert digits_end("x9", 1) == 2

against(digits_end, lambda s, i: next((j for j in range(i, len(s)) if not s[j].isdigit()), len(s)), lambda r: (s := "".join(r.choice("a12") for _ in range(r.randint(1, 10))), r.randrange(len(s))))""",
        solution="""def digits_end(s, i):
    j = i
    while j < len(s) and s[j].isdigit():
        j += 1
    return j""",
        notes="The same atom with a different test: `str.isdigit()` checks one character.",
    ),
    # ---------- 3. Move left, testing the current item ----------
    "last-nonspace": Exercise(
        spec={"sig": "last_nonspace(s: str) -> int", "where": ["0 <= len(s) <= 10", {"text": "s holds letters and spaces", "check": "all(c == ' ' or c.isalpha() for c in s)"}]},
        rating=2,
        section=S3,
        prompt="Write `last_nonspace(s)`: the index of the last character of `s` that isn't a space, or `-1` if there isn't one.",
        how="Start at `j = len(s) - 1` and use the loop above.",
        setup="",
        tests="""assert last_nonspace("hi  ") == 1

assert last_nonspace("a") == 0

assert last_nonspace("a   ") == 0

assert last_nonspace("   ") == -1

assert last_nonspace("") == -1

against(last_nonspace, lambda s: len(s.rstrip(" ")) - 1, lambda r: ("".join(r.choice(" ab") for _ in range(r.randint(0, 10))),))""",
        solution="""# j: s[j + 1:] is all spaces; starts at len(s) - 1
def last_nonspace(s):
    j = len(s) - 1
    while j >= 0 and s[j] == " ":
        j -= 1
    return j""",
        notes="When every character is a space, `j` walks off the front and stops at `-1`, which is exactly the answer.",
    ),
    "before-run": Exercise(
        spec={"sig": "before_run(xs: list[int], i: int) -> int", "where": ["1 <= len(xs) <= 20", {"text": "0 <= xs[k] <= 10", "check": "all(0 <= v <= 10 for v in xs)"}, "0 <= i < len(xs)"]},
        rating=2,
        section=S3,
        prompt="Write `before_run(xs, i)`. Position `i` sits in a run of equal values (`xs[i]` and its equal neighbors). Return the index just before that run, or `-1` if the run starts at index 0.",
        setup="",
        tests=f"""assert before_run([1, 1, 2, 2, 2, 3], 4) == 1

assert before_run([1, 1, 2, 2, 2, 3], 1) == -1

assert before_run([1, 1, 2, 2, 2, 3], 5) == 4

assert before_run([4], 0) == -1

against(before_run, lambda xs, i: next((j for j in range(i - 1, -1, -1) if xs[j] != xs[i]), -1), {AT})""",
        solution="""# j: xs[j + 1:i + 1] is all equal to xs[i]; starts at i
def before_run(xs, i):
    j = i
    while j >= 0 and xs[j] == xs[i]:
        j -= 1
    return j""",
        notes="`j` moves left while `xs[j]` equals `xs[i]`, so it stops just before the run, or at `-1`. The run is `xs[j + 1:i + 1]`.",
    ),
    "trailing-nines": Exercise(
        spec={"sig": "trailing_nines(digits: list[int]) -> int", "where": ["0 <= len(digits) <= 10", "0 <= digits[i] <= 9"]},
        rating=2,
        section=S3,
        prompt="`digits` is a number written as a list of digits, most significant first. Write `trailing_nines(digits)`, how many 9s it ends with.",
        setup="",
        tests="""assert trailing_nines([1, 2, 9, 9]) == 2

assert trailing_nines([9, 9, 9]) == 3

assert trailing_nines([9, 1]) == 0

assert trailing_nines([]) == 0

against(trailing_nines, lambda d: len(d) - len("".join(map(str, d)).rstrip("9")), lambda r: ([r.choice([1, 9, 9]) for _ in range(r.randint(0, 8))],))""",
        solution="""# j: digits[j + 1:] is all 9s; starts at len(digits) - 1
def trailing_nines(digits):
    j = len(digits) - 1
    while j >= 0 and digits[j] == 9:
        j -= 1
    return len(digits) - 1 - j""",
        notes="The answer comes from where `j` stopped: everything after `j` is a 9. This loop is the heart of adding one to a number stored as digits.",
    ),
    # ---------- 4. Move left, peeking at the item before ----------
    "run-start": Exercise(
        spec={"sig": "run_start(xs: list[int], i: int) -> int", "where": ["1 <= len(xs) <= 20", {"text": "0 <= xs[k] <= 10", "check": "all(0 <= v <= 10 for v in xs)"}, "0 <= i < len(xs)"]},
        rating=2,
        section=S4,
        prompt="Write `run_start(xs, i)`: the index where the run of equal values at position `i` begins (the smallest index in that run).",
        how="Use the loop above.",
        setup="",
        tests=f"""assert run_start([1, 1, 2, 2, 2, 3], 4) == 2

assert run_start([1, 1, 2, 2, 2, 3], 1) == 0

assert run_start([1, 1, 2, 2, 2, 3], 5) == 5

assert run_start([4], 0) == 0

against(run_start, lambda xs, i: next((j + 1 for j in range(i - 1, -1, -1) if xs[j] != xs[i]), 0), {AT})""",
        solution="""# j: xs[j:i + 1] is all equal to xs[i]; starts at i
def run_start(xs, i):
    j = i
    while j > 0 and xs[j - 1] == xs[i]:
        j -= 1
    return j""",
        notes="Peeking at `xs[j - 1]` keeps `j` inside the run, so the loop stops with `j` on its first index, and `j` is the answer with no `+ 1`.",
    ),
    "word-start": Exercise(
        spec={"sig": "word_start(s: str, i: int) -> int", "where": ["1 <= len(s) <= 20", {"text": "s holds letters and spaces", "check": "all(c == ' ' or c.isalpha() for c in s)"}, "0 <= i < len(s)", {"text": "s[i] != ' '", "check": "s[i:i + 1] != ' '"}]},
        rating=2,
        section=S4,
        prompt="Write `word_start(s, i)`. Words are separated by spaces. Return the index where the word holding `s[i]` begins.",
        setup="",
        tests="""assert word_start("hello world", 8) == 6

assert word_start("hello world", 0) == 0

assert word_start("hi", 1) == 0

assert word_start("a b", 2) == 2

against(word_start, lambda s, i: next((j + 1 for j in range(i - 1, -1, -1) if s[j] == " "), 0), lambda r: (s := "".join(r.choice(" ab") for _ in range(r.randint(0, 10))) + "a", r.choice([k for k, c in enumerate(s) if c != " "])))""",
        solution="""# j: s[j:i + 1] has no spaces; starts at i
def word_start(s, i):
    j = i
    while j > 0 and s[j - 1] != " ":
        j -= 1
    return j""",
        notes="The same shape; the test is now \"the character before isn't a space\" instead of \"equals `s[i]`\".",
    ),
    "trimmed-length": Exercise(
        spec={"sig": "trimmed_length(s: str) -> int", "where": ["0 <= len(s) <= 10", {"text": "s holds letters and spaces", "check": "all(c == ' ' or c.isalpha() for c in s)"}]},
        rating=2,
        section=S4,
        prompt="Write `trimmed_length(s)`, the length of `s` without its trailing spaces. Don't use `rstrip()`.",
        setup="",
        tests="""assert trimmed_length("hi  ") == 2

assert trimmed_length("hi") == 2

assert trimmed_length(" a b ") == 4

assert trimmed_length("   ") == 0

assert trimmed_length("") == 0

against(trimmed_length, lambda s: len(s.rstrip(" ")), lambda r: ("".join(r.choice(" ab") for _ in range(r.randint(0, 10))),))""",
        solution="""# j: s[j:] is all spaces; starts at len(s)
def trimmed_length(s):
    j = len(s)
    while j > 0 and s[j - 1] == " ":
        j -= 1
    return j""",
        pythonic="""def trimmed_length(s):
    return len(s.rstrip(" "))""",
        notes="Start at `len(s)`: the loop only ever reads `s[j - 1]`, so that's safe. The Pythonic form breaks this exercise's rule on purpose: in real code it's `len(s.rstrip(\" \"))`.",
    ),
    # ---------- 5. A loop that jumps: run-length ----------
    "count-runs": Exercise(
        spec={"sig": "count_runs(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 20", "0 <= xs[i] <= 10"]},
        rating=3,
        section=S5,
        requires=("run-end",),
        prompt="Write `count_runs(xs)`: how many runs of equal neighbors `xs` has. For `[1, 1, 2, 1]` that's 3.",
        how="Use the jumping loop above: `i = 0`, `while i < len(xs):`, count one, then `i = run_end(xs, i)`.",
        setup="",
        tests=f"""assert count_runs([1, 1, 2, 1]) == 3

assert count_runs([]) == 0

assert count_runs([7]) == 1

assert count_runs([2, 2, 2]) == 1

against(count_runs, lambda xs: sum(1 for i in range(len(xs)) if i == 0 or xs[i] != xs[i - 1]), {RUNS})""",
        solution="""def count_runs(xs):
    n = 0
    i = 0
    while i < len(xs):
        n += 1
        i = run_end(xs, i)
    return n""",
        pythonic="""from itertools import groupby

def count_runs(xs):
    return sum(1 for _ in groupby(xs))""",
        notes="Jumping `i` to `run_end(xs, i)` is the outer loop's whole step. Each index is visited once, so it's O(n), not O(n²). `groupby` yields one group per run.",
    ),
    "compress": Exercise(
        spec={"sig": "compress(xs: list[int]) -> list[tuple[int, int]]", "where": ["0 <= len(xs) <= 20", "0 <= xs[i] <= 10"]},
        rating=3,
        section=S5,
        requires=("run-end",),
        prompt="Write `compress(xs)`: a list of `(value, count)` pairs, one per run, in order. For `[4, 4, 4, 9, 4]` that's `[(4, 3), (9, 1), (4, 1)]`.",
        setup="",
        tests=f"""assert compress([4, 4, 4, 9, 4]) == [(4, 3), (9, 1), (4, 1)]

assert compress([]) == []

assert compress([1]) == [(1, 1)]

against(compress, lambda xs: [(k, len(list(g))) for k, g in __import__("itertools").groupby(xs)], {RUNS})""",
        solution="""def compress(xs):
    out = []
    i = 0
    while i < len(xs):
        j = run_end(xs, i)
        out.append((xs[i], j - i))
        i = j
    return out""",
        pythonic="""from itertools import groupby

def compress(xs):
    return [(k, len(list(g))) for k, g in groupby(xs)]""",
        notes="The run is `xs[i:j]`, so its length is `j - i`. This is run-length encoding.",
    ),
    "longest-run": Exercise(
        spec={"sig": "longest_run(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 20", "0 <= xs[i] <= 10"]},
        rating=3,
        section=S5,
        requires=("run-end",),
        prompt="Write `longest_run(xs)`: the length of the longest run, or 0 for an empty list.",
        setup="",
        tests=f"""assert longest_run([1, 1, 2, 2, 2, 3]) == 3

assert longest_run([]) == 0

assert longest_run([7]) == 1

against(longest_run, lambda xs: max((len(list(g)) for _, g in __import__("itertools").groupby(xs)), default=0), {RUNS})""",
        solution="""def longest_run(xs):
    best = 0
    i = 0
    while i < len(xs):
        j = run_end(xs, i)
        best = max(best, j - i)
        i = j
    return best""",
        pythonic="""from itertools import groupby

def longest_run(xs):
    return max((len(list(g)) for _, g in groupby(xs)), default=0)""",
        notes="Same jumping loop, different thing carried: a running max instead of a list. `best` starts at 0 so an empty list is right.",
    ),
    # ---------- 6. Invariants as asserts ----------
    "invariant-total": Exercise(
        spec={"sig": "total_checked(xs: list[int]) -> int", "where": ["0 <= len(xs) <= 20", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S6,
        prompt="Write `total_checked(xs)`: the sum of `xs` with a `while` loop, with its invariant as an `assert` at the top of the loop, `assert t == sum(xs[:i])`.",
        setup="",
        tests=f"""assert total_checked([3, 1, 4]) == 8

assert total_checked([]) == 0

against(total_checked, sum, {INTS})""",
        solution="""def total_checked(xs):
    t, i = 0, 0
    while i < len(xs):
        assert t == sum(xs[:i])
        t += xs[i]
        i += 1
    return t""",
        notes="The `assert` costs O(i) a pass, so this is O(n²). Keep it in here: the `assert` is the exercise. In real code, asserts like this check your reasoning while you write the loop, then come out once it's right.",
    ),
    "invariant-max": Exercise(
        spec={"sig": "max_so_far(xs: list[int]) -> int", "where": ["1 <= len(xs) <= 20", "-10 <= xs[i] <= 10"]},
        rating=2,
        section=S6,
        prompt="Write `max_so_far(xs)`: the largest value. Add the loop's invariant as an assert.",
        how="Start from `best = xs[0]` and loop over the rest.",
        setup="",
        tests=f"""assert max_so_far([3, 9, 2]) == 9

assert max_so_far([5]) == 5

assert max_so_far([-3, -1, -7]) == -1

against(max_so_far, max, {NONEMPTY})""",
        solution="""def max_so_far(xs):
    best = xs[0]
    i = 1
    while i < len(xs):
        assert best == max(xs[:i])
        if xs[i] > best:
            best = xs[i]
        i += 1
    return best""",
        pythonic="""def max_so_far(xs):
    return max(xs)""",
        notes="Starting from `xs[0]`, not 0, keeps all-negative lists right. Start from 0 and the invariant fires on the first pass.",
    ),
    "invariant-count": Exercise(
        spec={"sig": "count_below(xs: list[int], t: int) -> int", "where": ["0 <= len(xs) <= 20", "-10 <= xs[i] <= 10", "-10 <= t <= 10"]},
        rating=2,
        section=S6,
        prompt="Write `count_below(xs, t)`: how many values are below `t`, with a `while` loop and its invariant as an assert.",
        setup="",
        tests="""assert count_below([1, 5, 2], 3) == 2

assert count_below([], 0) == 0

assert count_below([3], 3) == 0

against(count_below, lambda xs, t: sum(x < t for x in xs), lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 12))], r.randint(-9, 9)))""",
        solution="""def count_below(xs, t):
    n, i = 0, 0
    while i < len(xs):
        assert n == sum(1 for x in xs[:i] if x < t)
        if xs[i] < t:
            n += 1
        i += 1
    return n""",
        pythonic="""def count_below(xs, t):
    return sum(x < t for x in xs)""",
        notes="The invariant names what `n` means: the count among `xs[:i]`. Write that first and the body follows.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("while-loop", "advance-while", "move-left-current", "move-left-peek", "run-length", "invariants")
