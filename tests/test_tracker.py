import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import tracker  # noqa: E402


def cell(source, text=None, error=False):
    outputs = []
    if text is not None:
        outputs.append({"output_type": "stream", "name": "stdout", "text": [text]})
    if error:
        outputs.append({"output_type": "error", "ename": "NameError", "evalue": "x", "traceback": ["Exercise 1: correct."], "text": ["Exercise 1: correct."]})
    return {"cell_type": "code", "source": source.splitlines(keepends=True), "outputs": outputs}


def notebook(path, *cells):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"cells": list(cells)}))
    return path


def finished(path, n=2):
    return notebook(path, *[cell(f"check.ex{i}(x)", f"Exercise {i}: correct.\n") for i in range(1, n + 1)])


# --- exercises ---

def test_counts_checks_marked_correct(tmp_path):
    nb = notebook(tmp_path / "01-a.ipynb",
                  cell("check.ex1(relu)", "Exercise 1: correct.\n"),
                  cell("check.ex2(out)", "Exercise 2: correct.\n"),
                  cell("check.ex3(...)", "Exercise 3: put your answer in place of the ...\n"),
                  {"cell_type": "markdown", "source": ["check.ex9(x) in prose"]})
    assert tracker.exercises(nb) == (2, 3)


def test_error_output_is_not_done(tmp_path):
    nb = notebook(tmp_path / "01-a.ipynb", cell("check.ex1(x)", error=True), cell("check.ex2(x)"))
    assert tracker.exercises(nb) == (0, 2)


def test_two_checks_in_one_cell_and_a_repeat_count_once(tmp_path):
    nb = notebook(tmp_path / "01-a.ipynb",
                  cell("check.ex1(a)\ncheck.ex2(b)", "Exercise 1: correct.\nExercise 2: not yet.\n"),
                  cell("check.ex2(b)", "Exercise 2: correct.\n"))
    assert tracker.exercises(nb) == (2, 2)


def test_exercise_10_is_not_done_by_exercise_1(tmp_path):
    nb = notebook(tmp_path / "01-a.ipynb", cell("check.ex1(a)\ncheck.ex10(b)", "Exercise 10: correct.\n"))
    assert tracker.exercises(nb) == (1, 2)


def test_commented_check_is_ignored(tmp_path):
    nb = notebook(tmp_path / "01-a.ipynb", cell("# check.ex1(a)\ncheck.ex2(b)  # check.ex3(c)", "Exercise 2: correct.\n"))
    assert tracker.exercises(nb) == (1, 1)


# --- check_rows ---

def test_only_numbered_notebooks_are_listed(tmp_path):
    finished(tmp_path / "nes" / "00-meet.ipynb")
    finished(tmp_path / "nes" / "zz-scrub-test.ipynb")
    finished(tmp_path / "nes" / "drill.ipynb")
    finished(tmp_path / "nes" / ".ipynb_checkpoints" / "00-meet-checkpoint.ipynb")
    rows = tracker.check_rows("NES", tmp_path / "nes", False, None)
    assert [r.name for r in rows] == ["nes/00-meet"]


def test_family_that_owes_nothing_is_complete_when_finished(tmp_path):
    finished(tmp_path / "nes" / "00-meet.ipynb")
    notebook(tmp_path / "nes" / "01-one.ipynb", cell("check.ex1(x)"))
    done, open_ = tracker.check_rows("NES", tmp_path / "nes", False, Counter())
    assert done.complete and not done.owed and done.cards == ""
    assert (open_.done, open_.total) == (0, 1) and not open_.complete


def test_finished_notebook_with_no_draft_is_owed(tmp_path):
    finished(tmp_path / "shaders" / "00-pixel.ipynb")
    [row] = tracker.check_rows("Shaders", tmp_path / "shaders", True, Counter(), note="say why")
    assert row.owed and not row.complete
    assert row.cards == "owed: none drafted (say why)"


def test_unfinished_notebook_owes_nothing_yet(tmp_path):
    notebook(tmp_path / "cnns" / "02-conv.ipynb", cell("check.ex1(x)"))
    [row] = tracker.check_rows("ML", tmp_path / "cnns", True, Counter())
    assert row.name == "cnns/02-conv" and not row.owed and row.cards == ""


