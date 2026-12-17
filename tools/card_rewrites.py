"""Definition-line wording for the cards of notebooks 02 to 08 (decided 2026-11-23).

Those notebooks teach "meaning line and three answers" (start, step, exit). Since
notebook 09 a solution opens with one comment line per thing it keeps: what it holds,
which items it covers, its starting value. This module turns the older cards into
that form without touching the notebooks:

- refront() rewords the sentence of a front that asks for the old comments;
- BLOCKS gives the definition lines that replace a reference's old comment block;
- NOTES rewords notes that name the old lines.

tools/exercise_cards.py calls apply() on every card it generates, so regenerating
keeps the wording. Run this file to apply it to arrays/cards0[2-8]*.json and to
the notes already in Anki (Anki open):

    uv run tools/card_rewrites.py [--dry-run]

Keys are "<file stem after 'cards'>#<index>", with the function name checked.
"""

from __future__ import annotations

import re

P = "one comment line for each thing you keep: what it holds, which items it covers, its starting value"
EACH = "what it holds, which items it covers, its starting value"

_RULES = [
    (r"First, as comments: the meaning line \(`# meaning: xs\[:j\] is all zeros`\), then start, step and exit\.",
     f"First, as a comment, one line for `j`: {EACH}."),
    (r"Write the meaning line and the start, step and exit answers as comments first, then the `while` loop\.",
     f"First, as a comment, one line for the index you keep: {EACH}. Then the `while` loop."),
    (r"; meaning lines and three answers first, and say why", f". First, {P}, and say why"),
    (r"One pass after a `sum\(xs\)`; meaning line and three answers first\.", f"One pass after a `sum(xs)`. First, {P}."),
    (r"Two lists are growing, so write a meaning line for each, then the three answers; a short last chunk is an exit question\.",
     f"Two lists are growing, so first write one comment line for each: {EACH}. Say what is still in hand when the loop ends."),
    (r"Two values are carried(?:, so write a meaning line for each, then the three answers|; a meaning line for each first)\.",
     f"Two values are carried, so first write one comment line for each: {EACH}."),
    (r"A meaning line for each write pointer and three answers first; the exit answer says why no slot is left empty\.",
     f"First, one comment line for each write pointer: {EACH}. Say why no slot is left empty."),
    (r"Meaning line for the pair of indices(?: and three answers)? first; what's left when the loop ends is an exit question\.",
     f"First, one comment line for the pair of indices and one for the list you build: what each holds, which items it covers, its starting value. Say what's left when the loop ends."),
    (r"Meaning line for the pair of indices first\.",
     f"First, one comment line for the pair of indices and one for anything else you keep: what each holds, which items it covers, its starting value."),
    (r"Meaning line for the helper first\.", f"First, one comment line for the helper's pair of indices: {EACH}."),
    (r"write the meaning line for the reversal first\.",
     f"write one comment line for the reversal's pair of indices first: {EACH}."),
    (r"(?:Both meaning lines|Meaning lines)(?: and (?:the )?three answers)? for the compaction first",
     f"First, one comment line for each pointer of the compaction: {EACH}"),
    (r"(?:Both meaning lines|Meaning lines)(?: and (?:the )?three answers)? first",
     f"First, one comment line for each pointer: {EACH}"),
    (r"[Mm]eaning line(?: and three answers)? first", f"First, {P}"),
    # tails that named the old answers
    (r"; the return comes from the exit answer\.", ". The return should follow from those lines, with no patching."),
    (r"[;,] (?:saying how (`w` is tied to `lo` and `hi`); )?the middle item is an exit question\.",
     lambda m: (f", saying how {m.group(1)}" if m.group(1) else "") + ". Say what happens to a middle item when the loop ends."),
    (r", with the step answer for both branches\.", ", and say why each branch may move its pointer."),
    (r"; the exit answer says why", ". Say why"),
    (r"; the exit answer needs the fact", ". Why every slot gets filled needs the fact"),
    (r"The last run is an exit question\.", "Say what happens to the last run when the loop ends."),
    # a request that used to hang off the old sentence becomes its own sentence
    (r"(its starting value), and say ", r"\1. Also say "),
    (r"(its starting value)[;:] say ", r"\1. Say "),
    (r"(its starting value), saying how ", r"\1. Say how "),
    (r"(its starting value); the tie rule", r"\1. The tie rule"),
]
_RULES = [(re.compile(a), b) for a, b in _RULES]
OLD = re.compile(r"meaning line|three answers|exit answer|exit question|step answer|start, step and exit", re.I)


