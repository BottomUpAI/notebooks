# Atom map

An atom is an idiom: bigger than a token, smaller than a pattern. Atoms nest. A composition of drilled atoms becomes an atom in its own right (Kind `composition`), so every new row is one step past what's already drilled, never a leap. **Drilled** means its notebook is finished and its cards exist. At standup, Claude checks the next row, makes sure its notebook is drafted (`tools/dsa_sync.py`), and pulls only the LeetCode problems it unlocks. That's up to **3 problems per newly unlocked set**, the rest left for cards and later.

Status: `planned`, `drafted` (notebook ready), `done` (notebook finished), `drilled` (cards exist).

## Arrays

| Atom | Kind | Needs | Taught in | Problems | Status |
|---|---|---|---|---|---|
| Traversal: by value, by index, enumerate, values backwards, index backwards, neighbors (zip), carried state, early exit, steps | atom | — | `arrays/01-traversal` | — | drilled |
| The manual-index `while` loop: step, stop condition, two bounds | atom | traversal | `arrays/02-while-loops` | — | drilled |
| Advance while a condition holds (run end, skip spaces) | atom | `while` loop | `arrays/02-while-loops` | — | drilled |
| Move left, testing the current item (`j >= 0`; stops one before the stretch) | atom | advance while | `arrays/02-while-loops` | — | drilled |
| Move left, peeking at the item before (`j > 0`; stops on the stretch's start) | atom | move left | `arrays/02-while-loops` | — | drilled |
| Run-length: count runs, compress | composition | advance while | `arrays/02-while-loops` | — | drilled |
| Invariants as asserts | atom | `while` loop | `arrays/02-while-loops` | — | drilled |
| Three questions for a loop index: why the meaning line is true before the first pass (usually: the stretch is empty), why one step keeps it true, what you know when the test fails (meaning + negated test = the answer) | atom | invariants | `arrays/03-ranges` (opens it) | — | drilled |
| Half-open ranges `[lo, hi)`: length, emptiness, overlap, splitting into pieces | atom | `while` loop, three questions | `arrays/03-ranges` | — | drilled |
| Closed ranges `[lo, hi]`: length, emptiness, overlap, splitting at mid (binary search's split) | atom | half-open ranges | `arrays/03-ranges` | — | drilled |

**For 03-ranges:** Nathan's recurring slip is a boundary specified wrong and then patched downstream (`+ 1` here, `- 1` there) instead of re-specified. The notebook opens with the three-questions atom, using his own two slips from 02 as worked examples, one per left-moving form:

- `trimmed_length` (peek form; meaning "everything from `j` on is a space"). He started at `len(s) - 1`. His first written reasoning took `len(s)` as making the *test* `s[j - 1] == ' '` true; it makes the *meaning line* true, vacuously, since `s[len(s):]` is empty. He also read the exit as "j is the first space", which fails when there are no trailing spaces; the exit fact is meaning + failed test.
- `trailing_nines` (test-current form; meaning "everything *after* `j` is a 9"), true at `len(digits) - 1` for the same reason.

The two forms differ only in which side of `j` the stretch sits on (after `j` vs from `j`); both start where it's empty. After the opener, every exercise asks for the meaning line and the three answers as comments before the code. When a check fails, go back to the meaning line, not the symptom.
| Neighbors by index: `for i in range(1, n)`, reading and writing `xs[i - 1]` | atom | traversal | `arrays/04-index-arithmetic` | | drilled |
| Index arithmetic: midpoints, wraparound with `%`, mirror index `n - 1 - i` | atom | ranges | `arrays/04-index-arithmetic` | | drilled |
| Swaps: `xs[i], xs[j] = xs[j], xs[i]` | atom | index arithmetic | `arrays/04-index-arithmetic` | | drilled |
| Two pointers from the ends (`while lo < hi`) | atom | ranges, invariants | `arrays/05-two-pointers` | Valid Palindrome, Two Sum II | drilled |
| In-place reversal | composition | two pointers from the ends, swaps | `arrays/05-two-pointers` | Reverse String | drilled |
| One end at a time (sorted input): move whichever pointer the comparison rules out | composition | two pointers from the ends | `arrays/05-two-pointers` | Two Sum II | drilled |
| Fast and slow pointers (same direction) | atom | `while` loop, invariants | `arrays/06-write-pointer` | | drilled |
| Write pointer: compact in place (keep, skip, overwrite) | composition | fast and slow pointers | `arrays/06-write-pointer` | **Remove Element** (first problem), Remove Duplicates from Sorted Array, Move Zeroes | drilled |
| Building results: append | atom | traversal | `arrays/07-building-results` | | drilled |
| Building results: preallocate `[0] * n` and fill by index | atom | traversal | `arrays/07-building-results` | Concatenation of Array | drilled |
| Building results: fill from both ends | composition | preallocate, two pointers from the ends | `arrays/07-building-results` | Squares of a Sorted Array, Merge Sorted Array | drilled |
| Running sums | atom | carried state | `arrays/08-running-values` | | drilled |
| Running max/min (initialize from `xs[0]` or `±inf`) | atom | carried state, invariants | `arrays/08-running-values` | Best Time to Buy and Sell Stock | drilled |
| Prefix sums: `prefix[i]` = sum of `xs[:i]`, range sum as a difference | composition | running sums, ranges | `arrays/08-running-values` | Range Sum Query, Subarray Sum Equals K | drilled |

### Array tricks

Each trick notebook states its invariant first and includes a case where the trick doesn't apply.

| Trick | Kind | Needs | Taught in | Problem | Status |
|---|---|---|---|---|---|
| Prefix and suffix products | composition | prefix sums, fill from both ends | `arrays/09-prefix-suffix` | Product of Array Except Self | drilled |
| Triple reversal | composition | in-place reversal, index arithmetic | `arrays/10-triple-reversal` | Rotate Array | drafted |
| Dutch flag (three pointers); the two-color case is just the write pointer | composition | write pointer, swaps, invariants | `arrays/11-dutch-flag` | Sort Colors | drafted |
| Two states in one cell | composition | neighbors by index, preallocate | `arrays/12-two-states` | Game of Life | drafted |
| Running maxima from both ends | composition | running max/min, two pointers from the ends | `arrays/13-maxima-both-ends` | Trapping Rain Water | drafted |
| The index as a hash, in place | composition | swaps, index arithmetic, invariants | `arrays/14-index-as-hash` | First Missing Positive | drafted |

Notebooks 10 to 14 were reset on Dec 6 for a second pass from blank, and rewritten since; their cards in Anki were drawn from the versions before the reset. When one of those cards doesn't match the notebook, check it against the notebook's current text and fix the card.

### Whole problems

After the atoms and tricks: whole problems under neutral names, built only from the rows above. No heading or prompt names the atom; picking it is the practice. Each Reference ends with a "Built from" line naming the atoms and their notebooks.

| Set | Kind | Needs | Taught in | Problems | Status |
|---|---|---|---|---|---|
| Whole problems for arrays (nine: three short, five medium, one long) | whole problems | every row above | `arrays/15-whole-problems` | — | drafted |

## Later

Linked lists come in with hashing; their first composition is the **LRU cache** (hash map + doubly linked list: get, put, evict; LeetCode LRU Cache), moved here from the retired system design notebooks (Nov 10).

Hashing and counting, sliding window, binary search, monotonic stack, heap and top-k, intervals, grids (bounds, neighborhoods, visited sets), BFS and DFS, topological sort, union-find, Dijkstra, backtracking and DP. Each follows the same rules. See the Nov 6 note (`docs/2026-11-06-dsa-scenario-notebooks.md` in the private boot-camp folder) for the element list.
