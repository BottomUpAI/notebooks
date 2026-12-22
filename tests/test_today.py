import json
from datetime import date

import today

DAY = """# Saturday

## Fixed today

- A call: `(cd x && .venv/bin/jupyter lab nes/09-not-an-item.ipynb)`

## Givens

- [ ] Anki review: `(cd ~/Projects/BottomUpLabs/notebooks && .venv/bin/jupyter lab tools/drill.ipynb)`, `start(new={"code": 3}, kinds=ALL, mix=True)`. Answer in the cell.
  - [x] Tensors: 15 + 3, 18 done
  - [ ] DSA: 13 + 3
- [ ] MathAcademy: `open https://mathacademy.com/learn`
- [ ] DSA: `arrays/13-maxima-both-ends.ipynb` Second pass, from blank.

## Deep

- [x] CNNs 2, first half: sections 1-4: `(cd ~/Projects/BottomUpLabs/notebooks && .venv/bin/jupyter lab cnns/02-convolution-and-pooling.ipynb)` deep
- [ ] Read a paper: say `study` to Claude

## Notes

- `jupyter lab shaders/01-one-pixel-at-a-time.ipynb` was fun
"""


def notebook(path, heading="", outputs=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    cells = [{"cell_type": "markdown", "metadata": {}, "source": [f"# {heading}\n"]}] if heading else []
    if outputs is not None:
        cells.append({"cell_type": "code", "metadata": {}, "execution_count": 1, "source": ["check.ex1(f)\n", "check.ex2(g)"],
                      "outputs": [{"output_type": "stream", "name": "stdout", "text": [outputs]}]})
    path.write_text(json.dumps({"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5}))


def test_the_day_file_gives_the_drill_call_the_card_lines_and_the_notebooks_in_order():
    plan = today.day_plan(DAY)
    assert plan["start"] == 'start(new={"code": 3}, kinds=ALL, mix=True)'
    assert plan["cards"] == [("x", "Tensors: 15 + 3, 18 done"), (" ", "DSA: 13 + 3")]
    assert plan["items"] == [("arrays/13-maxima-both-ends.ipynb", "DSA: Second pass, from blank.", False),
                             ("cnns/02-convolution-and-pooling.ipynb", "CNNs 2, first half: sections 1-4 deep", True)]


def test_a_math_card_line_is_a_card_line_of_the_page():
    text = DAY.replace("  - [ ] DSA: 13 + 3\n", "  - [ ] DSA: 13 + 3\n  - [ ] Math: 12 + 3\n")
    assert today.day_plan(text)["cards"] == [("x", "Tensors: 15 + 3, 18 done"), (" ", "DSA: 13 + 3"), (" ", "Math: 12 + 3")]


def test_an_empty_day_file_is_an_empty_plan():
    assert today.day_plan("") == {"start": "", "cards": [], "items": []}


def test_statuses_come_from_each_subjects_index(tmp_path):
    (tmp_path / "nes").mkdir()
    (tmp_path / "nes" / "index.yaml").write_text(
        "title: NES\nnotebooks:\n  # a comment\n  00-meet:\n    status: complete\n    by: nathan\n  01-one:\n    status: in-progress\n")
    assert today.statuses(tmp_path) == {"nes/00-meet": "complete", "nes/01-one": "in-progress"}


def test_unfinished_sorts_started_from_not_started_and_drops_the_finished(tmp_path, monkeypatch):
    import tracker
    monkeypatch.setattr(tracker, "SUBJECTS", {"NES": ("nes",)})
    notebook(tmp_path / "nes" / "00-done.ipynb", "Done", "Exercise 1: correct.\nExercise 2: correct.\n")
    notebook(tmp_path / "nes" / "01-half.ipynb", "Half", "Exercise 1: correct.\n")
    notebook(tmp_path / "nes" / "02-new.ipynb", "New", "")
    notebook(tmp_path / "misc" / "essay" / "essay.ipynb", "An essay", None)       # no exercises: the index decides
    notebook(tmp_path / "misc" / "idea.ipynb", "An idea", None)
    notebook(tmp_path / "misc" / "old.ipynb", "Old", None)
    (tmp_path / "misc" / "index.yaml").write_text(
        "title: Misc\nnotebooks:\n  essay:\n    status: in-progress\n  idea:\n    status: draft\n  old:\n    status: complete\n")
    started, waiting = today.unfinished(tmp_path)
    assert started == [("misc/essay/essay.ipynb", "Misc · An essay", "in progress"), ("nes/01-half.ipynb", "Half", "1 of 2 exercises")]
    assert waiting == [("misc/idea.ipynb", "Misc · An idea", "not started"), ("nes/02-new.ipynb", "New", "0 of 2 exercises")]


def test_the_page_lists_the_drill_then_todays_notebooks_then_what_is_started(tmp_path):
    notebook(tmp_path / "arrays" / "13-maxima-both-ends.ipynb", "Arrays 13: running maxima")
    started = [("arrays/13-maxima-both-ends.ipynb", "Arrays 13: running maxima", "3 of 16 exercises"),
               ("nes/01-half.ipynb", "Half", "1 of 2 exercises")]
    text = today.page(date(2026, 12, 5), today.day_plan(DAY), started, [("nes/02-new.ipynb", "New", "")], tmp_path)
    assert text.startswith("# Saturday, December 5\n")
    drill, mine, half = (text.index(s) for s in ("(tools/drill.ipynb)", "- [ ] [Arrays 13: running maxima](arrays/13-maxima-both-ends.ipynb): DSA", "- [Half](nes/01-half.ipynb): 1 of 2 exercises"))
    assert "start(new=" not in text      # the drill reads its numbers itself (Dec 16)
    assert drill < text.index("- [x] Tensors: 15 + 3, 18 done") < mine < half
    assert "- [x] [cnns/02-convolution-and-pooling.ipynb](cnns/02-convolution-and-pooling.ipynb)" in text    # a missing notebook keeps its path
    assert text.count("13-maxima-both-ends.ipynb") == 1          # on today's list, so not repeated under started
    assert "Not started yet (1)" in text and "- [New](nes/02-new.ipynb)" in text
    assert "shaders/01" not in text and "nes/09" not in text     # only Givens and the zone sections are read


def test_build_writes_one_markdown_cell_and_copes_with_no_day_file(tmp_path, monkeypatch):
    import paths
    import tracker
    monkeypatch.setattr(tracker, "SUBJECTS", {})
    monkeypatch.setattr(paths, "PRIVATE", tmp_path / "nowhere")
    out = today.build(date(2026, 12, 5), tmp_path)
    nb = json.loads(out.read_text())
    assert out == tmp_path / "today.ipynb" and [c["cell_type"] for c in nb["cells"]] == ["markdown"]
    assert "None named in today's day file." in "".join(nb["cells"][0]["source"])


def _heading(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"cells": [{"cell_type": "markdown", "source": [f"# {text}\n"]}]}))


def test_a_notebook_is_named_with_its_series_unless_its_heading_is_in_house_style(tmp_path):
    (tmp_path / "lean").mkdir()
    (tmp_path / "lean" / "index.yaml").write_text("title: Lean\nnotebooks:\n")
    (tmp_path / "arrays").mkdir()
    (tmp_path / "arrays" / "index.yaml").write_text("title: Arrays\nnotebooks:\n")
    _heading(tmp_path / "lean" / "01-tutorial-world.ipynb", "Tutorial World")
    _heading(tmp_path / "nes" / "01-meet-mario.ipynb", "NES 1: meet Mario")
    (tmp_path / "nes" / "index.yaml").write_text("title: NES and Interpretability\nnotebooks:\n")
    _heading(tmp_path / "arrays" / "08-running-values.ipynb", "Arrays 8: running values")
    _heading(tmp_path / "loose" / "x.ipynb", "No index here")
    assert today.label(tmp_path, tmp_path / "lean" / "01-tutorial-world.ipynb") == "Lean · Tutorial World"
    assert today.label(tmp_path, tmp_path / "nes" / "01-meet-mario.ipynb") == "NES 1: meet Mario"
    assert today.label(tmp_path, tmp_path / "arrays" / "08-running-values.ipynb") == "Arrays 8: running values"
    assert today.label(tmp_path, tmp_path / "loose" / "x.ipynb") == "No index here"


def test_the_bare_anki_line_still_gives_the_drill_call():
    bare = "## Givens\n\n- [ ] Anki review: `start(new={\"dsa\": 5}, kinds=ALL, mix=True)`\n  - [ ] DSA: 27 + 5\n- [ ] MathAcademy:\n"
    plan = today.day_plan(bare)
    assert plan["start"] == 'start(new={"dsa": 5}, kinds=ALL, mix=True)'
    assert plan["cards"] == [(" ", "DSA: 27 + 5")] and plan["items"] == []


def test_the_page_links_mathacademy_after_the_drill(tmp_path):
    text = today.page(date(2026, 12, 16), {"start": "", "cards": [], "items": []}, [], [], tmp_path)
    assert text.index("## 1. The drill") < text.index("[MathAcademy](https://mathacademy.com/learn)") < text.index("## 3. Today's notebooks")


def test_a_bare_anki_line_takes_its_numbers_from_the_card_lines():
    plan = today.day_plan("## Givens\n\n- [ ] Anki review:\n  - [ ] DSA: 27 + 5\n  - [ ] ML: 9 + 3\n")
    assert plan["start"] == 'start(new={"dsa": 5, "ml": 3}, kinds=ALL, mix=True)'


def test_locked_notebooks_are_never_offered_as_next_and_the_shared_limit_says_what_to_do_instead(tmp_path):
    """tools/schedule.py, rule 6 (his call, Dec 21, 2026): over the shared limit nothing new opens."""
    import schedule
    from schedule import Cards

    def nb(folder, stem, heading, out):
        notebook(tmp_path / folder / f"{stem}.ipynb", heading, out)
    nb("trees", "01-a", "Trees 1: a", "Exercise 1: correct.\nExercise 2: correct.\n")
    nb("lean", "01-a", "Lean 1: a", "")
    nb("rust", "01-a", "Rust 1: a", "")
    (tmp_path / "trees" / "index.yaml").write_text("title: Trees\nnotebooks:\n  01-a:\n    completed: 2026-12-15\n")
    (tmp_path / "lean" / "index.yaml").write_text("title: Lean\nnotebooks:\n  01-a:\n    status: draft\n")
    (tmp_path / "rust" / "index.yaml").write_text("title: Rust\nnotebooks:\n  01-a:\n    completed: 2026-12-01\n    reset: 2026-12-18\n")
    sched = schedule.plan(tmp_path, date(2026, 12, 21), {"trees/01": Cards(80, 0, 0)}, committed=lambda p: None)
    day = "## Deep\n\n- [ ] Lean 1: `jupyter lab lean/01-a.ipynb`\n"
    waiting = [("lean/01-a.ipynb", "Lean 1: a", "not started"), ("rust/01-a.ipynb", "Rust 1: a", "not started")]
    text = today.page(date(2026, 12, 21), today.day_plan(day), [], waiting, tmp_path, sched)
    assert "- [ ] [Lean 1: a](lean/01-a.ipynb): Lean 1 (locked)" in text
    assert ("**All series: new notebooks wait until waiting cards drop to 70 (80 now). "
            "Meanwhile: card catch-up in the drill; redo from blank: Rust 1.**") in text
    assert "Not started yet (1)" in text and "- [Rust 1: a](rust/01-a.ipynb)" in text
    assert "- [Lean 1: a](lean/01-a.ipynb)\n" not in text and "Not started and locked: 1 (what unlocks them is below)." in text