def refront(s: str) -> str:
    for pat, new in _RULES:
        s = pat.sub(new, s)
    return s


LOHI = "start at 0 and len(xs) - 1"
READ = "# r = how much of xs has been read: xs[:r]; starts at 0\n"
BLOCKS = {
    # ---- 03 ranges
    "03-exercises@three-leading:leading_zeros": "# j = how many leading items are known to be 0: xs[:j] is all zeros; starts at 0",
    "03-exercises@three-strip:strip_len": "# j = where the trailing x's begin: xs[j:] is all x; starts at len(xs)",
    "03-exercises@three-count-trailing:count_trailing": "# j = index of the item being tested: xs[j + 1:] is all x; starts at len(xs) - 1\n# the copies are xs[j + 1:], so there are len(xs) - 1 - j of them",
    "03-exercises@half-sum:range_sum": "# i = next index to add, from lo up to hi\n# t = sum of xs[lo:i]; starts at 0",
    "03-exercises@half-chunks:chunks": "# lo  = start of the next piece; starts at 0\n# out = the pieces so far as (lo, hi) pairs, covering [0, lo) end to start; starts empty",
    "03-exercises@closed-sum:closed_sum": "# i = next index to add, from lo up to hi inclusive, so the loop ends at hi + 1\n# t = sum of xs[lo:i]; starts at 0",
    "03#0:prefix_below": "# j = how many leading items are known to be below limit: xs[:j] is all below limit; starts at 0",
    "03#1:last_run_start": "# j = where the last run is known to begin: everything in xs[j:] equals the last item; starts at len(xs)",
    "03#2:trailing_negatives": "# j = index of the item being tested: everything in xs[j + 1:] is negative; starts at len(xs) - 1\n# the negatives are xs[j + 1:], so there are len(xs) - 1 - j of them",
    "03#3:count_in": "# i = next index to look at, from lo up to hi\n# c = how many x are in xs[lo:i]; starts at 0",
    "03#6:count_between": "# i = next index to look at, from first up to last inclusive, so the loop ends at last + 1\n# c = how many x are in xs[first:i]; starts at 0",
    # ---- 05 two pointers
    "05-exercises@ends-mirror:is_mirror": f"# lo, hi = the ends of the part not yet checked: every pair outside [lo, hi] matches; {LOHI}",
    "05-exercises@ends-depth:mirror_depth": f"# lo, hi = the ends of the part not yet checked: every pair outside [lo, hi] matches; {LOHI}\n# lo is also how many pairs have matched",
    "05-exercises@ends-count:count_mismatches": f"# lo, hi = the ends of the part not yet checked; {LOHI}\n# n = how many pairs outside [lo, hi] don't match; starts at 0",
    "05-exercises@ends-fold:fold": f"# lo, hi = the ends of the part not yet used; {LOHI}\n# out = the sums of the pairs outside [lo, hi], outermost first; starts empty\n# lo == hi at the end means one middle item is still unused",
    "05-exercises@rev-whole:reverse_in_place": f"# lo, hi = the ends of the part not yet swapped: outside [lo, hi], every item is in its final place; {LOHI}",
    "05-exercises@rev-fill:mirror_fill": f"# lo, hi = the ends of the part not yet done: every pair outside [lo, hi] matches, and the left items are unchanged; {LOHI}",
    "05-exercises@one-has-pair:has_pair_sum": f"# lo, hi = the ends of the indices still in play: no pair using an index outside [lo, hi] sums to t; {LOHI}\n# s < t: xs[lo] plus anything in [lo, hi] is at most s, so lo is settled\n# s > t: xs[hi] plus anything in [lo, hi] is at least s, so hi is settled",
    "05-exercises@one-best:best_under": f"# lo, hi = the ends of the indices still in play; {LOHI}\n# best = largest qualifying sum among pairs using an index outside [lo, hi]; None while there are none\n# s <= t: xs[hi] is lo's largest partner left, so s is lo's best and lo is settled\n# s > t: xs[hi] plus anything in [lo, hi] is at least s, so hi is settled",
    "05-exercises@one-count:count_pairs_under": f"# lo, hi = the ends of the indices still in play; {LOHI}\n# n = how many qualifying pairs use an index outside [lo, hi]; starts at 0\n# s < t: xs[lo] works with every index in (lo, hi], which is hi - lo pairs, and lo is settled\n# otherwise: xs[hi] plus anything in [lo, hi) is at least s, so hi is settled",
    "05#0:nested": "# lo, hi = the ends of the part not yet checked: every pair outside [lo, hi] is an opener with its own closer; start at 0 and len(s) - 1",
    "05#1:max_pair": f"# lo, hi = the ends of the part not yet paired; {LOHI}\n# best = largest sum among the pairs outside [lo, hi]; None while there are none",
    "05#2:reverse_part": "# i, j = the ends of the part of xs[lo:hi] not yet swapped: inside xs[lo:hi], every item outside [i, j] is in its final place; start at lo and hi - 1",
    "05#3:reverse_part": "# i, j = the ends of the part of xs[lo:hi] not yet swapped: inside xs[lo:hi], every item outside [i, j] is in its final place; start at lo and hi - 1",
    "05#4:pair_indices": f"# lo, hi = the ends of the indices still in play: no pair using an index outside [lo, hi] sums to t; {LOHI}",
    "05#5:closest_sum": f"# lo, hi = the ends of the indices still in play; {LOHI}\n# best = nearest sum to t among pairs using an index outside [lo, hi]; None while there are none",
    # ---- 06 write pointer
    "06-exercises@fs-subsequence:is_subsequence": "# j = how much of xs has been read: xs[:j]; starts at 0\n# i = how much of sub has been found: sub[:i] appears in xs[:j], in order; starts at 0",
    "06-exercises@fs-matched:matched": "# j = how much of xs has been read: xs[:j]; starts at 0\n# i = how much of sub has been found: sub[:i] appears in xs[:j], in order; starts at 0",
    "06-exercises@fs-distinct-sorted:count_distinct": "# f = how much of xs has been read: xs[:f]; starts at 1 (an empty xs is handled first)\n# s = index of the newest distinct value in xs[:f]; starts at 0\n# count = how many distinct values are in xs[:f]; starts at 1",
    "06-exercises@fs-first-gap:first_missing": "# i = how much of xs is known to be in ys: every value in xs[:i]; starts at 0\n# j = how much of ys is ruled out for xs[i]: every value in ys[:j] is smaller than xs[i]; starts at 0",
    "06-exercises@wp-keep-positive:keep_positive": READ + "# w = how many items are kept: xs[:w] holds the kept items of xs[:r], in order; starts at 0",
    "06-exercises@wp-drop-value:drop_value": READ + "# w = how many items are kept: xs[:w] holds the items of xs[:r] that aren't x, in order; starts at 0",
    "06-exercises@wp-zeros-to-end:zeros_to_end": READ + "# w = how many items are kept: xs[:w] holds the nonzero items of xs[:r], in order; starts at 0\n# after the loop the zeros belong in xs[w:]",
    "06-exercises@wp-dedupe-sorted:dedupe": READ + "# w = how many items are kept: xs[:w] holds one copy of each value in xs[:r], in order; starts at 0",
    "06#0:common_count": "# i, j = how much of xs and ys has been compared: nothing in xs[:i] or ys[:j] matches anything left; start at 0\n# n = how many values xs[:i] and ys[:j] share; starts at 0",
    "06#1:match_end": "# j = how much of xs has been read: xs[:j]; starts at 0\n# i = how much of sub has been found: sub[:i] appears in xs[:j], in order, and no more of sub does; starts at 0",
    "06#2:drop_short": "# r = how much of words has been read: words[:r]; starts at 0\n# w = how many words are kept: words[:w] holds the words of words[:r] with at least n letters, in order; starts at 0",
    "06#3:dedupe_two": READ + "# w = how many items are kept: xs[:w] holds the items of xs[:r], at most two copies of each value, in order; starts at 0",
    "06#4:drop_none": READ + "# w = how many items are kept: xs[:w] holds the items of xs[:r] that aren't None, in order; starts at 0",
    # ---- 07 building results
    "07-exercises@app-evens:evens": "# out = the even items read so far, in order; starts empty",
    "07-exercises@app-expand:expand": "# out = the expansion of the pairs read so far, in order; starts empty",
    "07-exercises@app-chunk:chunk": "# out = the full chunks of the items read so far; starts empty\n# row = the items read since the last full chunk, fewer than k of them; starts empty",
    "07-exercises@app-merge:merge": "# i, j = how much of xs and ys has been used: xs[:i] and ys[:j]; start at 0\n# out  = xs[:i] and ys[:j] merged, in order, with nothing bigger than anything left; starts empty",
    "07-exercises@pre-twice:twice": "# i = how many items are placed: for every j < i, out[j] and out[j + n] hold xs[j], with n = len(xs); starts at 0",
    "07-exercises@pre-reversed:reversed_copy": "# i = how many items are placed: for every j < i, out[n - 1 - j] holds xs[j]; starts at 0",
    "07-exercises@pre-interleave:interleave": "# i = how many pairs are placed: for every j < i, out[2 * j] holds xs[j] and out[2 * j + 1] holds ys[j]; starts at 0",
    "07-exercises@pre-place:place": "# i = how many items are placed: for every j < i, out[where[j]] holds xs[j]; starts at 0",
    "07-exercises@pre-identity:identity": "# i = how many rows are built: out holds rows 0 to i - 1, each its own list with its 1 in place; starts at 0",
    "07-exercises@both-squares:sorted_squares": "# lo, hi = the ends of the items not yet squared; start at 0 and n - 1\n# w = the next slot to fill, from the back: out[w + 1:] holds the squares of the items outside [lo, hi], in final order,\n#     and none of them is smaller than any square still inside; starts at n - 1\n# unread items are hi - lo + 1 and unfilled slots are w + 1, and the two stay equal",
    "07-exercises@both-desc:squares_descending": "# lo, hi = the ends of the items not yet squared; start at 0 and n - 1\n# w = the next slot to fill, from the front: out[:w] holds the squares of the items outside [lo, hi], largest first,\n#     and none of them is smaller than any square still inside; starts at 0",
    "07-exercises@both-split:split_parity": "# f = the next slot from the front: out[:f] holds the even items read so far, in order; starts at 0\n# b = the next slot from the back: out[b + 1:] holds the odd items read so far, the first one last; starts at n - 1\n# each item read fills one slot, so after n items f == b + 1 and the stretches meet with no gap",
    "07-exercises@both-merge-back:merge_into": "# i, j = the last unplaced items: xs[:i + 1] and ys[:j + 1] are not yet placed; start at m - 1 and len(ys) - 1\n# w = the next slot to fill, from the back: xs[w + 1:] holds every placed item, in final order,\n#     and none is smaller than any unplaced one; starts at len(xs) - 1\n# unplaced items are (i + 1) + (j + 1) and unfilled slots are w + 1, so w == i + j + 1 >= i:\n#     a write lands at or past i, never on an unread item before it",
    "07#0:runs": "# out = a (value, length) pair for every run that ends inside xs[:i]; starts empty\n# n   = the length so far of the run that hasn't ended; starts at 0",
    "07#1:only_in_first": "# i, j = how much of xs and ys has been compared: nothing in ys[:j] equals anything in xs[i:]; start at 0\n# out  = the items of xs[:i] that aren't in ys, in order; starts empty",
    "07#2:invert": "# i = how many items are placed: for every j < i, out[perm[j]] holds j; starts at 0",
    "07#3:transpose": "# i = how many rows of grid are placed: for every row a < i and every column b, out[b][a] holds grid[a][b]; starts at 0",
    "07#4:sorted_distances": "# lo, hi = the ends of the items not yet placed; start at 0 and n - 1\n# w = the next slot to fill, from the back: out[w + 1:] holds the distances of the items outside [lo, hi], in final order,\n#     and none of them is smaller than any distance still inside; starts at n - 1\n# unplaced items are hi - lo + 1 and unfilled slots are w + 1, and the two stay equal",
    "07#5:outside_in": "# lo, hi = the ends of the items not yet copied; start at 0 and n - 1\n# w = the next slot to fill: out[:w] holds the items outside [lo, hi], alternating front then back; starts at 0\n# two slots are written for every step inward, so w == 2 * lo",
    # ---- 08 running values
    "08-exercises@sum-running:running_sums": "# t   = sum of the items read so far; starts at 0\n# out = every total up to here, one per item read; starts empty",
    "08-exercises@sum-reach:first_reach": "# k = how many items have been added: no prefix shorter than k reaches goal; starts at 0\n# t = sum of xs[:k]; starts at 0",
    "08-exercises@sum-balance:balance_point": "# total = sum of every item\n# left  = sum of xs[:i], and no index before i balances; starts at 0\n# the right side of i is total - left - xs[i]",
    "08-exercises@max-arg:argmax": "# best = index of the first largest item in xs[:i]; starts at 0, with i from 1\n# a tie keeps the earlier one, so only a strictly larger item replaces it",
    "08-exercises@max-records:records": "# best = largest item read so far; -inf while there are none\n# n    = how many records are among the items read; starts at 0",
    "08-exercises@max-smallest-or:smallest_or": "# best = smallest item read so far; None while nothing has been read\n# best is None at the end only for an empty list, and then the answer is default",
    "08-exercises@max-rise:max_rise": "# low  = smallest price read so far; inf while there are none\n# best = largest rise between two prices read so far; starts at 0",
    "08-exercises@pfx-build:prefix_sums": "# prefix[j] = sum of xs[:j], for j from 0 to n      so prefix[0] = 0, and there are n + 1 slots",
    "08-exercises@pfx-window:best_window": "# lo   = start of the next window to try; starts at 1\n# best = largest sum among the windows that start before lo; starts as the window at 0, which exists because k <= n\n# the last window starts at n - k, because lo + k can be at most n",
    "08#0:first_dip": "# t = sum of xs[:i], and no total through an index before i is negative; starts at 0",
    "08#1:last_argmin": "# best = index of the last smallest item in xs[:i]; starts at 0, with i from 1",
    "08#2:max_drop": "# high = largest reading read so far; -inf while there are none\n# best = largest drop between two readings read so far; starts at 0",
    "08#3:window_sums": "# prefix[j] = sum of xs[:j], for j from 0 to n\n# out = the sum of xs[j:j + k] for every j < lo; starts empty",
}

