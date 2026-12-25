"""Draft one card per notebook exercise: <subject>/cardsNN-exercises.json.

Run: uv run python tools/exercise_cards.py, then for each new file
`uv run tools/add_cell_cards.py <file> --dry-run` and add it.

Every exercise in a finished notebook becomes a card (decided 2026-11-16), next to
the new-task cards in cardsNN.json. A front has to stand alone on a card: wording
that points back into the notebook ("the loop above", "one thing changes", "as in 06")
is cut by clean() or replaced in OVR, and an exercise that `requires` another gets
that helper in its setup and a "<helper> is given" sentence from GIVEN. For a new
notebook, add its OVR and GIVEN entries (a notebook that docs/dsa-atoms.md lists as drafted is skipped); SKIP lists exercises that were already cards.
It rewrites every cardsNN-exercises.json, so only add the files for new notebooks.

`--force NN [NN ...]` writes only those notebooks' files, drafted or not.
`--check NN [NN ...]` writes nothing: it builds those notebooks' cards in memory and prints
what tools/dsa_spec.py finds wrong with each card's given block.

Rung entries (`Exercise(rung=...)`, added to a notebook after it was finished) are left out: they
owe no atom tag, and their cards are drafted when he has done them (docs/predictions.md).
"""
import sys,glob,importlib.util,re,json,os
sys.path.insert(0,'tools')
import card_rewrites
import notebook_cards
import dsa_spec
CHECK=sys.argv[sys.argv.index('--check')+1:] if '--check' in sys.argv else None
FORCE=sys.argv[sys.argv.index('--force')+1:] if '--force' in sys.argv else []   # write these even while drafted
# Exercises that already have a card elsewhere. blk-part is 05's reverse_part again. The rest are
# later notebooks re-asking an earlier card's problem with the same approach (Dec 17,
# tools/card_duplicates.py): rot-left is 05's rotate_left, sum-running 01's running, new-list
# 04's rotated. Re-asks with a different approach stay, each card naming its approach (OVR). lists-left and
# lists-right are 01's running_max and 09's suffix_max again (Dec 18 review; dropped before
# they were shown).
# Retired (Dec 18): the invariant-assert cards drill the derivation form dropped on Nov 22; their
# notes are suspended in Anki (tools/push_card_edits.py), and the notebook keeps the exercises.
RETIRED={'invariant-total','invariant-max','invariant-count'}
SKIP={'by-value-between','run-end','rev-part','blk-part','rot-left','sum-running','new-list',
      'lists-left','lists-right',*RETIRED}