def test_drafted_but_not_in_anki_is_owed(tmp_path):
    finished(tmp_path / "cnns" / "01-mlp.ipynb")
    (tmp_path / "cnns" / "cards01.json").write_text(json.dumps([{}, {}, {}]))
    [row] = tracker.check_rows("ML", tmp_path / "cnns", True, Counter({"nb::cnns/01": 1}))
    assert row.owed and row.cards == "owed: 2 of 3 drafted cards not in Anki"
    [row] = tracker.check_rows("ML", tmp_path / "cnns", True, Counter({"nb::cnns/01": 3}))
    assert row.complete and row.cards == "3 in Anki"


def test_draft_counts_without_anki(tmp_path):
    finished(tmp_path / "cnns" / "01-mlp.ipynb")
    (tmp_path / "cnns" / "cards01.json").write_text(json.dumps([{}, {}]))
    (tmp_path / "cnns" / "cards01-exercises.json").write_text(json.dumps([{}]))
    [row] = tracker.check_rows("ML", tmp_path / "cnns", True, None)
    assert row.cards == "3 drafted" and not row.owed


# --- render ---

def test_render_hides_complete_rows_and_counts_them():
    rows = [tracker.Row("DSA", "arrays/01-traversal", 9, 9, "4/4 sections"),
            tracker.Row("DSA", "arrays/02-while", 9, 9, "4/4 sections"),
            tracker.Row("DSA", "arrays/12-two-states", 12, 16, "0/6 sections"),
            tracker.Row("NES", "nes/00-meet", 10, 10),
            tracker.Row("ML", "cnns/01-mlp", 19, 19, "owed: none drafted", owed=True),
            tracker.Row("Lean", "Tutorial, Addition", None, None, "25 in Anki")]
    out = tracker.render(rows, None, [])
    assert "arrays/01-traversal" not in out and "00-meet" not in out and "Tutorial" not in out
    assert "arrays/12-two-states" in out and "12/16" in out and "0/6 sections" in out
    assert "19/19" in out and "owed: none drafted" in out
    assert "Complete: DSA 2, NES 1." in out   # a card-file row (no exercises) is not a notebook
    assert "Cards due" not in out


def test_render_prints_problems_and_due():
    out = tracker.render([], {"Tensors": 1, "DSA": 3, "Lean": 0}, ["Couldn't read NES: /x is missing."])
    assert "Cards due: Tensors 1 · DSA 3 · Lean 0" in out
    assert out.rstrip().endswith("Couldn't read NES: /x is missing.")
    assert "Nothing open" in out


# --- DSA and Lean ---

def dsa_nb(key="arrays/12-two-states", tries=16, passed=12, drafted=()):
    import dsa_coverage
    return dsa_coverage.Notebook(key, [("First", "a"), ("Second", "b")], tries, passed, Counter(drafted))


def test_dsa_row_reads_coverage_notebook():
    [row] = tracker.dsa_rows([dsa_nb()], Counter({"a": 2}))
    assert (row.family, row.name, row.done, row.total) == ("DSA", "arrays/12-two-states", 12, 16)
    assert row.cards == "1/2 sections" and not row.owed and not row.complete


def test_dsa_done_with_uncarded_section_is_owed():
    [row] = tracker.dsa_rows([dsa_nb(tries=4, passed=4)], Counter({"a": 2}))
    assert row.owed and row.cards == "owed: 1/2 sections"
    [row] = tracker.dsa_rows([dsa_nb(tries=4, passed=4)], Counter({"a": 2, "b": 1}))
    assert row.complete and row.cards == "2/2 sections"


def test_dsa_without_anki_counts_drafts():
    [row] = tracker.dsa_rows([dsa_nb(tries=4, passed=4, drafted={"a": 1, "b": 1})], None)
    assert row.cards == "2/2 sections drafted" and row.complete


def test_dsa_planned_is_skipped():
    assert tracker.dsa_rows([dsa_nb(tries=0, passed=0)], Counter()) == []


