import importlib
import json
import pathlib

import teach

import tracker

ROOT = pathlib.Path(__file__).resolve().parent.parent
SUBJECTS = [ROOT / subject for subject in tracker.SUBJECTS["DSA"]]


def _glob(pattern):
    """Files matching `pattern` in each DSA subject folder."""
    return sorted(p for folder in SUBJECTS for p in folder.glob(pattern))


def _exercise_module(nb: pathlib.Path) -> str:
    num, rest = nb.stem.split("-", 1)
    return f"{nb.parent.name}.ex{num}_{rest.replace('-', '_')}"


def test_there_is_content():
    assert _glob("ex*.py") and _glob("[0-9]*.ipynb")


def test_every_exercise_reference_passes_its_own_tests():
    for mod in _glob("ex*.py"):
        name = f"{mod.parent.name}.{mod.stem}"
        assert teach.validate(name) == {}, name


def test_notebook_try_ids_match_exercises():
    for nb in _glob("[0-9]*.ipynb"):
        mod = importlib.import_module(_exercise_module(nb))
        cells = json.loads(nb.read_text())["cells"]
        tries = [c for c in cells if c["cell_type"] == "code" and "".join(c["source"]).startswith("%%try")]
        ids = ["".join(c["source"]).split()[1] for c in tries]
        assert ids == list(mod.EXERCISES), nb
        # Cells ship empty (Nathan writes every line), but that's checked when a
        # notebook is drafted, not here: once he starts, they hold his work.


def test_teaching_prose_comes_in_small_pieces():
    for nb in _glob("[0-9]*.ipynb"):
        for c in json.loads(nb.read_text())["cells"]:
            if c.get("metadata", {}).get("dsa", {}).get("role") in ("predict", "observed"):
                continue  # Nathan's own writing
            if c["cell_type"] == "markdown":
                text = "".join(c["source"])
                paras = [p for p in text.split("\n\n") if p.strip() and not p.lstrip().startswith("#")]
                for p in paras:
                    assert p.count(". ") + 1 <= 4, (nb.name, p[:60])


WRONG_ANSWERS = {  # plausible bugs the checks must catch
    "reverse-index": "def last_above(temps, t):\n    for i in range(len(temps) - 1, 0, -1):\n        if temps[i] > t:\n            return i\n    return -1",
    "reverse-values": "def newest_first_above(temps, t):\n    return [x for x in temps if x > t]",  # forgot to reverse
    "by-value": "def count_above(temps, t):\n    return sum(x >= t for x in temps)",
    "adjacent-pairs": "def rises(temps):\n    return sum(b >= a for a, b in zip(temps, temps[1:]))",
    "by-value-between": "def count_between(temps, lo, hi):\n    return sum(lo < x < hi for x in temps)",
    "by-index-shift": "def shift(temps, d):\n    temps = [x + d for x in temps]",  # rebinds, caller unchanged
    "reverse-values-all": "def newest_first(temps):\n    temps.reverse()\n    return temps",
    "reverse-index-all": "def indices_newest_first_above(temps, t):\n    return [i for i in range(len(temps) - 1, 0, -1) if temps[i] > t]",
    "adjacent-peaks": "def peaks(temps):\n    return sum(a <= b >= c for a, b, c in zip(temps, temps[1:], temps[2:]))",
    "state-max": "def warmest(temps):\n    best = 0\n    for x in temps:\n        if x > best:\n            best = x\n    return best",
    "early-any": "def any_freezing(temps):\n    return [x <= 32 for x in temps].count(True) > 0",  # doesn't stop
    "early-all": "def all_above(temps, t):\n    return bool(temps) and all(x > t for x in temps)",
    "step-backwards": "def backwards_every_other(xs):\n    return xs[::2][::-1]",
}


def test_checks_reject_the_classic_wrong_answers():
    from arrays.ex01_traversal import EXERCISES
    from code_checks import check
    for ex_id, code in WRONG_ANSWERS.items():
        ex = EXERCISES[ex_id]
        assert check(ex.setup, code, ex.tests) is not None, ex_id


