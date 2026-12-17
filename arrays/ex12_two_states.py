"""Notebook 12: two states in one cell (the Game of Life in place). Source of truth for
12-two-states.ipynb (regenerate with: python tools/dsa_sync.py arrays/12-two-states.ipynb).

Each section's first exercise shows the syntax; the reps after it don't,
and each changes one thing.
"""

from teach import Exercise

TITLE = "Arrays 12: two states in one cell (the Game of Life)"

INTRO = """\
The fourth trick notebook. The job: every cell of a list changes at the same moment, each by a rule that reads its neighbors as they are *now*, and the change has to happen in place. A row of live (1) and dead (0) cells is the small case. The Game of Life, on a grid, is the full one.

**Why the trick is sound.** A cell is 0 or 1, and a list slot can hold any whole number. So a slot can hold two things at once: the cell's state now and its state next, packed into one number as `old + 2 * new`. Adding 2 to a cell leaves `cell % 2` as it was.

That gives the invariant: **all through the marking pass, `cell % 2` is the cell's old state, for every cell, marked or not.** A neighbor read with `% 2` gives the same answer before and after it has been marked, so the order of the pass doesn't matter. A second pass replaces each cell with `cell // 2`, its new state.

Section 1 does the job the plain way, into a new list. Section 2 shows what breaks in place, and packs two numbers into one. Section 3 is the trick on a row.

Section 4 moves to a grid and its eight neighbors, the plain way. Section 5 is the Game of Life in place. Section 6 is a case where the trick doesn't apply.

**Before the code, say what each thing holds.** One comment line for each list, carried value or index your solution keeps: what it holds, which items it covers, and its starting value. Write them in your own words and your own convention. The Reference shows one convention, not the only one.

Write each answer in its `%%try` cell and run it: ✅ means the checks passed, and the closed **Reference** below holds the loop form (and a Pythonic one where it fits). When a check fails, go back to those lines before you touch an index: either a line is wrong, or the code doesn't do what the line says."""

S1, S2, S3, S4, S5, S6 = (
    "1. The next row, in a new list",
    "2. Two numbers in one cell",
    "3. The row in place",
    "4. A grid and its eight neighbors",
    "5. The Game of Life in place",
    "6. When the trick doesn't apply",
)

