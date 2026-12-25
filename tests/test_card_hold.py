import json
import re
import subprocess
from collections import Counter

import pytest

import card_hold
import paths
import tracker


def test_a_card_names_its_notebook_with_the_nb_tag():
    assert card_hold.notebook_of(["exec::python", "nb::cnns/01", "topic::torch"]) == "cnns/01"
    assert card_hold.notebook_of(["exec::python", "src::arena::0.2"]) == ""


def test_a_new_card_waits_for_its_notebook_or_for_having_one():
    done = {"cnns/01": True, "cnns/02": False}.__getitem__
    assert card_hold.waiting_on(["nb::cnns/01"], done) == ""
    assert card_hold.waiting_on(["nb::cnns/02"], done) == "cnns/02"
    assert card_hold.waiting_on(["src::arena::0.2"], done) == card_hold.NO_NOTEBOOK


def test_split_keeps_order_and_counts_what_waits():
    tags = {1: ["nb::a/01"], 2: ["nb::a/02"], 3: [], 4: ["nb::a/01"], 5: ["nb::a/02"]}
    asked = []
    free, held = card_hold.split([1, 2, 3, 4, 5], tags.__getitem__, lambda key: asked.append(key) or key == "a/01")
    assert free == [1, 4]
    assert held == Counter({"a/02": 2, card_hold.NO_NOTEBOOK: 1})
    assert sorted(asked) == ["a/01", "a/02"]                     # each notebook is read once
    line = card_hold.held_line("code", held)
    assert line.startswith("Held back: 3 new code card(s)") and "2 on a/02" in line and "1 with no notebook yet" in line
    assert card_hold.held_line("code", Counter()) == ""


def notebook(path, outputs):
    cells = [{"cell_type": "code", "source": [f"check.ex{n}(f)"],
              "outputs": [{"output_type": "stream", "text": [text]}]} for n, text in outputs]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"cells": cells}))


def test_finished_means_every_exercise_passed(tmp_path):
    notebook(tmp_path / "x" / "01-done.ipynb", [(1, "Exercise 1: correct."), (2, "Exercise 2: correct.")])
    notebook(tmp_path / "x" / "02-half.ipynb", [(1, "Exercise 1: correct."), (2, "Exercise 2: not yet")])
    assert card_hold.finished("x/01", roots=(tmp_path,)) is True
    assert card_hold.finished("x/02", roots=(tmp_path,)) is False
    assert card_hold.finished("x/03", roots=(tmp_path,)) is False        # no such notebook


def test_the_real_notebooks_are_found():
    """A key names a notebook in this repository: `<subject>/<NN>`."""
    if not (paths.REPO / "tensors" / "01-index-sentences.ipynb").exists():
        pytest.skip("tensors/01 isn't in this checkout")
    assert card_hold.finished("tensors/01") is True      # cnns/01 gained unfinished rungs on Dec 17
    assert card_hold.finished("cnns/02") is False


def test_no_notebook_sits_deeper_than_one_level():
    """Tracked notebooks only. The notebooks site allows <subject>/<name>.ipynb or <subject>/<name>/<name>.ipynb, with slug names."""
    slug = re.compile(r"^[a-z0-9-]+$")
    for subject in (s for subjects in tracker.SUBJECTS.values() for s in subjects):
        assert slug.match(subject), subject
        tracked = subprocess.run(["git", "ls-files", "--", f"{subject}/*.ipynb", f"{subject}/**/*.ipynb"],
                                 cwd=paths.REPO, capture_output=True, text=True).stdout.split("\n")
        for path in sorted({paths.REPO / line for line in tracked if line}):   # ignored scratch copies don't count
            parts = path.relative_to(paths.REPO / subject).with_suffix("").parts
            assert len(parts) == 1 or (len(parts) == 2 and parts[0] == parts[1]), path
            assert slug.match(parts[-1]), path