def lean_cards(folder, n_tutorial=2, n_addition=1):
    folder.mkdir(parents=True, exist_ok=True)
    cards = [{"tags": ["src::nng::tutorial", "topic::lean"]}] * n_tutorial + [{"tags": ["src::nng::addition"]}] * n_addition
    (folder / "cards01.json").write_text(json.dumps(cards))


def test_lean_row_names_worlds_and_counts(tmp_path):
    lean_cards(tmp_path)
    [row] = tracker.lean_rows(tmp_path, Counter({"tutorial": 2, "addition": 1}))
    assert (row.family, row.name, row.done) == ("Lean", "Tutorial, Addition", None)
    assert row.cards == "3 in Anki" and row.complete


def test_lean_drafted_more_than_anki_is_owed(tmp_path):
    lean_cards(tmp_path)
    [row] = tracker.lean_rows(tmp_path, Counter({"tutorial": 2}))
    assert row.owed and row.cards == "owed: 1 of 3 drafted cards not in Anki"
    [row] = tracker.lean_rows(tmp_path, None)
    assert row.cards == "3 drafted" and not row.owed


def test_a_lean_notebook_counts_its_prove_cells(tmp_path):
    nb = notebook(tmp_path / "lean" / "03-multiplication-world.ipynb",
                  cell("%%prove 1\nrw [mul_succ]  -- h' and a \"quote\"\nrfl\n", "Exercise 1: correct.\n\n  rfl   no goals\n"),
                  cell("%%prove 2\n-- your proof\n", "Exercise 2: type your proof under the %%prove line.\n"),
                  cell("%%prove 3\ninduction b with d hd\n", "Exercise 3: not yet. Every line ran, and 2 goals are left.\n"),
                  cell("%%play (a : MyNat) : a * 0 = 0\nrw [mul_zero]\nrfl\n", "Proved.\n"),
                  {"cell_type": "markdown", "source": ["%%prove 9 in prose"]})
    assert tracker.exercises(nb) == (1, 3)
    (nb.parent / "checks03.py").write_text('EXERCISES = {1: "mul-one", 2: "zero-mul", 3: "succ-mul"}\n'
                                           + "".join(f"def ex{n}(proof=...): pass\n" for n in (1, 2, 3)))
    [row] = tracker.check_rows("Lean", nb.parent, False, None)
    assert (row.name, row.done, row.total, row.left) == ("lean/03-multiplication-world", 1, 3, ("zero-mul", "succ-mul"))
    assert not row.complete and not row.owed


def test_the_lean_family_lists_notebooks_and_card_files(tmp_path):
    root = tree(tmp_path)
    notebook(root / "lean" / "03-mul.ipynb", cell("%%prove 1\nrfl\n", "Exercise 1: not yet. Lean stopped at `rfl`.\n"))
    (root / "lean" / "checks03.py").write_text('EXERCISES = {1: "mul-one"}\ndef ex1(proof=...): pass\n')
    rows, problems = tracker.collect(root, Counter(), Counter(), Counter({"tutorial": 2, "addition": 1}))
    lean = [(r.name, r.done, r.total) for r in rows if r.family == "Lean"]
    assert lean == [("lean/03-mul", 0, 1), ("Tutorial, Addition", None, None)] and not problems


# --- collect ---

def tree(tmp_path):
    """One repository root with every subject folder in tracker.SUBJECTS."""
    root = tmp_path / "root"
    finished(root / "cnns" / "01-mlp.ipynb")
    lean_cards(root / "lean")
    for subject in ("arrays", "optimization", "linear-algebra", "tensors", "rays", "atproto", "rust", "math", "ideonomy-and-diversity"):
        (root / subject).mkdir()
    finished(root / "shaders" / "00-pixel.ipynb")
    finished(root / "nes" / "00-meet.ipynb")
    return root


def test_collect_reads_every_family(tmp_path):
    root = tree(tmp_path)
    rows, problems = tracker.collect(root, Counter(), Counter(), Counter({"tutorial": 2, "addition": 1}))
    assert problems == []
    assert [(r.family, r.owed) for r in rows] == [("ML", True), ("Shaders", True), ("NES", True), ("Lean", False)]
    assert rows[1].cards == "owed: none drafted"