SECTIONS = {
    S1: """\
A **row** is a list of cells, each 1 (live) or 0 (dead). Every cell changes at once, by this rule: a cell is live next when exactly one of its two neighbors is live now. `[0, 1, 0, 0]` becomes `[1, 0, 1, 0]`.

The neighbors of cell `i` are cells `i - 1` and `i + 1`. An end cell has only one of them, and the missing one counts as dead.

```python
# i = the cell asked about; its neighbors are i - 1 and i + 1, each only if it is inside [0, n)
# count = how many of those neighbors are live; starts at 0
def live_neighbors(row, i):
    count = 0
    if i - 1 >= 0:
        count += row[i - 1]
    if i + 1 < len(row):
        count += row[i + 1]
    return count
```

**Watch out!** At `i == 0` there is no cell `i - 1`, but `row[-1]` is not an error in Python. It is the last cell. Without the test, the first cell would count the last one as its neighbor.

The plain way to make the next row is 07's preallocate and fill: a new list of `n` slots, and slot `i` gets cell `i`'s next state. Every count reads `row`, which never changes, so every count is of the row as it is now.""",
    S2: """\
Now do it in place, the first way that comes to mind: walk the row and overwrite each cell with its next state. `[0, 1, 0, 0]` should become `[1, 0, 1, 0]`, and this way it becomes `[1, 1, 1, 1]`.

Cell 0 is right. But cell 1 then counts cell 0, which already holds its *next* state, and the rule asks for its state now. Overwriting a cell destroys something a later cell still has to read.

The fix is to keep both states in the slot. A cell is 0 or 1, and the slot can hold any whole number, so store `old + 2 * new`:

- `0` is dead now, dead next
- `1` is live now, dead next
- `2` is dead now, live next
- `3` is live now, live next

```python
def packed(old, new):
    return old + 2 * new
```

Both states come back out with 04's arithmetic: `cell % 2` is the old state and `cell // 2` is the new one. A cell that hasn't been given a new state yet is just 0 or 1, and `cell % 2` is still its old state.""",
    S3: """\
With two states in a slot, the in-place version is two loops. The first **marks**: it adds 2 to each cell that will be live next. The second **finishes**: it replaces each cell with its new state.

```python
# all through the first loop, row[j] % 2 is cell j's old state, for every j, marked or not
# i = the cell being marked: row[:i] has been marked and row[i:] has not
def step_row(row):
    n = len(row)
    for i in range(n):
        count = 0
        if i - 1 >= 0:
            count += row[i - 1] % 2
        if i + 1 < n:
            count += row[i + 1] % 2
        if count == 1:
            row[i] += 2
    for i in range(n):
        row[i] //= 2
```

**Why it's sound.** Marking adds 2 or nothing, and neither changes `row[j] % 2`. So the first comment line is true before the loop and stays true after every pass. Each count is of old states only, whichever cells have been marked.

**Watch out!** Every read of a neighbor needs the `% 2`. Cell `i - 1` has been marked, so without it a marked cell counts as 2 or 3. Cell `i + 1` hasn't been marked, so the `% 2` changes nothing there, and it costs nothing to keep.

The finishing loop can't be folded into the first one. A cell can only be finished when no later cell needs its old state.""",
    S4: """\
A **grid** is a list of rows, all the same length. `grid[r]` is row `r`, and `grid[r][c]` is the cell in row `r` and column `c`. There are `len(grid)` rows and `len(grid[0])` columns, and the grids here have at least one of each.

A cell in a grid has up to eight neighbors: the cells that touch it, side to side or corner to corner. They are the 3-by-3 block centered on the cell, without the cell itself. A cell on an edge has fewer, and what is off the grid counts as dead.

```python
# (r, c) = the cell asked about
# rr, cc = the row and column of one cell of the 3-by-3 block centered on (r, c)
# count = the live cells read so far, leaving out (r, c) itself and anything off the grid; starts at 0
def around(grid, r, c):
    rows, cols = len(grid), len(grid[0])
    count = 0
    for rr in range(r - 1, r + 2):
        for cc in range(c - 1, c + 2):
            if (rr, cc) == (r, c):
                continue
            if 0 <= rr < rows and 0 <= cc < cols:
                count += grid[rr][cc]
    return count
```

`range(r - 1, r + 2)` is the three rows `r - 1`, `r` and `r + 1`: the range is half-open, so it stops one past the last row wanted. The bounds test does section 1's job in both directions at once. Without it, row `-1` would be read as the last row.

The **Game of Life** is one rule on this count. A live cell with 2 or 3 live neighbors stays live. A dead cell with exactly 3 live neighbors becomes live. Every other cell is dead next.

The plain way is a new grid. Notebook 07 named the trap: `[[0] * cols] * rows` is one row, `rows` times. Build each row on its own, with `[[0] * cols for _ in range(rows)]` or an append per row.""",
    S5: """\
The new grid costs a second grid's worth of room. Section 3's two loops remove it, and only one thing changes on the way from the row to the grid: the count reads old states.

```python
# (r, c) = the cell asked about; the grid may be partly marked
# count = the neighbors whose old state is live, among those read so far; starts at 0
def around_old(grid, r, c):
    rows, cols = len(grid), len(grid[0])
    count = 0
    for rr in range(r - 1, r + 2):
        for cc in range(c - 1, c + 2):
            if (rr, cc) == (r, c):
                continue
            if 0 <= rr < rows and 0 <= cc < cols:
                count += grid[rr][cc] % 2
    return count
```

The invariant is section 3's: all through the marking pass, `grid[r][c] % 2` is that cell's old state, for every cell. On a grid a cell's marked neighbors are the row above and the cell to its left, and its unmarked ones are the rest. The count doesn't need to know which is which.

**Watch out!** The rule also reads the cell's *own* state: a live cell and a dead cell with the same count can go different ways. Read it before marking it, or read it with `% 2`.""",
    S6: """\
The trick needs spare room in the slot. A cell that is 0 or 1 leaves the rest of the whole numbers free, and that room is where the second state goes.

Now let a cell hold *any* whole number, and let the rule be: each cell becomes itself plus its two neighbors, with a missing neighbor counting as 0. `[1, 2, 3]` becomes `[3, 6, 5]`. Every number already means something here, so there is no code left over to mean "this old value and that new one".

The plain way still works, and it is section 1's shape: a new list, filled by index from a row that never changes.

```python
# out[i] = row[i] plus its neighbors in row; slots [0, i) are filled; starts as n zeros
def smoothed(row):
    n = len(row)
    out = [0] * n
    for i in range(n):
        total = row[i]
        if i - 1 >= 0:
            total += row[i - 1]
        if i + 1 < n:
            total += row[i + 1]
        out[i] = total
    return out
```

On a row there is also a cheaper answer than a second list. When cell `i` is written, the only overwritten cell anything still needs is cell `i - 1`. One carried value can hold its old number.""",
}

CLOSING = """\
## Before you stop

Pick one of these and argue it out with Claude for a few minutes:

1. `step_row` reads the left neighbor with `% 2` because it has been marked. Say why the code is still right if the marking loop runs from the right end to the left, with nothing else changed. Which line of comments makes that true?

2. `life_step` needs a second pass over the whole grid to finish. Could a cell be finished as soon as the marking pass is two rows below it? Say what would have to be true of a cell before it's safe to finish, and what the code would give up.

3. Section 6's carried value works for a row. For the grid version of the same rule (each cell becomes the sum of its 3-by-3 block), how much would have to be carried to do it in place? Compare that with a whole second grid."""

ROW = "lambda r: ([r.randint(0, 1) for _ in range(r.randint(0, 8))],)"
ROW_I = "lambda r: (lambda row: (row, r.randrange(len(row))))([r.randint(0, 1) for _ in range(r.randint(1, 8))])"
PACKED = "lambda r: ([r.randint(0, 3) for _ in range(r.randint(0, 8))],)"
GRID = "lambda r: (lambda rows, cols: ([[r.randint(0, 1) for _ in range(cols)] for _ in range(rows)],))(r.randint(1, 5), r.randint(1, 5))"
GRID_RC = "lambda r: (lambda g: (g, r.randrange(len(g)), r.randrange(len(g[0]))))((lambda rows, cols: [[r.randint(0, 1) for _ in range(cols)] for _ in range(rows)])(r.randint(1, 5), r.randint(1, 5)))"
PACKED_GRID_RC = "lambda r: (lambda g: (g, r.randrange(len(g)), r.randrange(len(g[0]))))((lambda rows, cols: [[r.randint(0, 3) for _ in range(cols)] for _ in range(rows)])(r.randint(1, 5), r.randint(1, 5)))"
NUMS = "lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 8))],)"

# Reference helpers for the grid tests, given as each grid exercise's setup (it runs before the learner's cell).
_GRID_REFS = """def _want_around(g, r, c):
    return sum(g[rr][cc] % 2 for rr in range(r - 1, r + 2) for cc in range(c - 1, c + 2)
               if (rr, cc) != (r, c) and 0 <= rr < len(g) and 0 <= cc < len(g[0]))

def _want_life(g):
    return [[int(_want_around(g, r, c) == 3 or (g[r][c] == 1 and _want_around(g, r, c) == 2))
             for c in range(len(g[0]))] for r in range(len(g))]
"""