OVR={
 # Two approaches to one problem, each card naming its own (his call, Dec 17, 2026).
 'adjacent-pairs': 'Write `rises(temps)`, the number of days warmer than the day before. Approach: walk the neighbor pairs with `zip(temps, temps[1:])`.',
 'adjacent-diffs': 'Write `changes(temps)`, the list of day-to-day changes: each reading minus the one before it. Approach: walk the neighbor pairs with `zip(temps, temps[1:])`.',
 'nbr-rises': 'Write `rises(xs)`: how many items are bigger than the one before them. Approach: walk the indexes `i` from 1 and compare `xs[i]` with `xs[i - 1]`.',
 'nbr-diffs': "Write `diffs(xs)`: a new list of each item minus the one before it. For `[1, 4, 6]` that's `[3, 2]`, one shorter than `xs`. Approach: walk the indexes `i` from 1 and use `xs[i]` and `xs[i - 1]`.",
 'mirror-palindrome': 'Write `is_palindrome(xs)`: whether `xs` reads the same backwards. Approach: one index `i` over the left half, with its partner at `n - 1 - i`.',
 'mirror-mismatches': "Write `mismatches(xs)`: how many mirrored pairs differ. That's how many items you'd have to change to make `xs` a palindrome. Approach: one index `i` over the left half, with its partner at `n - 1 - i`.",
 'ends-mirror': 'Write `is_mirror(xs)`: whether `xs` reads the same forwards and backwards. No slicing. Approach: two indexes, `lo` from the left and `hi` from the right.',
 'ends-count': "Write `count_mismatches(xs)`: how many of the outside-in pairs don't match. Approach: two indexes, `lo` from the left and `hi` from the right.",
 'rev-fill': 'Write `mirror_fill(xs)`: in place, copy each left item over its partner on the right, so `xs` reads the same both ways (`[1, 2, 3, 4]` becomes `[1, 2, 2, 1]`). Approach: two indexes, `lo` from the left and `hi` from the right.',
 'reverse-values-all': 'Write `newest_first(temps)`, a new list of every reading, newest first. Approach: one slice.',
 'pre-reversed': 'Write `reversed_copy(xs)`: a new list with the items of `xs` in reverse order. No slicing. Approach: preallocate the new list, then fill it by index.',
 'compress': "Write `compress(xs)`: a list of `(value, count)` pairs, one per run, in order. For `[4, 4, 4, 9, 4]` that's `[(4, 3), (9, 1), (4, 1)]`. Approach: jump `i` to `run_end(xs, i)`.",
 'mid-split': 'Write `split_half(xs)`: return `(front, back)`, two new lists that together are `xs`, with the extra item in `front` when the length is odd. No slicing.',
 'app-chunk': 'Write `chunk(xs, k)`: `xs` split into lists of `k` items, in order, as a list of lists; the last may be short. `chunk([1, 2, 3, 4, 5], 2)` gives `[[1, 2], [3, 4], [5]]`. No slicing. Approach: append each item to the chunk being built.',
 'pre-twice': 'Write `twice(xs)`: a new list holding `xs` followed by `xs` again. No `+` or `*` on `xs` itself. Approach: preallocate, then fill by index.',
 'pre-interleave': 'Write `interleave(xs, ys)`: a new list `[xs[0], ys[0], xs[1], ys[1], ...]`. Approach: preallocate, then fill by index.',
 'pre-identity': "Write `identity(n)`: an `n` by `n` grid (a list of `n` rows, each a list of `n` numbers) that's all 0 except for a 1 at `[i][i]` in every row. Approach: preallocate each row, then fill by index.",
 'exc-product-nonzero': 'Write `others_product_nonzero(xs)`: a new list in which item `i` is the product of every item except `xs[i]`. `[1, 2, 3, 4]` gives `[24, 12, 8, 6]`. Approach: the product of everything, divided by `xs[i]`.',
 'rot-right': 'Write `rotate(xs, k)`: in place and with no second list, move the item at index `i` to index `(i + k) % n`. `[1, 2, 3, 4, 5]` with `k = 2` becomes `[4, 5, 1, 2, 3]`. Approach: three calls to `reverse_part`, the whole reversal first.',
 'three-count': "Write `sort_colors_count(xs)`: in place, make it the 0s, then the 1s, then the 2s. It doesn't call `sort` or `sorted`. Approach: count each color, then write the list over.",
 'plain-first': 'Write `first_missing_plain(xs)`: the smallest positive integer that is not in `xs`. Approach: try 1, 2, 3 and so on in turn.',
 'wrap-circle-sums': "The list is a circle: after the last item comes the first, and before the first comes the last. Write `circle_sums(xs)`: a new list where each item is replaced by itself plus its two neighbors on the circle.",
 'pfx-span': "`prefix` is the prefix-sum list of some `xs`: `prefix[i]` is the sum of `xs[:i]`. Write `span_sum(prefix, lo, hi)`: the sum of `xs[lo:hi]`, without seeing `xs`. No loop.",
 'pfx-closed': "`prefix` is the prefix-sum list of some `xs`: `prefix[i]` is the sum of `xs[:i]`. Write `closed_span_sum(prefix, lo, hi)`: the sum of `xs[lo]` through `xs[hi]`, both included.",
 'sfx-max': "Write `suffix_max(xs)`: a new list the same length as `xs`, in which item `i` is the largest of `xs[i:]`. `[3, 9, 2, 5]` gives `[9, 9, 5, 5]`, and an empty list gives `[]`. No `max()` on a list or slice.",
 'two-product': "Write `product_except_self(xs)`: a new list in which item `i` is the product of every item except `xs[i]`. Any item may be 0: `[0, 2, 3]` gives `[6, 0, 0]`. One output list, one carried value, no side lists and no division.",
 'two-max': "Write `others_max_lean(xs)`: a new list in which item `i` is the largest of the other items. `[3, 9, 2]` gives `[9, 3, 9]`. One output list and one carried value, no side lists. `max(a, b)` on two numbers is fine.",
 'one-slow': "Write `rotate_slow(xs, k)`: rotate `xs` right by `k`, in place, by calling `rotate_one` the right number of times. `[1, 2, 3, 4, 5]` with `k = 2` becomes `[4, 5, 1, 2, 3]`.",
 'rot-left': "Write `rotate_left(xs, k)`: in place and with no second list, move the item at index `i` to index `(i - k) % n`. `[1, 2, 3, 4, 5]` with `k = 2` becomes `[3, 4, 5, 1, 2]`.",
 'rot-parts-first': "Write `rotate_parts_first(xs, k)`: in place, move the item at index `i` to index `(i + k) % n`, with three calls to `reverse_part`, the whole reversal *last*: reverse each block where it stands, then reverse everything. `[1, 2, 3, 4, 5]` with `k = 2` becomes `[4, 5, 1, 2, 3]`.",
 'two-below-in': "Write `below_first_in(xs, lo, hi, t)`: in place, rearrange only the half-open stretch `xs[lo:hi]` so that its items below `t` come first, with no item lost, and leave the rest of `xs` alone. Return the index where the stretch's other items start, an index into `xs` from `lo` to `hi`.",
 'three-twice': "Write `sort_colors_twice(xs)`: in place, make it the 0s, then the 1s, then the 2s, by calling `below_first_in` twice.",
 'flag-bounds': "Write `color_bounds(xs)`: sort it in place in one pass, and return `(lo, hi)` so that `xs[lo:hi]` is exactly the 1s. `[2, 0, 1, 2, 0]` becomes `[0, 0, 1, 2, 2]` and the return is `(2, 3)`.",
 'row-neighbors': "`row` is a list of cells, each 1 (live) or 0 (dead). Write `live_neighbors(row, i)`: how many of cell `i`'s two neighbors are live. A neighbor that would be off the row counts as dead.",
 'pack-old': "`cells` is a list of packed cells. A packed cell holds `old + 2 * new`, for an old state and a new state that are each 0 or 1. Write `old_states(cells)`: a new list of their old states. `old_states([3, 2, 1, 0])` is `[1, 0, 1, 0]`.",
 'pack-finish': "`cells` is a list of packed cells. A packed cell holds `old + 2 * new`, for an old state and a new state that are each 0 or 1. Write `finish(cells)`: in place, replace each cell with its new state. `[3, 2, 1, 0]` becomes `[1, 1, 0, 0]`.",
 'inplace-row': "`row` is a list of cells, each 1 (live) or 0 (dead). Every cell changes at once: a cell is live next when exactly one of its two neighbors is live now, and a missing neighbor counts as dead. Write `step_row(row)`: in place, with no second list. `[0, 1, 0, 0]` becomes `[1, 0, 1, 0]`.",
 'inplace-self': "`row` is a list of cells, each 1 (live) or 0 (dead). Every cell changes at once: a cell is live next when exactly one of *itself and its left neighbor* is live now. Cell 0 has no left neighbor, and the missing one counts as dead. Write `step_row_left(row)`: in place, with no second list. `[1, 1, 0]` becomes `[1, 0, 1]`.",
 'inplace-circle': "`row` is a list of cells, each 1 (live) or 0 (dead), and it is a circle: the last cell's right neighbor is cell 0, and cell 0's left neighbor is the last cell. Every cell changes at once: a cell is live next when exactly one of its two neighbors is live now. Write `step_circle(row)`: in place, with no second list. The neighbors of cell `i` are cells `(i - 1) % n` and `(i + 1) % n`, even when those are the same cell or cell `i` itself.",
 'life-around-old': "`grid` is a grid of packed cells. A packed cell holds `old + 2 * new`, for an old state and a new state that are each 0 or 1. Write `around_old(grid, r, c)`: how many of the up to eight cells around `grid[r][c]` have a live *old* state. The cell itself isn't counted, and anything off the grid counts as dead. On a grid of plain 0s and 1s it counts the live cells around the cell.",
 'life-step': "Write `life_step(grid)`: in place, give every cell its next state under the Game of Life rule, all at once. A live cell with 2 or 3 live neighbors stays live, a dead cell with exactly 3 becomes live, and every other cell is dead. It makes no second grid.",
 'life-changed': "Write `life_step_changed(grid)`: in place and with no second grid, give every cell its next state under the Game of Life rule, all at once, and return how many cells changed state. A live cell with 2 or 3 live neighbors stays live, a dead cell with exactly 3 becomes live, and every other cell is dead. A grid that stays the same returns 0.",
 'plain-carry': "`row` holds any whole numbers. Write `smooth_in_place(row)`: in place, with no second list, each cell becomes itself plus the numbers its two neighbors held *before* the change, with a missing neighbor counting as 0. `[1, 2, 3]` becomes `[3, 6, 5]`. The numbers can be anything, so nothing can be packed into a cell.",
 'side-right': "`heights` is a list of wall heights. Write `tallest_from(heights, i)`: the tallest wall among positions `i` to the end, with position `i` included. `tallest_from([3, 0, 2], 1)` is 2. No `max()`.",
 'side-level': "Write `level_at(heights, i)`: the height water rises to above position `i` of a row of walls, which is the lower of the tallest wall at or left of `i` and the tallest wall at or right of `i`. `level_at([3, 0, 2], 1)` is 2. No `min()`.",
 'plain-at': "Write `water_at(heights, i)`: how much water stands above position `i` of a row of walls, which is the level there minus the wall already standing there. `water_at([3, 0, 2], 1)` is 2, and `water_at([3, 0, 2], 0)` is 0.",
 'plain-total': "Write `trapped_plain(heights)`: the total water a row of walls holds, by adding up the water above every position. `trapped_plain([3, 0, 2])` is 2, and an empty row holds 0.",
 'lists-levels': "Write `levels(heights)`: a new list in which item `i` is the level at position `i` of a row of walls, the smaller of the tallest wall at or left of `i` and the tallest wall at or right of `i`. Make it from the two given lists, with no rereading of the row. `levels([3, 0, 2])` is `[3, 2, 2]`, and `levels([4, 1, 0, 3])` is `[4, 3, 3, 3]`.",
 'lists-total': "Write `trapped_lists(heights)`: the total water a row of walls holds, from the list of levels. `trapped_lists([4, 1, 0, 3])` is 5.",
 'ends-walk': "`heights` is a list of wall heights. Write `tallest_by_ends(heights)`: the tallest wall of the row, or 0 for an empty row. No `max()`. Approach: two indexes walking in from the ends.",
 'ends-levels': "`heights` is a list of wall heights. The level at position `i` is the lower of the tallest wall at or left of `i` and the tallest wall at or right of `i`. Write `levels_by_ends(heights)`: a new list of the level at every position, with no lists of maxima. `levels_by_ends([4, 1, 0, 3])` is `[4, 3, 3, 3]`. Approach: two indexes walking in from the ends, one carried max each.",
 'pass-total': "`heights` is a row of walls, each one unit wide. Rain falls and runs off both ends. Write `trapped(heights)`: the total water the row holds, in one pass and with no lists. `trapped([4, 1, 0, 3])` is 5, and an empty row holds 0.",
 'pass-deepest': "`heights` is a row of walls, each one unit wide, and rain has filled it. Write `deepest(heights)`: the most water standing above any one position, or 0 when the row holds none. `deepest([4, 1, 0, 3])` is 3, the water above position 2. One pass and no lists.",
 'pass-wet': "`heights` is a row of walls, each one unit wide, and rain has filled it. Write `wet_count(heights)`: how many positions have any water above them. `wet_count([4, 1, 0, 3])` is 2, and `wet_count([2, 0, 2, 0, 2])` is 2. One pass and no lists.",
 'near-level': "`heights` is a list of wall heights. Write `level_near(heights, i, k)`: the level at position `i` when only walls within `k` positions count. The left side is the tallest of positions `i - k` to `i`, the right side is the tallest of `i` to `i + k`, a position off the row is left out, and the level is the lower side. No `max()` or `min()`.",
 'near-total': "Write `trapped_near(heights, k)`: the total water a row of walls holds when each position is held in only by walls within `k` positions of it, which is the sum over every position of its level minus its wall. `trapped_near([5, 0, 0, 1, 0, 5], 1)` is 1, and with `k = 5` it is 19.",
 'flags-first': "Write `first_missing_flags(xs)`: the smallest positive integer that is not in `xs`, found by scanning the flags.",
 'swap-once': "Slot `i` of `xs` stands for the value `i + 1`, and a value's home is the slot that stands for it. Write `send_home(xs, i)`: swap the item in slot `i` into its home slot. Nothing moves when the item has no home, or when its home slot already holds that value. It makes at most one swap.",
 'swap-report': "Slot `i` of `xs` stands for the value `i + 1`, and a value's home is the slot that stands for it. Write `sent_home(xs, i)`: swap the item in slot `i` into its home slot, and return `True` when it swapped and `False` when nothing moved. Nothing moves when the item has no home, or when its home slot already holds that value.",
 'settle-slot': "Slot `i` of `xs` stands for the value `i + 1`, and a value's home is the slot that stands for it. Write `settle(xs, i)`: keep swapping the item in slot `i` into its home slot until the item in slot `i` has no home or its home already holds that value. `settle([3, 4, -1, 1], 1)` leaves `[1, -1, 3, 4]`.",
 'settle-count': "Slot `i` of `xs` stands for the value `i + 1`, and a value's home is the slot that stands for it. Write `settle_count(xs, i)`: keep swapping the item in slot `i` into its home slot until the item there has no home or its home already holds that value, and return how many swaps it made. `settle_count([3, 4, -1, 1], 1)` is 3.",
 'all-settle': "Slot `i` of `xs` stands for the value `i + 1`, and a value's home is the slot that stands for it. Write `settle_all(xs)`: settle every slot from left to right: keep swapping the item in the slot into its home slot until that item has no home or its home already holds that value. Afterward slot `v - 1` holds `v` for every `v` from 1 to `n` that was in `xs`, and no item is lost.",
 'all-away': "Slot `i` of `xs` stands for the value `i + 1`, and a slot that holds its own value is at home. Write `first_away(xs)`: the first slot that is not at home, or `n` when every slot is at home. `first_away([1, 2, 5, 4])` is 2, and `first_away([1, 2, 3])` is 3.",
 'none-small': "Write `first_repeat_small(xs)`: reading from the left, the first item that equals an item before it, or `None` when no item repeats, in one pass, with a list of flags. `first_repeat_small([2, 3, 3, 2])` is 3.",
}
GIVEN={
       'flags-home':"`home(v, n)` is given: the slot where the value `v` belongs in a list of `n` items, which is `v - 1`, or `None` when `v` is not one of 1 to `n`.",
       'flags-seen':"`seen_flags(xs)` is given: a new list of `len(xs)` booleans in which item `i` is `True` when the value `i + 1` is in `xs`.",
       'all-settle':"`settle_all(xs)` is given: it rearranges `xs` in place so that slot `v - 1` holds `v` for every `v` from 1 to `n` that was in `xs`, and loses no item.",
       'all-away':"`first_away(xs)` is given: the first `i` where `xs[i]` is not `i + 1`, or `len(xs)` when there is none.",
       'side-left':"`tallest_upto(heights, i)` is given: the tallest wall among positions 0 to `i`, with `i` included.",
       'side-right':"`tallest_from(heights, i)` is given: the tallest wall among positions `i` to the end, with `i` included.",
       'side-level':"`level_at(heights, i)` is given: the height water rises to above position `i`, the lower of the tallest wall at or left of `i` and the tallest at or right of `i`.",
       'plain-at':"`water_at(heights, i)` is given: how much water stands above position `i`.",
       'lists-left':"`left_tallest(heights)` is given: a list in which item `i` is the tallest wall among positions 0 to `i`.",
       'lists-right':"`right_tallest(heights)` is given: a list in which item `i` is the tallest wall among positions `i` to the end.",
       'lists-levels':"`levels(heights)` is given: a list in which item `i` is the level at position `i`.",
       'near-level':"`level_near(heights, i, k)` is given: the level at position `i` when only walls within `k` positions of it count.",
      'run-end':"`run_end(xs, i)` is given: the first index at or after `i` where the value differs from `xs[i]`, or `len(xs)` if the run goes to the end.",
       'pfx-build':"`prefix_sums(xs)` is given: it returns a list `p` of length `len(xs) + 1` in which `p[i]` is the sum of `xs[:i]`.",
       'one-right':"`rotate_one(xs)` is given: it moves every item of `xs` one slot to the right, in place, with the last item going to slot 0.",
       'blk-part':"`reverse_part(xs, lo, hi)` is given: it reverses the half-open stretch `xs[lo:hi]` in place and leaves the rest alone.",
       'wrd-each':"`reverse_each_word(chars)` is given: it reverses the letters of each word of `chars` in place and leaves the words and spaces where they are.",
       'two-below-in':"`below_first_in(xs, lo, hi, t)` is given: it rearranges only the stretch `xs[lo:hi]`, in place, so that its items below `t` come first, and returns the index where its other items start.",
       'row-neighbors':"`live_neighbors(row, i)` is given: how many of cell `i`'s two neighbors in `row` are live (1), where a neighbor that would be off the row counts as dead.",
       'grid-around':"`around(grid, r, c)` is given: how many of the up to eight cells around `grid[r][c]` are live, not counting the cell itself, with anything off the grid counting as dead.",
       'life-around-old':"`around_old(grid, r, c)` is given: how many of the up to eight cells around `grid[r][c]` have a live old state (`% 2` is 1), so it still counts correctly on a grid that is partly marked."}