def dsa_notebook(folder, nn, name, passes, rungs=()):
    """A DSA notebook the dsa_coverage way: exNN_name.py beside NN-name.ipynb, one %%try cell per
    exercise, passed when its saved output shows ✅. `rungs` are the passes of rung entries added
    after it (docs/predictions.md), in a section of their own at the end. None: never run."""
    folder.mkdir(parents=True, exist_ok=True)
    exercises = [f"'ex{i}': E('1. One')" for i in range(len(passes))]
    exercises += [f"'rung{i}': E('2. Rungs, added 2026-12-25', rung='card')" for i in range(len(rungs))]
    (folder / f"ex{nn}_{name}.py").write_text(
        "class E:\n    def __init__(self, section, rung=''):\n        self.section, self.rung = section, rung\n"
        f"EXERCISES = {{{', '.join(exercises)}}}\nATOMS = ('atom-{nn}',)\n")
    ids = [f"ex{i}" for i in range(len(passes))] + [f"rung{i}" for i in range(len(rungs))]
    cells = [{"cell_type": "code", "source": [f"%%try {ex_id}\n", "def f(): ..."],
              "outputs": [{"output_type": "stream", "text": ["✅ passed" if ok else "❌ not yet"]}] if ok is not None else []}
             for ex_id, ok in zip(ids, [*passes, *rungs])]
    (folder / f"{nn}-{name}.ipynb").write_text(json.dumps({"cells": cells}))


def test_a_dsa_notebook_is_finished_when_every_try_cell_passes_as_it_is_now(tmp_path):
    """DSA notebooks have no check.exN cells, so they are read the tracker's DSA way (dsa_coverage).
    The second pass counts: a notebook reset to blank is unfinished until it passes again."""
    arrays = tmp_path / "arrays"
    dsa_notebook(arrays, "09", "prefix", [True, True, True])
    dsa_notebook(arrays, "10", "triple", [None, None, None])        # reset to blank for the second pass
    dsa_notebook(arrays, "11", "dutch", [True, False, None])
    assert card_hold.finished("arrays/09", roots=(tmp_path,)) is True
    assert card_hold.finished("arrays/10", roots=(tmp_path,)) is False
    assert card_hold.finished("arrays/11", roots=(tmp_path,)) is False
    assert card_hold.finished("arrays/12", roots=(tmp_path,)) is False   # no such notebook


def test_rungs_added_after_a_finished_dsa_notebook_leave_it_finished(tmp_path):
    """Rungs for its missed cards (docs/predictions.md) come after a notebook is finished. Its cards were
    released on that pass, so the new %%try cells don't hold them back again, and a rung he hasn't
    passed yet doesn't count against it. A notebook not finished stays unfinished, rungs or not."""
    arrays = tmp_path / "arrays"
    dsa_notebook(arrays, "04", "done-rungs-blank", [True, True], rungs=[None, None])
    dsa_notebook(arrays, "06", "done-rung-failing", [True, True], rungs=[True, False])
    dsa_notebook(arrays, "07", "open-rungs-pass", [True, False], rungs=[True, True])
    dsa_notebook(arrays, "08", "blank-rungs-pass", [None, None], rungs=[True])
    assert card_hold.finished("arrays/04", roots=(tmp_path,)) is True
    assert card_hold.finished("arrays/06", roots=(tmp_path,)) is True
    assert card_hold.finished("arrays/07", roots=(tmp_path,)) is False
    assert card_hold.finished("arrays/08", roots=(tmp_path,)) is False


def test_rungs_do_not_trigger_rule_3_or_the_hold(tmp_path):
    """A finished notebook that gains rungs keeps its cards released: no hold, and no redo-first."""
    from schedule import REDO, Cards, plan

    arrays = tmp_path / "arrays"
    dsa_notebook(arrays, "06", "write", [True, True], rungs=[None, False])
    (arrays / "index.yaml").write_text("title: Arrays\nnotebooks:\n  06-write:\n    completed: 2026-12-15\n")
    today = __import__("datetime").date(2026, 12, 25)
    started = {"arrays/06": Cards(5, 2, 0)}.get
    assert card_hold.released("arrays/06", roots=(tmp_path,), cards_of=started, today=today) is True
    nb = plan(tmp_path, today, {"arrays/06": Cards(5, 2, 0)}, committed=lambda path: None)["arrays"][0]
    assert nb.finished and nb.status != REDO
    held = card_hold.split([1], lambda card: ["nb::arrays/06"], lambda key: card_hold.finished(key, roots=(tmp_path,)))
    assert held == ([1], Counter())


def test_a_broken_dsa_module_means_unfinished(tmp_path):
    arrays = tmp_path / "arrays"
    arrays.mkdir()
    (arrays / "ex05_half.py").write_text("EXERCISES = {")
    assert card_hold.finished("arrays/05", roots=(tmp_path,)) is False