_ROW_REF = "lambda row: [int(sum(row[j] for j in (i - 1, i + 1) if 0 <= j < len(row)) == 1) for i in range(len(row))]"

EXERCISES = {
    # ---------- 1. The next row, in a new list ----------
    "row-neighbors": Exercise(
        spec={"sig": "live_neighbors(row: list[int], i: int) -> int", "where": ["1 <= len(row) <= 10", {"text": "each item of row is 0 or 1", "check": "all(x in (0, 1) for x in row)"}, "0 <= i < len(row)"]},
        rating=2,
        section=S1,
        prompt="Write `live_neighbors(row, i)`: how many of cell `i`'s two neighbors are live. A neighbor that would be off the row counts as dead.",
        how="Use the two tests above. First, one line saying which indices the neighbors are and when each one exists, and one line for `count`.",
        setup="",
        tests=f"""assert live_neighbors([1, 0, 1], 1) == 2
assert live_neighbors([1, 0, 1], 0) == 0
assert live_neighbors([0, 0, 1], 0) == 0
assert live_neighbors([1, 0, 0], 2) == 0
assert live_neighbors([0, 1, 1], 2) == 1
assert live_neighbors([1, 1], 0) == 1
assert live_neighbors([1, 1], 1) == 1
assert live_neighbors([1], 0) == 0

assert unchanged(live_neighbors, [1, 1, 0], 1) == 1

against(live_neighbors, lambda row, i: sum(row[j] for j in (i - 1, i + 1) if 0 <= j < len(row)), {ROW_I})""",
        solution="""# i = the cell asked about; its neighbors are i - 1 and i + 1, each only if it is inside [0, n)
# count = how many of those neighbors are live; starts at 0
def live_neighbors(row, i):
    count = 0
    if i - 1 >= 0:
        count += row[i - 1]
    if i + 1 < len(row):
        count += row[i + 1]
    return count""",
        pythonic="""def live_neighbors(row, i):
    return sum(row[j] for j in (i - 1, i + 1) if 0 <= j < len(row))""",
        notes="The Pythonic form fits because both neighbors pass the same test: the index is inside `[0, n)`. `[0, 0, 1]` at `i = 0` is the case that catches a missing left test, where `row[-1]` reads the last cell.",
        contract="`live_neighbors(row, i)` returns how many of cells `i - 1` and `i + 1` are live, counting a cell off the row as dead",
    ),
    "row-next": Exercise(
        spec={"sig": "next_row(row: list[int]) -> list[int]", "where": ["0 <= len(row) <= 10", "0 <= row[i] <= 1"]},
        rating=2,
        section=S1,
        prompt="Write `next_row(row)`: a *new* list where cell `i` is 1 when exactly one of its neighbors in `row` is live, and 0 otherwise. `next_row([0, 1, 0, 0])` is `[1, 0, 1, 0]`.",
        how="Preallocate and fill by index.\n\nOne thing changes: the count is used for every cell, and the answers go into a new list. First, one line for the new list: what slot `i` holds, and which slots are filled so far.",
        setup="",
        requires=("row-neighbors",),
        tests=f"""assert next_row([0, 1, 0, 0]) == [1, 0, 1, 0]
assert next_row([1, 0, 1]) == [0, 0, 0]
assert next_row([1, 1]) == [1, 1]
assert next_row([1]) == [0]
assert next_row([0, 0, 0]) == [0, 0, 0]
assert next_row([]) == []

assert unchanged(next_row, [1, 0, 0]) == [0, 1, 0]

row = [0]
assert next_row(row) is not row

against(next_row, {_ROW_REF}, {ROW})""",
        solution="""# out[i] = cell i's next state, worked out from row; slots [0, i) are filled; starts as n zeros
def next_row(row):
    n = len(row)
    out = [0] * n
    for i in range(n):
        if live_neighbors(row, i) == 1:
            out[i] = 1
    return out""",
        pythonic="""def next_row(row):
    return [int(live_neighbors(row, i) == 1) for i in range(len(row))]""",
        notes="The Pythonic form fits: each slot depends only on `row`, which doesn't change, so the slots can be made in one expression. `[1, 0, 1]` is the case to keep: the middle cell has two live neighbors, and the rule asks for exactly one.",
    ),
    # ---------- 2. Two numbers in one cell ----------
    "pack-both": Exercise(
        spec={"sig": "packed(old: int, new: int) -> int", "where": ["0 <= old <= 1", "0 <= new <= 1"]},
        rating=1,
        section=S2,
        prompt="Write `packed(old, new)`: the one number that holds a cell's state now (`old`) and its state next (`new`), so that the result `% 2` gives `old` back and the result `// 2` gives `new`. `packed(1, 0)` is 1 and `packed(0, 1)` is 2.",
        how="First, one line saying how each state is read back out of the result.",
        setup="",
        tests="""assert packed(0, 0) == 0
assert packed(1, 0) == 1
assert packed(0, 1) == 2
assert packed(1, 1) == 3

for old in (0, 1):
    for new in (0, 1):
        assert packed(old, new) % 2 == old
        assert packed(old, new) // 2 == new""",
        solution="""# the result % 2 is old, and the result // 2 is new
def packed(old, new):
    return old + 2 * new""",
        notes="This is the same arithmetic as two digits in base 2: `old` is the ones digit and `new` is the twos digit. `% 2` reads the ones digit and `// 2` drops it.",
    ),
    "pack-old": Exercise(
        spec={"sig": "old_states(cells: list[int]) -> list[int]", "where": ["0 <= len(cells) <= 10", "0 <= cells[i] <= 3"]},
        rating=2,
        section=S2,
        prompt="`cells` is a list of packed cells. Write `old_states(cells)`: a new list of their old states. `old_states([3, 2, 1, 0])` is `[1, 0, 1, 0]`.",
        how="One thing changes: the direction, from the packed number back to one of its states. First, one line for the new list.",
        setup="",
        tests=f"""assert old_states([3, 2, 1, 0]) == [1, 0, 1, 0]
assert old_states([2, 2]) == [0, 0]
assert old_states([1]) == [1]
assert old_states([]) == []

assert unchanged(old_states, [3, 2]) == [1, 0]

against(old_states, lambda cells: [c % 2 for c in cells], {PACKED})""",
        solution="""# out = the old states of the cells read so far, in reading order; starts empty
def old_states(cells):
    out = []
    for cell in cells:
        out.append(cell % 2)
    return out""",
        pythonic="""def old_states(cells):
    return [cell % 2 for cell in cells]""",
        notes="A 2 is a dead cell that will be live, so its old state is 0. Reading it as \"live\" because it isn't 0 is the slip the `% 2` prevents.",
    ),
    "pack-finish": Exercise(
        spec={"sig": "finish(cells: list[int]) -> None", "where": ["0 <= len(cells) <= 10", "0 <= cells[i] <= 3"], "in_place": ["cells"]},
        rating=2,
        section=S2,
        prompt="`cells` is a list of packed cells. Write `finish(cells)`: in place, replace each cell with its new state. `[3, 2, 1, 0]` becomes `[1, 1, 0, 0]`.",
        how="One thing changes: which state is read, and the list is changed in place. First, one line saying what a cell holds before its turn and what it holds after.",
        setup="",
        tests=f"""cells = [3, 2, 1, 0]
finish(cells)
assert cells == [1, 1, 0, 0]

cells = [1, 1]
finish(cells)
assert cells == [0, 0]

cells = [2]
finish(cells)
assert cells == [1]

cells = []
finish(cells)
assert cells == []

assert finish([3, 0]) is None

against(lambda cells: (finish(cells), cells), lambda cells: (None, [c // 2 for c in cells]), {PACKED})""",
        solution="""# i = the cell being finished: cells[:i] hold new states only, and cells[i:] are still packed
def finish(cells):
    for i in range(len(cells)):
        cells[i] //= 2""",
        pythonic="""def finish(cells):
    cells[:] = [cell // 2 for cell in cells]""",
        notes="The loop goes by index because it writes: `for cell in cells: cell //= 2` changes a local name and leaves the list alone. The Pythonic form builds a second list before copying it back, which gives up the room the trick was saving.",
        contract="`finish(cells)` replaces each packed cell with its new state, `cell // 2`, in place, and returns nothing",
    ),
    # ---------- 3. The row in place ----------
    "inplace-row": Exercise(
        spec={"sig": "step_row(row: list[int]) -> None", "where": ["0 <= len(row) <= 10", "0 <= row[i] <= 1"], "in_place": ["row"]},
        rating=3,
        section=S3,
        prompt="Write `step_row(row)`: in place, give every cell its next state under section 1's rule (live next when exactly one neighbor is live now). It makes no second list.",
        how="Use the two loops above. First, one line saying what `row[j] % 2` is during the first loop, and one for `i`.",
        setup="",
        tests=f"""row = [0, 1, 0, 0]
step_row(row)
assert row == [1, 0, 1, 0]

row = [1, 0, 1]
step_row(row)
assert row == [0, 0, 0]

row = [1, 1, 1]
step_row(row)
assert row == [1, 0, 1]

row = [1, 1]
step_row(row)
assert row == [1, 1]

row = [1]
step_row(row)
assert row == [0]

row = []
step_row(row)
assert row == []

assert step_row([0, 1]) is None

against(lambda row: (step_row(row), row), lambda row: (None, ({_ROW_REF})(row)), {ROW})""",
        solution="""# all through the first loop, row[j] % 2 is cell j's old state, for every j, marked or not
# i = the cell being marked: row[:i] has been marked and row[i:] has not
def step_row(row):
    n = len(row)
    for i in range(n):
        count = 0
        if i - 1 >= 0:
            count += row[i - 1] % 2
        if i + 1 < n:
            count += row[i + 1] % 2
        if count == 1:
            row[i] += 2
    for i in range(n):
        row[i] //= 2""",
        notes="No clean Pythonic form: the point is to change the list in place with no second list. `[1, 1]` is the case that catches a left neighbor read without `% 2`: cell 0 is marked to 3, and cell 1 then counts 3 where it should count 1.",
    ),
    "inplace-self": Exercise(
        spec={"sig": "step_row_left(row: list[int]) -> None", "where": ["0 <= len(row) <= 10", "0 <= row[i] <= 1"], "in_place": ["row"]},
        rating=3,
        section=S3,
        prompt="A different rule: a cell is live next when exactly one of *itself and its left neighbor* is live now. Cell 0 has no left neighbor, and the missing one counts as dead. Write `step_row_left(row)`: in place. `[1, 1, 0]` becomes `[1, 0, 1]`.",
        how="One thing changes: the rule reads the cell itself, and only one neighbor. First, the same two lines.",
        setup="",
        tests=f"""row = [1, 1, 0]
step_row_left(row)
assert row == [1, 0, 1]

row = [1, 0, 0]
step_row_left(row)
assert row == [1, 1, 0]

row = [1, 1, 1, 1]
step_row_left(row)
assert row == [1, 0, 0, 0]

row = [0, 1]
step_row_left(row)
assert row == [0, 1]

row = [1]
step_row_left(row)
assert row == [1]

row = []
step_row_left(row)
assert row == []

assert step_row_left([0, 1]) is None

against(lambda row: (step_row_left(row), row), lambda row: (None, [int(row[i] + (row[i - 1] if i >= 1 else 0) == 1) for i in range(len(row))]), {ROW})""",
        solution="""# all through the first loop, row[j] % 2 is cell j's old state, for every j, marked or not
# i = the cell being marked: row[:i] has been marked and row[i:] has not
def step_row_left(row):
    n = len(row)
    for i in range(n):
        count = row[i]
        if i - 1 >= 0:
            count += row[i - 1] % 2
        if count == 1:
            row[i] += 2
    for i in range(n):
        row[i] //= 2""",
        notes="`row[i]` is read before it is marked, so it is still 0 or 1 and needs no `% 2`. This rule only looks left, so there is a second in-place answer with no packing: walk from the right end, and every cell is written after the one cell that reads it. `[1, 0, 0]` is the case that catches a missing `% 2`: cell 0 is marked to 3, and cell 1 then counts 3.",
    ),
    "inplace-circle": Exercise(
        spec={"sig": "step_circle(row: list[int]) -> None", "where": ["0 <= len(row) <= 10", "0 <= row[i] <= 1"], "in_place": ["row"]},
        rating=3,
        section=S3,
        prompt="Back to section 1's rule, but the row is a circle: the last cell's right neighbor is cell 0, and cell 0's left neighbor is the last cell. Write `step_circle(row)`: in place. The neighbors of cell `i` are cells `(i - 1) % n` and `(i + 1) % n`, even when those are the same cell or cell `i` itself.",
        how="One thing changes: no neighbor is ever missing. First, the same two lines, and one for the two neighbor indices.",
        setup="",
        tests=f"""row = [0, 1, 0, 0]
step_circle(row)
assert row == [1, 0, 1, 0]

row = [1, 0, 0, 0]
step_circle(row)
assert row == [0, 1, 0, 1]

row = [1, 0, 0]
step_circle(row)
assert row == [0, 1, 1]

row = [0, 1, 0]
step_circle(row)
assert row == [1, 0, 1]

row = [1, 1, 0]
step_circle(row)
assert row == [1, 1, 0]

row = [1, 0]
step_circle(row)
assert row == [0, 0]

row = [1]
step_circle(row)
assert row == [0]

row = []
step_circle(row)
assert row == []

assert step_circle([0, 1, 0]) is None

against(lambda row: (step_circle(row), row), lambda row: (None, [int(row[(i - 1) % len(row)] + row[(i + 1) % len(row)] == 1) for i in range(len(row))]), {ROW})""",
        solution="""# all through the first loop, row[j] % 2 is cell j's old state, for every j, marked or not
# i = the cell being marked: row[:i] has been marked and row[i:] has not
# cell i's neighbors are (i - 1) % n and (i + 1) % n: the cells one step each way around the circle
def step_circle(row):
    n = len(row)
    for i in range(n):
        count = row[(i - 1) % n] % 2 + row[(i + 1) % n] % 2
        if count == 1:
            row[i] += 2
    for i in range(n):
        row[i] //= 2""",
        notes="Here the *right* neighbor can be a marked cell too: the last cell's right neighbor is cell 0, the first one marked. `[0, 1, 0]` is the case that catches a right neighbor read without `% 2`: cell 0 is marked to 2, and the last cell then counts it as live. The two `%` signs do different jobs: `% n` wraps an index, and `% 2` reads an old state.",
    ),
    # ---------- 4. A grid and its eight neighbors ----------
    "grid-around": Exercise(
        spec={"sig": "around(grid: list[list[int]], r: int, c: int) -> int", "where": ["1 <= len(grid) <= 5", "1 <= len(grid[0]) <= 5", "len(grid[i]) == len(grid[0])", "0 <= grid[i][j] <= 1", "0 <= r < len(grid)", "0 <= c < len(grid[0])"]},
        rating=3,
        section=S4,
        prompt="Write `around(grid, r, c)`: how many of the up to eight cells around `grid[r][c]` are live. The cell itself isn't counted, and anything off the grid counts as dead.",
        how="Use the loops above. First, one line each for `(r, c)`, for `rr` and `cc`, and for `count`.",
        setup=_GRID_REFS,
        tests=f"""g = [[1, 1, 1],
     [1, 0, 1],
     [1, 1, 1]]
assert around(g, 1, 1) == 8
assert around(g, 0, 0) == 2
assert around(g, 0, 1) == 4
assert around(g, 2, 2) == 2

g = [[0, 0, 0],
     [0, 1, 0],
     [0, 0, 0]]
assert around(g, 1, 1) == 0
assert around(g, 0, 0) == 1
assert around(g, 2, 1) == 1

g = [[0, 0, 1],
     [0, 0, 0],
     [1, 0, 0]]
assert around(g, 0, 0) == 0
assert around(g, 2, 2) == 0

assert around([[1]], 0, 0) == 0
assert around([[1, 1, 0]], 0, 1) == 1
assert around([[1], [1], [1]], 1, 0) == 2

assert unchanged(around, [[1, 0], [1, 1]], 0, 1) == 3

against(around, _want_around, {GRID_RC})""",
        solution="""# (r, c) = the cell asked about
# rr, cc = the row and column of one cell of the 3-by-3 block centered on (r, c)
# count = the live cells read so far, leaving out (r, c) itself and anything off the grid; starts at 0
def around(grid, r, c):
    rows, cols = len(grid), len(grid[0])
    count = 0
    for rr in range(r - 1, r + 2):
        for cc in range(c - 1, c + 2):
            if (rr, cc) == (r, c):
                continue
            if 0 <= rr < rows and 0 <= cc < cols:
                count += grid[rr][cc]
    return count""",
        notes="A comprehension over the same nine cells exists, and it is one long line with three conditions, so the loop is the form to keep. The grid with live cells in two opposite corners is the case that catches a missing bounds test: row `-1` and column `-1` would wrap to the far side.",
        contract="`around(grid, r, c)` returns how many of the up to eight cells around `grid[r][c]` are live, on a grid of 0s and 1s, counting anything off the grid as dead",
    ),
    "grid-counts": Exercise(
        spec={"sig": "neighbor_counts(grid: list[list[int]]) -> list[list[int]]", "where": ["1 <= len(grid) <= 5", "1 <= len(grid[0]) <= 5", "len(grid[i]) == len(grid[0])", "0 <= grid[i][j] <= 1"]},
        rating=3,
        section=S4,
        prompt="Write `neighbor_counts(grid)`: a *new* grid of the same shape, where each cell holds the number of live cells around that cell of `grid`. `neighbor_counts([[1, 0], [0, 1]])` is `[[1, 2], [2, 1]]`.",
        how="One thing changes: the count is taken for every cell, and the answers go into a new grid. First, one line for the new grid: what `out[r][c]` holds, and how its rows are made.",
        setup=_GRID_REFS,
        requires=("grid-around",),
        tests=f"""assert neighbor_counts([[1, 0], [0, 1]]) == [[1, 2], [2, 1]]
assert neighbor_counts([[1, 1, 1]]) == [[1, 2, 1]]
assert neighbor_counts([[1]]) == [[0]]
assert neighbor_counts([[0, 0], [0, 0], [0, 1]]) == [[0, 0], [1, 1], [1, 0]]

assert unchanged(neighbor_counts, [[1, 0], [1, 1]]) == [[2, 3], [2, 2]]

g = [[0, 0], [0, 0]]
out = neighbor_counts(g)
assert out is not g
assert out[0] is not out[1]
assert out[0] is not g[0]

against(neighbor_counts, lambda g: [[_want_around(g, r, c) for c in range(len(g[0]))] for r in range(len(g))], {GRID})""",
        solution="""# out[r][c] = the number of live cells around grid[r][c]; each row of out is its own new list of cols zeros
def neighbor_counts(grid):
    rows, cols = len(grid), len(grid[0])
    out = [[0] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            out[r][c] = around(grid, r, c)
    return out""",
        pythonic="""def neighbor_counts(grid):
    return [[around(grid, r, c) for c in range(len(grid[0]))] for r in range(len(grid))]""",
        notes="The Pythonic form fits: every slot depends only on `grid`, and the nested comprehension makes a new list for each row by itself. With `[[0] * cols] * rows` every row of `out` is the same list, so each row would end up as a copy of the last one written.",
    ),
    "grid-next": Exercise(
        spec={"sig": "next_grid(grid: list[list[int]]) -> list[list[int]]", "where": ["1 <= len(grid) <= 5", "1 <= len(grid[0]) <= 5", "len(grid[i]) == len(grid[0])", "0 <= grid[i][j] <= 1"]},
        rating=3,
        section=S4,
        prompt="Write `next_grid(grid)`: a *new* grid holding the next state of every cell under the Game of Life rule. A live cell with 2 or 3 live neighbors stays live, a dead cell with exactly 3 becomes live, and every other cell is dead.",
        how="One thing changes: each slot gets the rule's answer, not the count. First, one line for the new grid.",
        setup=_GRID_REFS,
        requires=("grid-around",),
        tests=f"""g = [[0, 1, 0],
     [0, 1, 0],
     [0, 1, 0]]
assert next_grid(g) == [[0, 0, 0],
                        [1, 1, 1],
                        [0, 0, 0]]

g = [[1, 1],
     [1, 1]]
assert next_grid(g) == [[1, 1], [1, 1]]

g = [[1, 1],
     [1, 0]]
assert next_grid(g) == [[1, 1], [1, 1]]

g = [[1, 1, 1],
     [1, 1, 1],
     [1, 1, 1]]
assert next_grid(g) == [[1, 0, 1],
                        [0, 0, 0],
                        [1, 0, 1]]

assert next_grid([[1]]) == [[0]]
assert next_grid([[1, 1, 1]]) == [[0, 1, 0]]
assert next_grid([[0, 0], [0, 0]]) == [[0, 0], [0, 0]]

assert unchanged(next_grid, [[1, 1], [1, 0]]) == [[1, 1], [1, 1]]

g = [[0, 0], [0, 0]]
out = next_grid(g)
assert out is not g
assert out[0] is not out[1]

against(next_grid, _want_life, {GRID})""",
        solution="""# out[r][c] = the next state of grid[r][c]; each row of out is its own new list, and starts as zeros
def next_grid(grid):
    rows, cols = len(grid), len(grid[0])
    out = [[0] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            count = around(grid, r, c)
            if count == 3 or (grid[r][c] == 1 and count == 2):
                out[r][c] = 1
    return out""",
        notes="A nested comprehension could do it, with the rule squeezed into one expression; the loop keeps the rule readable. A count of 3 gives a live cell whatever the cell was, so the cell's own state only matters at a count of 2.",
    ),
    # ---------- 5. The Game of Life in place ----------
    "life-around-old": Exercise(
        spec={"sig": "around_old(grid: list[list[int]], r: int, c: int) -> int", "where": ["1 <= len(grid) <= 5", "1 <= len(grid[0]) <= 5", "len(grid[i]) == len(grid[0])", "0 <= grid[i][j] <= 3", "0 <= r < len(grid)", "0 <= c < len(grid[0])"]},
        rating=3,
        section=S5,
        prompt="`grid` is a grid of packed cells. Write `around_old(grid, r, c)`: how many of the cells around `grid[r][c]` have a live *old* state. On a grid of plain 0s and 1s it gives what `around` gives.",
        how="Use the loops above. First, one line for `(r, c)` and one for `count`.",
        setup=_GRID_REFS,
        tests=f"""g = [[3, 2, 1],
     [2, 0, 2],
     [1, 2, 3]]
assert around_old(g, 1, 1) == 4
assert around_old(g, 0, 0) == 0
assert around_old(g, 0, 1) == 2

g = [[2, 2],
     [2, 2]]
assert around_old(g, 0, 0) == 0

g = [[3, 3],
     [3, 1]]
assert around_old(g, 1, 1) == 3

g = [[1, 1, 1],
     [1, 0, 1],
     [1, 1, 1]]
assert around_old(g, 1, 1) == 8
assert around_old(g, 0, 0) == 2

assert around_old([[3]], 0, 0) == 0

assert unchanged(around_old, [[3, 0], [2, 1]], 0, 1) == 2

against(around_old, _want_around, {PACKED_GRID_RC})""",
        solution="""# (r, c) = the cell asked about; the grid may be partly marked
# count = the neighbors whose old state is live, among those read so far; starts at 0
def around_old(grid, r, c):
    rows, cols = len(grid), len(grid[0])
    count = 0
    for rr in range(r - 1, r + 2):
        for cc in range(c - 1, c + 2):
            if (rr, cc) == (r, c):
                continue
            if 0 <= rr < rows and 0 <= cc < cols:
                count += grid[rr][cc] % 2
    return count""",
        notes="Only the `% 2` changed. A neighbor holding 2 is dead now, and one holding 3 is one live cell, not three.",
        contract="`around_old(grid, r, c)` returns how many of the up to eight cells around `grid[r][c]` have a live old state (`cell % 2 == 1`), on a grid of packed cells",
    ),
    "life-step": Exercise(
        spec={"sig": "life_step(grid: list[list[int]]) -> None", "where": ["1 <= len(grid) <= 5", "1 <= len(grid[0]) <= 5", "len(grid[i]) == len(grid[0])", "0 <= grid[i][j] <= 1"], "in_place": ["grid"]},
        rating=4,
        section=S5,
        prompt="Write `life_step(grid)`: in place, give every cell its next state under the Game of Life rule. It makes no second grid.",
        how="One thing changes from `step_row`: the cells are in a grid. First, one line saying what `grid[r][c] % 2` is during the marking pass, and one for the cell being marked.",
        setup=_GRID_REFS,
        requires=("life-around-old",),
        tests=f"""g = [[0, 1, 0],
     [0, 1, 0],
     [0, 1, 0]]
life_step(g)
assert g == [[0, 0, 0],
             [1, 1, 1],
             [0, 0, 0]]

g = [[1, 1],
     [1, 1]]
life_step(g)
assert g == [[1, 1], [1, 1]]

g = [[1, 1],
     [1, 0]]
life_step(g)
assert g == [[1, 1], [1, 1]]

g = [[1, 1, 1],
     [1, 1, 1],
     [1, 1, 1]]
life_step(g)
assert g == [[1, 0, 1],
             [0, 0, 0],
             [1, 0, 1]]

g = [[1, 1, 1]]
life_step(g)
assert g == [[0, 1, 0]]

g = [[1]]
life_step(g)
assert g == [[0]]

rows = [[0, 1], [1, 1]]
g = rows
life_step(g)
assert g is rows and g == [[1, 1], [1, 1]]

assert life_step([[1, 0]]) is None

against(lambda g: (life_step(g), g), lambda g: (None, _want_life(g)), {GRID})""",
        solution="""# all through the first pass, grid[r][c] % 2 is that cell's old state, for every cell, marked or not
# (r, c) = the cell being marked: the rows above it and the cells to its left in its row are marked
def life_step(grid):
    rows, cols = len(grid), len(grid[0])
    for r in range(rows):
        for c in range(cols):
            count = around_old(grid, r, c)
            if count == 3 or (grid[r][c] == 1 and count == 2):
                grid[r][c] += 2
    for r in range(rows):
        for c in range(cols):
            grid[r][c] //= 2""",
        notes="No clean Pythonic form: the grid is changed in place, with no second grid. `grid[r][c] == 1` is safe because the cell is read before it is marked. Three live cells in a column is the case that catches a count taken without `% 2`.",
    ),
    "life-changed": Exercise(
        spec={"sig": "life_step_changed(grid: list[list[int]]) -> int", "where": ["1 <= len(grid) <= 5", "1 <= len(grid[0]) <= 5", "len(grid[i]) == len(grid[0])", "0 <= grid[i][j] <= 1"], "in_place": ["grid"]},
        rating=4,
        section=S5,
        prompt="Write `life_step_changed(grid)`: do what `life_step` does, in place, and return how many cells changed state. A grid that stays the same returns 0.",
        how="One thing changes: what it returns. First, the same two lines, and one saying which packed values mean a cell changed.",
        setup=_GRID_REFS,
        requires=("life-around-old",),
        tests=f"""g = [[0, 1, 0],
     [0, 1, 0],
     [0, 1, 0]]
assert life_step_changed(g) == 4
assert g == [[0, 0, 0],
             [1, 1, 1],
             [0, 0, 0]]

g = [[1, 1],
     [1, 1]]
assert life_step_changed(g) == 0
assert g == [[1, 1], [1, 1]]

g = [[1, 1],
     [1, 0]]
assert life_step_changed(g) == 1
assert g == [[1, 1], [1, 1]]

g = [[1]]
assert life_step_changed(g) == 1
assert g == [[0]]

g = [[0, 0]]
assert life_step_changed(g) == 0
assert g == [[0, 0]]

against(lambda g: (life_step_changed(g), g), lambda g: (sum(a != b for old, new in zip(g, _want_life(g)) for a, b in zip(old, new)), _want_life(g)), {GRID})""",
        solution="""# all through the first pass, grid[r][c] % 2 is that cell's old state, for every cell, marked or not
# (r, c) = the cell being marked: the rows above it and the cells to its left in its row are marked
# a packed 1 (live, then dead) or 2 (dead, then live) is a cell that changed; 0 and 3 stayed as they were
# changed = how many of the cells finished so far changed; starts at 0
def life_step_changed(grid):
    rows, cols = len(grid), len(grid[0])
    for r in range(rows):
        for c in range(cols):
            count = around_old(grid, r, c)
            if count == 3 or (grid[r][c] == 1 and count == 2):
                grid[r][c] += 2
    changed = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] in (1, 2):
                changed += 1
            grid[r][c] //= 2
    return changed""",
        notes="Between the two passes a cell holds both states, so the answer is read straight off the packed value. It could be counted in the marking pass too: a cell changes when its new state differs from `grid[r][c]`, read before the mark.",
    ),
    # ---------- 6. When the trick doesn't apply ----------
    "plain-smooth": Exercise(
        spec={"sig": "smoothed(row: list[int]) -> list[int]", "where": ["0 <= len(row) <= 10", "-10 <= row[i] <= 10"]},
        rating=2,
        section=S6,
        prompt="`row` holds any whole numbers. Write `smoothed(row)`: a *new* list where each cell is itself plus its two neighbors in `row`, with a missing neighbor counting as 0. `smoothed([1, 2, 3])` is `[3, 6, 5]`.",
        how="Use the loop above. First, one line for the new list.",
        setup="",
        tests=f"""assert smoothed([1, 2, 3]) == [3, 6, 5]
assert smoothed([5, 0, 0, 1]) == [5, 5, 1, 1]
assert smoothed([4, -4]) == [0, 0]
assert smoothed([7]) == [7]
assert smoothed([]) == []

assert unchanged(smoothed, [1, 1, 1]) == [2, 3, 2]

row = [0]
assert smoothed(row) is not row

against(smoothed, lambda row: [sum(row[j] for j in (i - 1, i, i + 1) if 0 <= j < len(row)) for i in range(len(row))], {NUMS})""",
        solution="""# out[i] = row[i] plus its neighbors in row; slots [0, i) are filled; starts as n zeros
def smoothed(row):
    n = len(row)
    out = [0] * n
    for i in range(n):
        total = row[i]
        if i - 1 >= 0:
            total += row[i - 1]
        if i + 1 < n:
            total += row[i + 1]
        out[i] = total
    return out""",
        pythonic="""def smoothed(row):
    return [sum(row[max(i - 1, 0):i + 2]) for i in range(len(row))]""",
        notes="The Pythonic form fits because the three cells are one slice. A slice forgives a stop past the end, but not a negative start: `row[-1:2]` is not the first two cells, so the start needs `max(i - 1, 0)`.",
    ),
    "plain-carry": Exercise(
        spec={"sig": "smooth_in_place(row: list[int]) -> None", "where": ["0 <= len(row) <= 10", "-10 <= row[i] <= 10"], "in_place": ["row"]},
        rating=3,
        section=S6,
        prompt="Write `smooth_in_place(row)`: the same rule, in place, with no second list. `[1, 2, 3]` becomes `[3, 6, 5]`.",
        how="One thing changes: the list is its own output, so the one old number a later cell still needs has to be carried. First, one line for the carried value: which cell's number it is, and its starting value.",
        setup="",
        tests=f"""row = [1, 2, 3]
smooth_in_place(row)
assert row == [3, 6, 5]

row = [5, 0, 0, 1]
smooth_in_place(row)
assert row == [5, 5, 1, 1]

row = [1, 1, 1, 1]
smooth_in_place(row)
assert row == [2, 3, 3, 2]

row = [4, -4]
smooth_in_place(row)
assert row == [0, 0]

row = [7]
smooth_in_place(row)
assert row == [7]

row = []
smooth_in_place(row)
assert row == []

assert smooth_in_place([1, 2]) is None

against(lambda row: (smooth_in_place(row), row), lambda row: (None, [sum(row[j] for j in (i - 1, i, i + 1) if 0 <= j < len(row)) for i in range(len(row))]), {NUMS})""",
        solution="""# left = the old number of cell i - 1, or 0 when there is no such cell; starts at 0
# i = the cell being written: row[:i] hold new numbers and row[i:] hold old ones
def smooth_in_place(row):
    n = len(row)
    left = 0
    for i in range(n):
        old = row[i]
        total = left + old
        if i + 1 < n:
            total += row[i + 1]
        row[i] = total
        left = old""",
        notes="No clean Pythonic form: the carried value changes on every pass. `left` starting at 0 is the missing neighbor of cell 0, so the left end needs no test. On a grid the same idea has to carry a whole row of old numbers, which is why the Game of Life packs them instead.",
    ),
}

# One card tag per section, in order (`atom::<tag>`); tools/dsa_coverage.py checks each has a card.
ATOMS = ("next-in-copy", "two-in-one-cell", "row-in-place", "grid-neighbors", "life-in-place", "no-spare-room")