def test_each_try_cell_is_followed_by_a_closed_reference():
    for nb in _glob("[0-9]*.ipynb"):
        mod = importlib.import_module(_exercise_module(nb))
        cells = json.loads(nb.read_text())["cells"]
        for i, c in enumerate(cells):
            src = "".join(c["source"])
            if c["cell_type"] == "code" and src.startswith("%%try"):
                ex = mod.EXERCISES[src.split()[1]]
                nxt = cells[i + 1]
                body = "".join(nxt["source"])
                assert nxt["cell_type"] == "markdown", (nb.name, src)
                hidden = not getattr(mod, "SHOW_RATINGS", True)     # then the rating waits in the Reference
                assert body == teach.reference_md(ex, show_rating=hidden), (nb.name, src)


def _synced():
    for nb in _glob("[0-9]*.ipynb"):
        cells = json.loads(nb.read_text())["cells"]
        if any("dsa" in c.get("metadata", {}) for c in cells):
            yield nb, cells


def test_there_is_a_synced_notebook():
    assert list(_synced())


def _keyed(cells):
    """(role, id, source) for each keyed cell, first occurrence only: a
    copy-pasted %%try cell keeps its key, and sync ignores the copy."""
    out, seen = [], set()
    for c in cells:
        d = c.get("metadata", {}).get("dsa")
        if d and (d["role"], d["id"]) not in seen:
            seen.add((d["role"], d["id"]))
            out.append((d["role"], d["id"], "".join(c["source"])))
    return out


def test_synced_notebooks_match_their_module_except_try_cells():
    import dsa_sync
    for nb, cells in _synced():
        want = [(c.metadata["dsa"]["role"], c.metadata["dsa"]["id"], c.source)
                for c in dsa_sync.desired_cells(_exercise_module(nb))]
        have = _keyed(cells)
        assert [w[:2] for w in want] == [h[:2] for h in have], nb.name
        for w, h in zip(want, have):
            if w[0] not in dsa_sync.LEARNER_ROLES:
                assert w == h, (nb.name, w[:2])


def test_v2_prompts_show_syntax_first_and_stay_short():
    for nb, _ in _synced():
        mod = importlib.import_module(_exercise_module(nb))
        seen = set()
        for ex_id, ex in mod.EXERCISES.items():
            assert ex.prompt.strip(), (nb.name, ex_id)
            for p in ex.prompt.split("\n\n"):
                assert p.count(". ") + 1 <= 4, (nb.name, ex_id)
            if ex.section not in seen:  # the section's first rep shows the syntax (in its task or its How cell)
                seen.add(ex.section)
                assert "`" in ex.prompt + ex.how, (nb.name, ex_id)


WRONG_02 = {
    "run-end": "def run_end(xs, i):\n    j = i\n    while j < len(xs) and xs[j] == xs[i]:\n        j += 1\n    return j - 1",
    "while-stop": "def first_negative(xs):\n    i = 0\n    while xs[i] >= 0:\n        i += 1\n    return i",
    "run-start": "def run_start(xs, i):\n    j = i\n    while j > 0 and xs[j - 1] == xs[i]:\n        j -= 1\n    return j + 1",
    "longest-run": "def longest_run(xs):\n    best, i = 1, 0\n    while i < len(xs):\n        j = run_end(xs, i)\n        best = max(best, j - i)\n        i = j\n    return best",
    "word-start": "def word_start(s, i):\n    j = i\n    while j > 0 and s[j] != \" \":\n        j -= 1\n    return j",
    "trimmed-length": "def trimmed_length(s):\n    j = len(s) - 1\n    while j > 0 and s[j] == \" \":\n        j -= 1\n    return j + 1",
    "digits-end": "def digits_end(s, i):\n    j = i\n    while s[j].isdigit():\n        j += 1\n    return j",
    "last-nonspace": "def last_nonspace(s):\n    j = len(s) - 1\n    while j > 0 and s[j] == \" \":\n        j -= 1\n    return j",
    "before-run": "def before_run(xs, i):\n    j = i\n    while j > 0 and xs[j] == xs[i]:\n        j -= 1\n    return j",
    "while-step": "def sum_every_third(xs):\n    t, i = 0, 1\n    while i < len(xs):\n        t += xs[i]\n        i += 3\n    return t",
}