def test_missing_folder_is_reported_and_others_print(tmp_path):
    root = tree(tmp_path)
    import shutil
    shutil.rmtree(root / "shaders")
    shutil.rmtree(root / "nes")
    rows, problems = tracker.collect(root, Counter(), Counter(), Counter())
    assert [r.family for r in rows] == ["ML", "Lean"]
    assert problems == [f"Couldn't read Shaders: {root / 'shaders'} is missing.",
                        f"Couldn't read NES: {root / 'nes'} is missing."]


def test_collect_without_anki(tmp_path):
    root = tree(tmp_path)
    rows, problems = tracker.collect(root, None, None, None)
    assert problems == []
    assert [r.family for r in rows] == ["ML", "Shaders", "NES", "Lean"]


def test_main_prints_with_anki_closed(tmp_path, monkeypatch, capsys):
    root = tree(tmp_path)
    monkeypatch.setattr(tracker, "ROOT", root)
    monkeypatch.setattr(tracker, "anki_tags", lambda *a, **k: None)
    monkeypatch.setattr(tracker, "cards_due", lambda: None)
    assert tracker.main() == 0
    out = capsys.readouterr().out
    assert "cnns/01-mlp" in out and "Anki isn't reachable" in out and "Cards due" not in out


# --- things that can't be read ---

def test_unreadable_notebook_keeps_the_family(tmp_path):
    finished(tmp_path / "cnns" / "01-mlp.ipynb")
    (tmp_path / "cnns" / "04-new.ipynb").write_text("")
    good, bad = tracker.check_rows("ML", tmp_path / "cnns", False, Counter())
    assert good.complete
    assert bad.name == "cnns/04-new" and not bad.complete and bad.cards.startswith("couldn't read")


def test_cards_file_that_is_not_a_list_is_named(tmp_path):
    finished(tmp_path / "cnns" / "01-mlp.ipynb")
    (tmp_path / "cnns" / "cards01.json").write_text(json.dumps({"cards": [{}, {}], "deck": "x"}))
    [row] = tracker.check_rows("ML", tmp_path / "cnns", True, Counter())
    assert not row.complete and row.cards == "couldn't read: cards01.json isn't a list of cards"


def test_broken_dsa_module_is_reported_and_others_print(tmp_path):
    root = tree(tmp_path)
    (root / "arrays" / "ex13_x.py").write_text("def broken(:\n")
    rows, problems = tracker.collect(root, Counter(), Counter(), Counter({"tutorial": 2, "addition": 1}))
    assert [r.family for r in rows] == ["ML", "Shaders", "NES", "Lean"]
    assert len(problems) == 1 and problems[0].startswith("Couldn't read DSA: SyntaxError")


def test_broken_lean_cards_file_is_reported_and_others_print(tmp_path):
    root = tree(tmp_path)
    (root / "lean" / "cards01.json").write_text(json.dumps({"cards": []}))
    rows, problems = tracker.collect(root, Counter(), Counter(), Counter())
    assert [r.family for r in rows] == ["ML", "Shaders", "NES"]
    assert problems == ["Couldn't read Lean: ValueError: cards01.json isn't a list of cards"]


# --- the minor findings ---

def test_hash_inside_a_string_does_not_hide_the_check(tmp_path):
    nb = notebook(tmp_path / "01-a.ipynb",
                  cell("src = \"#version 300\"; check.ex1(src)  # check.ex2(no)", "Exercise 1: correct.\n"),
                  cell("check.ex3('it''s #1')", "Exercise 3: correct.\n"))
    assert tracker.exercises(nb) == (2, 2)


def test_root_level_notebook_tag(tmp_path):
    finished(tmp_path / "shaders" / "00-pixel.ipynb")
    (tmp_path / "shaders" / "cards00.json").write_text(json.dumps([{}, {}]))
    [row] = tracker.check_rows("Shaders", tmp_path / "shaders", True, Counter({"nb::shaders/00": 2}))
    assert row.complete and row.cards == "2 in Anki"