NOTES = [
    ("Meaning line: everything after j is a 0.", "What `j` holds: everything after `j` is a 0."),
    ("Meaning line: everything from j on is a 0.", "What `j` holds: everything from `j` on is a 0."),
    ("Same meaning line, so the same start, test and return.", "`j` holds the same thing, so the start, the test and the return are the same."),
    ("it comes from the meaning line, since", "it comes from the line saying what `j` holds, since"),
    ("the exit answer names the two cases, and only", "the loop ends with lo > hi or lo == hi, and only"),
    ("is the lo == hi case of the exit answer: one item", "is the lo == hi case: one item"),
    ("The exit answer says exactly which slots to fill:", "What `w` holds says exactly which slots to fill:"),
    ("The exit answer says xs[:w] is everything kept,", "When the loop ends, xs[:w] is everything kept,"),
    ("and the exit answer says which.", "the one for the list that isn't used up."),
    ("so the exit answer has to treat them separately.", "so they have to be treated separately after the loop."),
    ("That arithmetic comes from the meaning line,", "That arithmetic comes from the line saying what `j` holds,"),
    ("At exit: the meaning, plus either", "At the end: what `j` holds, plus either"),
    ("meaning line", "definition line"),
    ("Meaning line", "Definition line"),
]


def _func(sol: str) -> str:
    m = re.search(r"def (\w+)\(", sol)
    return m.group(1) if m else "?"


