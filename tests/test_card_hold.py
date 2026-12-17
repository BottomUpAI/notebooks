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