def test_drafts_kept_elsewhere_are_found_by_their_own_tag(tmp_path):
    finished(tmp_path / "linear-algebra" / "01-names.ipynb")
    drafts = tmp_path / "cards" / "cards.json"
    drafts.parent.mkdir()
    drafts.write_text(json.dumps([{}, {}, {}]))
    elsewhere = {"linear-algebra/01": (drafts, "src::notebook::linear-algebra-1")}
    [row] = tracker.check_rows("ML", tmp_path / "linear-algebra", True, Counter(), elsewhere=elsewhere)
    assert row.cards == "owed: 3 of 3 drafted cards not in Anki"
    [row] = tracker.check_rows("ML", tmp_path / "linear-algebra", True, Counter({"src::notebook::linear-algebra-1": 3}), elsewhere=elsewhere)
    assert row.complete and row.cards == "3 in Anki"


def test_the_linear_algebra_drafts_are_registered():
    path, tag = tracker.elsewhere(tracker.ROOT)["linear-algebra/01"]
    assert path == tracker.ROOT / "cards" / "linear-algebra-names" / "cards.json" and path.exists()
    assert tag == "src::notebook::linear-algebra-1"


def test_lean_files_sharing_a_world_do_not_cover_each_other(tmp_path):
    tmp_path.mkdir(exist_ok=True)
    (tmp_path / "cards01.json").write_text(json.dumps([{"tags": ["src::nng::addition"]}] * 2))
    (tmp_path / "cards02.json").write_text(json.dumps([{"tags": ["src::nng::addition"]}] * 2))
    first, second = tracker.lean_rows(tmp_path, Counter({"addition": 3}))
    assert first.cards == "2 in Anki" and first.complete
    assert second.cards == "owed: 1 of 2 drafted cards not in Anki" and second.owed


def test_empty_lean_cards_file_has_no_row(tmp_path):
    (tmp_path / "cards01.json").write_text("[]")
    assert tracker.lean_rows(tmp_path, Counter()) == []


def test_anki_tags_counts_notes_per_tag(monkeypatch):
    import card_load
    replies = {"findNotes": [1, 2], "notesInfo": [{"tags": ["nb::a/01", "topic::x"]}, {"tags": ["nb::a/01"]}]}
    monkeypatch.setattr(card_load, "anki", lambda action, **kw: replies[action])
    assert tracker.anki_tags("nb::", "tag:nb::*") == Counter({"a/01": 2})
    assert tracker.anki_tags("", "tag:nb::*") == Counter({"nb::a/01": 2, "topic::x": 1})


def test_anki_closed_gives_none(monkeypatch):
    import urllib.error
    import card_load

    def closed(action, **kw):
        raise urllib.error.URLError("refused")
    monkeypatch.setattr(card_load, "anki", closed)
    assert tracker.anki_tags("nb::", "tag:nb::*") is None
    assert tracker.cards_due() is None


def test_cards_due_has_every_kind(monkeypatch):
    import card_load
    monkeypatch.setattr(card_load, "anki", lambda action, **kw: [1, 2] if "is:due" in kw["query"] else [1, 2, 3])
    due = tracker.cards_due()
    assert list(due) == [label for label, _, _ in card_load.KINDS] and set(due.values()) == {2}


# --- names from the lesson contract ---

def declared(folder, nn="01", names=("teal", "repaired", "green-down", "ring", "row")):
    table = ", ".join(f'{i}: "{name}"' for i, name in enumerate(names, 1))
    defs = "".join(f"def ex{i}(x=...): ...\n" for i in range(1, len(names) + 1))
    (folder / f"checks{nn}.py").write_text(f"import something_missing\nEXERCISES = {{{table}}}\n{defs}")


def test_names_what_is_left(tmp_path):
    folder = tmp_path / "shaders"
    notebook(folder / "01-wgsl.ipynb", *[cell(f"check.ex{i}(x)", f"Exercise {i}: correct.\n") for i in (1, 2, 3)],
             cell("check.ex4(...)", "Exercise 4: put your answer in place of the ...\n"), cell("check.ex5(x)"))
    declared(folder)
    assert tracker.progress(folder / "01-wgsl.ipynb") == (3, 5, ("ring", "row"))
    [row] = tracker.check_rows("Shaders", folder, True, Counter())
    assert (row.done, row.total, row.left) == (3, 5, ("ring", "row"))
    assert "3/5 (left: ring, row)" in tracker.render([row], None, [])


