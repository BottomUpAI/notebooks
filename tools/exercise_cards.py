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
"""
import sys,glob,importlib.util,re,json,os
sys.path.insert(0,'tools')
import card_rewrites
import dsa_spec
CHECK=sys.argv[sys.argv.index('--check')+1:] if '--check' in sys.argv else None
FORCE=sys.argv[sys.argv.index('--force')+1:] if '--force' in sys.argv else []   # write these even while drafted
SKIP={'by-value-between','run-end','rev-part','blk-part'}   # already cards (blk-part is 05's reverse_part again)
OVR={
 'last-nonspace': "Write `last_nonspace(s)`: the index of the last character of `s` that isn't a space, or `-1` if there isn't one. Start at `j = len(s) - 1` and move left while the character you're on is a space.",
 'run-start': "Write `run_start(xs, i)`: the index where the run of equal values at position `i` begins (the smallest index in that run). Move left while the item before you is still part of the run.",
 'count-runs': "Write `count_runs(xs)`: how many runs of equal neighbors `xs` has. Use the jumping loop: `i = 0`, `while i < len(xs):`, count one, then `i = run_end(xs, i)`. For `[1, 1, 2, 1]` that's 3.",
 'invariant-total': "Write `total_checked(xs)`: the sum of `xs` with a `while` loop, with its invariant as an `assert` at the top of the loop, `assert t == sum(xs[:i])`.",
 'three-leading': "Write `leading_zeros(xs)`: how many zeros `xs` starts with. First, as comments: the meaning line (`# meaning: xs[:j] is all zeros`), then start, step and exit. Then the loop.",
 'three-count-trailing': "Write `count_trailing(xs, x)`: how many copies of `x` `xs` ends with. Test the item you're on (`j >= 0`), not the one before it. Meaning line and three answers first; the return comes from the exit answer.",
 'half-overlap': "`a` and `b` are half-open ranges, each a `(lo, hi)` pair. Write `overlap(a, b)`: how many integers are in both. No loop: work it out from the ends.",
 'mid-right': "Write `right_middle(xs)`: the middle item, the *right* one when there are two. Use the half-open range of indices, `[0, len(xs))`.",
 'wrap-circle-sums': "The list is a circle: after the last item comes the first, and before the first comes the last. Write `circle_sums(xs)`: a new list where each item is replaced by itself plus its two neighbors on the circle. Range line first.",
 'ends-count': "Write `count_mismatches(xs)`: how many of the outside-in pairs don't match. No early exit. Meaning line and three answers first.",
 'wp-zeros-to-end': "Write `zeros_to_end(xs)`: in place, move every 0 to the end, keeping the other items in their order. Compact first, then deal with the tail. Meaning lines and three answers for the compaction first.",
 'wp-dedupe-sorted': "Write `dedupe(xs)`: in place, keep one copy of each value at the front, in order, and return how many there are. The keep test looks at what you've already written: an item is kept if it differs from the last kept one. Meaning lines and three answers first.",
 'app-expand': "`pairs` holds `(value, count)` pairs. Write `expand(pairs)`: a new list with each value repeated `count` times, in order. `[('a', 2), ('b', 0), ('c', 1)]` gives `['a', 'a', 'c']`, so one item in can mean any number out. Meaning line and three answers first.",
 'app-chunk': "Write `chunk(xs, k)`: `xs` split into lists of `k` items, in order, as a list of lists; the last may be short. `chunk([1, 2, 3, 4, 5], 2)` gives `[[1, 2], [3, 4], [5]]`. Build each chunk by append, with no slicing. Two lists are growing, so write a meaning line for each, then the three answers; a short last chunk is an exit question.",
 'app-merge': "Write `merge(xs, ys)`: a new sorted list holding every item of both. Walk each with its own index and append the smaller. Meaning line for the pair of indices and three answers first; what's left when the loop ends is an exit question.",
 'pre-place': "Write `place(xs, where)`: a new list in which `xs[i]` sits at index `where[i]`. `place(['a', 'b', 'c'], [2, 0, 1])` gives `['b', 'c', 'a']`, so the slot comes from data, not arithmetic. Meaning line and three answers first; the exit answer needs the fact you were given about `where`.",
 'both-squares': "Write `sorted_squares(xs)`: a new list of the squares, sorted. No `sort` or `sorted`: preallocate, read `xs` with a pointer at each end, and fill the result from the back. Meaning line and three answers first, and say how the write index is tied to the two read pointers.",
 'both-desc': "Write `squares_descending(xs)`: a new list of the squares from largest to smallest. No `sort` or `sorted`: read `xs` with a pointer at each end, and decide which end of the result you fill from. Meaning line and three answers first.",
 'both-split': "Write `split_parity(xs)`: a new list of the same length, with the even items at the front in their original order and the odd items at the back, the first odd one last. `[1, 2, 3, 4, 5]` gives `[2, 4, 5, 3, 1]`. The two pointers are on the *output*, one writing from each end, and the input is read front to back. A meaning line for each write pointer and three answers first; the exit answer says why no slot is left empty.",
 'max-records': "Write `records(xs)`: how many items are strictly larger than everything before them. The first item always counts, and an empty list has none: `records([3, 1, 4, 4, 5])` is `3`. Choose the start so the first item needs no special case. Meaning line and three answers first.",
 'max-smallest-or': "Write `smallest_or(xs, default)`: the smallest item of `xs`, or `default` when `xs` is empty. The caller must never get the start value back, so decide how the code knows nothing was read. No `min()`. Meaning line and three answers first.",
 'max-rise': "`prices` holds one price per day. Write `max_rise(prices)`: the largest `prices[j] - prices[i]` with `i < j` (buy, then sell later), or `0` if no pair rises. `max_rise([7, 1, 5, 3, 6])` is `5`. Two values are carried, so write a meaning line for each, then the three answers.",
 'pfx-span': "`prefix` is the prefix-sum list of some `xs`: `prefix[i]` is the sum of `xs[:i]`. Write `span_sum(prefix, lo, hi)`: the sum of `xs[lo:hi]`, without seeing `xs`. No loop. Before the code, write one comment saying what `prefix[hi]` and `prefix[lo]` each hold.",
 'pfx-closed': "`prefix` is the prefix-sum list of some `xs`: `prefix[i]` is the sum of `xs[:i]`. Write `closed_span_sum(prefix, lo, hi)`: the sum of `xs[lo]` through `xs[hi]`, both included. The range is closed: convert it to boundaries in a comment first, then subtract.",
 'sfx-max': "Write `suffix_max(xs)`: a new list the same length as `xs`, in which item `i` is the largest of `xs[i:]`. `[3, 9, 2, 5]` gives `[9, 9, 5, 5]`, and an empty list gives `[]`. There is no extra slot for the empty stretch. No `max()` on a list or slice. First, one line for `out[i]` and one for the value you carry.",
 'sfx-leaders': "An item is a leader if it's strictly larger than everything after it; the last item always is. Write `count_leaders(xs)`, how many leaders `xs` has: `count_leaders([5, 3, 4, 1])` is `3` (5, 4 and 1). Build no list: keep one carried value and a count. First, one line for each of the two.",
 'exc-sum': "Write `others_sum(xs)`: a new list in which item `i` is the sum of every item of `xs` except `xs[i]`. `[1, 2, 3]` gives `[5, 4, 3]`. One pass for the whole, one pass to take each item back out. First, one line for `total` and one for `out[i]`.",
 'exc-product-nonzero': "Write `others_product_nonzero(xs)`: a new list in which item `i` is the product of every item except `xs[i]`. `[1, 2, 3, 4]` gives `[24, 12, 8, 6]`. Use `//`. First, one line for `total` and one for `out[i]`; the second needs something from the contract, and it should say why `//` is exact.",
 'exc-max': "Write `others_max(xs)`: a new list in which item `i` is the largest of the other items. `[3, 9, 2]` gives `[9, 3, 9]`. `max(a, b)` on two numbers is fine; `max()` on a list or slice isn't. Use two side lists. First, one line each for the two side lists and for `out[i]`: what a slot holds and what stands for an empty side. One of them has to say why the contract asks for two items.",
 'two-product': "Write `product_except_self(xs)`: a new list in which item `i` is the product of every item except `xs[i]`. Any item may be 0: `[0, 2, 3]` gives `[6, 0, 0]`. One output list, one carried value, no side lists and no division. First, one line for what `out[i]` holds between the two loops and one for the carried value.",
 'two-max': "Write `others_max_lean(xs)`: a new list in which item `i` is the largest of the other items. `[3, 9, 2]` gives `[9, 3, 9]`. One output list and one carried value, no side lists. `max(a, b)` on two numbers is fine. First, one line for what `out[i]` holds between the two loops and one for the carried value, each saying what stands for an empty side.",
 'two-diff': "Write `left_minus_right(xs)`: a new list in which item `i` is the sum of the items before `xs[i]` minus the sum of the items after it. `[10, 4, 8, 3]` gives `[-15, -1, 11, 22]`. One output list, one carried value. First, one line for what `out[i]` holds between the two loops and one for the carried value.",
 'one-left': "Write `rotate_one_left(xs)`: in place, move every item one slot to the left and the first item to the last slot. `[1, 2, 3, 4]` becomes `[2, 3, 4, 1]`. First, one line for the held item and one for what the loop does to slot `i`; the second line decides which way the loop runs.",
 'one-slow': "Write `rotate_slow(xs, k)`: rotate `xs` right by `k`, in place, by calling `rotate_one` the right number of times. `[1, 2, 3, 4, 5]` with `k = 2` becomes `[4, 5, 1, 2, 3]`. First, one line saying how many calls are needed and why that number is enough.",
 'blk-last': "Write `reverse_last(xs, k)`: in place, reverse the last `k` items and leave the rest alone. `[1, 2, 3, 4, 5]` with `k = 3` becomes `[1, 2, 5, 4, 3]`. Call `reverse_part`. First, one line saying which half-open stretch the last `k` items are.",
 'blk-sides': "Write `reverse_sides(xs, m)`: in place, reverse `xs[:m]` and reverse `xs[m:]`, each on its own. `[1, 2, 3, 4, 5]` with `m = 2` becomes `[2, 1, 5, 4, 3]`. Call `reverse_part`. First, one line naming each stretch as a half-open range.",
 'rot-right': "Write `rotate(xs, k)`: in place, move the item at index `i` to index `(i + k) % n`, with three calls to `reverse_part` and no second list. `[1, 2, 3, 4, 5]` with `k = 2` becomes `[4, 5, 1, 2, 3]`. First, one line for `k` after wrapping and one for what `xs[:k]` and `xs[k:]` hold after the whole reversal.",
 'rot-left': "Write `rotate_left(xs, k)`: in place, move the item at index `i` to index `(i - k) % n`, with three calls to `reverse_part` and no second list. `[1, 2, 3, 4, 5]` with `k = 2` becomes `[3, 4, 5, 1, 2]`. The block that moves is the *first* `k` items. First, one line for `k` after wrapping and one for where the two blocks sit after the whole reversal.",
 'rot-parts-first': "Write `rotate_parts_first(xs, k)`: in place, move the item at index `i` to index `(i + k) % n`, with three calls to `reverse_part`, the whole reversal *last*: reverse each block where it stands, then reverse everything. `[1, 2, 3, 4, 5]` with `k = 2` becomes `[4, 5, 1, 2, 3]`. First, one line for `k` after wrapping and one for which two stretches the blocks are *before* anything has moved.",
 'wrd-order': "Write `reverse_words(chars)`: in place, put the words in the opposite order, each word still reading forwards. `list(\"the sky is blue\")` becomes `list(\"blue is sky the\")`. Call `reverse_part` and `reverse_each_word`. First, one line for what the list holds after the whole reversal.",
 'new-text': "Write `rotated_text(s, k)`: a new string in which the character at index `i` of `s` sits at index `(i + k) % n`. `rotated_text(\"abcde\", 2)` is `\"deabc\"`. First, one line for `k` after wrapping and one for `cut`, the index where the string is cut.",
 'new-list': "Write `rotated_copy(xs, k)`: a *new* list in which the item at index `i` of `xs` sits at index `(i + k) % n`. `rotated_copy([1, 2, 3, 4, 5], 2)` is `[4, 5, 1, 2, 3]`. First, one line for what `out[j]` holds.",
 'two-below': "Write `below_first(xs, t)`: in place, move the items below `t` in front of the others, swapping so that no item is lost, and return the boundary: the index where the others start. `[5, 1, 4, 2]` with `t = 3` can become `[1, 2, 4, 5]`, with a return of 2. The order inside a group isn't checked. First, one line for the write index and one for the read index.",
 'two-below-in': "Write `below_first_in(xs, lo, hi, t)`: in place, rearrange only the half-open stretch `xs[lo:hi]` so that its items below `t` come first, swapping so that no item is lost, and leave the rest of `xs` alone. Return the index where the stretch's other items start, an index into `xs` from `lo` to `hi`. First, one line for the write index and one for the read index; each needs its starting value.",
 'back-zeros': "Write `zeros_last(xs)`: in place, move every 0 behind the other items with one loop of swaps, growing the group of zeros from the back, and return the index where the zeros start. The others don't have to keep their order. First, one line for the read index, one for the back group's index and one for the stretch between them.",
 'three-count': "Write `sort_colors_count(xs)`: in place, make it the 0s, then the 1s, then the 2s, by counting each color and then writing the list over. It doesn't call `sort` or `sorted`. First, one line for `counts` and one for the slot being written.",
 'three-twice': "Write `sort_colors_twice(xs)`: in place, make it the 0s, then the 1s, then the 2s, by calling `below_first_in` twice. First, one line saying what the first call leaves in `xs` and what it returns, and one naming the stretch the second call works on.",
 'flag-colors': "Write `sort_colors(xs)`: in place, make it the 0s, then the 1s, then the 2s, in one pass with three indices. It uses no counting, no `sort` or `sorted`, and no second list. First, one line each for `lo`, `mid` and `hi`, and one for the unread stretch.",
 'flag-bounds': "Write `color_bounds(xs)`: sort it in place in one pass with three indices, and return `(lo, hi)` so that `xs[lo:hi]` is exactly the 1s. `[2, 0, 1, 2, 0]` becomes `[0, 0, 1, 2, 2]` and the return is `(2, 3)`. First, one line each for the three indices and one for the unread stretch; the return comes straight from them.",
 'flag-pivot': "Write `three_way(xs, t)`: in place and in one pass, put the items below `t` first, then the items equal to `t`, then the items above `t`. Return `(lo, hi)` so that `xs[lo:hi]` is exactly the items equal to `t`. The order inside the first and last groups isn't checked. First, one line each for the three indices and one for the unread stretch.",
 'flag-pairs': "`pairs` holds `(color, name)` pairs. Write `sort_pairs(pairs)`: in place and in one pass, put the pairs with color 0 first, then color 1, then color 2. Every pair must still be in the list, whole. First, one line each for the three indices and one for the unread stretch.",
 'keep-order': "`pairs` holds `(color, name)` pairs. Write `grouped_in_order(pairs)`: a *new* list with the color-0 pairs first, then color 1, then color 2. Inside each color the pairs keep the order they had in `pairs`. First, one line saying what each list you build holds.",
 'keep-pivot': "Write `stable_three_way(xs, t)`: a *new* list with the items below `t` first, then the items equal to `t`, then the items above `t`, each group in the order it had in `xs`. `stable_three_way([5, 1, 4, 2, 3], 3)` is `[1, 2, 3, 5, 4]`. First, one line saying what each list you build holds.",
 'row-neighbors': "`row` is a list of cells, each 1 (live) or 0 (dead). Write `live_neighbors(row, i)`: how many of cell `i`'s two neighbors are live. A neighbor that would be off the row counts as dead. First, one line saying which indices the neighbors are and when each one exists, and one line for `count`.",
 'row-next': "Write `next_row(row)`: a *new* list where cell `i` is 1 when exactly one of its neighbors in `row` is live, and 0 otherwise. `next_row([0, 1, 0, 0])` is `[1, 0, 1, 0]`. Preallocate and fill by index. First, one line for the new list: what slot `i` holds, and which slots are filled so far.",
 'pack-both': "Write `packed(old, new)`: one number that holds a cell's state now (`old`) and its state next (`new`), so that the result `% 2` gives `old` back and the result `// 2` gives `new`. `packed(1, 0)` is 1 and `packed(0, 1)` is 2. First, one line saying how each state is read back out of the result.",
 'pack-old': "`cells` is a list of packed cells. A packed cell holds `old + 2 * new`, for an old state and a new state that are each 0 or 1. Write `old_states(cells)`: a new list of their old states. `old_states([3, 2, 1, 0])` is `[1, 0, 1, 0]`. First, one line for the new list.",
 'pack-finish': "`cells` is a list of packed cells. A packed cell holds `old + 2 * new`, for an old state and a new state that are each 0 or 1. Write `finish(cells)`: in place, replace each cell with its new state. `[3, 2, 1, 0]` becomes `[1, 1, 0, 0]`. First, one line saying what a cell holds before its turn and what it holds after.",
 'inplace-row': "`row` is a list of cells, each 1 (live) or 0 (dead). Every cell changes at once: a cell is live next when exactly one of its two neighbors is live now, and a missing neighbor counts as dead. Write `step_row(row)`: in place, with no second list. Use two loops: mark each cell with its new state packed beside its old one, then finish. `[0, 1, 0, 0]` becomes `[1, 0, 1, 0]`. First, one line saying what `row[j] % 2` is during the first loop, and one for `i`.",
 'inplace-self': "`row` is a list of cells, each 1 (live) or 0 (dead). Every cell changes at once: a cell is live next when exactly one of *itself and its left neighbor* is live now. Cell 0 has no left neighbor, and the missing one counts as dead. Write `step_row_left(row)`: in place, with no second list. `[1, 1, 0]` becomes `[1, 0, 1]`. First, one line saying what `row[j] % 2` is during the first loop, and one for `i`.",
 'inplace-circle': "`row` is a list of cells, each 1 (live) or 0 (dead), and it is a circle: the last cell's right neighbor is cell 0, and cell 0's left neighbor is the last cell. Every cell changes at once: a cell is live next when exactly one of its two neighbors is live now. Write `step_circle(row)`: in place, with no second list. The neighbors of cell `i` are cells `(i - 1) % n` and `(i + 1) % n`, even when those are the same cell or cell `i` itself. First, one line saying what `row[j] % 2` is during the first loop, one for `i`, and one for the two neighbor indices.",
 'grid-around': "Write `around(grid, r, c)`: how many of the up to eight cells around `grid[r][c]` are live. Loop over the 3-by-3 block centered on the cell; the cell itself isn't counted, and anything off the grid counts as dead. First, one line each for `(r, c)`, for `rr` and `cc`, and for `count`.",
 'grid-counts': "Write `neighbor_counts(grid)`: a *new* grid of the same shape, where each cell holds the number of live cells around that cell of `grid`. `neighbor_counts([[1, 0], [0, 1]])` is `[[1, 2], [2, 1]]`. First, one line for the new grid: what `out[r][c]` holds, and how its rows are made.",
 'grid-next': "Write `next_grid(grid)`: a *new* grid holding the next state of every cell under the Game of Life rule. A live cell with 2 or 3 live neighbors stays live, a dead cell with exactly 3 becomes live, and every other cell is dead. First, one line for the new grid.",
 'life-around-old': "`grid` is a grid of packed cells. A packed cell holds `old + 2 * new`, for an old state and a new state that are each 0 or 1. Write `around_old(grid, r, c)`: how many of the up to eight cells around `grid[r][c]` have a live *old* state. The cell itself isn't counted, and anything off the grid counts as dead. On a grid of plain 0s and 1s it counts the live cells around the cell. First, one line for `(r, c)` and one for `count`.",
 'life-step': "Write `life_step(grid)`: in place, give every cell its next state under the Game of Life rule, all at once. A live cell with 2 or 3 live neighbors stays live, a dead cell with exactly 3 becomes live, and every other cell is dead. It makes no second grid. First, one line saying what `grid[r][c] % 2` is during the marking pass, and one for the cell being marked.",
 'life-changed': "Write `life_step_changed(grid)`: in place and with no second grid, give every cell its next state under the Game of Life rule, all at once, and return how many cells changed state. A live cell with 2 or 3 live neighbors stays live, a dead cell with exactly 3 becomes live, and every other cell is dead. A grid that stays the same returns 0. First, one line saying what `grid[r][c] % 2` is during the marking pass, one for the cell being marked, and one saying which packed values mean a cell changed.",
 'plain-smooth': "`row` holds any whole numbers. Write `smoothed(row)`: a *new* list where each cell is itself plus its two neighbors in `row`, with a missing neighbor counting as 0. `smoothed([1, 2, 3])` is `[3, 6, 5]`. Preallocate and fill by index. First, one line for the new list.",
 'plain-carry': "`row` holds any whole numbers. Write `smooth_in_place(row)`: in place, with no second list, each cell becomes itself plus the numbers its two neighbors held *before* the change, with a missing neighbor counting as 0. `[1, 2, 3]` becomes `[3, 6, 5]`. The numbers can be anything, so nothing can be packed into a cell. First, one line for the carried value: which cell's number it is, and its starting value.",
 'side-left': "`heights` is a list of wall heights. Write `tallest_upto(heights, i)`: the tallest wall among positions 0 to `i`, with position `i` included. No `max()`. First, one line for `best`: which walls it covers and its starting value.",
 'side-right': "`heights` is a list of wall heights. Write `tallest_from(heights, i)`: the tallest wall among positions `i` to the end, with position `i` included. `tallest_from([3, 0, 2], 1)` is 2. No `max()`. First, one line for `best`: which walls it covers and its starting value.",
 'side-level': "Write `level_at(heights, i)`: the height water rises to above position `i` of a row of walls, which is the lower of the tallest wall at or left of `i` and the tallest wall at or right of `i`. `level_at([3, 0, 2], 1)` is 2. No `min()`. First, one line each for the two values you compare.",
 'plain-at': "Write `water_at(heights, i)`: how much water stands above position `i` of a row of walls, which is the level there minus the wall already standing there. `water_at([3, 0, 2], 1)` is 2, and `water_at([3, 0, 2], 0)` is 0. First, one line saying why the result is never negative.",
 'plain-total': "Write `trapped_plain(heights)`: the total water a row of walls holds, by adding up the water above every position. `trapped_plain([3, 0, 2])` is 2, and an empty row holds 0. First, one line for the carried total.",
 'lists-left': "`heights` is a list of wall heights. Write `left_tallest(heights)`: a new list the same length as `heights`, in which item `i` is the tallest wall among positions 0 to `i`. One pass, with a carried value. `left_tallest([1, 4, 2, 5])` is `[1, 4, 4, 5]`. First, one line for `out[i]` and one for the value you carry.",
 'lists-right': "`heights` is a list of wall heights. Write `right_tallest(heights)`: a new list the same length as `heights`, in which item `i` is the tallest wall among positions `i` to the end. One pass, with a carried value. `right_tallest([1, 4, 2, 5])` is `[5, 5, 5, 5]`, and `right_tallest([3, 0, 2])` is `[3, 2, 2]`. First, one line for `out[i]` and one for the value you carry.",
 'lists-levels': "Write `levels(heights)`: a new list in which item `i` is the level at position `i` of a row of walls, the smaller of the tallest wall at or left of `i` and the tallest wall at or right of `i`. Make it from the two given lists, with no rereading of the row. `levels([3, 0, 2])` is `[3, 2, 2]`, and `levels([4, 1, 0, 3])` is `[4, 3, 3, 3]`. First, one line for the new list.",
 'lists-total': "Write `trapped_lists(heights)`: the total water a row of walls holds, from the list of levels. `trapped_lists([4, 1, 0, 3])` is 5. First, one line for the carried total.",
 'ends-walk': "`heights` is a list of wall heights. Write `tallest_by_ends(heights)`: the tallest wall of the row, or 0 for an empty row, found by walking in from both ends. Each end carries its own running max, and the side with the smaller one moves. No `max()`. First, one line each for `lo`, `hi`, `left` and `right`.",
 'ends-levels': "`heights` is a list of wall heights. The level at position `i` is the lower of the tallest wall at or left of `i` and the tallest wall at or right of `i`. Write `levels_by_ends(heights)`: a new list of the level at every position, made by walking in from both ends with one carried max per end and no lists of maxima. Preallocate, and fill each slot at the moment its position is read. `levels_by_ends([4, 1, 0, 3])` is `[4, 3, 3, 3]`. First, one line each for `lo`, `hi`, `left` and `right`, and one for the new list.",
 'pass-total': "`heights` is a row of walls, each one unit wide. Rain falls and runs off both ends. Write `trapped(heights)`: the total water the row holds, in one pass and with no lists. `trapped([4, 1, 0, 3])` is 5, and an empty row holds 0. First, one line each for `lo`, `hi`, `left`, `right` and `total`.",
 'pass-deepest': "`heights` is a row of walls, each one unit wide, and rain has filled it. Write `deepest(heights)`: the most water standing above any one position, or 0 when the row holds none. `deepest([4, 1, 0, 3])` is 3, the water above position 2. One pass and no lists. First, one line each for `lo`, `hi`, `left` and `right`, and one for the largest value you carry.",
 'pass-wet': "`heights` is a row of walls, each one unit wide, and rain has filled it. Write `wet_count(heights)`: how many positions have any water above them. `wet_count([4, 1, 0, 3])` is 2, and `wet_count([2, 0, 2, 0, 2])` is 2. One pass and no lists. First, one line each for `lo`, `hi`, `left` and `right`, and one for the count.",
 'near-level': "`heights` is a list of wall heights. Write `level_near(heights, i, k)`: the level at position `i` when only walls within `k` positions count. The left side is the tallest of positions `i - k` to `i`, the right side is the tallest of `i` to `i + k`, a position off the row is left out, and the level is the lower side. No `max()` or `min()`. First, one line for each side: which positions it covers.",
 'near-total': "Write `trapped_near(heights, k)`: the total water a row of walls holds when each position is held in only by walls within `k` positions of it, which is the sum over every position of its level minus its wall. `trapped_near([5, 0, 0, 1, 0, 5], 1)` is 1, and with `k = 5` it is 19. First, one line for the carried total.",
 'plain-first': "Write `first_missing_plain(xs)`: the smallest positive integer that is not in `xs`, the plain way: try each candidate in turn with `in`. First, one line for `v`: what is known about the values below it, and its starting value.",
 'plain-above': "Write `first_missing_above(xs, k)`: the smallest integer above `k` that is not in `xs`, one candidate at a time. `first_missing_above([3, 4, -1, 1], 2)` is 5, and with `k = 0` it is 2. First, one line for the candidate.",
 'flags-home': "Slot `i` of a list of `n` items stands for the value `i + 1`. Write `home(v, n)`: the slot where the value `v` belongs, or `None` when `v` has no slot in a list of `n` items. `home(1, 4)` is 0, `home(4, 4)` is 3, and `home(5, 4)` is `None`. First, one line for `h`.",
 'flags-seen': "Write `seen_flags(xs)`: a new list of `n` booleans, where `n` is `len(xs)`, in which item `i` is `True` when the value `i + 1` is in `xs`. `seen_flags([3, 4, -1, 1])` is `[True, False, True, True]`. One pass over `xs`. First, one line for the new list.",
 'flags-first': "Write `first_missing_flags(xs)`: the smallest positive integer that is not in `xs`, found by scanning the flags. First, one line for the slot being checked, and one saying what the answer is when every flag is `True`.",
 'swap-once': "Slot `i` of `xs` stands for the value `i + 1`, and a value's home is the slot that stands for it. Write `send_home(xs, i)`: swap the item in slot `i` into its home slot. Nothing moves when the item has no home, or when its home slot already holds that value. It makes at most one swap. First, one line for `h`.",
 'swap-report': "Slot `i` of `xs` stands for the value `i + 1`, and a value's home is the slot that stands for it. Write `sent_home(xs, i)`: swap the item in slot `i` into its home slot, and return `True` when it swapped and `False` when nothing moved. Nothing moves when the item has no home, or when its home slot already holds that value. First, one line for `h`.",
 'settle-slot': "Slot `i` of `xs` stands for the value `i + 1`, and a value's home is the slot that stands for it. Write `settle(xs, i)`: keep swapping the item in slot `i` into its home slot until the item in slot `i` has no home or its home already holds that value. `settle([3, 4, -1, 1], 1)` leaves `[1, -1, 3, 4]`. First, one line for `h`, and one saying when slot `i` is settled.",
 'settle-count': "Slot `i` of `xs` stands for the value `i + 1`, and a value's home is the slot that stands for it. Write `settle_count(xs, i)`: keep swapping the item in slot `i` into its home slot until the item there has no home or its home already holds that value, and return how many swaps it made. `settle_count([3, 4, -1, 1], 1)` is 3. First, one line for `h`, one saying when slot `i` is settled, and one for the count.",
 'all-settle': "Slot `i` of `xs` stands for the value `i + 1`, and a value's home is the slot that stands for it. Write `settle_all(xs)`: settle every slot from left to right: keep swapping the item in the slot into its home slot until that item has no home or its home already holds that value. Afterward slot `v - 1` holds `v` for every `v` from 1 to `n` that was in `xs`, and no item is lost. First, one line for `i` and one for `h`.",
 'all-away': "Slot `i` of `xs` stands for the value `i + 1`, and a slot that holds its own value is at home. Write `first_away(xs)`: the first slot that is not at home, or `n` when every slot is at home. `first_away([1, 2, 5, 4])` is 2, and `first_away([1, 2, 3])` is 3. First, one line for the slot being checked.",
 'all-first': "Write `first_missing(xs)`: the smallest positive integer that is not in `xs`, with no second list. First, one line saying what is true of `xs` after `settle_all`, and one saying which value slot `i` stands for.",
 'other-all': "Write `all_missing(xs)`: a list of every value from 1 to `n` that is not in `xs`, in rising order, where `n` is `len(xs)`. `all_missing([2, 2, 5, 9])` is `[1, 3, 4]`. First, one line for the list you build.",
 'other-zero': "Write `first_missing_zero(xs)`: the smallest of 0, 1, 2 and so on that is not in `xs`. `first_missing_zero([0, 1, 3])` is 2, and `first_missing_zero([1, 2])` is 0. No second list. First, one line saying which value slot `i` stands for and which slot the value `v` belongs in. Write the code from that line.",
 'none-repeat': "Write `first_repeat(xs)`: reading from the left, the first item that equals an item before it, or `None` when no item repeats. `first_repeat([5, 1000000000, 5])` is 5, and `first_repeat([1, 2, 2, 1])` is 2. First, one line for `i` and one for `j`.",
 'none-small': "Write `first_repeat_small(xs)`: reading from the left, the first item that equals an item before it, or `None` when no item repeats, in one pass, with a list of flags. `first_repeat_small([2, 3, 3, 2])` is 3. First, one line for the flags: what `seen[i]` says, and about which value.",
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
    secs=[]
    for e in m.EXERCISES.values():
        if e.section not in secs: secs.append(e.section)
    assert len(secs)==len(m.ATOMS),(f,len(secs),len(m.ATOMS))
    out=[]
    for k,e in m.EXERCISES.items():
        if k in SKIP: continue
        front=OVR.get(k) or clean(e.prompt)
        setup=e.setup or ""
        for r in e.requires:
            front=GIVEN[r]+" "+front
        deep=[r for r in needed(m.EXERCISES,k) if r not in e.requires]   # helpers the given ones call, first
        for r in [*e.requires,*reversed(deep)]:
            setup=(code_only(m.EXERCISES[r].solution)+("\n\n"+setup if setup else "")).strip()
        if re.search(r"\babove\b(?! `)|this time|again\b|as in 0|One thing|Same ", front) and nn!='01': left.append((k,front))
        c={"front":front,"setup":setup,"solution":e.solution,"tests":e.tests,"notes":e.notes or "","source":"dsa/"+nb,   # the Source the cards already carry in Anki; card_rewrites matches on it
          
           "tags":["dsa","arrays",topic,"atom::"+m.ATOMS[secs.index(e.section)],"src::notebook-exercise"]}
        if e.pythonic: c["pythonic"]=e.pythonic
        if e.spec: c["spec"]=e.spec   # the given block (tools/dsa_spec.py)
        if e.rating is not None: c["rating"]=e.rating   # the card inherits the exercise's rating
        c=card_rewrites.apply(c,f"{nn}-exercises#{len(out)}")   # definition-line wording for 02-08
        out.append(c)
    if CHECK is not None:
        for i,c in enumerate(out):
            for prob in dsa_spec.all_problems(c): print(f"{nn}-exercises#{i} ({c['front'][:40]}...): {prob}")
        continue
    json.dump(out,open(f'arrays/cards{nn}-exercises.json','w'),indent=1,ensure_ascii=False)
    print(nn,len(out))
for k,fr in left: print('CHECK',k,'|',fr)