def apply(card: dict, stem_idx: str) -> dict:
    """The card in definition-line wording. `stem_idx` is like '05#3' for a hand-written card, or
    '05-exercises@ends-mirror' for a generated one: keyed by its exercise's stable name, since a
    position shifts whenever an exercise is skipped (Dec 17, 2026)."""
    c = dict(card)
    # Fronts are no longer reworded: since Dec 16, 2026 a front says what to compute and the
    # limits, never what to write first (tests/test_card_fronts.py), so refront() is not applied.
    notes = c.get("notes", "")
    for old, new in NOTES:
        notes = notes.replace(old, new)
    if "notes" in c or notes:
        c["notes"] = notes
    key = f"{stem_idx}:{_func(c['solution'])}"
    if key in BLOCKS:
        lines = c["solution"].split("\n")
        k = 0
        while k < len(lines) and lines[k].lstrip().startswith("#"):
            k += 1
        c["solution"] = "\n".join([BLOCKS[key]] + lines[k:])
    return c


def leftovers(c: dict) -> list[str]:
    texts = [c["front"], c.get("notes", "")] + [v["front"] for v in c.get("variants", [])]
    bad = [t for t in texts if OLD.search(t)]
    if re.search(r"^\s*# *(meaning|start|step|exit)\b", c["solution"], re.M):
        bad.append(c["solution"].split("\ndef ")[0])
    return bad