def test_02_checks_reject_the_classic_wrong_answers():
    from arrays.ex02_while_loops import EXERCISES
    from code_checks import check
    for ex_id, code in WRONG_02.items():
        ex = EXERCISES[ex_id]
        prior = "\n\n".join(EXERCISES[r].solution for r in teach._chain(EXERCISES, ex_id))
        fail = check(ex.setup, f"{prior}\n\n{code}", ex.tests)
        assert fail is not None and "NameError" not in fail, (ex_id, fail)


WRONG_03 = {  # boundary slips: a start or test that doesn't match the meaning line, or a patched return
    "three-leading": "def leading_zeros(xs):\n    j = 0\n    while j < len(xs) - 1 and xs[j] == 0:\n        j += 1\n    return j",
    "three-strip": "def strip_len(xs, x):\n    j = len(xs) - 1\n    while j > 0 and xs[j - 1] == x:\n        j -= 1\n    return j + 1",
    "three-count-trailing": "def count_trailing(xs, x):\n    j = len(xs) - 1\n    while j >= 0 and xs[j] == x:\n        j -= 1\n    return len(xs) - j",
    "half-sum": "def range_sum(xs, lo, hi):\n    t, i = 0, lo\n    while i <= hi - 1 and i < len(xs) - 1:\n        t += xs[i]\n        i += 1\n    return t",
    "half-overlap": "def overlap(a, b):\n    return min(a[1], b[1]) - max(a[0], b[0])",
    "half-chunks": "def chunks(n, k):\n    return [(lo, lo + k) for lo in range(0, n, k)]",
    "closed-sum": "def closed_sum(xs, lo, hi):\n    t, i = 0, lo\n    while i < hi:\n        t += xs[i]\n        i += 1\n    return t",
    "closed-overlap": "def closed_overlap(a, b):\n    return max(0, min(a[1], b[1]) - max(a[0], b[0]))",
    "closed-halves": "def halves(lo, hi):\n    mid = (lo + hi) // 2\n    return (lo, mid), (mid, hi)",
}


def test_03_checks_reject_boundary_slips():
    from arrays.ex03_ranges import EXERCISES
    from code_checks import check
    for ex_id, code in WRONG_03.items():
        fail = check(EXERCISES[ex_id].setup, code, EXERCISES[ex_id].tests)
        assert fail is not None and "NameError" not in fail, (ex_id, fail)


def test_keyed_ignores_copy_pasted_duplicates():
    cells = [{"metadata": {"dsa": {"role": "try", "id": "a"}}, "source": ["%%try a\n# mine"]},
             {"metadata": {"dsa": {"role": "try", "id": "a"}}, "source": ["%%try a\n# a copy"]},
             {"metadata": {}, "source": ["scratch"]}]
    assert _keyed(cells) == [("try", "a", "%%try a\n# mine")]


def test_every_exercise_used_by_another_states_its_contract():
    for mod in _glob("ex*.py"):
        exercises = importlib.import_module(f"{mod.parent.name}.{mod.stem}").EXERCISES
        for ex_id, ex in exercises.items():
            for r in ex.requires:
                assert exercises[r].contract.strip(), (mod.name, r)