def test_more_than_three_left_shows_no_names(tmp_path):
    folder = tmp_path / "shaders"
    notebook(folder / "01-wgsl.ipynb", cell("check.ex1(x)", "Exercise 1: correct.\n"), *[cell(f"check.ex{i}(x)") for i in (2, 3, 4, 5)])
    declared(folder)
    [row] = tracker.check_rows("Shaders", folder, True, Counter())
    out = tracker.render([row], None, [])
    assert len(row.left) == 4 and "1/5" in out and "left:" not in out


def test_falls_back_without_a_checks_file(tmp_path):
    nb = notebook(tmp_path / "01-a.ipynb", cell("check.ex1(x)", "Exercise 1: correct.\n"), cell("check.ex2(x)"))
    assert tracker.progress(nb) == (1, 2, ())


def test_falls_back_when_nothing_is_declared(tmp_path):
    nb = notebook(tmp_path / "01-a.ipynb", cell("check.ex1(x)", "Exercise 1: correct.\n"), cell("check.ex2(x)"))
    (tmp_path / "checks01.py").write_text("def helper(): ...\n")
    assert tracker.progress(nb) == (1, 2, ())


def test_total_comes_from_the_declarations(tmp_path):
    nb = notebook(tmp_path / "01-a.ipynb", cell("check.ex1(x)", "Exercise 1: correct.\n"))   # the cell for ex2 was deleted
    declared(tmp_path, names=("teal", "repaired"))
    assert tracker.progress(nb) == (1, 2, ("repaired",))


def test_undeclared_check_in_notebook_is_couldnt_read(tmp_path):
    folder = tmp_path / "nes"
    notebook(folder / "01-a.ipynb", cell("check.ex1(x)", "Exercise 1: correct.\n"), cell("check.ex9(x)"))
    declared(folder, names=("teal",))
    finished(folder / "02-b.ipynb")
    bad, good = tracker.check_rows("NES", folder, False, Counter())
    assert bad.cards == "couldn't read: 01-a.ipynb checks exercise 9, which checks01.py doesn't name" and not bad.complete
    assert good.complete


def test_bad_checks_file_is_couldnt_read_and_others_print(tmp_path):
    folder = tmp_path / "nes"
    finished(folder / "01-a.ipynb")
    (folder / "checks01.py").write_text('EXERCISES = {1: "a", 2: "a"}\ndef ex1(): ...\ndef ex2(): ...\n')
    finished(folder / "02-b.ipynb")
    bad, good = tracker.check_rows("NES", folder, False, Counter())
    assert bad.cards == 'couldn\'t read: checks01.py: the name "a" is used twice' and good.complete


def test_checks_file_with_a_syntax_error_is_named_and_others_print(tmp_path):
    folder = tmp_path / "nes"
    finished(folder / "01-a.ipynb")
    (folder / "checks01.py").write_text("def ex1(:\n")
    finished(folder / "02-b.ipynb")
    bad, good = tracker.check_rows("NES", folder, False, Counter())
    assert bad.cards == "couldn't read: checks01.py: doesn't parse (line 1)" and good.complete


def test_notebook_without_checks_beside_a_checks_file_is_not_listed(tmp_path):
    folder = tmp_path / "nes"
    finished(folder / "02-b.ipynb")
    notebook(folder / "02-notes.ipynb", cell("print('notes')"))
    declared(folder, nn="02", names=("teal", "repaired"))
    assert [r.name for r in tracker.check_rows("NES", folder, False, Counter())] == ["nes/02-b"]


def test_a_notebook_its_series_has_not_unlocked_says_locked():
    rows = [tracker.Row("Shaders", "shaders/03-shaping", 0, 27), tracker.Row("Shaders", "shaders/01-pixel", 18, 18),
            tracker.Row("NES", "nes/03-scroll", 1, 6, "owed: x")]
    tracker.mark_locked(rows, {"shaders/03-shaping", "shaders/01-pixel", "nes/03-scroll"})
    assert [r.cards for r in rows] == ["locked", "", "locked; owed: x"]