def main(argv: list[str]) -> int:
    import glob
    import json
    import subprocess

    import exec_cards
    from add_cell_cards import _solution, _variants_field
    from cell_cards import CELL_TAG
    from code_checks import check, encode

    dry = "--dry-run" in argv
    changes = []  # (old, new)
    for path in sorted(glob.glob("arrays/cards0[2-8]*.json")):
        stem = path.split("/cards")[-1][:-5]
        old = json.loads(subprocess.run(["git", "show", f"HEAD:{path}"], capture_output=True, text=True, check=True).stdout)
        new = [apply(c, f"{stem}#{n}") for n, c in enumerate(old)]
        for c in new:
            assert not leftovers(c), (path, leftovers(c))
            for setup, tests in [(c["setup"], c["tests"])] + [(v["setup"], v["tests"]) for v in c.get("variants", [])]:
                assert not check(setup, c["solution"], tests), (path, c["front"])
        changes += [(o, n) for o, n in zip(old, new) if o != n]
        if not dry:
            with open(path, "w") as f:
                json.dump(new, f, indent=1, ensure_ascii=False)
    print(f"{len(changes)} cards reworded in the JSON files{' (dry run)' if dry else ''}.")

    ids = exec_cards.anki("findNotes", query=f"tag:{CELL_TAG}")
    by_front = {}
    for info in exec_cards.anki("notesInfo", notes=ids):
        by_front.setdefault(info["fields"]["Front"]["value"], []).append(info)
    done = missing = 0
    for o, n in changes:
        hits = [i for i in by_front.get(encode(o["front"]), []) if i["fields"]["Source"]["value"] == encode(o.get("source", ""))]
        if len(hits) != 1:
            missing += 1
            print(f"  not updated in Anki ({len(hits)} matches): {o['front'][:70]}")
            continue
        if not dry:
            exec_cards.anki("updateNoteFields", note={"id": hits[0]["noteId"], "fields": {
                "Front": encode(n["front"]), "Solution": encode(_solution(n)),
                "Notes": encode(n.get("notes", "")), "Variants": _variants_field(n),
            }})
        done += 1
    print(f"{done} notes {'would be ' if dry else ''}updated in Anki; {missing} not matched.")
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main(sys.argv[1:]))