WRONG_04 = {  # boundary slips: a range that doesn't match its range line, the wrong middle, a wrap that misses
    "nbr-rises": "def rises(xs):\n    return sum(xs[i] > xs[i - 1] for i in range(len(xs)))",
    "nbr-first-drop": "def first_drop(xs):\n    for i in range(1, len(xs)):\n        if xs[i] < xs[i - 1]:\n            return i - 1\n    return -1",
    "nbr-diffs": "def diffs(xs):\n    return [xs[i] - xs[i - 1] for i in range(len(xs))]",
    "nbr-running-total": "def running_total(xs):\n    for i in range(len(xs) - 1, 0, -1):\n        xs[i] += xs[i - 1]",
    "mirror-palindrome": "def is_palindrome(xs):\n    n = len(xs)\n    for i in range(n // 2):\n        if xs[i] != xs[n - i]:\n            return False\n    return True",
    "mirror-mismatches": "def mismatches(xs):\n    n = len(xs)\n    return sum(xs[i] != xs[n - 1 - i] for i in range(n))",
    "mirror-pairs": "def mirror_pairs(xs):\n    n = len(xs)\n    return [(xs[i], xs[n - 1 - i]) for i in range((n + 1) // 2)]",
    "mid-middle": "def middle(xs):\n    return xs[len(xs) // 2]",
    "mid-right": "def right_middle(xs):\n    return xs[(len(xs) - 1) // 2]",
    "mid-split": "def split_half(xs):\n    m = len(xs) // 2\n    return xs[:m], xs[m:]",
    "wrap-circular-rises": "def circular_rises(xs):\n    return sum(xs[i + 1] > xs[i] for i in range(len(xs) - 1))",
    "wrap-rotated": "def rotated(xs, k):\n    n = len(xs)\n    out = [None] * n\n    for i in range(n):\n        out[(i - k) % n] = xs[i]\n    return out",
    "wrap-clock": "def clock(h, d):\n    return (h + d) % 12",
    "wrap-circle-sums": "def circle_sums(xs):\n    n = len(xs)\n    return [xs[i - 1] + xs[i] + xs[i + 1] for i in range(n)]",
    "swap-ends": "def swap_ends(xs):\n    if len(xs) > 1:\n        xs[0] = xs[-1]\n        xs[-1] = xs[0]",
    "swap-pairs": "def swap_pairs(xs):\n    for i in range(0, len(xs), 2):\n        xs[i], xs[i + 1] = xs[i + 1], xs[i]",
    "swap-min-front": "def min_to_front(xs):\n    if xs:\n        m = min(xs)\n        xs[0], xs[xs.index(m)] = m, xs[0]",
    "swap-bubble-pass": "def bubble_pass(xs):\n    count = 0\n    for i in range(len(xs)):\n        if xs[i - 1] > xs[i]:\n            xs[i - 1], xs[i] = xs[i], xs[i - 1]\n            count += 1\n    return count",
}


def test_04_checks_reject_boundary_slips():
    from arrays.ex04_index_arithmetic import EXERCISES
    from code_checks import check
    assert set(WRONG_04) == {ex_id for ex_id, ex in EXERCISES.items() if not ex.rung}   # rungs: WRONG_RUNGS
    for ex_id, code in WRONG_04.items():
        fail = check(EXERCISES[ex_id].setup, code, EXERCISES[ex_id].tests)
        assert fail is not None and "NameError" not in fail, (ex_id, fail)


WRONG_RUNGS = {  # the slip each rung added Dec 25 is there to catch, in 04, 06 and 07
    ("04", "rung-climb-lengths"): "def climb_lengths(xs):\n    out = []\n    for i in range(len(xs)):\n        out.append(out[i - 1] + 1 if i and xs[i] >= xs[i - 1] else 1)\n    return out",   # >= lets a flat step climb
    ("04", "rung-climb-at-end"): "def climb_at_end(xs):\n    run = 1\n    for i in range(1, len(xs)):\n        if xs[i] > xs[i - 1]:\n            run += 1\n    return run",   # never starts over
    ("04", "rung-front-size"): "def front_size(n):\n    return n // 2",   # the extra goes to the back
    ("04", "rung-front-size-float"): "def front_size(n):\n    return (n + 1) // 2 * 1.0",   # the right size, as a float
    ("04", "rung-copy-range"): "def copy_range(xs, lo, hi):\n    out = []\n    for i in range(lo, hi + 1):\n        out.append(xs[i])\n    return out",   # closed range
    ("06", "rung-value-changes"): "def value_changes(xs):\n    return sum(xs[f] != xs[f - 1] for f in range(len(xs)))",   # xs[0] against xs[-1]
    ("06", "rung-new-values"): "def new_values(xs):\n    return [xs[f] for f in range(1, len(xs)) if xs[f] != xs[f - 1]]",   # the first item is new too
    ("06", "rung-end-of"): "def end_of(x, xs):\n    j = 0\n    while j < len(xs) and xs[j] != x:\n        j += 1\n    return j if j < len(xs) else None",   # the match's index, not one past it
    ("06", "rung-pair-end"): "def pair_end(a, b, xs):\n    return max(xs.index(a), xs.index(b)) + 1",   # b may come before a, or be a's own item
    ("06", "rung-in-sorted"): "def in_sorted(x, ys):\n    j = 0\n    while j < len(ys) and ys[j] < x:\n        j += 1\n    return j < len(ys)",   # stopped, but never asked if it's x
    ("06", "rung-all-found"): "def all_found(xs, ys):\n    i = j = 0\n    while i < len(xs) and j < len(ys):\n        if ys[j] < xs[i]:\n            i += 1\n        elif ys[j] == xs[i]:\n            i += 1\n            j += 1\n        else:\n            j += 1\n    return i == len(xs)",   # moves the wrong index when ys[j] is smaller
    ("07", "rung-run-last-indices"): "def run_last_indices(xs):\n    return [i for i in range(len(xs) - 1) if xs[i + 1] != xs[i]]",   # the last run never ends
    ("07", "rung-first-run"): "def first_run(xs):\n    for i in range(len(xs)):\n        if i + 1 == len(xs) or xs[i + 1] != xs[i]:\n            return (xs[i], i)",   # the last index, not the count
}