def clean(p):
    p=re.sub(r",? with the loop above", "", p)
    p=re.sub(r" Use the loop above\.", "", p)
    p=re.sub(r", like the example above", "", p)
    return p
def code_only(sol): return "\n".join(l for l in sol.split("\n") if not l.lstrip().startswith("#")).strip()
def needed(exs,k,seen=None):
    """The exercises k's reference leans on, directly or through another, each after the ones it calls."""
    seen=[] if seen is None else seen
    for r in exs[k].requires:
        needed(exs,r,seen)
        if r not in seen: seen.append(r)
    return seen
left=[]
ATOMS_MD=open('docs/dsa-atoms.md').read().split('\n')
def unfinished(nb):   # atoms.md still says drafted or planned: the notebook isn't finished, so no cards yet
    row=[l for l in ATOMS_MD if '`'+nb+'`' in l]
    return bool(row) and row[0].rstrip(' |').split('|')[-1].strip() in ('drafted','planned')
for f in sorted(glob.glob('arrays/ex*.py')):
    nn=re.search(r'ex(\d\d)',f).group(1)
    if CHECK is not None and nn not in CHECK: continue
    nb=os.path.splitext(glob.glob(f'arrays/{nn}-*.ipynb')[0])[0]
    if FORCE and nn not in FORCE: continue
    if unfinished(nb) and CHECK is None and nn not in FORCE: print(nn,'skipped: not finished'); continue
    topic=os.path.basename(nb)[3:]
    spec=importlib.util.spec_from_file_location('m',f); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    rungs={k for k,e in m.EXERCISES.items() if getattr(e,'rung','')}   # rungs added after the notebook: no atom tag, no card here yet (tools/dsa_coverage.py)
    secs=[]
    for k,e in m.EXERCISES.items():
        if k not in rungs and e.section not in secs: secs.append(e.section)
    assert len(secs)==len(m.ATOMS),(f,len(secs),len(m.ATOMS))
    out=[]
    for k,e in m.EXERCISES.items():
        if k in SKIP or k in rungs: continue
        front=OVR.get(k) or clean(e.prompt)
        setup=e.setup or ""
        for r in e.requires:
            front=GIVEN[r]+" "+front
        deep=[r for r in needed(m.EXERCISES,k) if r not in e.requires]   # helpers the given ones call, first
        for r in [*e.requires,*reversed(deep)]:
            setup=(code_only(m.EXERCISES[r].solution)+("\n\n"+setup if setup else "")).strip()
        if re.search(r"\babove\b(?! `)|this time|again\b|as in 0|One thing|Same ", front) and nn!='01': left.append((k,front))
        c={"front":front,"setup":setup,"solution":e.solution,"tests":e.tests,"notes":e.notes or "","source":notebook_cards.footer(nb),   # path and title (tools/notebook_cards.py)
           "ex":k,   # the exercise's stable name: push tags the note with it, and the drill links to it (tools/card_links.py)
           "tags":["dsa","arrays",topic,"atom::"+m.ATOMS[secs.index(e.section)],"src::notebook-exercise","nb::"+nb.split('-')[0]]}
        if e.pythonic: c["pythonic"]=e.pythonic
        if e.spec: c["spec"]=e.spec   # the given block (tools/dsa_spec.py)
        if e.rating is not None: c["rating"]=e.rating   # the card inherits the exercise's rating
        c=card_rewrites.apply(c,f"{nn}-exercises@{k}")   # definition-line wording for 02-08
        out.append(c)
    if CHECK is not None:
        for i,c in enumerate(out):
            for prob in dsa_spec.all_problems(c): print(f"{nn}-exercises#{i} ({c['front'][:40]}...): {prob}")
        continue
    json.dump(out,open(f'arrays/cards{nn}-exercises.json','w'),indent=1,ensure_ascii=False)
    print(nn,len(out))
for k,fr in left: print('CHECK',k,'|',fr)