def test_the_tracker_and_the_hold_agree_on_the_real_arrays_notebooks():
    import dsa_coverage
    for nb in dsa_coverage.notebooks():
        key = nb.key[:nb.key.index("/") + 3]
        assert card_hold.finished(key) == (nb.tries > 0 and nb.passed == nb.tries), key


def test_released_means_finished_and_not_stale(tmp_path):
    """Rule 3 (tools/schedule.py): a finished notebook whose cards haven't started 21 days on waits for a redo."""
    from schedule import Cards

    notebook(tmp_path / "x" / "01-old.ipynb", [(1, "Exercise 1: correct.")])
    notebook(tmp_path / "x" / "02-new.ipynb", [(1, "Exercise 1: correct.")])
    notebook(tmp_path / "x" / "03-open.ipynb", [(1, "Exercise 1: not yet")])
    (tmp_path / "x" / "index.yaml").write_text("title: X\nnotebooks:\n  01-old:\n    completed: 2026-11-01\n"
                                               "  02-new:\n    completed: 2026-12-15\n  03-open:\n    status: draft\n")
    unshown = {"x/01": Cards(5, 0, 0), "x/02": Cards(5, 0, 0), "x/03": Cards(5, 0, 0)}.get
    today = __import__("datetime").date(2026, 12, 18)
    assert card_hold.released("x/01", roots=(tmp_path,), cards_of=unshown, today=today) is False
    assert card_hold.released("x/02", roots=(tmp_path,), cards_of=unshown, today=today) is True
    assert card_hold.released("x/03", roots=(tmp_path,), cards_of=unshown, today=today) is False
    started = {"x/01": Cards(5, 1, 0)}.get
    assert card_hold.released("x/01", roots=(tmp_path,), cards_of=started, today=today) is True


def test_a_card_is_drafted_by_its_source_tag_and_an_exercise_card_otherwise():
    assert card_hold.is_exercise(["nb::cnns/01", "ex::relu"])
    assert card_hold.is_exercise(["nb::arrays/09", "src::notebook-exercise"])
    assert not card_hold.is_exercise(["nb::arrays/09", "src::notebook::arrays-09"])
    assert not card_hold.is_exercise(["nb::arrays/09", "src::notebook::arrays-09", "ex::prefix"])   # names what it builds on


def test_exercise_cards_come_first_and_drafted_cards_wait_for_them_to_pass():
    """Experiment 7 (Dec 19): a notebook's drafted cards come after its exercise cards have each passed once."""
    ex, dr = "src::notebook-exercise", "src::notebook::arrays-09"
    tags = {1: ["nb::a/09", dr], 2: ["nb::a/09", ex], 3: ["nb::a/10", dr], 4: ["nb::a/10", ex], 5: ["nb::a/10", dr], 6: [dr]}
    asked = []
    groups = [("a/09", [1, 2]), ("a/10", [3, 4, 5]), ("", [6])]
    out, held = card_hold.exercises_first(groups, tags.__getitem__, lambda key: asked.append(key) or key == "a/10")
    assert out == [("a/09", [2]), ("a/10", [4, 3, 5]), ("", [6])]      # a drafted card with no notebook isn't this rule's
    assert held == Counter({card_hold.DRAFTED + "a/09": 1})
    assert sorted(asked) == ["a/09", "a/10"]                           # each notebook is asked once


def test_a_notebook_whose_every_card_waits_drops_out_of_the_order():
    tags = {1: ["nb::a/09", "src::notebook::a-09"], 2: ["nb::a/09", "src::notebook::a-09"]}
    out, held = card_hold.exercises_first([("a/09", [1, 2])], tags.__getitem__, lambda key: False)
    assert out == [] and held == Counter({card_hold.DRAFTED + "a/09": 2})


def test_held_line_names_drafted_cards_apart_from_cards_waiting_on_a_notebook():
    held = Counter({"a/10": 2, card_hold.DRAFTED + "a/09": 4})
    assert card_hold.held_line("DSA", held) == (
        "Held back: 2 new DSA card(s) waiting for their notebooks (2 on a/10). "
        "Held back: 4 drafted DSA card(s) until each exercise card of their notebook has passed once (4 on a/09).")
    assert card_hold.split_held(held) == (Counter({"a/10": 2}), Counter({"a/09": 4}))