def test_rungs_say_not_yet_to_the_slip_each_is_for():
    """Every rung (Exercise(rung=...)) has a wrong answer here, and its check turns it down with a failed
    assert that shows what came back, not an error about the test itself."""
    from code_checks import check
    rungs = set()
    for mod in _glob("ex*.py"):
        for ex_id, ex in importlib.import_module(f"{mod.parent.name}.{mod.stem}").EXERCISES.items():
            if ex.rung:
                rungs.add((mod.stem[2:4], ex_id))
    assert rungs == {(nn, ex_id.removesuffix("-float")) for nn, ex_id in WRONG_RUNGS}
    for (nn, ex_id), code in WRONG_RUNGS.items():
        [mod] = _glob(f"ex{nn}_*.py")
        ex = importlib.import_module(f"{mod.parent.name}.{mod.stem}").EXERCISES[ex_id.removesuffix("-float")]
        fail = check(ex.setup, code, ex.tests)
        assert fail is not None and fail.startswith("assert ") and "Error" not in fail, (ex_id, fail)


WRONG_08 = {  # the slips this notebook is about: is the current item in yet, what the start is, which layout
    "sum-running": "def running_sums(xs):\n    out, t = [], 0\n    for x in xs:\n        out.append(t)\n        t += x\n    return out",
    "sum-reach": "def first_reach(xs, goal):\n    t = 0\n    for i in range(len(xs)):\n        t += xs[i]\n        if t >= goal:\n            return i\n    return None",
    "sum-balance": "def balance_point(xs):\n    total, left = sum(xs), 0\n    for i in range(len(xs)):\n        left += xs[i]\n        if left == total - left:\n            return i\n    return None",
    "max-arg": "def argmax(xs):\n    best = 0\n    for i in range(1, len(xs)):\n        if xs[i] >= xs[best]:\n            best = i\n    return best",
    "max-records": "def records(xs):\n    best, n = 0, 0\n    for x in xs:\n        if x > best:\n            best = x\n            n += 1\n    return n",
    "max-smallest-or": "def smallest_or(xs, default):\n    best = default\n    for x in xs:\n        if x < best:\n            best = x\n    return best",
    "max-rise": "def max_rise(prices):\n    return max(prices) - min(prices) if prices else 0",
    "pfx-build": "def prefix_sums(xs):\n    out, t = [], 0\n    for x in xs:\n        t += x\n        out.append(t)\n    return out",
    "pfx-span": "def span_sum(prefix, lo, hi):\n    return prefix[hi] - prefix[lo - 1]",
    "pfx-closed": "def closed_span_sum(prefix, lo, hi):\n    return prefix[hi] - prefix[lo]",
    "pfx-window": "def best_window(xs, k):\n    prefix = prefix_sums(xs)\n    best = 0\n    for lo in range(len(xs) - k):\n        best = max(best, prefix[lo + k] - prefix[lo])\n    return best",
}


def test_08_checks_reject_the_slips_it_teaches():
    from arrays.ex08_running_values import EXERCISES
    from code_checks import check
    assert set(WRONG_08) == set(EXERCISES)
    for ex_id, code in WRONG_08.items():
        ex = EXERCISES[ex_id]
        prior = "\n\n".join(EXERCISES[r].solution for r in teach._chain(EXERCISES, ex_id))
        fail = check(ex.setup, f"{prior}\n\n{code}" if prior else code, ex.tests)
        assert fail is not None and "NameError" not in fail, (ex_id, fail)
